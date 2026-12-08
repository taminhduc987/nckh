"""Core SEATauBench / tau2-Bench evaluation metrics and Vietnamese text statistics.

Exact parity with tau2-Bench (`tau2.metrics.agent_metrics`):
- `is_successful(reward)`: `abs(reward - 1.0) <= 1e-6`
- `pass_hat_k(num_trials, num_success, k)`: exact unbiased combinatorial estimator
  C(c, k) / C(n, k), returning 0.0 when c < k and NaN when n < k.
- `diacritic_ratio(text)`: identical definition to `app/textstats.py` so simulated
  and real transcripts are measured on the exact same manipulation-check scale.
"""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

# Identical to app/textstats.py
_VI_MARKED = set(
    "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩị"
    "òóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
)
_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def is_successful(reward: float | None, tol: float = 1e-6) -> float:
    """Return 1.0 if reward == 1.0 (within tol), 0.0 if unsuccessful, NaN if missing.

    Matches `tau2.metrics.agent_metrics.is_successful` (`(1 - 1e-6) <= reward <= (1 + 1e-6)`).
    """
    if reward is None or (isinstance(reward, float) and math.isnan(reward)):
        return float("nan")
    return 1.0 if abs(float(reward) - 1.0) <= tol else 0.0


def pass_hat_k(num_trials: int, num_success: int, k: int) -> float:
    """Exact tau2-Bench unbiased pass^k estimator: C(c, k) / C(n, k).

    Args:
        num_trials: Total number of trials `n` for a task.
        num_success: Number of successful trials `c` (where `is_successful(reward) == 1`).
        k: Target number of consecutive independent successes (`k >= 1`).

    Returns:
        float in [0, 1], or NaN if `num_trials < k` or `k < 1`.
    """
    if k < 1 or num_trials < k:
        return float("nan")
    if num_success < k:
        return 0.0
    if num_success > num_trials:
        raise ValueError(f"num_success ({num_success}) > num_trials ({num_trials})")
    return math.comb(num_success, k) / math.comb(num_trials, k)


def diacritic_ratio(text: str) -> float | None:
    """Fraction of alphabetic words containing at least one Vietnamese diacritic/đ.

    Identical to `app/textstats.py:diacritic_ratio`. Returns None if no words.
    """
    if not text:
        return None
    words = _WORD_RE.findall(unicodedata.normalize("NFC", text.lower()))
    if not words:
        return None
    marked = sum(1 for w in words if any(c in _VI_MARKED for c in w))
    return marked / len(words)


def strip_vietnamese_diacritics(text: str) -> str:
    """Utility to strip Vietnamese diacritics (for testing / reference comparisons)."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D")


def compute_task_pass_k(
    df: pd.DataFrame,
    group_cols: Sequence[str] = ("source", "model", "condition"),
    task_col: str = "task_key",
    success_col: str = "success",
    ks: Iterable[int] = (1, 2, 3, 4),
) -> pd.DataFrame:
    """Compute per-task success rate and exact pass^k for each group x task.

    Drops rows with missing `success_col` (unscored sessions).
    """
    ks = tuple(ks)
    valid = df.dropna(subset=[success_col]).copy()
    if valid.empty:
        cols = list(group_cols) + [task_col, "n_trials", "n_success", "success_rate"] + [
            f"pass_hat_{k}" for k in ks
        ]
        return pd.DataFrame(columns=cols)

    valid[success_col] = valid[success_col].astype(int)
    grouped = (
        valid.groupby(list(group_cols) + [task_col], dropna=False, observed=True)[success_col]
        .agg(n_trials="count", n_success="sum")
        .reset_index()
    )
    grouped["success_rate"] = grouped["n_success"] / grouped["n_trials"]
    for k in ks:
        grouped[f"pass_hat_{k}"] = [
            pass_hat_k(int(n), int(c), k)
            for n, c in zip(grouped["n_trials"], grouped["n_success"])
        ]
    return grouped


def summarize_pass_k(
    df: pd.DataFrame,
    group_cols: Sequence[str] = ("source", "model", "condition"),
    task_col: str = "task_key",
    success_col: str = "success",
    ks: Iterable[int] = (1, 2, 3, 4),
    n_boot: int = 2000,
    seed: int = 300,
) -> pd.DataFrame:
    """Aggregate pass^k across tasks (tau2-Bench macro-average over tasks) + bootstrap 95% CI.

    Bootstrap resamples tasks with replacement (cluster bootstrap at task level) so CIs
    respect task-level clustering.
    """
    ks = tuple(ks)
    task_df = compute_task_pass_k(
        df, group_cols=group_cols, task_col=task_col, success_col=success_col, ks=ks
    )
    if task_df.empty:
        return pd.DataFrame()

    rng = np.random.default_rng(seed)
    rows = []
    for keys, sub in task_df.groupby(list(group_cols), dropna=False, observed=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(group_cols, keys))
        row["n_tasks"] = int(len(sub))
        row["n_episodes"] = int(sub["n_trials"].sum())
        row["micro_success_rate"] = float(sub["n_success"].sum() / sub["n_trials"].sum())
        row["macro_success_rate"] = float(sub["success_rate"].mean())
        for k in ks:
            col = f"pass_hat_{k}"
            vals = sub[col].dropna().to_numpy(dtype=float)
            row[f"n_tasks_k{k}"] = int(len(vals))
            if len(vals) == 0:
                row[col] = float("nan")
                row[f"{col}_ci_low"] = float("nan")
                row[f"{col}_ci_high"] = float("nan")
            elif len(vals) == 1:
                row[col] = float(vals[0])
                row[f"{col}_ci_low"] = float(vals[0])
                row[f"{col}_ci_high"] = float(vals[0])
            else:
                row[col] = float(np.mean(vals))
                idx = rng.integers(0, len(vals), size=(n_boot, len(vals)))
                boot_means = vals[idx].mean(axis=1)
                lo, hi = np.percentile(boot_means, [2.5, 97.5])
                row[f"{col}_ci_low"] = float(lo)
                row[f"{col}_ci_high"] = float(hi)
        rows.append(row)
    return pd.DataFrame(rows)
