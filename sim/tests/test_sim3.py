"""Test RQ6 trên DỮ LIỆU GIẢ: chia theo người, chống rò test, đo thu hẹp kèm CI. Không gọi API."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from sim.improved import __main__ as cli, arms, data, gap  # noqa: E402
from sim.improved.fake_data import make_export, make_sim  # noqa: E402

BASE = {"co_dau": "vi_user_co_dau", "khong_dau": "vi_user_khong_dau"}
LEN = {c: arms.variant("len", c) for c in data.CONDITIONS}


@pytest.fixture
def world(tmp_path):
    e = make_export(tmp_path / "export")
    split = tmp_path / "split.json"
    data.make_split(e, split, seed=1)
    return e, split, tmp_path


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["rq6", *map(str, argv)])
    return cli.main()


def people(sessions):
    return {s.pid for s in sessions}


# ---- chia theo người, chống rò ----
def test_split_by_person(world):
    e, split, tmp = world
    s = data.read_json(split)
    train, test = data._load(e, s, "train"), data._load(e, s, "test")
    assert not people(train) & people(test) and len(people(train)) == len(people(test)) == 20
    assert all(x.typing_condition != "tu_nhien" for x in train + test)
    with pytest.raises(data.LeakageError, match="không ghi đè"):
        data.make_split(e, split, seed=2)
    assert data.make_split(e, tmp / "again.json", seed=1)["test"] == s["test"]


def test_split_survives_new_pid_salt(world):
    e, split, tmp = world
    for name, col in (("participants", "pid"), ("sessions", "participant")):
        with (e / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        with (e / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows({**r, col: "z" + r[col][::-1]} for r in rows)
    assert data.make_split(e, tmp / "again.json", seed=1)["test"] == data.read_json(split)["test"]


def test_train_never_reads_test_messages(world):
    e, split, tmp = world
    for sid in data.read_json(split)["test"]:
        (e / "runs" / f"{sid}.json").unlink()
    arms.fit(e, split, tmp / "fit")  # vẫn chạy được: không mở file test nào


def test_test_set_is_locked(world):
    e, split, tmp = world
    arms.fit(e, split, tmp / "fit")
    with pytest.raises(data.LeakageError, match="chưa đóng băng"):
        data.open_test(e, split, tmp / "fit" / "fit.json")
    with pytest.raises(data.LeakageError, match="train"):
        arms.freeze(tmp / "fit", "len", {"side": "test"})
    arms.freeze(tmp / "fit", "len", {"side": "train"})
    assert data.open_test(e, split, tmp / "fit" / "frozen.json")
    assert data.open_test(e, split, tmp / "fit" / "frozen.json")  # cùng cấu hình thì chạy lại được
    arms.fit(e, split, tmp / "fit2")
    arms.freeze(tmp / "fit2", "all", {"side": "train"})
    with pytest.raises(data.LeakageError, match="cấu hình khác"):
        data.open_test(e, split, tmp / "fit2" / "frozen.json")
    f = tmp / "fit" / "frozen.json"
    f.write_text(f.read_text(encoding="utf-8").replace('"arm": "len"', '"arm": "all"'), encoding="utf-8")
    with pytest.raises(data.LeakageError, match="bị sửa"):
        data.open_test(e, split, f)


def test_withdrawal_after_fit_blocks_test(world):
    e, split, tmp = world
    arms.fit(e, split, tmp / "fit")
    arms.freeze(tmp / "fit", "len", {"side": "train"})
    gone = data.read_json(split)["train"][0]
    (e / "withdrawn.csv").write_text(f"session_id\n{gone}\n", encoding="utf-8-sig")
    with pytest.raises(data.LeakageError, match="fit lại"):
        data.open_test(e, split, tmp / "fit" / "frozen.json")


# ---- cải tiến chỉ học từ train ----
def test_length_target_reaches_prompt(world):
    e, split, tmp = world
    fitted = arms.fit(e, split, tmp / "fit")
    cfg = arms.build_config("len", "co_dau", fitted)
    assert cfg.length_config.soft_max_tokens is None
    assert f"{cfg.length_config.p_short:.0%} lượt dài 5–14 từ" in cfg.build_persona_guidelines_block()


def test_real_run_gates(world):
    e, split, tmp = world
    arms.fit(e, split, tmp / "fit")
    with pytest.raises(data.LeakageError, match="giả"):
        arms.check_real_run("len", tmp / "fit")
    f = tmp / "fit" / "fit.json"
    f.write_text(f.read_text(encoding="utf-8").replace('"is_synthetic": true', '"is_synthetic": false'), encoding="utf-8")
    arms.check_real_run("len", tmp / "fit")
    with pytest.raises(data.LeakageError, match="PII"):
        arms.check_real_run("style", tmp / "fit")
    arms.confirm_pii_review(tmp / "fit")
    arms.check_real_run("style", tmp / "fit")


# ---- phép đo ----
def test_recovers_known_narrowing(world, monkeypatch):
    """Người giả ~6 từ/lượt, sim gốc 14, sim cải tiến 7: gap phải giảm khoảng 7 từ, CI trên 0."""
    e, split, tmp = world
    base = make_sim(tmp / "base", mean_words=14, variants=BASE)
    better = make_sim(tmp / "len", mean_words=7, variants=LEN, seed=2)
    assert run_cli(monkeypatch, "fit", "--export", e, "--split", split, "--fit", tmp / "fit") == 0
    common = ("--export", e, "--split", split, "--base", base, "--improved", better)
    assert run_cli(monkeypatch, "test-gap", *common, "--fit", tmp / "fit", "--out", tmp / "no.json") == 2
    assert not (tmp / "test_access.jsonl").exists()
    assert run_cli(monkeypatch, "train-gap", *common, "--out", tmp / "train.json") == 0
    assert run_cli(monkeypatch, "freeze", "--fit", tmp / "fit", "--arm", "len", "--selection", tmp / "train.json") == 0
    assert run_cli(monkeypatch, "test-gap", *common, "--fit", tmp / "fit", "--out", tmp / "test.json") == 0
    rep = data.read_json(tmp / "test.json")
    r = rep["metrics"]["words_per_turn"]["all"]
    assert rep["is_synthetic"] and r["n_people"] == 20 and r["verdict"] == "thu hẹp"
    assert r["narrowing"] == pytest.approx(7, abs=1) and r["narrowing_ci95"][0] < r["narrowing"] < r["narrowing_ci95"][1]
    assert rep["metrics"]["reward"]["all"]["verdict"] != "thu hẹp"  # hai sim giả có cùng tỉ lệ thành công
    assert "DỮ LIỆU GIẢ" in gap.to_markdown(rep)


def test_ci_does_not_invent_improvement():
    """Hai bản sim cùng phân phối: báo 'thu hẹp' hoặc 'nới rộng' không được quá thường xuyên."""
    rng, wrong, n = np.random.default_rng(0), 0, 200
    cells = [("retail", str(i), "co_dau") for i in range(8)]
    for k in range(n):
        level = rng.normal(6, 1, 20)
        human = [(f"p{p}", cells[(p + j) % 8], {"x": level[p] + rng.normal(0, 1)}) for p in range(20) for j in range(4)]
        sims = [[(f"s{c}{t}", c, {"x": rng.normal(9, 1)}) for c in cells for t in range(4)] for _ in range(2)]
        wrong += gap.narrowing(human, *sims, "x", n_boot=300, seed=k)["verdict"] != "chưa kết luận được"
    print(f"sai: {wrong}/{n}")
    assert wrong / n <= 0.12


def test_refuses_unfair_comparisons(world):
    e, split, tmp = world
    train = data.load_train(e, split)
    base = make_sim(tmp / "base", mean_words=14, variants=BASE)
    other = make_sim(tmp / "len", mean_words=7, variants=LEN)
    f = other / "sim_runs.jsonl"
    good = f.read_text(encoding="utf-8")
    f.write_text(good.replace('"user_llm": ""', '"user_llm": "khac"'), encoding="utf-8")
    with pytest.raises(ValueError, match="user_llm"):
        gap.compare(e, train, base, other, side="train")
    f.write_text(good.replace('"is_mock": true', '"is_mock": false'), encoding="utf-8")
    with pytest.raises(ValueError, match="dữ liệu giả"):
        gap.compare(e, train, base, other, side="train")
    f.write_text(good, encoding="utf-8")
    s = other / "scores.csv"
    s.write_text(s.read_text(encoding="utf-8-sig").replace("stub", "judge-khac"), encoding="utf-8-sig")
    assert not gap.compare(e, train, base, other, side="train", n_boot=50)["reward_compared"]


# ---- nối với runner ----
def test_arm_runs_through_tau2_without_same_task_examples(world):
    pytest.importorskip("tau2")
    from sim import run_rq1
    from sim.improved.arms import _CURRENT_TASK
    from sim.interface import load_sim_runs
    from tau2.registry import registry
    e, split, tmp = world
    arms.fit(e, split, tmp / "fit")
    cfg = run_rq1.load_config()
    m = run_rq1.execute(cfg, cfg["user_models"][0], run_rq1.pick_agent(cfg, None), [("retail", "7")], out=tmp / "run", trials=1,
                        cap=1.0, mock=True, concurrency=1, allow_partial=False, provider_info={}, rq6=("style", tmp / "fit"))
    assert m["status"] == "complete" and m["locked"]["rq6"]["arm"] == "style"
    assert {r["sim_variant"] for r in load_sim_runs(tmp / "run")} == {arms.variant("style", c) for c in data.CONDITIONS}
    User = registry.get_user_constructor(arms.variant("style", "khong_dau"))
    with pytest.raises(data.LeakageError, match="task hiện tại"):
        User("m")
    _CURRENT_TASK.set(("retail", "3"))
    try:
        user = User("m", instructions="x")
        assert '"duoc' in user.system_prompt
        picked = user.few_shot_pool.select_examples(current_domain="retail", current_task_id="3", typing_style="khong_dau", k=50)
        assert picked and all((x.domain, x.task_id) != ("retail", "3") for x in picked)
        assert {x.participant_id for x in picked} <= people(data.load_train(e, split))
    finally:
        _CURRENT_TASK.set(None)


def test_rq6_has_its_own_budget(world, monkeypatch, capsys):
    pytest.importorskip("tau2")
    from sim import run_rq1
    e, split, tmp = world
    arms.fit(e, split, tmp / "fit")
    monkeypatch.setattr(run_rq1, "execute", lambda *a, **k: pytest.fail("không được chạy"))
    monkeypatch.setattr(sys, "argv", ["run_rq1.py", "--model", "qwen3-235b-a22b-instruct-2507", "--agent",
                                      "anthropic/claude-haiku-5-5", "--rq6-arm", "len", "--rq6-fit", str(tmp / "fit"), "--yes"])
    assert run_rq1.main() == 2 and "RQ6" in capsys.readouterr().out
