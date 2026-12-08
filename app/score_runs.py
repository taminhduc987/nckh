"""Chấm offline các hội thoại đã thu, đúng evaluator + gói ngôn ngữ như `tau2 run --lang-id vi`.

Chạy từ repo SEATauBench (cần biến môi trường cho LLM judge NL assertions, mặc định
DEFAULT_LLM_NL_ASSERTIONS trong tau2/config.py):
    python <web/app>/score_runs.py --db "$DATABASE_URL" [--eval-type all|env] [--rescore]
    python <web/app>/score_runs.py --data-dir <NCKH_DATA_DIR>   # SQLite local
Ghi reward vào bảng sessions và reward_info vào run JSON trong bảng runs.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "viet_gym"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from viet_gym_env import VietUserGymEnv  # noqa: E402

from db import DB  # noqa: E402
from tau2.data_model.simulation import SimulationRun  # noqa: E402
from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation  # noqa: E402


def score(target: str, eval_type: str = "all", rescore: bool = False) -> list[tuple]:
    db = DB(target)
    where = "" if rescore else "AND s.reward IS NULL"
    rows = db.all("SELECT s.*, r.run_json FROM sessions s JOIN runs r ON r.session_id=s.id "
                  f"WHERE r.status='final' {where}")
    out = []
    for s in rows:
        run = SimulationRun.model_validate_json(s["run_json"])
        cfg = json.loads(db.one("SELECT config_json FROM run_config WHERE config_hash=?",
                                (s["config_hash"],))["config_json"])
        env = VietUserGymEnv(domain=s["domain"], task_id=s["task_id"], lang_id=cfg["lang_id"],
                             lang_components=cfg["lang_components"])
        res = evaluate_simulation(
            simulation=run, task=env._get_task(),
            evaluation_type=EvaluationType.ALL if eval_type == "all" else EvaluationType.ENV,
            solo_mode=False, domain=s["domain"],
            lang_id=cfg["lang_id"], lang_components=cfg["lang_components"])
        run.reward_info = res
        db.save_run(s["id"], "final", run.model_dump_json())
        db.exec("UPDATE sessions SET reward=? WHERE id=?", (res.reward, s["id"]))
        out.append((s["id"], res.reward))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--db", help="DATABASE_URL Postgres (hoặc đường dẫn file SQLite)")
    g.add_argument("--data-dir", type=Path, help="thư mục chứa nckh.sqlite3")
    ap.add_argument("--eval-type", choices=["all", "env"], default="all",
                    help="all = giống tau2 run (cần LLM judge). env = chỉ DB, để kiểm tra nhanh.")
    ap.add_argument("--rescore", action="store_true")
    a = ap.parse_args()
    res = score(a.db or str(a.data_dir / "nckh.sqlite3"), a.eval_type, a.rescore)
    print(f"Đã chấm {len(res)} hội thoại. Reward TB: "
          f"{sum(r for _, r in res) / len(res):.3f}" if res else "Không có gì để chấm.")
