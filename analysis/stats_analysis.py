"""Statistical analysis pipeline comparing simulated users vs real Vietnamese users.

Strictly separates:
  1. CONFIRMATORY analyses (pre-specified primary hypotheses, Holm-Bonferroni FWER correction)
  2. EXPLORATORY analyses (hypothesis-generating: model-family breakdown, domain, region/dialect,
     manipulation check, termination reasons; Benjamini-Hochberg FDR reported separately)

Methods implemented:
  - Exact SEATauBench / tau2-Bench success rate & pass^k (k = 1..4) by source x condition
  - Task-level sim-real correlation (Pearson r, Spearman rho, Kendall tau, MAE, bias) + bootstrap 95% CI
  - Crossed random-effects logistic regression:
        success ~ source * condition + (1 | participant_id) + (1 | task_key)
    via `statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb()`, with cluster-robust
    logistic fallback and an optional R `lme4::glmer` verification script export.
  - Effect sizes (Risk Difference, Cohen's h, Odds Ratio) + cluster bootstrap 95% CIs
  - Holm-Bonferroni step-down adjustment across the confirmatory hypothesis family.
"""

from __future__ import annotations

import argparse
import json
import math
import warnings
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.stats.multitest import multipletests

from .loader import check_sim_real_parity, load_unified
from .metrics import compute_task_pass_k, summarize_pass_k


# ---------------------------------------------------------------------------
# Multiple-comparison corrections
# ---------------------------------------------------------------------------
def holm_adjust(p_values: Sequence[float], alpha: float = 0.05) -> tuple[list[float], list[bool]]:
    """Holm-Bonferroni step-down FWER adjustment. Handles NaN gracefully."""
    p_arr = np.asarray(p_values, dtype=float)
    adj = np.full_like(p_arr, np.nan)
    rej = np.zeros(len(p_arr), dtype=bool)
    valid = ~np.isnan(p_arr)
    if valid.any():
        r_v, p_v, _, _ = multipletests(p_arr[valid], alpha=alpha, method="holm")
        adj[valid] = p_v
        rej[valid] = r_v
    return [float(x) for x in adj], [bool(x) for x in rej]


def bh_fdr_adjust(p_values: Sequence[float], alpha: float = 0.05) -> tuple[list[float], list[bool]]:
    """Benjamini-Hochberg FDR adjustment (for exploratory analyses only)."""
    p_arr = np.asarray(p_values, dtype=float)
    adj = np.full_like(p_arr, np.nan)
    rej = np.zeros(len(p_arr), dtype=bool)
    valid = ~np.isnan(p_arr)
    if valid.any():
        r_v, p_v, _, _ = multipletests(p_arr[valid], alpha=alpha, method="fdr_bh")
        adj[valid] = p_v
        rej[valid] = r_v
    return [float(x) for x in adj], [bool(x) for x in rej]


# ---------------------------------------------------------------------------
# Effect sizes + cluster bootstrap CIs
# ---------------------------------------------------------------------------
def cohens_h(p1: float, p2: float) -> float:
    """Cohen's h for difference between two proportions: 2*arcsin(sqrt(p1)) - 2*arcsin(sqrt(p2))."""
    p1 = min(max(float(p1), 0.0), 1.0)
    p2 = min(max(float(p2), 0.0), 1.0)
    return 2.0 * math.asin(math.sqrt(p1)) - 2.0 * math.asin(math.sqrt(p2))


def odds_ratio_haldane(s1: int, n1: int, s2: int, n2: int) -> float:
    """Odds ratio (group 1 vs group 2) with Haldane-Anscombe +0.5 correction if any cell is 0."""
    f1, f2 = n1 - s1, n2 - s2
    if min(s1, f1, s2, f2) == 0:
        return ((s1 + 0.5) * (f2 + 0.5)) / ((f1 + 0.5) * (s2 + 0.5))
    return (s1 * f2) / (f1 * s2)


