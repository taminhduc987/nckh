"""Test Việt hóa: ID nhất quán, tất định, không sót tên/địa chỉ tiếng Anh, gold trajectory vẫn đạt 114/114.
Chạy từ repo SEATauBench: python -m pytest <repo>/scripts/vietnamize/test_vietnamize.py -q   (~2 phút, không gọi API)
"""
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from vietnamize import ADDR_KEYS, build_overlay  # noqa: E402

from tau2.utils.utils import DATA_DIR  # noqa: E402

VI = Path("tau2/domains/retail/vi")


def _load(root):
    db = json.loads((root / VI / "db.json").read_text(encoding="utf-8"))
    raw = json.loads((root / VI / "tasks.json").read_text(encoding="utf-8"))
    return db, raw["tasks"] if isinstance(raw, dict) else raw


@pytest.fixture(scope="module")
def overlay(tmp_path_factory):
    out = tmp_path_factory.mktemp("ov")
    man = build_overlay(DATA_DIR, out, seed=300)
    return out, man


def test_ids_consistent(overlay):
    out, _ = overlay
    (db0, t0), (db1, t1) = _load(DATA_DIR), _load(out)
    assert len(db1["users"]) == len(db0["users"]) and set(db1["orders"]) == set(db0["orders"])
    assert db1["products"] == db0["products"]
    for uid, u in db1["users"].items():
        assert u["user_id"] == uid
        assert all(o in db1["orders"] and db1["orders"][o]["user_id"] == uid for o in u["orders"])
    assert all(o["user_id"] in db1["users"] for o in db1["orders"].values())
    keys = Counter((u["name"]["first_name"].lower(), u["name"]["last_name"].lower(), u["address"]["zip"])
                   for u in db1["users"].values())
    keys0 = Counter((u["name"]["first_name"].lower(), u["name"]["last_name"].lower(), u["address"]["zip"])
                    for u in db0["users"].values())
    assert sorted(keys.values()) == sorted(keys0.values())  # tra cứu tên+zip mơ hồ y như bản gốc, không hơn
    assert len({u["email"] for u in db1["users"].values()}) == len(db1["users"])
    # phần không phải tên/địa chỉ giữ nguyên
    for oid, o in db0["orders"].items():
        n = db1["orders"][oid]
        assert {k: v for k, v in n.items() if k not in ("user_id", "address")} == \
               {k: v for k, v in o.items() if k not in ("user_id", "address")}
        assert n["address"]["zip"] == o["address"]["zip"] and n["address"]["country"] == "Việt Nam"
    # tham số action trỏ tới user/đơn tồn tại
    for t in t1:
        for a in t["evaluation_criteria"]["actions"] or []:
            if "user_id" in a["arguments"]:
                assert a["arguments"]["user_id"] in db1["users"], (t["id"], a)
            if ADDR_KEYS <= set(a["arguments"]):
                assert a["arguments"]["country"] == "Việt Nam"
    assert [t["id"] for t in t1] == [t["id"] for t in t0]


def test_no_english_leftovers_in_plan_tasks(overlay):
    out, man = overlay
    plan = json.loads((REPO / "app/task_plan.json").read_text(encoding="utf-8"))
    ids = {t["task_id"] for t in plan["tasks"] + [plan["practice"]] if t["domain"] == "retail"}
    assert not (ids & set(man["scenario_leftovers"])), man["scenario_leftovers"]
    assert man["scenario_leftovers"] == {}  # hiện tại cả 114 task đều sạch


def test_deterministic(overlay, tmp_path):
    out, man = overlay
    man2 = build_overlay(DATA_DIR, tmp_path / "ov2", seed=300)
    assert man2["out"] == man["out"]


def test_gold_still_passes_on_overlay(overlay):
    """Bằng chứng ID nhất quán đầu-cuối: evaluator gốc replay gold trajectory trên DB Việt hóa -> 114/114."""
    out, _ = overlay
    rep = out / "gold.json"
    env = dict(os.environ, TAU2_DATA_DIR=str(out))
    subprocess.run([sys.executable, str(REPO / "viet_gym/verify_gold.py"), "--domains", "retail", "--out", str(rep)],
                   env=env, check=True, capture_output=True)
    r = json.loads(rep.read_text())["domains"]["retail"]
    assert r["gold_pass"] == r["n_tasks"] == 114, r["gold_fail"]
