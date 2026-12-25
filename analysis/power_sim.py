"""Simulation-based power analysis & MDE calculator for NCKH (task `pl4`).

Simulates binary task success under a crossed random-effects logistic model:
    logit(P(Y = 1)) = beta_0 + beta_sim * I(sim) + beta_kh * I(khong_dau)
                      + beta_int * I(sim & khong_dau) + u_participant + u_task

Supports:
  - Extracting empirical baseline rate & variance components from pilot export (`--pilot-real`)
  - Sweeping sample sizes (default: 40, 50, 60 real participants per typing condition)
  - Computing power for H1 (sim vs real), H2 (typing condition), and H3 (interaction)
  - Estimating Minimum Detectable Effect (MDE in percentage points / risk difference) at 80% power
  - Reproducible seeded runs + Markdown report output (`analysis/reports/power.md`)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit, logit

from .loader import load_real_export


@dataclass
class PowerParams:
    """Parameters for crossed random-effects logistic power simulation."""

    baseline_p: float = 0.50          # Real co_dau success rate (target 20-80% per QD1)
    sigma_participant: float = 0.60   # SD of participant random intercept (log-odds)
    sigma_task: float = 0.80          # SD of task random intercept (log-odds)
    n_tasks: int = 20                 # Total tasks in task_plan.json
    tasks_per_participant: int = 4    # Main tasks per real participant
    sim_trials_per_task: int = 4      # Trials per (task x condition) for anchor sim
    alpha: float = 0.05
    target_power: float = 0.80


def estimate_pilot_params(real_export_path: str | Path) -> PowerParams:
    """Estimate baseline_p and rough random-effect SDs from a pilot web export."""
    df = load_real_export(real_export_path, include_practice=False, only_completed=False)
    valid = df.dropna(subset=["success"])
    if valid.empty:
        return PowerParams()

    p0 = float(np.clip(valid["success"].mean(), 0.15, 0.85))
    # Empirical logit-scale dispersion across participants and tasks (with shrinkage floor)
    part_means = valid.groupby("participant_id")["success"].mean().clip(0.05, 0.95)
    task_means = valid.groupby("task_key")["success"].mean().clip(0.05, 0.95)
    sig_p = float(np.clip(np.std(logit(part_means), ddof=1), 0.30, 1.50)) if len(part_means) > 2 else 0.60
    sig_t = float(np.clip(np.std(logit(task_means), ddof=1), 0.30, 1.50)) if len(task_means) > 2 else 0.80

    return PowerParams(
        baseline_p=round(p0, 4),
        sigma_participant=round(sig_p, 4),
        sigma_task=round(sig_t, 4),
        n_tasks=max(int(valid["task_key"].nunique()), 20),
    )


def _simulate_once(
    rng: np.random.Generator,
    n_per_group: int,
    *,
    delta_sim_pp: float,
    delta_kh_pp: float,
    delta_int_pp: float,
    params: PowerParams,
) -> tuple[float, float, float]:
    """Simulate one study dataset and return cluster-robust Wald p-values for (H1, H2, H3)."""
    p0 = float(np.clip(params.baseline_p, 0.05, 0.95))
    b0 = float(logit(p0))
    b_sim = float(logit(np.clip(p0 + delta_sim_pp, 0.02, 0.98)) - b0)
    b_kh = float(logit(np.clip(p0 + delta_kh_pp, 0.02, 0.98)) - b0)
    # Interaction shift on top of additive log-odds
    p_sim_kh_add = float(expit(b0 + b_sim + b_kh))
    b_int = float(logit(np.clip(p_sim_kh_add + delta_int_pp, 0.02, 0.98)) - (b0 + b_sim + b_kh))

    task_u = rng.normal(0.0, params.sigma_task, size=params.n_tasks)

    # Real participants: between-subjects (n_per_group in co_dau, n_per_group in khong_dau)
    n_real = 2 * n_per_group
    part_u = rng.normal(0.0, params.sigma_participant, size=n_real)

    rows_is_sim: list[int] = []
    rows_is_kh: list[int] = []
    rows_y: list[int] = []
    rows_cluster: list[int] = []

    for pid in range(n_real):
        is_kh = 1 if pid >= n_per_group else 0
        chosen_tasks = rng.choice(params.n_tasks, size=min(params.tasks_per_participant, params.n_tasks), replace=False)
        for tid in chosen_tasks:
            eta = b0 + b_kh * is_kh + part_u[pid] + task_u[tid]
            y = int(rng.random() < expit(eta))
            rows_is_sim.append(0)
            rows_is_kh.append(is_kh)
            rows_y.append(y)
            rows_cluster.append(pid)

    # Anchor simulated user: n_tasks x sim_trials_per_task x 2 conditions
    cluster_offset = n_real
    for is_kh in (0, 1):
        for tr in range(params.sim_trials_per_task):
            cid = cluster_offset + is_kh * params.sim_trials_per_task + tr
            for tid in range(params.n_tasks):
                eta = b0 + b_sim + b_kh * is_kh + b_int * is_kh + task_u[tid]
                y = int(rng.random() < expit(eta))
                rows_is_sim.append(1)
                rows_is_kh.append(is_kh)
                rows_y.append(y)
                rows_cluster.append(cid)

    is_sim_arr = np.asarray(rows_is_sim, dtype=float)
    is_kh_arr = np.asarray(rows_is_kh, dtype=float)
    inter_arr = is_sim_arr * is_kh_arr
    y_arr = np.asarray(rows_y, dtype=float)
    clusters = np.asarray(rows_cluster, dtype=int)

    X = np.column_stack([np.ones_like(is_sim_arr), is_sim_arr, is_kh_arr, inter_arr])
    try:
        model = sm.GLM(y_arr, X, family=sm.families.Binomial())
        res = model.fit(cov_type="cluster", cov_kwds={"groups": clusters}, disp=False)
        pvals = res.pvalues
        return float(pvals[1]), float(pvals[2]), float(pvals[3])
    except Exception:
        return 1.0, 1.0, 1.0


def run_power_grid(
    *,
    sample_sizes: Sequence[int] = (40, 50, 60),
    effect_sizes_pp: Sequence[float] = (0.08, 0.10, 0.12, 0.15, 0.20),
    n_sims: int = 200,
    seed: int = 2026,
    params: PowerParams | None = None,
) -> pd.DataFrame:
    """Run Monte Carlo power grid across sample sizes and effect sizes (risk difference)."""
    p = params or PowerParams()
    rng = np.random.default_rng(seed)

    records: list[dict[str, float | int]] = []
    for n_per_group in sample_sizes:
        for eff in effect_sizes_pp:
            hits_h1 = 0
            hits_h2 = 0
            hits_h3 = 0
            for _ in range(n_sims):
                p1, p2, p3 = _simulate_once(
                    rng,
                    n_per_group,
                    delta_sim_pp=eff,
                    delta_kh_pp=-eff,
                    delta_int_pp=eff,
                    params=p,
                )
                if p1 < p.alpha:
                    hits_h1 += 1
                if p2 < p.alpha:
                    hits_h2 += 1
                if p3 < p.alpha:
                    hits_h3 += 1

            records.append(
                {
                    "n_per_group": int(n_per_group),
                    "total_real_participants": int(2 * n_per_group),
                    "effect_pp": round(float(eff), 4),
                    "power_h1_sim_vs_real": round(hits_h1 / n_sims, 4),
                    "power_h2_typing": round(hits_h2 / n_sims, 4),
                    "power_h3_interaction": round(hits_h3 / n_sims, 4),
                }
            )
    return pd.DataFrame(records)


def compute_mde_summary(grid: pd.DataFrame, target_power: float = 0.80) -> pd.DataFrame:
    """Find smallest tested effect size (pp) achieving `target_power` for each N and hypothesis."""
    rows: list[dict[str, object]] = []
    for n_grp, sub in grid.groupby("n_per_group"):
        sub_s = sub.sort_values("effect_pp")
        rec: dict[str, object] = {
            "n_per_group": int(n_grp),
            "total_real_participants": int(2 * n_grp),
        }
        for col, label in (
            ("power_h1_sim_vs_real", "mde_h1_pp"),
            ("power_h2_typing", "mde_h2_pp"),
            ("power_h3_interaction", "mde_h3_pp"),
        ):
            ok = sub_s[sub_s[col] >= target_power]
            rec[label] = float(ok["effect_pp"].iloc[0]) if not ok.empty else float("nan")
        rows.append(rec)
    return pd.DataFrame(rows)


def render_power_report(
    grid: pd.DataFrame,
    mde: pd.DataFrame,
    *,
    params: PowerParams,
    n_sims: int,
    seed: int,
    pilot_source: str | None = None,
) -> str:
    """Render Markdown report for `analysis/reports/power.md`."""
    lines = [
        "# Báo cáo Power Analysis & Cỡ mẫu (`pl4`)",
        "",
        f"- **Seed tái lập:** `{seed}` | **Số lần mô phỏng/ô:** `{n_sims}` | **α:** `{params.alpha}` | **Mục tiêu power:** `{int(params.target_power * 100)}%`",
        f"- **Nguồn tham số:** `{pilot_source or 'giả định mặc định trước pilot (sẽ cập nhật sau pl3)'}`",
        f"- **Tham số mô hình:** `baseline_p={params.baseline_p}`, `sigma_participant={params.sigma_participant}`, `sigma_task={params.sigma_task}`, `n_tasks={params.n_tasks}`, `tasks_per_participant={params.tasks_per_participant}`, `sim_trials_per_task={params.sim_trials_per_task}`",
        "",
        "## 1. Minimum Detectable Effect (MDE, điểm phần trăm) tại Power ≥ 80%",
        "",
        "| Số người/nhóm | Tổng người thật | MDE H1 (Sim–Real) | MDE H2 (Kiểu gõ) | MDE H3 (Tương tác) |",
        "|---:|---:|---:|---:|---:|",
    ]
    for _, r in mde.iterrows():
        def _fmt(v: float) -> str:
            return f"{v * 100:.0f} pp" if pd.notna(v) else "> max tested"
        lines.append(
            f"| {int(r['n_per_group'])} | {int(r['total_real_participants'])} | "
            f"{_fmt(r['mde_h1_pp'])} | {_fmt(r['mde_h2_pp'])} | {_fmt(r['mde_h3_pp'])} |"
        )

    lines.extend(
        [
            "",
            "## 2. Bảng Power chi tiết theo cỡ mẫu và độ lớn hiệu ứng",
            "",
            "| N/nhóm | Tổng N thật | Effect (pp) | Power H1 | Power H2 | Power H3 |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in grid.iterrows():
        lines.append(
            f"| {int(r['n_per_group'])} | {int(r['total_real_participants'])} | "
            f"{r['effect_pp'] * 100:.0f} pp | {r['power_h1_sim_vs_real']:.3f} | "
            f"{r['power_h2_typing']:.3f} | {r['power_h3_interaction']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Lưu ý chốt cỡ mẫu (giao Đức duyệt theo ngân sách)",
            "",
            "- Chạy lại script này với `--pilot-real <path/to/pilot_export.zip>` ngay sau khi có dữ liệu `pl2`/`pl3` để thay phương sai giả định bằng phương sai thực nghiệm.",
            "- Cỡ mẫu tối thiểu khuyến nghị: chọn mức `N/nhóm` đạt power ≥ 80% cho H1 và H2 ở mức hiệu ứng thực tế (10–15 pp), cân đối với ngân sách thù lao người tham gia.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: Iterable[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Simulation-based power analysis for NCKH (pl4).")
    ap.add_argument("--pilot-real", type=str, default=None, help="Optional pilot web export zip/dir")
    ap.add_argument("--sample-sizes", type=int, nargs="+", default=[40, 50, 60], help="Real participants per group")
    ap.add_argument("--effects", type=float, nargs="+", default=[0.08, 0.10, 0.12, 0.15, 0.20], help="Effect sizes (risk diff)")
    ap.add_argument("--n-sims", type=int, default=200, help="Monte Carlo iterations per cell")
    ap.add_argument("--seed", type=int, default=2026, help="Random seed")
    ap.add_argument("--out-md", type=str, default="analysis/reports/power.md", help="Output markdown report path")
    ap.add_argument("--out-json", type=str, default=None, help="Optional JSON summary path")
    args = ap.parse_args(list(argv) if argv is not None else None)

    params = estimate_pilot_params(args.pilot_real) if args.pilot_real else PowerParams()
    grid = run_power_grid(
        sample_sizes=args.sample_sizes,
        effect_sizes_pp=args.effects,
        n_sims=args.n_sims,
        seed=args.seed,
        params=params,
    )
    mde = compute_mde_summary(grid, target_power=params.target_power)
    report = render_power_report(
        grid, mde, params=params, n_sims=args.n_sims, seed=args.seed, pilot_source=args.pilot_real
    )

    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(report, encoding="utf-8")

    if args.out_json:
        out_json = Path(args.out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "seed": args.seed,
            "n_sims": args.n_sims,
            "params": asdict(params),
            "mde": mde.to_dict(orient="records"),
            "grid": grid.to_dict(orient="records"),
        }
        out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