def bootstrap_two_group_effect(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    *,
    value_col: str = "success",
    cluster_col: str = "task_key",
    paired_on_cluster: bool = True,
    n_boot: int = 2000,
    seed: int = 300,
) -> dict[str, Any]:
    """Compute Risk Difference, Cohen's h, Odds Ratio, and bootstrap 95% CIs (group A - group B).

    When `paired_on_cluster=True`, resamples shared clusters (e.g., tasks) with replacement so
    paired structure across tasks is preserved. Otherwise resamples clusters independently
    within each group (e.g., participants).
    """
    a = df_a.dropna(subset=[value_col]).copy()
    b = df_b.dropna(subset=[value_col]).copy()
    if a.empty or b.empty:
        return {
            "n_a": int(len(a)),
            "n_b": int(len(b)),
            "p_a": float("nan"),
            "p_b": float("nan"),
            "risk_diff": float("nan"),
            "risk_diff_ci_low": float("nan"),
            "risk_diff_ci_high": float("nan"),
            "cohens_h": float("nan"),
            "cohens_h_ci_low": float("nan"),
            "cohens_h_ci_high": float("nan"),
            "odds_ratio": float("nan"),
            "odds_ratio_ci_low": float("nan"),
            "odds_ratio_ci_high": float("nan"),
            "p_value": float("nan"),
            "test_used": "insufficient_data",
        }

    s_a, n_a = int(a[value_col].sum()), int(len(a))
    s_b, n_b = int(b[value_col].sum()), int(len(b))
    p_a, p_b = s_a / n_a, s_b / n_b
    rd = p_a - p_b
    ch = cohens_h(p_a, p_b)
    or_val = odds_ratio_haldane(s_a, n_a, s_b, n_b)

    rng = np.random.default_rng(seed)
    boot_rd = np.empty(n_boot, dtype=float)
    boot_ch = np.empty(n_boot, dtype=float)
    boot_or = np.empty(n_boot, dtype=float)

    if paired_on_cluster and cluster_col in a.columns and cluster_col in b.columns:
        shared = sorted(set(a[cluster_col].dropna()) & set(b[cluster_col].dropna()))
    else:
        shared = []

    if shared and len(shared) >= 2:
        # Pre-aggregate (sum, count) per cluster for fast vectorized bootstrap
        ga = a.groupby(cluster_col)[value_col].agg(["sum", "count"]).reindex(shared)
        gb = b.groupby(cluster_col)[value_col].agg(["sum", "count"]).reindex(shared)
        sa_arr, na_arr = ga["sum"].to_numpy(float), ga["count"].to_numpy(float)
        sb_arr, nb_arr = gb["sum"].to_numpy(float), gb["count"].to_numpy(float)
        m = len(shared)

        idx = rng.integers(0, m, size=(n_boot, m))
        bsa = sa_arr[idx].sum(axis=1)
        bna = na_arr[idx].sum(axis=1)
        bsb = sb_arr[idx].sum(axis=1)
        bnb = nb_arr[idx].sum(axis=1)
        bpa = bsa / np.maximum(bna, 1.0)
        bpb = bsb / np.maximum(bnb, 1.0)
        boot_rd = bpa - bpb
        boot_ch = 2.0 * np.arcsin(np.sqrt(np.clip(bpa, 0.0, 1.0))) - 2.0 * np.arcsin(
            np.sqrt(np.clip(bpb, 0.0, 1.0))
        )
        boot_or = ((bsa + 0.5) * (bnb - bsb + 0.5)) / ((bna - bsa + 0.5) * (bsb + 0.5))

        # Paired task-level Wilcoxon signed-rank test (or paired t-test fallback if ties/zero)
        diff_task = (sa_arr / na_arr) - (sb_arr / nb_arr)
        if np.allclose(diff_task, 0.0):
            p_val = 1.0
            test_used = "paired_task_wilcoxon"
        else:
            try:
                _, p_val = stats.wilcoxon(diff_task, zero_method="wilcox")
                test_used = "paired_task_wilcoxon"
            except ValueError:
                _, p_val = stats.ttest_rel(sa_arr / na_arr, sb_arr / nb_arr)
                test_used = "paired_task_ttest"
    else:
        # Independent cluster bootstrap
        ca = list(a.groupby(cluster_col)[value_col].agg(["sum", "count"]).itertuples(index=False, name=None))
        cb = list(b.groupby(cluster_col)[value_col].agg(["sum", "count"]).itertuples(index=False, name=None))
        sa_arr = np.array([x[0] for x in ca], dtype=float)
        na_arr = np.array([x[1] for x in ca], dtype=float)
        sb_arr = np.array([x[0] for x in cb], dtype=float)
        nb_arr = np.array([x[1] for x in cb], dtype=float)

        ia = rng.integers(0, len(ca), size=(n_boot, len(ca)))
        ib = rng.integers(0, len(cb), size=(n_boot, len(cb)))
        bsa, bna = sa_arr[ia].sum(axis=1), na_arr[ia].sum(axis=1)
        bsb, bnb = sb_arr[ib].sum(axis=1), nb_arr[ib].sum(axis=1)
        bpa, bpb = bsa / np.maximum(bna, 1.0), bsb / np.maximum(bnb, 1.0)
        boot_rd = bpa - bpb
        boot_ch = 2.0 * np.arcsin(np.sqrt(np.clip(bpa, 0.0, 1.0))) - 2.0 * np.arcsin(
            np.sqrt(np.clip(bpb, 0.0, 1.0))
        )
        boot_or = ((bsa + 0.5) * (bnb - bsb + 0.5)) / ((bna - bsa + 0.5) * (bsb + 0.5))

        _, p_val = stats.fisher_exact([[s_a, n_a - s_a], [s_b, n_b - s_b]])
        test_used = "fisher_exact"

    rd_lo, rd_hi = np.percentile(boot_rd, [2.5, 97.5])
    ch_lo, ch_hi = np.percentile(boot_ch, [2.5, 97.5])
    or_lo, or_hi = np.percentile(boot_or, [2.5, 97.5])
    return {
        "n_a": n_a,
        "n_b": n_b,
        "n_shared_clusters": len(shared),
        "p_a": float(p_a),
        "p_b": float(p_b),
        "risk_diff": float(rd),
        "risk_diff_ci_low": float(rd_lo),
        "risk_diff_ci_high": float(rd_hi),
        "cohens_h": float(ch),
        "cohens_h_ci_low": float(ch_lo),
        "cohens_h_ci_high": float(ch_hi),
        "odds_ratio": float(or_val),
        "odds_ratio_ci_low": float(or_lo),
        "odds_ratio_ci_high": float(or_hi),
        "p_value": float(p_val),
        "test_used": test_used,
    }


