"""Quy trình RQ6. Không lệnh nào ở đây gọi API; chạy sim thật dùng `sim/run_rq1.py --rq6-arm`.

    python -m sim.improved split       --export E --split S/split.json --seed 2026
    python -m sim.improved fit         --export E --split S/split.json --fit F
    python -m sim.improved confirm-pii --fit F                      # người đọc kho ví dụ xong mới chạy
    python -m sim.improved train-gap   --export E --split S/split.json --base B --improved I --out train_len.json
    python -m sim.improved freeze      --fit F --arm len --selection train_len.json
    python -m sim.improved test-gap    --export E --split S/split.json --fit F --base B --improved I --out test.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sim.improved import arms, data, gap


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["split", "fit", "confirm-pii", "train-gap", "freeze", "test-gap"])
    for name in ("export", "split", "fit", "base", "improved", "selection", "out"):
        ap.add_argument(f"--{name}", type=Path)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--test-frac", type=float, default=0.5)
    ap.add_argument("--arm", choices=sorted(arms.ARMS))
    a = ap.parse_args()
    need = {"split": ("export", "split", "seed"), "fit": ("export", "split", "fit"), "confirm-pii": ("fit",),
            "train-gap": ("export", "split", "base", "improved", "out"), "freeze": ("fit", "arm", "selection"),
            "test-gap": ("export", "split", "fit", "base", "improved", "out")}[a.step]
    missing = [f"--{n}" for n in need if getattr(a, n) is None]
    if missing:
        ap.error(f"{a.step} cần {' '.join(missing)}")
    try:
        if a.step == "split":
            print(data.make_split(a.export, a.split, seed=a.seed, test_frac=a.test_frac)["n_people"])
        elif a.step == "fit":
            print(f"train: {arms.fit(a.export, a.split, a.fit)['n_train_sessions']} phiên -> {a.fit}")
        elif a.step == "confirm-pii":
            arms.confirm_pii_review(a.fit)
        elif a.step == "freeze":
            print(arms.freeze(a.fit, a.arm, data.read_json(a.selection))["sha256"])
        else:
            if a.step == "test-gap":
                frozen = data.read_json(a.fit / "frozen.json")
                got = {r["sim_variant"] for r in gap.load_sim_runs(a.improved)}
                if got != {arms.variant(frozen["arm"], c) for c in data.CONDITIONS}:
                    raise data.LeakageError(f"Đã đóng băng arm `{frozen['arm']}` nhưng kết quả là {sorted(got)}.")
                sessions = data.open_test(a.export, a.split, a.fit / "frozen.json")
            else:
                sessions = data.load_train(a.export, a.split)
            report = gap.compare(a.export, sessions, a.base, a.improved, side=a.step.split("-")[0])
            data.write_new(a.out, report)
            print(gap.to_markdown(report))
    except (data.LeakageError, ValueError, FileNotFoundError) as e:
        print(f"DỪNG: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
