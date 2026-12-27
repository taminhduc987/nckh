"""Chấm lại một đợt RQ1 bằng `app/score_runs.py --tau2-results` (cùng judge với người thật), gộp thành `scores.csv`.

    python sim/score_rq1.py sim/results/rq1/qwen3-instruct-2507          # chỉ in ước tính, không gọi API
    python sim/score_rq1.py sim/results/rq1/qwen3-instruct-2507 --yes    # GỌI JUDGE THẬT, sau khi Đức duyệt
    python sim/score_rq1.py <thư mục mock> --judge-llm stub              # test, không hợp lệ cho phân tích

Mỗi file kết quả chạy một tiến trình `score_runs.py`; script này không tự chấm. Xong thì ghi lại `sim_runs.jsonl` có reward.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.run_rq1 import load_config, price  # noqa: E402
from sim.tau2_to_interface import convert_files, meta_from_manifest  # noqa: E402


def judge_cost_upper(files: list[Path], cfg: dict) -> tuple[int, float]:
    """(số lần gọi judge, USD cận trên) đếm từ hội thoại thật trong file."""
    j_in, j_out = price(cfg["judge"])
    calls, usd = 0, 0.0
    for f in files:
        res = json.loads(f.read_text(encoding="utf-8"))
        n_nl = {str(t["id"]): len(t["evaluation_criteria"].get("nl_assertions") or [])
                for t in res["tasks"] if "NL_ASSERTION" in t["evaluation_criteria"]["reward_basis"]}
        for s in res["simulations"]:
            n = n_nl.get(str(s["task_id"]), 0)
            if n and s["termination_reason"] in ("user_stop", "agent_stop"):
                chars = sum(len(m.get("content") or "") for m in s["messages"])
                calls += 1
                usd += ((chars / 1.5 + 1000) * j_in + 500 * n * j_out) / 1e6
    return calls, usd


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--judge-llm", help="mặc định: judge trong sim_models.yaml; 'stub' chỉ để test")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()

    cfg = load_config()
    manifest = json.loads((a.run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    files = sorted(a.run_dir.glob("raw/*/results.json"))
    judge = a.judge_llm or cfg["judge"]["llm"]
    stub = judge == "stub"
    if stub and not manifest["locked"]["is_mock"]:
        print("Không chấm phiên thật bằng judge stub.")
        return 2
    if not stub and os.environ.get("TAU2_DATA_DIR", "") != manifest["tau2_data_dir"]:
        print("TAU2_DATA_DIR khác lúc chạy sim: điểm sẽ sai.")
        return 2
    calls, usd = judge_cost_upper(files, cfg)
    total = manifest["spent_usd"] + usd
    print(f"judge={judge}: {calls} lần gọi, cận trên ${0 if stub else usd:.4f}; cộng tiền sim đã chi ${manifest['spent_usd']:.4f} "
          f"= ${total:.4f} (trần ${manifest['cap_usd']:.2f})")
    if not stub:
        if not a.yes:
            print("Chỉ ước tính, chưa gọi API.")
            return 0
        if manifest["locked"]["is_mock"]:
            print("Đây là đợt mock: không gọi judge thật.")
            return 2
        if total > manifest["cap_usd"]:
            print("Vượt trần: không chạy.")
            return 2

    import tau2
    env = {**os.environ, "SEATAU_DIR": str(Path(tau2.__file__).resolve().parents[2]), "PYTHONUTF8": "1"}
    rows: list[dict] = []
    for f in files:
        part = f.parent / "scores.csv"
        cmd = [sys.executable, str(REPO_ROOT / "app" / "score_runs.py"), "--tau2-results", str(f), "--out", str(part),
               "--judge-llm", judge, *([] if stub else ["--judge-args", json.dumps(cfg["judge"]["llm_args"]), "--yes"])]
        subprocess.run(cmd, check=True, env=env)
        with part.open(encoding="utf-8", newline="") as fh:
            rows += [{**r, "results_file": f"{f.parent.name}/{f.name}"} for r in csv.DictReader(fh)]
    errors = [r for r in rows if r["error"]]
    out = a.run_dir / "scores.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    info = convert_files(files, a.run_dir, meta=meta_from_manifest(a.run_dir / "run_manifest.json"), scores_csv=out)
    manifest["judge_used"] = {"llm": judge, "args": rows[0]["judge_args"],
                              "calls": sum(int(r["judge_calls"] or 0) for r in rows),
                              "cost_usd": sum(float(r["judge_cost"] or 0) for r in rows)}
    manifest["interface"] = info
    (a.run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(rows)} phiên -> {out}; lỗi chấm: {len(errors)}; đã gắn reward cho {info['n_scored']}/{info['n_runs']} phiên")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
