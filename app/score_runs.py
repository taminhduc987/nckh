"""Chấm offline bằng ĐÚNG evaluator gốc của SEATauBench (commit 312f3e6), như `tau2 run --lang-id vi`:
DB/ENV + ACTION + COMMUNICATE + NL_ASSERTION (theo reward_basis của từng task). Judge NL cấu hình được.

Chạy từ repo SEATauBench (cùng TAU2_DATA_DIR với lúc thu, nếu dùng bản Việt hóa):
    # 1) hội thoại người thật trong DB của web
    python <repo>/app/score_runs.py --db "$DATABASE_URL" [--judge-llm gpt-4.1-mini] [--rescore] [--yes]
    python <repo>/app/score_runs.py --data-dir <NCKH_DATA_DIR>          # SQLite local
    # 2) chấm lại kết quả `tau2 run` (simulated users) bằng CÙNG judge -> so sim–real công bằng
    python <repo>/app/score_runs.py --tau2-results data/simulations/<run>.json --out sim_scores.csv --yes

Judge: --judge-llm / NCKH_JUDGE_LLM (mặc định = upstream `azure/gpt-4.1-mini`), --judge-args /
NCKH_JUDGE_LLM_ARGS (mặc định {"temperature": 0.0}). `--judge-llm stub` = không gọi API (NL luôn đạt, chỉ để test).
Luôn in ước tính số lần gọi judge + chi phí TRƯỚC khi chạy; có lần gọi API thật thì phải thêm --yes.
Kết quả: sessions.reward, bảng `scores` (1 dòng/phiên, cột xem docs/data_contract.md), run.reward_info.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "viet_gym"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scoring import (SCORER_VERSION, UPSTREAM_JUDGE_ARGS, UPSTREAM_JUDGE_LLM, breakdown, evaluate,  # noqa: E402
                     judge, now_iso, stub_judge_args)
from viet_gym_env import VietUserGymEnv  # noqa: E402

from db import DB, SCORE_COLS  # noqa: E402
from tau2.data_model.simulation import SimulationRun, TerminationReason  # noqa: E402
from tau2.data_model.tasks import RewardType  # noqa: E402

def judge_from_args(llm: str | None, args_json: str | None) -> tuple[str | None, dict | None, str]:
    llm = llm or os.environ.get("NCKH_JUDGE_LLM") or None
    args_json = args_json or os.environ.get("NCKH_JUDGE_LLM_ARGS") or None
    if llm == "stub":
        return None, stub_judge_args(), "stub"
    args = json.loads(args_json) if args_json else dict(UPSTREAM_JUDGE_ARGS)
    return llm or UPSTREAM_JUDGE_LLM, args, llm or UPSTREAM_JUDGE_LLM


def _seatau_commit() -> str:
    try:
        return subprocess.run(["git", "-C", os.environ.get("SEATAU_DIR", "."), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return os.environ.get("SEATAU_COMMIT", "unknown")


def needs_judge(run: SimulationRun, task) -> bool:
    ec = task.evaluation_criteria
    return (ec is not None and RewardType.NL_ASSERTION in ec.reward_basis and bool(ec.nl_assertions)
            and run.termination_reason in (TerminationReason.AGENT_STOP, TerminationReason.USER_STOP))


def estimate(items, judge_llm: str | None, label: str) -> tuple[int, float | None]:
    """Ước tính số lần gọi judge và chi phí (USD) theo bảng giá litellm. ~3,2 ký tự/token cho tiếng Việt
    (đo trên tokenizer o200k là xấp xỉ, nên chỉ coi là cỡ độ lớn); completion ~150 token/assertion."""
    n, pt, ct = 0, 0, 0
    for run, task in items:
        if needs_judge(run, task):
            n += 1
            chars = sum(len(str(m.content or "")) for m in run.messages or [])
            pt += int(chars / 3.2) + 450
            ct += 150 * len(task.evaluation_criteria.nl_assertions)
    cost = None
    if n and label != "stub":
        try:
            import litellm
            p, c = litellm.cost_per_token(model=judge_llm, prompt_tokens=pt, completion_tokens=ct)
            cost = p + c
        except Exception:  # noqa: BLE001
            cost = None
    print(f"[ước tính] {len(items)} hội thoại, {n} lần gọi judge ({label}), ~{pt} prompt + ~{ct} completion token, "
          f"chi phí ≈ {'0 (stub)' if label == 'stub' else ('$%.4f' % cost if cost is not None else 'không rõ giá model')}")
    return n, cost


def _row(sid: str, res, ju, eval_type: str, judge_label: str, run: SimulationRun) -> dict:
    return {"session_id": sid, "scored_at": now_iso(), "scorer_version": SCORER_VERSION, "eval_type": eval_type,
            "judge_llm": judge_label, "judge_args": json.dumps(ju.args, sort_keys=True),
            "judge_calls": ju.calls, "judge_cost": round(ju.cost, 8) if judge_label != "stub" else 0.0,
            "seatau_commit": _seatau_commit(), "tau2_data_dir": os.environ.get("TAU2_DATA_DIR", ""),
            "termination_reason": run.termination_reason.value, **breakdown(res)}


def score_one(run, task, domain, lang_id, lang_components, eval_type, jl, ja, label, sid):
    with judge(jl, ja) as ju:
        res = evaluate(run, task, domain, lang_id, lang_components, eval_type)
    row = _row(sid, res, ju, eval_type, label, run)
    res.info = {**(res.info or {}), "nckh_scoring": {k: row[k] for k in (
        "scored_at", "scorer_version", "eval_type", "judge_llm", "judge_args", "seatau_commit", "tau2_data_dir")}}
    return res, row


def score(target: str, eval_type: str = "all", rescore: bool = False, judge_llm: str | None = None,
          judge_args: str | None = None, yes: bool = False) -> list[tuple]:
    """Chấm các phiên `final` trong DB web. Trả [(session_id, reward)]."""
    jl, ja, label = judge_from_args(judge_llm, judge_args)
    db = DB(target)
    where = "" if rescore else "AND s.reward IS NULL"
    rows = db.all("SELECT s.*, r.run_json FROM sessions s JOIN runs r ON r.session_id=s.id "
                  f"WHERE r.status='final' {where}")
    items = []
    for s in rows:
        run = SimulationRun.model_validate_json(s["run_json"])
        cfg = json.loads(db.one("SELECT config_json FROM run_config WHERE config_hash=?",
                                (s["config_hash"],))["config_json"])
        env = VietUserGymEnv(domain=s["domain"], task_id=s["task_id"], lang_id=cfg["lang_id"],
                             lang_components=cfg["lang_components"])
        items.append((s, run, env._get_task(), cfg))
    n_calls, _ = estimate([(r, t) for _, r, t, _ in items], jl, label) if eval_type == "all" else (0, 0)
    if n_calls and label != "stub" and not yes:
        print("Có gọi API judge thật. Thêm --yes để chạy.")
        return []
    out = []
    for s, run, task, cfg in items:
        res, row = score_one(run, task, s["domain"], cfg["lang_id"], cfg["lang_components"], eval_type,
                             jl, ja, label, s["id"])
        run.reward_info = res
        db.save_run(s["id"], "final", run.model_dump_json())
        db.exec("UPDATE sessions SET reward=? WHERE id=?", (res.reward, s["id"]))
        db.upsert("scores", row, ["session_id"])
        out.append((s["id"], res.reward))
    return out


def score_tau2_results(path: Path, out_csv: Path, domain: str | None, lang_id: str | None,
                       eval_type: str = "all", judge_llm: str | None = None, judge_args: str | None = None,
                       yes: bool = False) -> list[dict]:
    """Chấm lại file kết quả `tau2 run` (simulated users) bằng cùng evaluator + judge như dữ liệu người thật."""
    from tau2.data_model.simulation import Results

    jl, ja, label = judge_from_args(judge_llm, judge_args)
    res_obj = Results.load(path)
    info = res_obj.info.model_dump() if hasattr(res_obj.info, "model_dump") else {}
    domain = domain or (info.get("environment_info") or {}).get("domain_name")
    lang_id = lang_id if lang_id is not None else info.get("lang_id")
    lang_components = info.get("lang_components")
    tasks = {str(t.id): t for t in res_obj.tasks}
    items = [(s, tasks[str(s.task_id)]) for s in res_obj.simulations]
    n_calls, _ = estimate(items, jl, label) if eval_type == "all" else (0, 0)
    if n_calls and label != "stub" and not yes:
        print("Có gọi API judge thật. Thêm --yes để chạy.")
        return []
    rows = []
    for sim, task in items:
        base = {"source": "tau2_run", "results_file": path.name, "task_id": str(sim.task_id),
                "trial": sim.trial, "seed": sim.seed,
                "original_reward": sim.reward_info.reward if sim.reward_info else None}
        try:
            _, row = score_one(sim, task, domain, lang_id, lang_components, eval_type, jl, ja, label, sim.id)
            rows.append({**base, **row, "error": ""})
        except Exception as e:  # noqa: BLE001 - replay lỗi (vd. kết quả cũ không khớp code hiện tại): ghi lại, chấm tiếp
            rows.append({**base, **{c: None for c in SCORE_COLS}, "session_id": sim.id, "error": repr(e)[:300]})
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "results_file", "task_id", "trial", "seed", "original_reward",
                                          *SCORE_COLS, "error"])
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--db", help="DATABASE_URL Postgres (hoặc đường dẫn file SQLite)")
    g.add_argument("--data-dir", type=Path, help="thư mục chứa nckh.sqlite3")
    g.add_argument("--tau2-results", type=Path, help="file/thư mục kết quả `tau2 run` để chấm lại cùng judge")
    ap.add_argument("--out", type=Path, default=Path("sim_scores.csv"), help="CSV khi dùng --tau2-results")
    ap.add_argument("--domain")
    ap.add_argument("--lang-id")
    ap.add_argument("--eval-type", choices=["all", "env"], default="all",
                    help="all = giống tau2 run (có judge NL). env = chỉ DB, không gọi LLM.")
    ap.add_argument("--judge-llm", help="model litellm cho NL_ASSERTION; 'stub' = không gọi API")
    ap.add_argument("--judge-args", help='JSON, vd. \'{"temperature": 0.0}\'')
    ap.add_argument("--rescore", action="store_true")
    ap.add_argument("--yes", action="store_true", help="đồng ý gọi API judge thật (tốn tiền)")
    a = ap.parse_args()
    import name_lookup
    print(f"name_lookup={name_lookup.info()['mode']} (phải trùng chế độ lúc thu/chạy sim, xem run_config.name_lookup)")
    if a.tau2_results:
        rows = score_tau2_results(a.tau2_results, a.out, a.domain, a.lang_id, a.eval_type, a.judge_llm,
                                  a.judge_args, a.yes)
        print(f"Đã chấm {len(rows)} simulation -> {a.out}")
    else:
        res = score(a.db or str(a.data_dir / "nckh.sqlite3"), a.eval_type, a.rescore, a.judge_llm, a.judge_args,
                    a.yes)
        print(f"Đã chấm {len(res)} hội thoại. Reward TB: {sum(r for _, r in res) / len(res):.3f}"
              if res else "Không có gì để chấm.")