# ---------------------------------------------------------------------------
# Task-level Sim-Real Correlation
# ---------------------------------------------------------------------------
def compute_sim_real_correlation(
    df: pd.DataFrame,
    *,
    sim_model: str | None = None,
    condition: str | None = None,
    n_boot: int = 2000,
    seed: int = 300,
) -> dict[str, Any]:
    """Task-level correlation (Pearson r, Spearman rho, Kendall tau), MAE, and bias (sim - real).

    Bootstrap 95% CIs resample tasks with replacement.
    """
    sub = df.dropna(subset=["success"]).copy()
    if condition is not None:
        sub = sub[sub["condition"] == condition]

    real = sub[sub["source"] == "real"]
    sim = sub[sub["source"] == "sim"]
    if sim_model is not None:
        sim = sim[sim["model"] == sim_model]

    real_task = real.groupby("task_key")["success"].mean().rename("p_real")
    sim_task = sim.groupby("task_key")["success"].mean().rename("p_sim")
    paired = pd.concat([sim_task, real_task], axis=1).dropna()

    n_tasks = len(paired)
    label_model = sim_model or "ALL_SIM"
    label_cond = condition or "ALL_COND"

    if n_tasks < 3:
        return {
            "sim_model": label_model,
            "condition": label_cond,
            "n_tasks": n_tasks,
            "pearson_r": float("nan"),
            "pearson_p": float("nan"),
            "pearson_ci_low": float("nan"),
            "pearson_ci_high": float("nan"),
            "spearman_rho": float("nan"),
            "spearman_p": float("nan"),
            "spearman_ci_low": float("nan"),
            "spearman_ci_high": float("nan"),
            "kendall_tau": float("nan"),
            "kendall_p": float("nan"),
            "mae": float("nan"),
            "mae_ci_low": float("nan"),
            "mae_ci_high": float("nan"),
            "bias_sim_minus_real": float("nan"),
            "bias_ci_low": float("nan"),
            "bias_ci_high": float("nan"),
            "rmse": float("nan"),
        }

    x = paired["p_sim"].to_numpy(float)
    y = paired["p_real"].to_numpy(float)

    def _safe_corr(fn, a, b):
        if np.std(a) == 0 or np.std(b) == 0:
            return float("nan"), float("nan")
        res = fn(a, b)
        return float(res[0]), float(res[1])

    pr, pp = _safe_corr(stats.pearsonr, x, y)
    sr, sp = _safe_corr(stats.spearmanr, x, y)
    kt, kp = _safe_corr(stats.kendalltau, x, y)
    diff = x - y
    mae = float(np.mean(np.abs(diff)))
    bias = float(np.mean(diff))
    rmse = float(np.sqrt(np.mean(diff ** 2)))

    rng = np.random.default_rng(seed)
    boot_pr, boot_sr, boot_mae, boot_bias = [], [], [], []
    for _ in range(n_boot):
        idx = rng.integers(0, n_tasks, size=n_tasks)
        bx, by = x[idx], y[idx]
        boot_mae.append(float(np.mean(np.abs(bx - by))))
        boot_bias.append(float(np.mean(bx - by)))
        if np.std(bx) > 0 and np.std(by) > 0:
            boot_pr.append(float(stats.pearsonr(bx, by)[0]))
            boot_sr.append(float(stats.spearmanr(bx, by)[0]))

    def _ci(arr):
        if len(arr) < 10:
            return float("nan"), float("nan")
        lo, hi = np.percentile(arr, [2.5, 97.5])
        return float(lo), float(hi)

    pr_lo, pr_hi = _ci(boot_pr)
    sr_lo, sr_hi = _ci(boot_sr)
    mae_lo, mae_hi = _ci(boot_mae)
    bias_lo, bias_hi = _ci(boot_bias)

    return {
        "sim_model": label_model,
        "condition": label_cond,
        "n_tasks": n_tasks,
        "pearson_r": pr,
        "pearson_p": pp,
        "pearson_ci_low": pr_lo,
        "pearson_ci_high": pr_hi,
        "spearman_rho": sr,
        "spearman_p": sp,
        "spearman_ci_low": sr_lo,
        "spearman_ci_high": sr_hi,
        "kendall_tau": kt,
        "kendall_p": kp,
        "mae": mae,
        "mae_ci_low": mae_lo,
        "mae_ci_high": mae_hi,
        "bias_sim_minus_real": bias,
        "bias_ci_low": bias_lo,
        "bias_ci_high": bias_hi,
        "rmse": rmse,
    }


