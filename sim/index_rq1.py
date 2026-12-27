"""Gom các đợt RQ1 đã chấm thành `index.json` + `scores.csv` chung, và kiểm chúng so sánh được với nhau. Không gọi API.

    python sim/index_rq1.py [sim/results/rq1]

Dừng nếu các đợt khác agent, judge, overlay, litellm, seed, guideline, tập task hay số trial: khi đó khác biệt giữa các họ
model user không còn chỉ do model user. `index.json` đánh dấu `same_family_as_agent` để `analysis/` báo cáo RQ1 cả khi có
lẫn khi bỏ user sim cùng họ với agent (qd1 §5.1). Script này không tính thống kê (QD5).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SHARED = ("is_mock", "agent", "seatau_commit", "litellm_version", "lang_id", "max_steps", "max_errors", "base_seed",
          "name_lookup", "guideline_sha256", "vietnamize", "tasks")


class NotComparable(RuntimeError):
    pass


def build(root: Path) -> dict[str, Any]:
    dirs = sorted(p.parent for p in root.glob("*/run_manifest.json"))
    if not dirs:
        raise NotComparable(f"Chưa có đợt chạy nào trong {root}.")
    entries, rows, first = [], [], None
    for d in dirs:
        m = json.loads((d / "run_manifest.json").read_text(encoding="utf-8"))
        if m["status"] != "complete":
            raise NotComparable(f"{d.name}: chưa đủ phiên ({m['n_sessions_ok']}/{m['n_sessions_planned']}).")
        if "judge_used" not in m:
            raise NotComparable(f"{d.name}: chưa chấm (chạy sim/score_rq1.py).")
        shared = {k: m["locked"][k] for k in SHARED}
        shared["judge"] = {k: m["judge_used"][k] for k in ("llm", "args")}
        shared["trials"] = m["trials_requested"]
        if first is None:
            first = (d.name, shared)
        diff = [k for k in shared if shared[k] != first[1][k]]
        if diff:
            raise NotComparable(f"{d.name} khác {first[0]} ở {diff}.")
        user = m["locked"]["user"]
        entries.append({"dir": d.name, "user_model": user["id"], "family": user["family"], "provider": user["provider"],
                        "quantization": user["quantization"], "same_family_as_agent": m["same_family_as_agent"],
                        "n_sessions": m["n_sessions_ok"], "spent_usd": m["spent_usd"] + m["judge_used"]["cost_usd"]})
        with (d / "scores.csv").open(encoding="utf-8", newline="") as f:
            rows += [{"user_model": user["id"], "family": user["family"],
                      "same_family_as_agent": int(m["same_family_as_agent"]), **r} for r in csv.DictReader(f)]
    models = [e["user_model"] for e in entries]
    if len(set(models)) != len(models):
        raise NotComparable(f"Một user model có nhiều hơn một đợt chạy: {models}.")
    index = {"shared": first[1], "runs": entries, "n_families": len({e["family"] for e in entries}),
             "report_sets": {"all": models, "excluding_agent_family": [e["user_model"] for e in entries
                                                                       if not e["same_family_as_agent"]]}}
    with (root / "scores.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (root / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    return index


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        idx = build(Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "sim" / "results" / "rq1")
    except NotComparable as e:
        sys.exit(f"DỪNG: {e}")
    print(json.dumps(idx["report_sets"], ensure_ascii=False), f"{idx['n_families']} họ")
