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
VI_AIR = Path("tau2/domains/airline/vi")


def _load(root, vi=VI):
    db = json.loads((root / vi / "db.json").read_text(encoding="utf-8"))
    raw = json.loads((root / vi / "tasks.json").read_text(encoding="utf-8"))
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
    assert not (ids & set(man["scenario_leftovers"]["retail"])), man["scenario_leftovers"]
    assert man["scenario_leftovers"] == {"retail": {}, "airline": {}}  # cả 114 + 50 task đều sạch tên/địa chỉ


def test_deterministic(overlay, tmp_path):
    out, man = overlay
    man2 = build_overlay(DATA_DIR, tmp_path / "ov2", seed=300)
    assert man2["out"] == man["out"]


def test_source_data_untouched(overlay):
    """Overlay KHÔNG được ghi vào data gốc của SEATauBench (qua symlink)."""
    out, man = overlay
    for d in ("retail", "airline"):
        vi = DATA_DIR / "tau2/domains" / d / "vi"
        from vietnamize import sha
        assert sha(vi / "db.json") == man["src"][d]["db.json"] != man["out"][d]["db.json"]
        assert not (out / "tau2/domains" / d / "vi").is_symlink()


def test_airline_ids_consistent(overlay):
    out, _ = overlay
    (db0, t0), (db1, t1) = _load(DATA_DIR, VI_AIR), _load(out, VI_AIR)
    assert db1["flights"] == db0["flights"] and set(db1["reservations"]) == set(db0["reservations"])
    for uid, u in db1["users"].items():
        assert u["user_id"] == uid and all(db1["reservations"][r]["user_id"] == uid for r in u["reservations"])
        assert u["address"] == db0["users"][[k for k in db0["users"] if k.endswith(uid[-5:]) and
                                              db0["users"][k]["dob"] == u["dob"]][0]]["address"]
    for rid, r in db0["reservations"].items():
        n = db1["reservations"][rid]
        assert len(n["passengers"]) == len(r["passengers"])
        assert [p["dob"] for p in n["passengers"]] == [p["dob"] for p in r["passengers"]]
    for t in t1:
        for a in t["evaluation_criteria"]["actions"] or []:
            if "user_id" in a["arguments"]:
                assert a["arguments"]["user_id"] in db1["users"], (t["id"], a)
    s = json.dumps([t["user_scenario"] for t in t1], ensure_ascii=False)
    assert "Philadelphia" in s and "LaGuardia" in s  # thành phố sân bay giữ nguyên


def test_gold_still_passes_on_overlay(overlay):
    """Bằng chứng ID nhất quán đầu-cuối: evaluator gốc replay gold trajectory trên DB Việt hóa -> 114/114, 50/50."""
    out, _ = overlay
    rep = out / "gold.json"
    env = dict(os.environ, TAU2_DATA_DIR=str(out))
    subprocess.run([sys.executable, str(REPO / "viet_gym/verify_gold.py"), "--out", str(rep)],
                   env=env, check=True, capture_output=True)
    doms = json.loads(rep.read_text())["domains"]
    assert doms["retail"]["gold_pass"] == doms["retail"]["n_tasks"] == 114, doms["retail"]["gold_fail"]
    assert doms["airline"]["gold_pass"] == doms["airline"]["n_tasks"] == 50, doms["airline"]["gold_fail"]


def _lookup(out, cases, mode):
    code = (
        "import sys,json; sys.path.insert(0, %r)\n"
        "from loguru import logger; logger.remove()\n"
        "from scoring import _vi_environment\n"
        "from tau2.data_model.message import ToolCall\n"
        "env=_vi_environment('retail','vi')\n"
        "res=[]\n"
        "for f,l in %r:\n"
        "    r=env.get_response(ToolCall(id='x',name='find_user_id_by_name_zip',"
        "arguments={'first_name':f,'last_name':l,'zip':'80280'}))\n"
        "    res.append(None if r.error else r.content)\n"
        "tool=env.get_tools()\n"
        "t=[x for x in tool if x.name=='find_user_id_by_name_zip'][0]\n"
        "print(json.dumps({'res':res,'schema':t.openai_schema}, ensure_ascii=False))\n"
    ) % (str(REPO / "viet_gym"), cases)
    env = dict(os.environ, TAU2_DATA_DIR=str(out), NCKH_NAME_LOOKUP=mode)
    return json.loads(subprocess.run([sys.executable, "-c", code], env=env, check=True, capture_output=True,
                                     text=True).stdout.strip().splitlines()[-1])


def _lookup_cases(man):
    mp = man["mapping"]["retail"]
    first, last = mp["first_name"]["Ethan"], mp["last_name"]["Garcia"]  # user gốc ethan_garcia_1261, zip 80280
    from vietnamize import slug
    first_ascii = " ".join(slug(w).capitalize() for w in first.split())
    return [(first, last), (first.lower(), last.lower()), (first_ascii, slug(last).capitalize()),
            ("  " + first_ascii.upper() + " ", slug(last)), (first.split()[-1], last)]


def test_lookup_fold_finds_unaccented_names(overlay):
    """QD4 (chốt 2026-12-16, phương án B): tra cứu tên KHÔNG phân biệt dấu (NCKH_NAME_LOOKUP=fold, mặc định).
    Tên gõ không dấu / chữ hoa / thừa khoảng trắng vẫn tìm thấy đúng user; tách sai họ-tên (chỉ lấy tên cuối) vẫn
    KHÔNG tìm thấy (đó là lỗi hiểu tên của agent, như nhau ở hai điều kiện kiểu gõ). Schema tool agent thấy không đổi."""
    out, man = overlay
    cases = _lookup_cases(man)
    fold = _lookup(out, cases, "fold")
    exact = _lookup(out, cases, "exact")
    uid = fold["res"][0]
    assert uid and uid.endswith("_1261"), fold["res"]
    assert fold["res"] == [uid, uid, uid, uid, None], (cases, fold["res"])
    # chế độ exact = hành vi gốc của SEATauBench (ablation): bỏ dấu thì không thấy
    assert exact["res"] == [uid, uid, None, None, None], (cases, exact["res"])
    assert fold["schema"] == exact["schema"]


def test_lookup_fold_has_no_collisions(overlay):
    """Bỏ dấu không được làm 2 user trùng (first, last, zip): nếu trùng, tool trả 'User not found' thay vì đoán."""
    out, _ = overlay
    sys.path.insert(0, str(REPO / "viet_gym"))
    import name_lookup
    db = json.loads((out / "tau2/domains/retail/vi/db.json").read_text(encoding="utf-8"))
    assert name_lookup.collisions(db["users"]) == []
    assert name_lookup.fold("  Trần  Văn Hùng ") == "tran van hung" == name_lookup.fold("TRAN van HUNG")
    assert name_lookup.fold("Đặng Thị Ánh") == "dang thi anh"
