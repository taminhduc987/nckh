"""Test SIM1: guideline, phép đo kiểu gõ, và đường chạy tau2 không gọi judge. Không gọi API."""
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from sim.check_pilot import report  # noqa: E402
from sim.guidelines_loader import REQUIRED_STOP_TOKENS, load_vi_guidelines  # noqa: E402
from sim.interface import build_turn_records, summarize_user_turns  # noqa: E402


@pytest.mark.parametrize("cond", ["co_dau", "khong_dau"])
def test_guidelines_keep_control_tokens(cond):
    text = load_vi_guidelines(cond)
    assert all(t in text for t in REQUIRED_STOP_TOKENS)


def test_no_duplicate_prompts_with_analysis():
    assert not (REPO_ROOT / "analysis" / "prompts").exists()
    assert [p.name for p in (REPO_ROOT / "sim" / "prompts").iterdir()] == ["README.md"]


def test_control_token_is_not_counted_as_word():
    turns = build_turn_records("r", [
        {"role": "user", "content": "Cảm ơn bạn nhiều nhé. ###STOP###"},
        {"role": "user", "content": "###STOP###"},
    ])
    assert turns[0].diacritic_ratio == 1.0 and turns[0].n_words == 5
    assert turns[0].content.endswith("###STOP###")
    assert summarize_user_turns(turns)[:2] == (1, 1.0)


def test_ratio_matches_web_formula():
    sys.path.insert(0, str(REPO_ROOT / "app"))
    from textstats import diacritic_ratio
    for text in ("Mình muốn đổi size 41 được không ạ?", "minh muon doi giay", "Dạ em ĐỒNG Ý"):
        assert build_turn_records("r", [{"role": "user", "content": text}])[0].diacritic_ratio == round(
            diacritic_ratio(text), 4)


def _run(cond, ratio, mock=False):
    return {"domain": "retail", "task_id": "7", "typing_condition": cond, "trial": 0, "user_llm": "m",
            "n_user_turns": 3, "mean_diacritic_ratio": ratio, "verb_cv": None, "termination_reason": "user_stop",
            "is_mock": mock}


def test_check_pilot_thresholds():
    assert report([_run("co_dau", 0.95), _run("khong_dau", 0.0)])[1] == 0
    assert report([_run("co_dau", 0.90)])[1] == 1  # ngưỡng là > 0.9, không phải >=
    assert report([_run("khong_dau", 0.05)])[1] == 1
    assert report([_run("co_dau", None)])[1] == 1
    assert report([_run("co_dau", 0.95, mock=True)])[1] == 2  # mock không bao giờ thành "đạt"


def test_disable_inline_judge_forces_env(monkeypatch):
    pytest.importorskip("tau2")
    from tau2.evaluator.evaluator import EvaluationType
    from tau2.runner import batch

    from sim.run_tau2_vi import disable_inline_judge
    seen = []
    monkeypatch.setattr(batch, "run_tasks", lambda *a, **k: seen.append(k["evaluation_type"]))
    disable_inline_judge()
    disable_inline_judge()
    batch.run_tasks("cfg", [])
    assert seen == [EvaluationType.ENV]


def test_standalone_mode_message(tmp_path):
    """--standalone-mock phải nói là bị ép, không nói "chưa cài tau2"."""
    pytest.importorskip("tau2")
    from tau2.utils.utils import DATA_DIR
    out = subprocess.run([sys.executable, "-X", "utf8", str(REPO_ROOT / "sim" / "smoke_test.py"), "--standalone-mock",
                          "--seatau-dir", str(DATA_DIR.parent), "--out-dir", str(tmp_path)],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr[-2000:]
    assert "ép bằng --standalone-mock" in out.stdout and "chưa cài" not in out.stdout