# ---------------------------------------------------------------------------
# Crossed Random-Effects Logistic Regression: (1 | participant_id) + (1 | task_key)
# ---------------------------------------------------------------------------
def fit_mixed_effects_logistic(
    df: pd.DataFrame,
    *,
    formula: str = "success ~ C(source, Treatment(reference='real')) * C(condition, Treatment(reference='co_dau'))",
    participant_col: str = "participant_id",
    task_col: str = "task_key",
) -> dict[str, Any]:
    """Fit crossed random-effects logistic regression using BinomialBayesMixedGLM (VB).

    Random effects: `(1 | participant_id) + (1 | task_key)`.
    Returns fixed-effect log-OR, SE, OR, 95% CI, Wald z, two-sided p-value, and random-effect SDs.
    Note: Variational Bayes (fit_vb) is an analytical approximation; for final camera-ready
    reporting, cross-check with the exported R `lme4::glmer` script (`verify_glmer.R`).
    """
    sub = df.dropna(subset=["success", participant_col, task_col]).copy()
    sub["success"] = sub["success"].astype(int)

    if len(sub) < 10 or sub["success"].nunique() < 2:
        return {
            "converged": False,
            "method": "BinomialBayesMixedGLM.fit_vb",
            "formula": formula,
            "n_obs": int(len(sub)),
            "error": "Insufficient observations or zero outcome variance.",
            "fixed_effects": [],
            "random_effects": {},
        }

    vc_formulas: dict[str, str] = {}
    if sub[participant_col].nunique() >= 2:
        vc_formulas["participant"] = f"0 + C({participant_col})"
    if sub[task_col].nunique() >= 2:
        vc_formulas["task"] = f"0 + C({task_col})"

    if not vc_formulas:
        return {
            "converged": False,
            "method": "BinomialBayesMixedGLM.fit_vb",
            "formula": formula,
            "n_obs": int(len(sub)),
            "error": "Need >= 2 levels for at least one random effect.",
            "fixed_effects": [],
            "random_effects": {},
        }

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = BinomialBayesMixedGLM.from_formula(formula, vc_formulas, sub)
            res = model.fit_vb()

        fe_names = list(model.exog_names)
        fe_mean = np.asarray(res.fe_mean, dtype=float)
        fe_sd = np.asarray(res.fe_sd, dtype=float)

        fixed_effects = []
        for name, coef, se in zip(fe_names, fe_mean, fe_sd):
            z = float(coef / se) if se > 0 else float("nan")
            p = float(2.0 * stats.norm.sf(abs(z))) if not np.isnan(z) else float("nan")
            ci_lo = float(coef - 1.96 * se)
            ci_hi = float(coef + 1.96 * se)
            fixed_effects.append(
                {
                    "term": name,
                    "log_or": float(coef),
                    "se": float(se),
                    "z": z,
                    "p_value": p,
                    "ci_low_log_or": ci_lo,
                    "ci_high_log_or": ci_hi,
                    "or": float(math.exp(np.clip(coef, -20, 20))),
                    "or_ci_low": float(math.exp(np.clip(ci_lo, -20, 20))),
                    "or_ci_high": float(math.exp(np.clip(ci_hi, -20, 20))),
                }
            )

        # In BinomialBayesMixedGLM, vcp_mean is log(SD) of each variance component
        vc_names = list(model.vcp_names)
        vcp_mean = np.asarray(res.vcp_mean, dtype=float)
        vcp_sd = np.asarray(res.vcp_sd, dtype=float)
        random_effects = {
            name: {
                "log_sd": float(m),
                "log_sd_se": float(s),
                "sd": float(math.exp(np.clip(m, -10, 10))),
            }
            for name, m, s in zip(vc_names, vcp_mean, vcp_sd)
        }

        return {
            "converged": True,
            "method": "BinomialBayesMixedGLM.fit_vb",
            "formula": formula,
            "vc_formulas": vc_formulas,
            "n_obs": int(len(sub)),
            "n_participants": int(sub[participant_col].nunique()),
            "n_tasks": int(sub[task_col].nunique()),
            "fixed_effects": fixed_effects,
            "random_effects": random_effects,
            "note": (
                "Variational Bayes approximation for crossed random-effects logistic regression. "
                "Verify final paper numbers with R lme4::glmer (verify_glmer.R)."
            ),
        }
    except Exception as exc:
        return {
            "converged": False,
            "method": "BinomialBayesMixedGLM.fit_vb",
            "formula": formula,
            "n_obs": int(len(sub)),
            "error": repr(exc),
            "fixed_effects": [],
            "random_effects": {},
        }


