"""Test runner RQ1 (SIM2Q/SIM2): chốt chi phí, không trộn cấu hình, chuyển đổi, chấm. Mock LLM, không ra mạng."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("tau2")
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from sim import run_rq1  # noqa: E402
from sim.budget import BudgetExceeded, BudgetGuard  # noqa: E402
from sim.interface import load_sim_runs, load_sim_turns  # noqa: E402

CFG = run_rq1.load_config()
QWEN = run_rq1.pick_model(CFG, "qwen3-235b-a22b-instruct-2507")
AGENT = run_rq1.pick_agent(CFG, None)
TASKS = [("retail", "76"), ("airline", "17")]


def go(out, **kw):
    args = {"trials": 2, "cap": 2.0, "mock": True, "concurrency": 2, "allow_partial": False,
            "provider_info": {"checked": False}, "model": QWEN, "agent": AGENT, "tasks": TASKS, **kw}
    model, agent, tasks = args.pop("model"), args.pop("agent"), args.pop("tasks")
    return run_rq1.execute(CFG, model, agent, tasks, out=out, **args)


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    out = tmp_path_factory.mktemp("rq1")
    return out, go(out)


# ---- cấu hình đã duyệt ----
def test_locked_config_matches_decision():
    assert QWEN["litellm_model"] == "deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507"
    assert (QWEN["quantization"], QWEN["approved_cap_usd"], CFG["seatau"]["num_trials"]) == ("fp8", 2.0, 4)
    assert (QWEN["llm_args"]["temperature"], QWEN["llm_args"]["top_p"]) == (0.0, 1.0)
    assert len(run_rq1.load_tasks(None)) == 20


def test_params_really_sent():
    sent = run_rq1.effective_params(QWEN["litellm_model"], QWEN["llm_args"], with_tools=False)
    assert sent["temperature"] == 0.0 and sent["top_p"] == 1.0 and "seed" in sent
    assert run_rq1.effective_params(AGENT["llm"], AGENT["llm_args"], with_tools=True)["thinking"] == {"type": "disabled"}
    luna = run_rq1.pick_agent(CFG, "gpt-6-luna")
    assert run_rq1.effective_params(luna["llm"], luna["llm_args"], with_tools=True)["reasoning_effort"] == "none"
    with pytest.raises(run_rq1.PreflightError, match="reasoning_effort"):  # đúng lỗi bỏ âm thầm đã gặp
        run_rq1.effective_params("gpt-6-luna", {"reasoning_effort": "none"}, with_tools=True)


# ---- trần chi phí ----
def _msg(pt, ct):
    return SimpleNamespace(usage={"prompt_tokens": pt, "completion_tokens": ct}, cost=0.0)


def test_budget_never_exceeds_cap_and_survives_restart(tmp_path):
    calls = []

    def fake(model, messages, **kw):
        calls.append(1)
        return _msg(100_000, 1_000)  # 0.0105 USD với giá (0.1, 0.5)

    prices = {"m": (0.1, 0.5)}
    prompt = [SimpleNamespace(content="x" * 200_000)]
    guard = BudgetGuard(0.05, tmp_path / "l.jsonl", prices)
    f = guard.wrap(fake, "agent")
    with pytest.raises(BudgetExceeded):
        for _ in range(100):
            f(model="m", messages=prompt)
    assert guard.tripped and guard.spent <= 0.05 and len(calls) == 4
    again = BudgetGuard(0.05, tmp_path / "l.jsonl", prices)
    assert again.spent == pytest.approx(guard.spent)
    with pytest.raises(BudgetExceeded):
        again.wrap(fake, "agent")(model="m", messages=prompt)
    assert len(calls) == 4
    with pytest.raises(BudgetExceeded, match="giá"):
        BudgetGuard(1, tmp_path / "x.jsonl", {}).wrap(fake, "user")(model="m", messages=prompt)


def test_cap_stops_run_without_calls(tmp_path):
    m = go(tmp_path / "r", cap=1e-6, trials=1)
    assert (m["status"], m["stop_reason"], m["n_sessions_ok"], m["spent_usd"]) == ("incomplete", "budget_cap", 0, 0)


def test_stops_after_first_trial_when_projection_over_cap(tmp_path, monkeypatch):
    # bỏ khoản giữ chỗ để chỉ kiểm phần ngoại suy sau trial 1
    monkeypatch.setattr(BudgetGuard, "_estimate", lambda *a: 0.0)
    probe = go(tmp_path / "probe", trials=1)
    m = go(tmp_path / "r", trials=4, cap=probe["spent_usd"] * 2)
    assert m["stop_reason"] == "projected_over_cap" and m["n_sessions_ok"] == len(TASKS) * 2
    assert {r["typing_condition"] for r in load_sim_runs(tmp_path / "r")} == {"co_dau", "khong_dau"}


@pytest.mark.parametrize("argv,needle", [
    ([], "Chỉ ước tính"),
    (["--yes"], "--agent"),
    (["--yes", "--agent", "anthropic/claude-haiku-5-5"], "API_KEY"),
])
def test_cli_never_calls_api_without_all_gates(argv, needle, monkeypatch, capsys):
    for k in run_rq1.KEY_ENV.values():
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(run_rq1, "execute", lambda *a, **k: pytest.fail("không được chạy"))
    monkeypatch.setattr(sys, "argv", ["run_rq1.py", "--model", QWEN["id"], *argv])
    assert run_rq1.main() == (2 if argv else 0)
    assert needle in capsys.readouterr().out


def test_cli_cannot_raise_cap(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["run_rq1.py", "--model", QWEN["id"], "--cap-usd", "5"])
    with pytest.raises(SystemExit, match="cao hơn trần"):
        run_rq1.main()


# ---- kiểm trước khi chạy thật ----
def test_provider_check():
    def listing(*eps):
        return lambda url: {"data": {"endpoints": [
            {"tag": t, "pricing": {"prompt": str(i / 1e6), "completion": str(o / 1e6)}} for t, i, o in eps]}}

    assert run_rq1.check_provider(QWEN, listing(("deepinfra/fp8/flex", 0.072, 0.44), ("deepinfra/fp8", 0.09, 0.55)))["checked"]
    with pytest.raises(run_rq1.PreflightError, match="không còn"):
        run_rq1.check_provider(QWEN, listing(("parasail/fp8", 0.14, 0.8)))
    with pytest.raises(run_rq1.PreflightError, match="Giá"):
        run_rq1.check_provider(QWEN, listing(("deepinfra/fp8", 0.2, 0.55)))


def test_overlay_check(tmp_path, monkeypatch):
    monkeypatch.delenv("TAU2_DATA_DIR", raising=False)
    with pytest.raises(run_rq1.PreflightError):
        run_rq1.check_overlay()
    f = tmp_path / "tau2" / "domains" / "retail" / "vi" / "db.json"
    f.parent.mkdir(parents=True)
    f.write_text("{}")
    man = {"version": "vietnamize-1", "seed": 300,
           "out": {"retail": {"db.json": hashlib.sha256(f.read_bytes()).hexdigest()}}}
    (tmp_path / "nckh_vietnamize_manifest.json").write_text(json.dumps(man))
    monkeypatch.setenv("TAU2_DATA_DIR", str(tmp_path))
    assert run_rq1.check_overlay()["seed"] == 300
    f.write_text("{ }")
    with pytest.raises(run_rq1.PreflightError, match="sha256"):
        run_rq1.check_overlay()


# ---- chạy mock từ đầu tới cuối ----
def test_end_to_end_manifest_and_interface(finished):
    out, m = finished
    assert m["status"] == "complete" and m["n_sessions_ok"] == 2 * 2 * 2
    lock = m["locked"]
    assert lock["seatau_commit"].startswith("312f3e6") and lock["litellm_version"] and lock["name_lookup"]["mode"] == "fold"
    assert (lock["user"]["provider"], lock["user"]["quantization"]) == ("deepinfra", "fp8")
    assert (m["temperature"], m["top_p"], lock["base_seed"]) == (0.0, 1.0, 300)
    assert len(set(m["seeds_by_trial"].values())) == 2
    assert m["usage"]["user"]["calls"] == 8 and m["usage"]["agent"]["calls"] == 0  # user mock dừng ngay lượt đầu
    runs, turns = load_sim_runs(out), load_sim_turns(out)
    assert len(runs) == 8 and all(r["is_mock"] and r["provider"] == "mock" and r["reward"] is None for r in runs)
    assert {(r["domain"], r["typing_condition"], r["trial"]) for r in runs} == {
        (d, c, k) for d in ("retail", "airline") for c in ("co_dau", "khong_dau") for k in (0, 1)}
    assert all(r["mean_diacritic_ratio"] == 0.0 for r in runs if r["typing_condition"] == "khong_dau")
    assert {t["run_id"] for t in turns} == {r["run_id"] for r in runs}


def test_resume_skips_done_and_refuses_other_config(finished):
    out, m = finished
    again = go(out)
    assert again["spent_usd"] == m["spent_usd"] and again["n_sessions_ok"] == 8
    other = {**QWEN, "provider": "parasail"}
    with pytest.raises(run_rq1.PreflightError, match="Không trộn"):
        go(out, model=other)


def test_scoring_with_stub_judge_fills_reward(finished):
    out, _ = finished
    r = subprocess.run([sys.executable, "-X", "utf8", str(REPO_ROOT / "sim" / "score_rq1.py"), str(out), "--judge-llm", "stub"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    runs = load_sim_runs(out)
    assert all(x["reward"] in (0.0, 1.0) and x["db_reward"] is not None for x in runs)
    assert (out / "scores.csv").read_text(encoding="utf-8").count("\n") == 9
