"""Generate realistic synthetic real-user export zips and simulated-user tau2 outputs.

Used to test the entire loader + metrics + statistical analysis pipeline end-to-end
BEFORE touching any real participant data or spending API budget.

The synthetic real-user export matches `app/main.py:/admin/export` byte-for-byte in schema:
  - README.txt, run_config.jsonl
  - participants.csv/.jsonl, sessions.csv/.jsonl, turns.csv/.jsonl, post_task.csv/.jsonl
  - runs/<session_id>.json (SimulationRun JSON)
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from .metrics import diacritic_ratio

DEFAULT_TASK_PLAN = Path(__file__).resolve().parent.parent / "app" / "task_plan.json"

_CO_DAU_UTTERANCES = [
    "Chào shop, mình muốn kiểm tra và đổi sản phẩm trong đơn hàng này giúp mình nhé.",
    "Đúng rồi bạn, địa chỉ giao hàng của mình vẫn như trong hồ sơ nhé.",
    "Cảm ơn bạn nhiều, thế là xong hết yêu cầu của mình rồi ạ.",
]
_KHONG_DAU_UTTERANCES = [
    "chao shop, minh muon kiem tra va doi san pham trong don hang nay giup minh nhe",
    "dung roi ban, dia chi giao hang cua minh van nhu trong ho so nhe",
    "cam on ban nhieu, the la xong het yeu cau cua minh roi a",
]

_SURVEY_CHOICES = {
    "age_band": ["18–22", "23–29", "30–39", "40–49", "50+"],
    "region": ["Bắc", "Trung", "Nam", "Khác"],
    "device": ["Điện thoại", "Máy tính", "Máy tính bảng"],
    "ime": ["Telex", "VNI", "Bàn phím điện thoại", "Không dùng", "Khác"],
    "habit": ["Luôn có dấu", "Thường có dấu", "Nửa nọ nửa kia", "Thường không dấu", "Luôn không dấu"],
    "shop_freq": ["Hàng tuần", "Hàng tháng", "Vài lần/năm", "Hiếm khi"],
}

_MODEL_SPECS = [
    ("qwen3-235b-a22b", "qwen", "openrouter/qwen/qwen3-235b-a22b", 0.85, -0.25),
    ("gpt-4.1", "openai", "gpt-4.1", 1.05, -0.20),
    ("claude-sonnet-4", "anthropic", "anthropic/claude-sonnet-4-20250514", 0.95, -0.30),
    ("gemini-2.5-flash", "google", "gemini/gemini-2.5-flash", 0.65, -0.35),
    ("deepseek-v3", "deepseek", "openrouter/deepseek/deepseek-chat-v3-0324", 0.75, -0.30),
]


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


def _csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    cols = list(dict.fromkeys(k for r in rows for k in r)) if rows else []
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def _assign_abba(idx: int, tasks: list[dict[str, Any]], k: int = 4) -> list[dict[str, Any]]:
    """Mirror of `app/assignment.py:assign(..., typing_mode='assigned')`."""
    n = len(tasks)
    k = min(k, n)
    start = (idx * k) % n
    chosen = [tasks[(start + j) % n] for j in range(k)]
    shift = idx % k
    chosen = chosen[shift:] + chosen[:shift]
    a, b = ("co_dau", "khong_dau") if (idx // 2) % 2 == 0 else ("khong_dau", "co_dau")
    pattern = [a, b, b, a] if idx % 2 == 0 else [b, a, a, b]
    conds = [pattern[j % 4] for j in range(k)]
    return [dict(t, typing_condition=c) for t, c in zip(chosen, conds)]


def _task_latent_effects(tasks: list[dict[str, Any]], rng: np.random.Generator) -> dict[str, float]:
    """Latent log-odds difficulty anchored to p_en from task_plan.json."""
    eff = {}
    for t in tasks:
        key = f"{t['domain']}:{t['task_id']}"
        p_en = float(t.get("p_en", 0.6))
        p_clip = min(max(p_en, 0.12), 0.90)
        eff[key] = math.log(p_clip / (1.0 - p_clip)) + float(rng.normal(0.0, 0.25))
    return eff


def generate_synthetic_dataset(
    out_dir: str | Path,
    *,
    task_plan_path: str | Path = DEFAULT_TASK_PLAN,
    n_participants: int = 40,
    tasks_per_participant: int = 4,
    sim_trials: int = 4,
    seed: int = 2026,
    agent_llm: str = "anthropic/claude-haiku-5-5",
    seatau_commit: str = "312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9",
) -> dict[str, Path]:
    """Create both a synthetic real export zip and synthetic sim results tree in `out_dir`.

    Ground-truth DGP (log-odds of success):
      - Real co_dau:    logit = task_u + part_u - 0.15
      - Real khong_dau: logit = task_u + part_u - 0.15 - 0.85   (strong diacritics penalty)
      - Sim co_dau:     logit = task_u + model_bias
      - Sim khong_dau:  logit = task_u + model_bias + model_khong_dau_delta (smaller penalty)
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    plan = json.loads(Path(task_plan_path).read_text(encoding="utf-8"))
    tasks = plan["tasks"]
    practice = plan["practice"]
    task_u = _task_latent_effects(tasks, rng)

    # ------------------------------------------------------------------
    # 1. Synthetic Real-User Web Export ZIP
    # ------------------------------------------------------------------
    cfg_hash = "synth0000001"
    run_config_row = {
        "config_hash": cfg_hash,
        "config_json": json.dumps(
            {
                "seatau_commit": seatau_commit,
                "app_commit": "synthetic",
                "agent_llm": agent_llm,
                "agent_llm_args": {"temperature": 0.0},
                "seed": 300,
                "lang_id": "vi",
                "lang_components": ["db", "policy", "tasks", "tools", "user_guidelines"],
                "max_steps": 200,
                "max_errors": 10,
                "typing_mode": "assigned",
                "tasks_per_participant": tasks_per_participant,
                "task_plan": plan,
            },
            ensure_ascii=False,
        ),
        "created_at": 1765000000.0,
    }

    participants: list[dict[str, Any]] = []
    sessions: list[dict[str, Any]] = []
    turns: list[dict[str, Any]] = []
    post_task: list[dict[str, Any]] = []
    scores: list[dict[str, Any]] = []
    runs_json: dict[str, str] = {}

    for i in range(n_participants):
        pid = hashlib.sha256(f"synth_salt_{seed}_{i}".encode()).hexdigest()[:10]
        part_u = float(rng.normal(0.0, 0.55))
        survey = {k: str(rng.choice(v)) for k, v in _SURVEY_CHOICES.items()}
        participants.append(
            {
                "pid": pid,
                "consent_version": "v1.0-synth",
                "consent_iso": "2026-12-08T10:00:00Z",
                "finished": 1,
                **survey,
                "share_public": int(rng.integers(0, 2)),
            }
        )

        # Practice session (position=0, is_practice=1) -> loader MUST exclude by default
        pr_sid = f"real_p{i:03d}_prac"
        sessions.append(
            {
                "id": pr_sid,
                "participant": pid,
                "config_hash": cfg_hash,
                "domain": practice["domain"],
                "task_id": str(practice["task_id"]),
                "position": 0,
                "is_practice": 1,
                "typing_condition": "tu_nhien",
                "started_at": 1765000100.0 + i * 1000,
                "ended_at": 1765000220.0 + i * 1000,
                "started_iso": "2026-12-08T10:01:40Z",
                "ended_iso": "2026-12-08T10:03:40Z",
                "end_reason": "user_end",
                "n_user_turns": 2,
                "reward": 1.0,
                "agent_cost": 0.004,
                "prompt_tokens": 5000,
                "completion_tokens": 400,
                "agent_llm": agent_llm,
                "error": None,
                "llm_retries": 0,
            }
        )

        # Main tasks (ABBA/BAAB)
        assigned = _assign_abba(i, tasks, k=tasks_per_participant)
        for pos, t in enumerate(assigned, start=1):
            sid = f"real_p{i:03d}_t{pos}"
            tkey = f"{t['domain']}:{t['task_id']}"
            cond = t["typing_condition"]
            logit = task_u[tkey] + part_u - 0.15 + (-0.85 if cond == "khong_dau" else 0.0)
            p_succ = _sigmoid(logit)
            reward = 1.0 if rng.random() < p_succ else 0.0

            utts = _CO_DAU_UTTERANCES if cond == "co_dau" else _KHONG_DAU_UTTERANCES
            t0 = 1765000300.0 + i * 1000 + pos * 150
            msgs = [{"role": "assistant", "content": "Xin chào, em có thể giúp gì cho anh/chị ạ?"}]
            for turn_idx, text in enumerate(utts, start=1):
                dr = diacritic_ratio(text)
                turns.append(
                    {
                        "session_id": sid,
                        "turn": turn_idx,
                        "sent_at": t0 + turn_idx * 25.0,
                        "sent_iso": "2026-12-08T10:05:00Z",
                        "n_chars": len(text),
                        "diacritic_ratio": dr,
                        "compose_ms": int(rng.integers(2500, 12000)),
                        "n_deletes": int(rng.integers(0, 6)),
                        "n_paste_blocked": 0,
                        "agent_latency_ms": int(rng.integers(600, 2200)),
                        "agent_cost": 0.0025,
                        "llm_retries": 0,
                    }
                )
                msgs.append({"role": "user", "content": text})
                msgs.append(
                    {
                        "role": "assistant",
                        "content": "Dạ em đã xử lý yêu cầu cho anh/chị rồi ạ.",
                        "cost": 0.0025,
                        "usage": {"prompt_tokens": 3500, "completion_tokens": 200},
                    }
                )

            sessions.append(
                {
                    "id": sid,
                    "participant": pid,
                    "config_hash": cfg_hash,
                    "domain": t["domain"],
                    "task_id": str(t["task_id"]),
                    "position": pos,
                    "is_practice": 0,
                    "typing_condition": cond,
                    "started_at": t0,
                    "ended_at": t0 + 110.0,
                    "started_iso": "2026-12-08T10:05:00Z",
                    "ended_iso": "2026-12-08T10:06:50Z",
                    "end_reason": "user_end",
                    "n_user_turns": len(utts),
                    "reward": reward,
                    "agent_cost": 0.0075,
                    "prompt_tokens": 10500,
                    "completion_tokens": 600,
                    "agent_llm": agent_llm,
                    "error": None,
                }
            )
            post_task.append(
                {
                    "session_id": sid,
                    "solved": "Xong" if reward == 1.0 else "Chưa",
                    "satisfaction": str(int(rng.integers(4, 6) if reward == 1.0 else rng.integers(1, 4))),
                    "scenario_clear": "Dễ",
                    "followed_typing": "Có",
                    "comment": "",
                    "created_iso": "2026-12-08T10:07:00Z",
                }
            )
            scores.append(
                {
                    "session_id": sid,
                    "scored_at": "2026-12-08T12:00:00Z",
                    "scorer_version": "nckh-scoring-1",
                    "eval_type": "all",
                    "judge_llm": "gpt-6-luna",
                    "judge_args": json.dumps({"temperature": 0.0}),
                    "judge_calls": 1,
                    "judge_cost": 0.0018,
                    "seatau_commit": seatau_commit,
                    "tau2_data_dir": "",
                    "termination_reason": "user_stop",
                    "reward": reward,
                    "reward_basis": "DB,NL_ASSERTION" if t["domain"] == "retail" else "DB,COMMUNICATE",
                    "db_reward": reward,
                    "env_assertion_reward": None,
                    "action_reward": None,
                    "communicate_reward": reward if t["domain"] == "airline" else None,
                    "nl_reward": reward if t["domain"] == "retail" else None,
                    "n_nl_assertions": 2 if t["domain"] == "retail" else None,
                    "n_nl_met": (2 if reward == 1.0 else 0) if t["domain"] == "retail" else None,
                    "language_correctness": 1.0,
                }
            )
            runs_json[f"runs/{sid}.json"] = json.dumps(
                {
                    "id": sid,
                    "task_id": str(t["task_id"]),
                    "termination_reason": "user_stop",
                    "duration": 110.0,
                    "agent_cost": 0.0075,
                    "user_cost": 0.0,
                    "messages": msgs,
                    "reward_info": {"reward": reward},
                },
                ensure_ascii=False,
            )

    real_zip = out / "synthetic_real_export.zip"
    with zipfile.ZipFile(real_zip, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("SCHEMA_VERSION", "1.2\n")
        z.writestr("README.txt", "Synthetic NCKH web export (schema 1.2) for pipeline testing.\n")
        z.writestr("run_config.jsonl", json.dumps(run_config_row, ensure_ascii=False) + "\n")
        for name, rows in (
            ("participants", participants),
            ("sessions", sessions),
            ("turns", turns),
            ("post_task", post_task),
            ("scores", scores),
        ):
            z.writestr(f"{name}.csv", _csv_bytes(rows))
            z.writestr(f"{name}.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
        for rel, body in runs_json.items():
            z.writestr(rel, body)

    # ------------------------------------------------------------------
    # 2. Synthetic Simulated-User Results (5 model families x 2 conditions)
    # ------------------------------------------------------------------
    sim_root = out / "synthetic_sim_runs"
    sim_root.mkdir(parents=True, exist_ok=True)
    domains = sorted({t["domain"] for t in tasks})

    for model_id, family, litellm_model, bias, khong_dau_delta in _MODEL_SPECS:
        for cond in ("co_dau", "khong_dau"):
            run_dir = sim_root / f"{model_id}_{cond}"
            run_dir.mkdir(parents=True, exist_ok=True)
            manifest_runs = []
            for dom in domains:
                dom_tasks = [t for t in tasks if t["domain"] == dom]
                sims = []
                for t in dom_tasks:
                    tkey = f"{dom}:{t['task_id']}"
                    logit = task_u[tkey] + bias + (khong_dau_delta if cond == "khong_dau" else 0.0)
                    p_succ = _sigmoid(logit)
                    utts = _CO_DAU_UTTERANCES if cond == "co_dau" else _KHONG_DAU_UTTERANCES
                    for trial in range(sim_trials):
                        reward = 1.0 if rng.random() < p_succ else 0.0
                        msgs = [{"role": "assistant", "content": "Xin chào, em có thể giúp gì ạ?"}]
                        for u in utts:
                            msgs.append({"role": "user", "content": u})
                            msgs.append(
                                {
                                    "role": "assistant",
                                    "content": "Dạ em đã kiểm tra và xử lý xong ạ.",
                                    "cost": 0.0025,
                                    "usage": {"prompt_tokens": 4000, "completion_tokens": 250},
                                }
                            )
                        msgs.append({"role": "user", "content": "###STOP###"})
                        sims.append(
                            {
                                "id": f"{model_id}_{cond}_{dom}_{t['task_id']}_t{trial}",
                                "task_id": str(t["task_id"]),
                                "trial": trial,
                                "duration": float(rng.uniform(8.0, 25.0)),
                                "termination_reason": "user_stop",
                                "agent_cost": 0.008,
                                "user_cost": 0.004,
                                "messages": msgs,
                                "reward_info": {"reward": reward},
                            }
                        )
                res_file = f"{dom}_results.json"
                (run_dir / res_file).write_text(
                    json.dumps(
                        {
                            "info": {
                                "git_commit": seatau_commit,
                                "environment_info": {"domain_name": dom},
                                "agent_info": {"llm": agent_llm},
                                "user_info": {"llm": litellm_model},
                            },
                            "simulations": sims,
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                manifest_runs.append({"domain": dom, "results_file": res_file})

            manifest = {
                "user_model_id": model_id,
                "model_family": family,
                "user_llm": litellm_model,
                "agent_llm": agent_llm,
                "condition": cond,
                "seatau_commit": seatau_commit,
                "lang_id": "vi",
                "seed": 300,
                "num_trials": sim_trials,
                "config_hash": f"sim_{model_id}_{cond}",
                "runs": manifest_runs,
            }
            (run_dir / "run_manifest.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
            )

    return {"real_zip": real_zip, "sim_dir": sim_root}