# ---------------------------------------------------------------------------
# Full Confirmatory vs Exploratory Pipeline
# ---------------------------------------------------------------------------
def run_full_analysis(
    df: pd.DataFrame,
    *,
    anchor_model: str = "qwen3-235b-a22b",
    conditions: Sequence[str] = ("co_dau", "khong_dau"),
    ks: Sequence[int] = (1, 2, 3, 4),
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 300,
) -> dict[str, Any]:
    """Run the complete confirmatory + exploratory statistical analysis pipeline."""
    # Filter primary analysis dataset to scored episodes in target conditions
    scored = df.dropna(subset=["success"]).copy()
    primary = scored[scored["condition"].isin(conditions)].copy()

    # Check if anchor model exists; if not, fall back to first available sim model with warning
    sim_models = sorted(primary.loc[primary["source"] == "sim", "model"].dropna().unique().tolist())
    anchor_used = anchor_model if anchor_model in sim_models else (sim_models[0] if sim_models else None)

    # 1. Core SEATauBench metrics: success rate & pass^k by source x condition and model x condition
    pass_k_source_cond = summarize_pass_k(
        primary, group_cols=("source", "condition"), ks=ks, n_boot=n_boot, seed=seed
    )
    pass_k_model_cond = summarize_pass_k(
        primary, group_cols=("source", "model", "condition"), ks=ks, n_boot=n_boot, seed=seed
    )

    # =========================================================================
    # CONFIRMATORY ANALYSES (Holm-Bonferroni corrected across primary family)
    # =========================================================================
    real_df = primary[primary["source"] == "real"]
    anchor_df = primary[(primary["source"] == "sim") & (primary["model"] == anchor_used)] if anchor_used else primary.iloc[0:0]
    joint_anchor_real = pd.concat([real_df, anchor_df], ignore_index=True)

    # H1: Sim (anchor) vs Real overall
    h1_eff = bootstrap_two_group_effect(
        anchor_df, real_df, cluster_col="task_key", paired_on_cluster=True, n_boot=n_boot, seed=seed + 1
    )

    # H2a: Real co_dau vs khong_dau
    h2a_eff = bootstrap_two_group_effect(
        real_df[real_df["condition"] == "co_dau"],
        real_df[real_df["condition"] == "khong_dau"],
        cluster_col="participant_id",
        paired_on_cluster=True,
        n_boot=n_boot,
        seed=seed + 2,
    )

    # H2b: Anchor Sim co_dau vs khong_dau
    h2b_eff = bootstrap_two_group_effect(
        anchor_df[anchor_df["condition"] == "co_dau"],
        anchor_df[anchor_df["condition"] == "khong_dau"],
        cluster_col="task_key",
        paired_on_cluster=True,
        n_boot=n_boot,
        seed=seed + 3,
    )

    # H3: Mixed-effects logistic regression (source * condition + (1|participant) + (1|task))
    glmm_joint = fit_mixed_effects_logistic(joint_anchor_real)
    glmm_real_only = fit_mixed_effects_logistic(
        real_df,
        formula="success ~ C(condition, Treatment(reference='co_dau'))",
    )

    # Extract interaction p-value from joint GLMM
    h3_interaction = next(
        (fe for fe in glmm_joint.get("fixed_effects", []) if ":" in fe["term"]),
        None,
    )
    h3_p = h3_interaction["p_value"] if h3_interaction else float("nan")

    # H4: Task-level correlation between Anchor Sim and Real (overall)
    h4_corr = compute_sim_real_correlation(
        primary, sim_model=anchor_used, condition=None, n_boot=n_boot, seed=seed + 4
    )

    # Assemble confirmatory hypothesis table + Holm-Bonferroni correction
    confirmatory_tests = [
        {
            "hypothesis_id": "H1_sim_vs_real_anchor",
            "description": f"Anchor sim ({anchor_used}) vs real human overall task success",
            "effect_metric": "risk_diff (sim - real)",
            "estimate": h1_eff["risk_diff"],
            "ci_low": h1_eff["risk_diff_ci_low"],
            "ci_high": h1_eff["risk_diff_ci_high"],
            "cohens_h": h1_eff["cohens_h"],
            "odds_ratio": h1_eff["odds_ratio"],
            "p_raw": h1_eff["p_value"],
            "test": h1_eff["test_used"],
        },
        {
            "hypothesis_id": "H2a_real_diacritics",
            "description": "Real humans: co_dau vs khong_dau task success",
            "effect_metric": "risk_diff (co_dau - khong_dau)",
            "estimate": h2a_eff["risk_diff"],
            "ci_low": h2a_eff["risk_diff_ci_low"],
            "ci_high": h2a_eff["risk_diff_ci_high"],
            "cohens_h": h2a_eff["cohens_h"],
            "odds_ratio": h2a_eff["odds_ratio"],
            "p_raw": h2a_eff["p_value"],
            "test": h2a_eff["test_used"],
        },
        {
            "hypothesis_id": "H2b_sim_diacritics_anchor",
            "description": f"Anchor sim ({anchor_used}): co_dau vs khong_dau task success",
            "effect_metric": "risk_diff (co_dau - khong_dau)",
            "estimate": h2b_eff["risk_diff"],
            "ci_low": h2b_eff["risk_diff_ci_low"],
            "ci_high": h2b_eff["risk_diff_ci_high"],
            "cohens_h": h2b_eff["cohens_h"],
            "odds_ratio": h2b_eff["odds_ratio"],
            "p_raw": h2b_eff["p_value"],
            "test": h2b_eff["test_used"],
        },
        {
            "hypothesis_id": "H3_source_x_condition_interaction",
            "description": "Mixed-effects logistic interaction: source(sim) x condition(khong_dau)",
            "effect_metric": "log_or (interaction)",
            "estimate": h3_interaction["log_or"] if h3_interaction else float("nan"),
            "ci_low": h3_interaction["ci_low_log_or"] if h3_interaction else float("nan"),
            "ci_high": h3_interaction["ci_high_log_or"] if h3_interaction else float("nan"),
            "cohens_h": float("nan"),
            "odds_ratio": h3_interaction["or"] if h3_interaction else float("nan"),
            "p_raw": h3_p,
            "test": "BinomialBayesMixedGLM.fit_vb",
        },
        {
            "hypothesis_id": "H4_sim_real_task_correlation",
            "description": f"Task-level Spearman correlation: anchor sim ({anchor_used}) vs real",
            "effect_metric": "spearman_rho",
            "estimate": h4_corr["spearman_rho"],
            "ci_low": h4_corr["spearman_ci_low"],
            "ci_high": h4_corr["spearman_ci_high"],
            "cohens_h": float("nan"),
            "odds_ratio": float("nan"),
            "p_raw": h4_corr["spearman_p"],
            "test": "spearmanr",
        },
    ]

    p_holm, rej_holm = holm_adjust([t["p_raw"] for t in confirmatory_tests], alpha=alpha)
    for t, ph, rh in zip(confirmatory_tests, p_holm, rej_holm):
        t["p_holm"] = ph
        t["reject_holm"] = rh
        t["analysis_type"] = "confirmatory"

    # =========================================================================
    # EXPLORATORY ANALYSES (hypothesis-generating, BH-FDR reported separately)
    # =========================================================================
    # E1: Per-model sim-real correlations (overall + by condition)
    exp_correlations: list[dict[str, Any]] = []
    for m in [None] + sim_models:
        for cond in [None] + list(conditions):
            exp_correlations.append(
                compute_sim_real_correlation(primary, sim_model=m, condition=cond, n_boot=n_boot, seed=seed + 10)
            )

    # E2: Per-model sim-real gap (effect size + CI)
    exp_model_gaps: list[dict[str, Any]] = []
    for m in sim_models:
        m_df = primary[(primary["source"] == "sim") & (primary["model"] == m)]
        eff = bootstrap_two_group_effect(
            m_df, real_df, cluster_col="task_key", paired_on_cluster=True, n_boot=n_boot, seed=seed + 20
        )
        eff["sim_model"] = m
        eff["analysis_type"] = "exploratory"
        exp_model_gaps.append(eff)
    if exp_model_gaps:
        p_fdr, rej_fdr = bh_fdr_adjust([g["p_value"] for g in exp_model_gaps], alpha=alpha)
        for g, pf, rf in zip(exp_model_gaps, p_fdr, rej_fdr):
            g["p_fdr_bh"] = pf
            g["reject_fdr_bh"] = rf

    # E3: Domain breakdown (retail vs airline)
    exp_by_domain = summarize_pass_k(
        primary, group_cols=("domain", "source", "condition"), ks=ks, n_boot=min(n_boot, 1000), seed=seed + 30
    )

    # E3b: Sensitivity breakdown by passive_db_pass (docs/data_contract.md §5)
    exp_by_passive = (
        summarize_pass_k(
            primary, group_cols=("passive_db_pass", "source", "condition"), ks=ks, n_boot=min(n_boot, 1000), seed=seed + 35
        )
        if "passive_db_pass" in primary.columns
        else pd.DataFrame()
    )

    # E4: Manipulation check — actual diacritic_ratio by source x model x condition
    manip_check = (
        primary.groupby(["source", "model", "condition"], dropna=False, observed=True)["mean_diacritic_ratio"]
        .agg(n="count", mean="mean", std="std", median="median", q25=lambda s: s.quantile(0.25), q75=lambda s: s.quantile(0.75))
        .reset_index()
    )

    # E5: Real-user subgroup breakdown (region / dialect secondary axis, device, ime, position)
    exp_subgroups: dict[str, list[dict[str, Any]]] = {}
    for col in ("region", "device", "ime", "habit", "position"):
        if col in real_df.columns and real_df[col].notna().any():
            grp = (
                real_df.dropna(subset=[col])
                .groupby([col, "condition"], observed=True)["success"]
                .agg(n="count", success_rate="mean")
                .reset_index()
            )
            exp_subgroups[col] = grp.to_dict(orient="records")

    # E6: Termination reason & QC summary (on ALL loaded rows including incomplete)
    qc_summary = {
        "total_rows": int(len(df)),
        "scored_rows": int(len(scored)),
        "unscored_rows": int(len(df) - len(scored)),
        "primary_rows": int(len(primary)),
        "n_real_participants": int(real_df["participant_id"].nunique()) if not real_df.empty else 0,
        "n_sim_models": len(sim_models),
        "sim_models": sim_models,
        "anchor_model_requested": anchor_model,
        "anchor_model_used": anchor_used,
        "parity_check": check_sim_real_parity(df),
        "end_reasons": (
            df.groupby(["source", "end_reason"], dropna=False).size().reset_index(name="count").to_dict(orient="records")
        ),
    }

    return {
        "qc": qc_summary,
        "confirmatory": {
            "alpha": alpha,
            "correction": "holm",
            "anchor_model": anchor_used,
            "hypotheses": confirmatory_tests,
            "pass_k_by_source_condition": pass_k_source_cond.to_dict(orient="records"),
            "glmm_joint_anchor_real": glmm_joint,
            "glmm_real_only": glmm_real_only,
            "anchor_correlation": h4_corr,
        },
        "exploratory": {
            "note": "Exploratory analyses are hypothesis-generating only; not part of confirmatory FWER family.",
            "pass_k_by_model_condition": pass_k_model_cond.to_dict(orient="records"),
            "sim_real_correlations": exp_correlations,
            "per_model_sim_real_gaps": exp_model_gaps,
            "pass_k_by_domain": exp_by_domain.to_dict(orient="records"),
            "pass_k_by_passive_db_pass": exp_by_passive.to_dict(orient="records"),
            "manipulation_check_diacritics": manip_check.to_dict(orient="records"),
            "real_subgroups": exp_subgroups,
        },
    }


