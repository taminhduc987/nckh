"""End-to-end tests of the statistical analysis pipeline on synthetic data."""

import math
from pathlib import Path

import pytest

from analysis.loader import load_unified
from analysis.stats_analysis import (
    cohens_h,
    holm_adjust,
    render_markdown_report,
    run_full_analysis,
    save_analysis_outputs,
)
from analysis.synthetic_data import DEFAULT_TASK_PLAN, generate_synthetic_dataset


def test_holm_adjust_properties():
    p_raw = [0.001, 0.02, 0.04, 0.50]
    p_adj, rej = holm_adjust(p_raw, alpha=0.05)
    assert p_adj[0] == pytest.approx(0.004)
    assert p_adj[1] == pytest.approx(0.06)
    assert p_adj[2] == pytest.approx(0.08)
    assert p_adj[3] == pytest.approx(0.50)
    assert rej == [True, False, False, False]


def test_cohens_h_sign_and_bounds():
    assert cohens_h(0.5, 0.5) == pytest.approx(0.0)
    assert cohens_h(0.8, 0.4) > 0
    assert cohens_h(0.4, 0.8) == pytest.approx(-cohens_h(0.8, 0.4))


def test_full_pipeline_recovers_synthetic_ground_truth(tmp_path):
    paths = generate_synthetic_dataset(
        tmp_path / "data",
        n_participants=48,
        tasks_per_participant=4,
        sim_trials=4,
        seed=2026,
    )
    df = load_unified(
        real_path=paths["real_zip"],
        sim_paths=paths["sim_dir"],
        task_plan_path=DEFAULT_TASK_PLAN,
    )
    results = run_full_analysis(
        df,
        anchor_model="qwen3-235b-a22b",
        n_boot=400,
        seed=300,
    )

    # QC checks
    assert results["qc"]["n_real_participants"] == 48
    assert results["qc"]["n_sim_models"] == 5
    assert results["qc"]["anchor_model_used"] == "qwen3-235b-a22b"

    # Confirmatory vs exploratory strictly separated
    conf = results["confirmatory"]
    exp = results["exploratory"]
    assert conf["correction"] == "holm"
    assert len(conf["hypotheses"]) == 5
    assert all(h["analysis_type"] == "confirmatory" for h in conf["hypotheses"])
    assert all(g["analysis_type"] == "exploratory" for g in exp["per_model_sim_real_gaps"])

    # Ground-truth signal checks:
    # 1. Anchor sim overestimates real (positive risk_diff)
    h1 = next(h for h in conf["hypotheses"] if h["hypothesis_id"] == "H1_sim_vs_real_anchor")
    assert h1["estimate"] > 0.05
    assert h1["p_holm"] >= h1["p_raw"] - 1e-12

    # 2. Real co_dau > real khong_dau (positive risk_diff)
    h2a = next(h for h in conf["hypotheses"] if h["hypothesis_id"] == "H2a_real_diacritics")
    assert h2a["estimate"] > 0.05

    # 3. Positive sim-real task-level correlation (both share task_u)
    h4 = next(h for h in conf["hypotheses"] if h["hypothesis_id"] == "H4_sim_real_task_correlation")
    assert h4["estimate"] > 0.2

    # 4. Crossed random-effects logistic regression converged with both random effects
    glmm = conf["glmm_joint_anchor_real"]
    assert glmm["converged"] is True
    assert "participant" in glmm["random_effects"]
    assert "task" in glmm["random_effects"]
    assert glmm["random_effects"]["task"]["sd"] > 0.0

    # 5. Outputs & markdown report render cleanly
    out_paths = save_analysis_outputs(df, results, tmp_path / "out")
    for p in out_paths.values():
        assert p.exists() and p.stat().st_size > 0
    md = render_markdown_report(results)
    assert "CONFIRMATORY ANALYSES" in md
    assert "EXPLORATORY ANALYSES" in md
    assert "Holm-Bonferroni" in md
