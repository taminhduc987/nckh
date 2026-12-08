"""Unit tests for SEATauBench / tau2-Bench metrics (pass^k, is_successful, diacritic_ratio)."""

import math
import pandas as pd
import pytest

from analysis.metrics import (
    compute_task_pass_k,
    diacritic_ratio,
    is_successful,
    pass_hat_k,
    strip_vietnamese_diacritics,
    summarize_pass_k,
)


def test_is_successful_matches_tau2():
    assert is_successful(1.0) == 1.0
    assert is_successful(1.0 - 5e-7) == 1.0
    assert is_successful(0.999) == 0.0
    assert is_successful(0.0) == 0.0
    assert math.isnan(is_successful(None))
    assert math.isnan(is_successful(float("nan")))


def test_pass_hat_k_exact_combinatorial():
    # n=4, c=3:
    # k=1 -> 3/4 = 0.75
    # k=2 -> C(3,2)/C(4,2) = 3/6 = 0.5
    # k=3 -> C(3,3)/C(4,3) = 1/4 = 0.25
    # k=4 -> 0.0
    assert pass_hat_k(4, 3, 1) == pytest.approx(0.75)
    assert pass_hat_k(4, 3, 2) == pytest.approx(0.5)
    assert pass_hat_k(4, 3, 3) == pytest.approx(0.25)
    assert pass_hat_k(4, 3, 4) == pytest.approx(0.0)
    # n < k -> NaN
    assert math.isnan(pass_hat_k(2, 2, 3))
    # c == n -> 1.0
    assert pass_hat_k(4, 4, 4) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        pass_hat_k(2, 3, 1)


def test_diacritic_ratio_parity_with_app_textstats():
    assert diacritic_ratio("mình muốn đổi hàng") == pytest.approx(1.0)
    assert diacritic_ratio("minh muon doi hang") == pytest.approx(0.0)
    assert diacritic_ratio("12345") is None
    assert strip_vietnamese_diacritics("Đổi đơn hàng tiếng Việt") == "Doi don hang tieng Viet"


def test_summarize_pass_k_macro_average():
    df = pd.DataFrame(
        [
            # task A: 4/4 success -> pass^1=1, pass^2=1, pass^4=1
            *[{"source": "sim", "model": "m1", "condition": "co_dau", "task_key": "retail:1", "success": 1.0}] * 4,
            # task B: 2/4 success -> pass^1=0.5, pass^2=1/6, pass^4=0
            *[{"source": "sim", "model": "m1", "condition": "co_dau", "task_key": "retail:2", "success": 1.0}] * 2,
            *[{"source": "sim", "model": "m1", "condition": "co_dau", "task_key": "retail:2", "success": 0.0}] * 2,
        ]
    )
    tdf = compute_task_pass_k(df, ks=(1, 2, 4))
    assert len(tdf) == 2
    sdf = summarize_pass_k(df, ks=(1, 2, 4), n_boot=200, seed=42)
    row = sdf.iloc[0]
    assert row["pass_hat_1"] == pytest.approx((1.0 + 0.5) / 2)
    assert row["pass_hat_2"] == pytest.approx((1.0 + 1.0 / 6.0) / 2)
    assert row["pass_hat_4"] == pytest.approx(0.5)
    assert row["pass_hat_1_ci_low"] <= row["pass_hat_1"] <= row["pass_hat_1_ci_high"]
