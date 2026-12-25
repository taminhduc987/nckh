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


def test_real_export_schema_1_2_withdrawn_and_retries(tmp_path):
    import json
    import zipfile

    export_dir = tmp_path / "export_v12"
    export_dir.mkdir()
    (export_dir / "SCHEMA_VERSION").write_text("1.2\n", encoding="utf-8")
    (export_dir / "participants.jsonl").write_text(
        json.dumps({"pid": "p1", "share_public": 1, "region": "Bắc"}) + "\n",
        encoding="utf-8",
    )
    (export_dir / "sessions.jsonl").write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "s_keep",
                        "participant": "p1",
                        "domain": "retail",
                        "task_id": "67",
                        "position": 1,
                        "is_practice": 0,
                        "typing_condition": "co_dau",
                        "end_reason": "user_end",
                        "reward": 1.0,
                        "agent_llm": "anthropic/claude-haiku-5-5",
                        "llm_retries": 2,
                    }
                ),
                json.dumps(
                    {
                        "id": "s_withdrawn",
                        "participant": "p1",
                        "domain": "retail",
                        "task_id": "68",
                        "position": 2,
                        "is_practice": 0,
                        "typing_condition": "khong_dau",
                        "end_reason": "user_end",
                        "reward": 0.0,
                        "agent_llm": "anthropic/claude-haiku-5-5",
                        "llm_retries": 0,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (export_dir / "withdrawn.jsonl").write_text(
        json.dumps({"session_id": "s_withdrawn"}) + "\n",
        encoding="utf-8",
    )

    df = load_real_export(export_dir)
    assert list(df["episode_id"]) == ["s_keep"]
    assert df.loc[0, "llm_retries"] == 2
    assert df.loc[0, "share_public"] == 1
    assert df.loc[0, "schema_version"] == "1.2"


def test_load_sim_interface_v1_directory(tmp_path):
    import json

    sim_dir = tmp_path / "sim_v1"
    sim_dir.mkdir()
    (sim_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "sim-interface-v1",
                "seatau_commit": "312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9",
                "n_runs": 2,
                "n_turns": 2,
            }
        ),
        encoding="utf-8",
    )
    (sim_dir / "sim_runs.jsonl").write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "run_id": "r1",
                        "typing_condition": "diacritics",
                        "domain": "retail",
                        "task_id": "67",
                        "trial": 0,
                        "agent_llm": "anthropic/claude-haiku-5-5",
                        "user_llm": "Qwen3-235B-A22B-Instruct-2507",
                        "termination_reason": "user_stop",
                        "reward": 1.0,
                        "n_user_turns": 3,
                        "mean_diacritic_ratio": 0.95,
                        "agent_cost_usd": 0.017,
                        "user_cost_usd": 0.01,
                    }
                ),
                json.dumps(
                    {
                        "run_id": "r2",
                        "typing_condition": "no_diacritics",
                        "domain": "airline",
                        "task_id": "17",
                        "trial": 0,
                        "agent_llm": "anthropic/claude-haiku-5-5",
                        "user_llm": "Qwen3-235B-A22B-Instruct-2507",
                        "termination_reason": "user_stop",
                        "reward": 0.0,
                        "n_user_turns": 4,
                        "mean_diacritic_ratio": 0.02,
                        "agent_cost_usd": 0.018,
                        "user_cost_usd": 0.012,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (sim_dir / "sim_turns.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"run_id": "r1", "turn": 0, "role": "user", "n_chars": 40, "diacritic_ratio": 0.95}),
                json.dumps({"run_id": "r2", "turn": 0, "role": "user", "n_chars": 35, "diacritic_ratio": 0.02}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    df = load_sim_results(sim_dir)
    assert list(df.columns) == UNIFIED_COLUMNS
    assert len(df) == 2
    assert set(df["condition"]) == {"co_dau", "khong_dau"}
    assert (df["model_family"] == "qwen").all()
    assert (df["schema_version"] == "sim-interface-v1").all()
    assert df.loc[df["episode_id"] == "r1", "mean_chars_per_turn"].iloc[0] == 40.0
