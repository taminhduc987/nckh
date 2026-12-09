"""Kiểm chứng đường chấm điểm bằng gold trajectory + đối chứng âm, và đánh dấu task "agent thụ động vẫn đạt".

    cd <SEATauBench> && python <repo>/viet_gym/verify_gold.py [--domains retail airline] [--judge stub|upstream|<model>]
        [--out report.json] [--annotate-task-plan <repo>/app/task_plan.json]

- gold   : agent gọi đúng action vàng + nói đủ communicate_info -> PHẢI đạt reward 1 ở mọi task.
- empty  : agent không làm gì -> task nào vẫn đạt (eval "all") là task "phải từ chối / chỉ trả lời":
           DB không đổi nên agent thụ động vẫn được điểm DB. Báo cáo riêng các task này.
- judge  : "stub" (mặc định, KHÔNG gọi API: NL_ASSERTION luôn đạt, chỉ kiểm đường ống) | "upstream"
           (azure/gpt-4.1-mini như tau2 run, TỐN TIỀN) | tên model litellm bất kỳ (TỐN TIỀN).
Đặt TAU2_DATA_DIR=<overlay Việt hóa> để kiểm bản Việt hóa (scripts/vietnamize).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scoring import breakdown, empty_run, evaluate, gold_run, judge, load_tasks, now_iso, stub_judge_args  # noqa: E402


def verify(domains=("retail", "airline"), judge_llm: str = "stub", lang_id: str = "vi",
           task_ids: dict[str, set[str]] | None = None) -> dict:
    from loguru import logger
    logger.remove()
    logger.add(sys.stderr, level="ERROR")
    llm, args = (None, stub_judge_args()) if judge_llm == "stub" else \
        (None, None) if judge_llm == "upstream" else (judge_llm, {"temperature": 0.0})
    report = {"created": now_iso(), "lang_id": lang_id, "judge": judge_llm, "domains": {}}
    with judge(llm, args) as ju:
        for d in domains:
            rows = []
            for t in load_tasks(d, lang_id):
                if task_ids and d in task_ids and str(t.id) not in task_ids[d]:
                    continue
                g = evaluate(gold_run(d, t, lang_id), t, d, lang_id)
                e = evaluate(empty_run(t), t, d, lang_id)
                e_env = evaluate(empty_run(t), t, d, lang_id, eval_type="env")
                writes = [a.name for a in (t.evaluation_criteria.actions or [])] if t.evaluation_criteria else []
                rows.append({"task_id": str(t.id), "gold_reward": g.reward, "gold": breakdown(g),
                             "empty_reward": e.reward, "empty_db_reward": e_env.reward,
                             "passive_db_pass": e_env.reward == 1.0,
                             "reward_basis": [b.value for b in t.evaluation_criteria.reward_basis],
                             "n_gold_actions": len(writes)})
            n_ok = sum(r["gold_reward"] == 1.0 for r in rows)
            report["domains"][d] = {
                "n_tasks": len(rows), "gold_pass": n_ok,
                "passive_db_pass": [r["task_id"] for r in rows if r["passive_db_pass"]],
                "empty_pass_all": [r["task_id"] for r in rows if r["empty_reward"] == 1.0],
                "gold_fail": [r["task_id"] for r in rows if r["gold_reward"] != 1.0],
                "tasks": rows,
            }
    report["judge_usage"] = {"llm": "stub (mock_response, không gọi API)" if judge_llm == "stub" else ju.llm, "calls": ju.calls, "cost_usd": 0.0 if judge_llm == "stub" else ju.cost,
                             "prompt_tokens": ju.prompt_tokens, "completion_tokens": ju.completion_tokens}
    return report


def annotate_task_plan(path: Path, report: dict) -> dict:
    """Thêm cờ `passive_db_pass` cho từng task trong task_plan (báo cáo riêng, xem docs/data_contract.md)."""
    plan = json.loads(path.read_text(encoding="utf-8"))
    passive = {(d, t) for d, r in report["domains"].items() for t in r["passive_db_pass"]}
    for t in plan["tasks"] + [plan["practice"]]:
        if t["domain"] in report["domains"]:
            t["passive_db_pass"] = (t["domain"], str(t["task_id"])) in passive
    plan["_passive_db_pass_note"] = (
        "passive_db_pass=true: agent không làm gì (không ghi DB) vẫn đạt điểm DB -> task kiểu 'phải từ chối / "
        "chỉ trả lời'. Báo cáo riêng; không gộp vào task success chính nếu reward_basis không có NL/COMMUNICATE "
        "phân biệt được. Sinh bởi viet_gym/verify_gold.py.")
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return plan


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", nargs="+", default=["retail", "airline"])
    ap.add_argument("--judge", default="stub")
    ap.add_argument("--lang-id", default="vi")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--annotate-task-plan", type=Path)
    a = ap.parse_args()
    rep = verify(a.domains, a.judge, a.lang_id)
    for d, r in rep["domains"].items():
        print(f"{d}: gold {r['gold_pass']}/{r['n_tasks']} | agent thụ động vẫn đạt DB: {len(r['passive_db_pass'])} task "
              f"| đạt cả eval 'all': {len(r['empty_pass_all'])} | gold trượt: {r['gold_fail']}")
    print("judge:", rep["judge_usage"])
    if a.out:
        a.out.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.annotate_task_plan:
        annotate_task_plan(a.annotate_task_plan, rep)
        print("đã ghi cờ passive_db_pass vào", a.annotate_task_plan)
