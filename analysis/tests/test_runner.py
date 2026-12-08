"""Tests for simulated user runner, config, prompt variants, cost estimation, and 2-task pilot."""

import json
from pathlib import Path

import pytest

from analysis.metrics import diacritic_ratio
from analysis.run_sim import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_TASK_PLAN_PATH,
    estimate_run_cost,
    format_cost_table,
    load_condition_prompt,
    load_sim_config,
    load_tasks_from_plan,
    run_simulations,
    select_models,
)


def test_config_has_anchor_qwen3_and_5_families():
    cfg = load_sim_config(DEFAULT_CONFIG_PATH)
    assert cfg["seatau"]["commit"] == "312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9"
    assert cfg["seatau"]["lang_id"] == "vi"
    models = cfg["user_models"]
    assert 4 <= len(models) <= 5
    families = {m["family"] for m in models}
    assert len(families) >= 4
    anchors = [m for m in models if m.get("is_anchor")]
    assert len(anchors) == 1
    assert "qwen3-235b-a22b" in anchors[0]["id"].lower()


def test_prompt_variants_exist_and_include_stop_tokens():
    cfg = load_sim_config(DEFAULT_CONFIG_PATH)
    p_co, path_co = load_condition_prompt(cfg, "co_dau")
    p_kh, path_kh = load_condition_prompt(cfg, "khong_dau")
    p_def, path_def = load_condition_prompt(cfg, "default")

    assert p_co and path_co and path_co.exists()
    assert p_kh and path_kh and path_kh.exists()
    assert p_def is None and path_def is None
    assert "###STOP###" in p_co and "###STOP###" in p_kh
    assert "CÓ ĐẦY ĐỦ DẤU" in p_co
    assert "HOÀN TOÀN KHÔNG DẤU" in p_kh
    # Both instruction texts themselves are written in Vietnamese
    assert diacritic_ratio(p_co) > 0.4


def test_pilot_selects_exactly_two_tasks_across_both_domains():
    cfg = load_sim_config(DEFAULT_CONFIG_PATH)
    pilot = load_tasks_from_plan(DEFAULT_TASK_PLAN_PATH, pilot=True, pilot_tasks_cfg=cfg.get("pilot_tasks"))
    assert len(pilot) == 2
    assert {t["domain"] for t in pilot} == {"retail", "airline"}


def test_cost_estimation_positive_and_scales_linearly():
    cfg = load_sim_config(DEFAULT_CONFIG_PATH)
    models = select_models(cfg)
    est_2 = estimate_run_cost(cfg, models=models, conditions=("co_dau", "khong_dau"), n_tasks=2, num_trials=4)
    est_20 = estimate_run_cost(cfg, models=models, conditions=("co_dau", "khong_dau"), n_tasks=20, num_trials=4)
    assert est_2["total_usd"] > 0
    assert est_20["total_usd"] == pytest.approx(est_2["total_usd"] * 10, rel=1e-3)
    table = format_cost_table(est_2)
    assert "qwen3-235b-a22b" in table


def test_dry_run_pilot_writes_full_reproducibility_manifests(tmp_path):
    manifests = run_simulations(
        out_dir=tmp_path / "sim_pilot",
        conditions=("co_dau", "khong_dau"),
        pilot=True,
        num_trials=2,
        dry_run=True,
    )
    # 5 models x 2 conditions = 10 manifests
    assert len(manifests) == 10
    for m in manifests:
        assert m["mode"] == "dry_run"
        assert m["lang_id"] == "vi"
        assert m["seatau_commit_expected"] == "312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9"
        assert m["prompt_sha256"] is not None
        assert len(m["runs"]) == 2  # retail + airline
        mf_path = tmp_path / "sim_pilot" / f"{m['user_model_id']}_{m['condition']}" / "run_manifest.json"
        assert mf_path.exists()
        loaded = json.loads(mf_path.read_text(encoding="utf-8"))
        assert loaded["config_hash"] == m["config_hash"]
