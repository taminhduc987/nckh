"""Tests for unified real + sim data loader."""

from pathlib import Path

import pytest

from analysis.loader import UNIFIED_COLUMNS, build_unified_tables, load_real_export, load_sim_results, load_unified
from analysis.synthetic_data import DEFAULT_TASK_PLAN, generate_synthetic_dataset


@pytest.fixture(scope="module")
def synth_paths(tmp_path_factory):
    out = tmp_path_factory.mktemp("synth_loader")
    return generate_synthetic_dataset(out, n_participants=20, tasks_per_participant=4, sim_trials=4, seed=101)


def test_load_real_export_excludes_practice_by_default(synth_paths):
    df = load_real_export(synth_paths["real_zip"])
    assert list(df.columns) == UNIFIED_COLUMNS
    assert len(df) == 20 * 4  # practice excluded
    assert (df["is_practice"] == 0).all()
    assert (df["source"] == "real").all()
    assert (df["model"] == "human").all()
    assert set(df["condition"]) == {"co_dau", "khong_dau"}
    # Manipulation check: co_dau diacritic ratio >> khong_dau
    mean_co = df.loc[df["condition"] == "co_dau", "mean_diacritic_ratio"].mean()
    mean_kh = df.loc[df["condition"] == "khong_dau", "mean_diacritic_ratio"].mean()
    assert mean_co > 0.5
    assert mean_kh < 0.05

    df_with_prac = load_real_export(synth_paths["real_zip"], include_practice=True)
    assert len(df_with_prac) == 20 * 5


def test_load_sim_results_all_models_and_conditions(synth_paths):
    df = load_sim_results(synth_paths["sim_dir"])
    assert list(df.columns) == UNIFIED_COLUMNS
    # 5 models x 2 conditions x 20 tasks x 4 trials = 800
    assert len(df) == 5 * 2 * 20 * 4
    assert (df["source"] == "sim").all()
    assert "qwen3-235b-a22b" in set(df["model"])
    assert len(set(df["model_family"])) == 5
    # Manipulation check on simulated user messages
    mean_co = df.loc[df["condition"] == "co_dau", "mean_diacritic_ratio"].mean()
    mean_kh = df.loc[df["condition"] == "khong_dau", "mean_diacritic_ratio"].mean()
    assert mean_co > 0.5
    assert mean_kh < 0.05


def test_load_unified_and_pass_k_tables(synth_paths):
    df = load_unified(
        real_path=synth_paths["real_zip"],
        sim_paths=synth_paths["sim_dir"],
        task_plan_path=DEFAULT_TASK_PLAN,
    )
    assert set(df["source"]) == {"real", "sim"}
    assert len(df) == 20 * 4 + 5 * 2 * 20 * 4
    tables = build_unified_tables(df, ks=(1, 2, 3, 4), n_boot=200)
    assert not tables["task_pass_k"].empty
    assert not tables["summary_by_source_condition"].empty
    assert not tables["summary_by_model_condition"].empty