# ---------------------------------------------------------------------------
# Report & R lme4::glmer verification script writers
# ---------------------------------------------------------------------------
R_GLMER_TEMPLATE = """# Cross-check script for mixed-effects logistic regression using exact Laplace/AGQ in R lme4.
# Usage: Rscript verify_glmer.R glmer_input.csv
args <- commandArgs(trailingOnly = TRUE)
csv_path <- if (length(args) >= 1) args[1] else "glmer_input.csv"

library(lme4)
df <- read.csv(csv_path, stringsAsFactors = TRUE)
df$source <- relevel(df$source, ref = "real")
df$condition <- relevel(df$condition, ref = "co_dau")

m_joint <- glmer(
  success ~ source * condition + (1 | participant_id) + (1 | task_key),
  data = df,
  family = binomial(link = "logit"),
  control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
)
print(summary(m_joint))
print(exp(cbind(OR = fixef(m_joint), confint(m_joint, parm = "beta_", method = "Wald"))))

df_real <- subset(df, source == "real")
if (nrow(df_real) >= 10 && length(unique(df_real$condition)) >= 2) {
  m_real <- glmer(
    success ~ condition + (1 | participant_id) + (1 | task_key),
    data = df_real,
    family = binomial(link = "logit"),
    control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
  )
  cat("\\n--- REAL USERS ONLY ---\\n")
  print(summary(m_real))
}
"""


