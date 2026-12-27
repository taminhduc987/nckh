"""Test SIM2: danh sách họ model và phần gom kết quả. Không gọi API, không chạy tau2."""
import csv
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("yaml")
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from sim import run_rq1  # noqa: E402
from sim.index_rq1 import SHARED, NotComparable, build  # noqa: E402

CFG = run_rq1.load_config()
OTHERS = [m for m in CFG["user_models"] if not m.get("is_anchor")]


def test_families_and_no_spend_without_approval():
    assert len({m["family"] for m in CFG["user_models"]}) == len(CFG["user_models"]) == 5
    assert all(m["approved_cap_usd"] is None for m in OTHERS)
    assert not {"gemini/gemini-2.5-flash", "gpt-4.1", "gpt-4.1-mini"} & {m["litellm_model"] for m in OTHERS}
    assert len({m["results_dir"] for m in CFG["user_models"]}) == 5


@pytest.mark.parametrize("model", OTHERS, ids=lambda m: m["id"])
def test_yes_is_refused_until_approved(model, monkeypatch, capsys):
    monkeypatch.setattr(run_rq1, "execute", lambda *a, **k: pytest.fail("không được chạy"))
    monkeypatch.setattr(sys, "argv", ["run_rq1.py", "--model", model["id"], "--agent", CFG["agent"]["llm"],
                                      "--cap-usd", "9", "--yes"])
    assert run_rq1.main() == 2 and "approved_cap_usd" in capsys.readouterr().out


@pytest.mark.parametrize("model", OTHERS, ids=lambda m: m["id"])
def test_no_param_is_silently_dropped(model):
    pytest.importorskip("litellm")
    run_rq1.effective_params(model["litellm_model"], model["llm_args"], with_tools=False)


def test_plan_reports_total_without_agent_family(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["run_rq1.py", "--model", "sim2"])
    assert run_rq1.main() == 0
    out = capsys.readouterr().out
    assert "640 phiên" in out and "tổng nếu bỏ họ của agent" in out and out.count("cùng họ với agent") == 1


def _run(root, name, family, same, **shared):
    d = root / name
    d.mkdir()
    locked = {**{k: "x" for k in SHARED}, **shared,
              "user": {"id": name, "family": family, "provider": "p", "quantization": None}}
    (d / "run_manifest.json").write_text(json.dumps({
        "locked": locked, "status": "complete", "n_sessions_ok": 1, "n_sessions_planned": 1, "trials_requested": 1,
        "same_family_as_agent": same, "spent_usd": 0.1, "judge_used": {"llm": "j", "args": "{}", "cost_usd": 0.0}}))
    with (d / "scores.csv").open("w", newline="") as f:
        csv.writer(f).writerows([["session_id", "reward"], [name + "-1", 1]])


def test_index_marks_agent_family(tmp_path):
    _run(tmp_path, "a", "anthropic", True)
    _run(tmp_path, "q", "qwen", False)
    idx = build(tmp_path)
    assert idx["report_sets"] == {"all": ["a", "q"], "excluding_agent_family": ["q"]}
    assert len((tmp_path / "scores.csv").read_text().splitlines()) == 3


def test_index_refuses_incomparable_runs(tmp_path):
    _run(tmp_path, "a", "anthropic", True)
    _run(tmp_path, "q", "qwen", False, litellm_version="khac")
    with pytest.raises(NotComparable, match="litellm_version"):
        build(tmp_path)
