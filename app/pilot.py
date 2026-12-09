"""Pilot end-to-end KHÔNG có người tham gia thật: chạy N phiên qua ĐÚNG luồng web (mã -> consent -> khảo sát ->
task -> câu hỏi sau task), agent là LLM thật (NCKH_AGENT_LLM), "người dùng" là user simulator gốc của SEATauBench
(tau2 `user_simulator`, có chỉ dẫn ngôn ngữ vi như `tau2 run --lang-id vi`). Sau đó chấm bằng score_runs.py.

Mục đích: kiểm đường ống thu thật (gọi model, lưu DB, log token/chi phí, export, chấm điểm), KHÔNG phải dữ liệu
nghiên cứu (user là LLM, không theo điều kiện kiểu gõ). Dữ liệu pilot nên nằm ở DB riêng (NCKH_DATA_DIR riêng).

    cd <SEATauBench> && NCKH_DEMO=0 NCKH_AGENT_LLM=gpt-4.1-mini NCKH_DATA_DIR=/tmp/nckh_pilot \\
        OPENAI_API_KEY=... python <repo>/app/pilot.py --sessions 2 --user-llm gpt-4.1-mini [--yes]

Pilot MIỄN PHÍ (OpenRouter free tier, cần OPENROUTER_API_KEY; free tier giới hạn số request/ngày):
    NCKH_DEMO=0 NCKH_AGENT_LLM=openrouter/nvidia/nemotron-3-ultra-550b-a55b:free NCKH_DATA_DIR=/tmp/nckh_pilot \
        OPENROUTER_API_KEY=... python <repo>/app/pilot.py --sessions 2 \
        --user-llm openrouter/nvidia/nemotron-3-ultra-550b-a55b:free --yes

Không có --yes: chỉ in ƯỚC TÍNH chi phí rồi dừng (không gọi API).
Ghi log tái lập (model ID, ngày, temperature, seed, commit SEATauBench + app, chi phí, token) vào
NCKH_DATA_DIR/pilot_<thời điểm>.json.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parent

# Ước lượng thô (đo 2026-12-08 trên SEATauBench 312f3e6): system prompt + tool schema tiếng Việt của agent
# ~20 nghìn ký tự (retail 8,3k + 12,2k; airline 8,9k + 11,1k) ≈ 6–7 nghìn token; ~15 lần gọi agent/phiên
# (kể cả bước gọi tool), lịch sử trung bình ~3 nghìn token -> ~150k prompt token/phiên. User sim ~12 lần x ~3k.
EST = {"agent_prompt": 150_000, "agent_completion": 3_000, "user_prompt": 36_000, "user_completion": 1_500}


def estimate(agent_llm: str, user_llm: str, n: int) -> dict:
    import litellm

    def c(model, p, q):
        try:
            a, b = litellm.cost_per_token(model=model, prompt_tokens=p, completion_tokens=q)
            return a + b
        except Exception:  # noqa: BLE001
            return None
    ag = c(agent_llm, EST["agent_prompt"] * n, EST["agent_completion"] * n)
    us = c(user_llm, EST["user_prompt"] * n, EST["user_completion"] * n)
    return {"sessions": n, "agent_usd": ag, "user_sim_usd": us,
            "total_usd": (ag or 0) + (us or 0) if ag is not None and us is not None else None,
            "assumptions": EST, "note": "ước lượng thô, chưa tính prompt caching; sai số có thể ±50%"}


def _git(path: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def run(n_sessions: int, user_llm: str, user_args: dict, max_user_turns: int) -> dict:
    sys.path.insert(0, str(APP))
    from fastapi.testclient import TestClient

    import main
    import settings
    from tau2.data_model.message import AssistantMessage
    from tau2.runner.build import build_user

    import llm_retry  # viet_gym đã ở sys.path qua runtime/main
    # agent đã được VietUserGymEnv bọc; pilot bọc thêm user simulator để free tier 429 không làm hỏng pilot
    llm_retry.install(("tau2.agent.llm_agent", "tau2.user.user_simulator"))

    if settings.DEMO:
        raise SystemExit("NCKH_DEMO=1: pilot cần agent thật, đặt NCKH_DEMO=0.")
    client = TestClient(main.app)
    code = main._create_participants(1)[0]
    client.post("/login", data={"code": code})
    client.post("/consent", data={"c_agree": "on", "c_no_pii": "on"})
    client.post("/survey", data={k: v[0] for k, v in main.SURVEY_FIELDS.items()})
    sessions = main.db.all("SELECT * FROM sessions WHERE participant=? ORDER BY position", (code,))[:n_sessions]
    out, user_cost = [], 0.0
    for s in sessions:
        t0 = time.time()
        r = client.get(f"/task/{s['id']}")
        assert r.status_code == 200, r.text[:300]
        live = main.envs.get(s["id"])
        task = live.env._get_task()
        user = build_user("user_simulator", live.env._get_environment(), task, llm=user_llm, llm_args=user_args,
                          lang_components=set(main.CONFIG["lang_components"]), runtime_lang_id=main.CONFIG["lang_id"])
        state = user.get_init_state()
        agent_msgs = [t for role, t in live.transcript if role == "agent"]
        done, turns = False, 0
        while not done and turns < max_user_turns:
            msg = AssistantMessage(role="assistant", content="\n".join(agent_msgs) or "...")
            um, state = user.generate_next_message(msg, state)
            user_cost += um.cost or 0.0
            text = (um.content or "").strip()
            turns += 1
            if user.is_stop(um) or not text:
                client.post(f"/api/task/{s['id']}/end")
                break
            resp = client.post(f"/api/task/{s['id']}/message", json={"text": text}).json()
            if "error" in resp and not resp.get("done"):
                raise RuntimeError(resp["error"])
            agent_msgs, done = resp.get("agent_messages", []), resp.get("done", False)
        else:
            if not done:
                client.post(f"/api/task/{s['id']}/end")
        if not s["is_practice"]:
            client.post(f"/post/{s['id']}", data={k: v[0] for k, v in main.POST_FIELDS.items()})
        row = main.db.one("SELECT * FROM sessions WHERE id=?", (s["id"],))
        out.append({"session_id": s["id"], "domain": s["domain"], "task_id": s["task_id"],
                    "is_practice": s["is_practice"], "end_reason": row["end_reason"], "user_turns": turns,
                    "agent_cost": row["agent_cost"], "prompt_tokens": row["prompt_tokens"],
                    "completion_tokens": row["completion_tokens"], "wall_s": round(time.time() - t0, 1)})
    return {"participant_code": "(pilot, không xuất)", "sessions": out, "user_sim_cost": user_cost,
            "config_hash": main.CONFIG_HASH, "config": {k: main.CONFIG[k] for k in (
                "seatau_commit", "app_commit", "agent_llm", "agent_llm_args", "seed", "lang_id", "max_steps",
                "litellm", "python")}, "db": "postgres" if main.db.kind == "postgres" else settings.DATABASE_URL}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", type=int, default=2, help="số phiên (phiên đầu là task luyện tập)")
    ap.add_argument("--user-llm", default="gpt-4.1-mini")
    ap.add_argument("--user-args", default='{"temperature": 0.0}')
    ap.add_argument("--max-user-turns", type=int, default=25)
    ap.add_argument("--yes", action="store_true", help="đồng ý gọi API thật (tốn tiền)")
    a = ap.parse_args()
    agent_llm = os.environ.get("NCKH_AGENT_LLM", "gpt-4.1-mini")
    est = estimate(agent_llm, a.user_llm, a.sessions)
    print("[ước tính]", json.dumps(est, ensure_ascii=False))
    if not a.yes:
        raise SystemExit("Chưa gọi API. Thêm --yes để chạy pilot thật.")
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    res = run(a.sessions, a.user_llm, json.loads(a.user_args), a.max_user_turns)
    agent_cost = sum(s["agent_cost"] or 0 for s in res["sessions"])
    log = {"kind": "pilot", "started_utc": started, "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "estimate": est, "user_sim": {"llm": a.user_llm, "args": json.loads(a.user_args)},
           "app_git_commit": _git(APP.parent), "agent_cost_usd": agent_cost,
           "total_cost_usd": agent_cost + res["user_sim_cost"], **res}
    data_dir = Path(os.environ.get("NCKH_DATA_DIR", APP / "data_out"))
    data_dir.mkdir(parents=True, exist_ok=True)
    p = data_dir / f"pilot_{started.replace(':', '')}.json"
    p.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("agent_cost_usd", "total_cost_usd", "sessions")}, ensure_ascii=False, indent=1))
    print("log:", p, "\nChấm: python", APP / "score_runs.py", "--data-dir", data_dir, "(hoặc --db $DATABASE_URL) --yes")
