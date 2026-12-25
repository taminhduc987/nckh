"""Tests for simulation-based power analysis (`analysis/power_sim.py`)."""

from analysis.power_sim import (
    PowerParams,
    compute_mde_summary,
    estimate_pilot_params,
    render_power_report,
    run_power_grid,
)
from analysis.synthetic_data import generate_synthetic_dataset


def test_power_grid_reproducible_and_monotonic():
    params = PowerParams(baseline_p=0.50, sigma_participant=0.50, sigma_task=0.60)
    g1 = run_power_grid(sample_sizes=(30, 60), effect_sizes_pp=(0.08, 0.22), n_sims=25, seed=77, params=params)
    g2 = run_power_grid(sample_sizes=(30, 60), effect_sizes_pp=(0.08, 0.22), n_sims=25, seed=77, params=params)
    assert g1.equals(g2)

    # Larger effect size yields >= power at N=60 for H1
    sub60 = g1[g1["n_per_group"] == 60].set_index("effect_pp")
    assert sub60.loc[0.22, "power_h1_sim_vs_real"] >= sub60.loc[0.08, "power_h1_sim_vs_real"]

    mde = compute_mde_summary(g1, target_power=0.80)
    assert list(mde["n_per_group"]) == [30, 60]
    md = render_power_report(g1, mde, params=params, n_sims=25, seed=77)
    assert "Minimum Detectable Effect" in md
    assert "Seed tái lập" in md


def test_estimate_pilot_params_from_synthetic_export(tmp_path):
    paths = generate_synthetic_dataset(tmp_path / "pilot", n_participants=12, tasks_per_participant=4, sim_trials=2, seed=5)
    p = estimate_pilot_params(paths["real_zip"])
    assert 0.15 <= p.baseline_p <= 0.85
    assert 0.30 <= p.sigma_participant <= 1.50
    assert 0.30 <= p.sigma_task <= 1.50