def _fmt(v: Any, digits: int = 3) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "NA"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def render_markdown_report(results: dict[str, Any]) -> str:
    qc = results["qc"]
    conf = results["confirmatory"]
    exp = results["exploratory"]

    lines = [
        "# Báo cáo phân tích Simulated Users vs Người dùng Việt thật (SEATauBench)",
        "",
        "## 0. Tóm tắt dữ liệu & QC",
        f"- Tổng số phiên: **{qc['total_rows']}** (đã chấm điểm: **{qc['scored_rows']}**, chưa chấm: **{qc['unscored_rows']}**)",
        f"- Số người tham gia thật (`real`): **{qc['n_real_participants']}**",
        f"- Số model simulated user: **{qc['n_sim_models']}** ({', '.join(qc['sim_models']) or 'none'})",
        f"- Anchor model (mốc SEATauBench): **{qc['anchor_model_used']}**",
        "",
        "---",
        "## 1. CONFIRMATORY ANALYSES (Hiệu chỉnh Holm-Bonferroni, $\\alpha = "
        f"{conf['alpha']}$)",
        "",
        "### 1.1. Success Rate & `pass^k` theo Nguồn × Kiểu gõ",
        "| Source | Condition | Tasks | Episodes | Micro SR | pass^1 (95% CI) | pass^2 | pass^3 | pass^4 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in conf["pass_k_by_source_condition"]:
        p1 = f"{_fmt(r.get('pass_hat_1'))} [{_fmt(r.get('pass_hat_1_ci_low'))}, {_fmt(r.get('pass_hat_1_ci_high'))}]"
        lines.append(
            f"| {r['source']} | {r['condition']} | {r['n_tasks']} | {r['n_episodes']} | "
            f"{_fmt(r.get('micro_success_rate'))} | {p1} | {_fmt(r.get('pass_hat_2'))} | "
            f"{_fmt(r.get('pass_hat_3'))} | {_fmt(r.get('pass_hat_4'))} |"
        )

    lines += [
        "",
        "### 1.2. Bảng kiểm định giả thuyết chính (Holm-Bonferroni)",
        "| Hypothesis | Metric | Estimate (95% CI) | Cohen's h | OR | p_raw | p_holm | Reject |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for h in conf["hypotheses"]:
        est = f"{_fmt(h['estimate'])} [{_fmt(h['ci_low'])}, {_fmt(h['ci_high'])}]"
        lines.append(
            f"| `{h['hypothesis_id']}` | {h['effect_metric']} | {est} | {_fmt(h['cohens_h'])} | "
            f"{_fmt(h['odds_ratio'])} | {_fmt(h['p_raw'], 4)} | {_fmt(h['p_holm'], 4)} | "
            f"{'YES' if h['reject_holm'] else 'no'} |"
        )

    glmm = conf["glmm_joint_anchor_real"]
    lines += [
        "",
        "### 1.3. Mixed-Effects Logistic Regression (`success ~ source * condition + (1|participant) + (1|task)`)",
        f"- Method: `{glmm.get('method')}` | Converged: **{glmm.get('converged')}** | N = {glmm.get('n_obs')}",
    ]
    if glmm.get("converged"):
        lines += [
            "| Term | log-OR | SE | OR (95% CI) | z | p |",
            "|---|---:|---:|---|---:|---:|",
        ]
        for fe in glmm["fixed_effects"]:
            or_ci = f"{_fmt(fe['or'])} [{_fmt(fe['or_ci_low'])}, {_fmt(fe['or_ci_high'])}]"
            lines.append(
                f"| `{fe['term']}` | {_fmt(fe['log_or'])} | {_fmt(fe['se'])} | {or_ci} | "
                f"{_fmt(fe['z'], 2)} | {_fmt(fe['p_value'], 4)} |"
            )
        re_str = ", ".join(f"{k}: SD={_fmt(v['sd'])}" for k, v in glmm.get("random_effects", {}).items())
        lines.append(f"- Random effects: {re_str}")
    else:
        lines.append(f"- Error: `{glmm.get('error')}`")

    lines += [
        "",
        "---",
        "## 2. EXPLORATORY ANALYSES *(Hypothesis-generating only — tách khỏi họ confirmatory)*",
        "",
        "### 2.1. Tương quan Sim–Real theo Task (theo từng model × kiểu gõ)",
        "| Sim Model | Condition | N Tasks | Spearman rho (95% CI) | Pearson r | MAE | Bias (Sim - Real) |",
        "|---|---|---:|---|---:|---:|---:|",
    ]
    for c in exp["sim_real_correlations"]:
        srho = f"{_fmt(c['spearman_rho'])} [{_fmt(c['spearman_ci_low'])}, {_fmt(c['spearman_ci_high'])}]"
        lines.append(
            f"| {c['sim_model']} | {c['condition']} | {c['n_tasks']} | {srho} | "
            f"{_fmt(c['pearson_r'])} | {_fmt(c['mae'])} | {_fmt(c['bias_sim_minus_real'])} |"
        )

    lines += [
        "",
        "### 2.2. Manipulation Check — Tỉ lệ từ có dấu thực tế (`mean_diacritic_ratio`)",
        "| Source | Model | Condition | N | Mean | Median | IQR |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for m in exp["manipulation_check_diacritics"]:
        iqr = f"[{_fmt(m.get('q25'))}, {_fmt(m.get('q75'))}]"
        lines.append(
            f"| {m['source']} | {m['model']} | {m['condition']} | {m['n']} | "
            f"{_fmt(m.get('mean'))} | {_fmt(m.get('median'))} | {iqr} |"
        )

    lines.append("")
    return "\n".join(lines)


def save_analysis_outputs(
    df: pd.DataFrame,
    results: dict[str, Any],
    out_dir: str | Path,
    *,
    anchor_model: str = "qwen3-235b-a22b",
    conditions: Sequence[str] = ("co_dau", "khong_dau"),
) -> dict[str, Path]:
    """Write report.md, results.json, unified_trials.csv, glmer_input.csv, and verify_glmer.R."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    paths = {
        "results_json": out / "results.json",
        "report_md": out / "report.md",
        "trials_csv": out / "unified_trials.csv",
        "glmer_csv": out / "glmer_input.csv",
        "glmer_r": out / "verify_glmer.R",
    }
    paths["results_json"].write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    paths["report_md"].write_text(render_markdown_report(results), encoding="utf-8")
    df.to_csv(paths["trials_csv"], index=False, encoding="utf-8-sig")

    scored = df.dropna(subset=["success"])
    glmer_df = scored[
        (scored["condition"].isin(conditions))
        & ((scored["source"] == "real") | (scored["model"] == results["qc"]["anchor_model_used"]))
    ][["episode_id", "source", "model", "condition", "participant_id", "task_key", "domain", "success"]]
    glmer_df.to_csv(paths["glmer_csv"], index=False, encoding="utf-8")
    paths["glmer_r"].write_text(R_GLMER_TEMPLATE, encoding="utf-8")
    return paths


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="NCKH Sim-vs-Real statistical analysis pipeline")
    ap.add_argument("--real", type=Path, help="Path to web /admin/export zip or directory")
    ap.add_argument("--sim", type=Path, nargs="+", help="One or more sim result dirs or JSON files")
    ap.add_argument("--task-plan", type=Path, default=None, help="Optional task_plan.json to filter tasks")
    ap.add_argument("--anchor-model", default="qwen3-235b-a22b")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=300)
    ap.add_argument("--out", type=Path, required=True, help="Output directory for report & tables")
    args = ap.parse_args(argv)

    df = load_unified(
        real_path=args.real,
        sim_paths=args.sim,
        task_plan_path=args.task_plan,
    )
    results = run_full_analysis(
        df,
        anchor_model=args.anchor_model,
        n_boot=args.n_boot,
        seed=args.seed,
    )
    paths = save_analysis_outputs(df, results, args.out, anchor_model=args.anchor_model)
    print(f"Wrote analysis outputs to {args.out}:")
    for k, p in paths.items():
        print(f"  - {k}: {p}")


if __name__ == "__main__":
    main()
