"""Đối chiếu kết quả chạy thử SIM1 với ngưỡng `diacritic_ratio` trên Bảng việc. Không gọi API.

    python sim/check_pilot.py <thư mục có sim_runs.jsonl>

In bảng markdown để dán vào `sim/results/guideline_pilot.md` mục 5. Ngưỡng lấy nguyên từ tiêu chí nghiệm thu SIM1
(có dấu > 0.9, không dấu < 0.05); đổi ngưỡng là quyết định của Đức nên không có cờ để đổi.
Thoát 0 = mọi phiên thật đạt, 1 = có phiên không đạt, 2 = chỉ có dữ liệu mock hoặc không có dữ liệu (không kết luận được).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.interface import load_sim_runs  # noqa: E402

MIN_CO_DAU = 0.9
MAX_KHONG_DAU = 0.05


def passes(condition: str, ratio: Optional[float]) -> Optional[bool]:
    """None = không đo được (không có lượt user nào có chữ)."""
    if ratio is None:
        return None
    return ratio > MIN_CO_DAU if condition == "co_dau" else ratio < MAX_KHONG_DAU


def report(runs: list[dict[str, Any]]) -> tuple[str, int]:
    lines = [
        "| Task | `typing_condition` | `user_llm` | `turns` | `diacritic_ratio` | `verb_cv` | Termination | Đạt ngưỡng? |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | --- |",
    ]
    results = []
    for r in sorted(runs, key=lambda x: (x["domain"], x["task_id"], x["typing_condition"], x["trial"])):
        ok = passes(r["typing_condition"], r["mean_diacritic_ratio"])
        if not r["is_mock"]:
            results.append(ok)
        label = {True: "Đạt", False: "**Không đạt**", None: "Không đo được"}[ok]
        lines.append(
            f"| `{r['domain']}/{r['task_id']}` | `{r['typing_condition']}` | `{r['user_llm']}` | {r['n_user_turns']} | "
            f"{r['mean_diacritic_ratio']} | {r['verb_cv']} | {r['termination_reason']} | "
            f"{label}{' (MOCK, không tính)' if r['is_mock'] else ''} |"
        )
    code = 2 if not results else (0 if all(x is True for x in results) else 1)
    return "\n".join(lines), code


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    table, code = report(load_sim_runs(sys.argv[1]))
    print(table)
    print({0: "\nKẾT LUẬN: đạt ngưỡng ở mọi phiên thật.", 1: "\nKẾT LUẬN: có phiên thật không đạt ngưỡng.",
           2: "\nKẾT LUẬN: chưa có phiên thật, không kết luận được."}[code])
    return code


if __name__ == "__main__":
    sys.exit(main())
