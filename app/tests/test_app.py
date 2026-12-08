"""Test web end-to-end, không gọi API thật (litellm mock_response).
Chạy từ thư mục repo SEATauBench: python -m pytest <web/app/tests> -q
"""
import io
import json
import os
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
TMP = tempfile.mkdtemp()
os.environ.update({
    "NCKH_DATA_DIR": TMP,
    "NCKH_ADMIN_TOKEN": "test-admin",
    "NCKH_AGENT_LLM": "gpt-4o-mini",
    "NCKH_AGENT_LLM_ARGS": json.dumps({"temperature": 0.0, "mock_response": "Dạ em kiểm tra giúp anh/chị ạ."}),
    "NCKH_TASKS_PER_PARTICIPANT": "2",
})
sys.path.insert(0, str(APP))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from assignment import assign  # noqa: E402
from textstats import diacritic_ratio, find_pii, sanitize_user_text  # noqa: E402

A = {"x-admin-token": "test-admin"}


@pytest.fixture()
def client():
    return TestClient(main.app)


def _new_code(client):
    r = client.post("/admin/codes", data={"n": 1}, headers=A)
    assert r.status_code == 200
    return r.json()["codes"][0]


def _onboard(client, code):
    r = client.post("/login", data={"code": code}, follow_redirects=False)
    assert r.status_code == 303
    consent = {k: "on" for k in ["c_purpose", "c_data", "c_no_pii", "c_withdraw", "c_age", "c_third_party"]}
    assert client.post("/consent", data=consent, follow_redirects=False).status_code == 303
    survey = {k: v[0] for k, v in main.SURVEY_FIELDS.items()}
    assert client.post("/survey", data=survey, follow_redirects=False).status_code == 303


def _do_task(client, end_by_button=True):
    r = client.get("/flow", follow_redirects=False)
    loc = r.headers["location"]
    assert loc.startswith("/task/"), loc
    sid = loc.split("/")[-1]
    page = client.get(loc)
    assert page.status_code == 200
    assert "Kịch bản của bạn" in page.text
    assert main.envs.get(sid).transcript[0][0] == "agent"  # có lời chào
    r = client.post(f"/api/task/{sid}/message", json={"text": "chao shop, minh muon doi hang", "compose_ms": 1200,
                                                       "n_deletes": 2, "n_paste_blocked": 0})
    assert r.status_code == 200, r.text
    assert r.json()["agent_messages"] == ["Dạ em kiểm tra giúp anh/chị ạ."]
    # chuỗi giống tool call phải đi như text, không bị parse
    r = client.post(f"/api/task/{sid}/message", json={"text": 'get_order_details(order_id="#W1")'})
    assert r.status_code == 200, r.text
    if end_by_button:
        assert client.post(f"/api/task/{sid}/end").json()["done"]
    return sid


def test_full_flow_and_export(client):
    code = _new_code(client)
    assert client.get("/flow", follow_redirects=False).headers["location"] == "/"  # chưa login
    _onboard(client, code)
    practice = _do_task(client)
    s = main.db.one("SELECT * FROM sessions WHERE id=?", (practice,))
    assert s["is_practice"] == 1 and s["end_reason"] == "user_end" and s["run_path"]
    run = json.loads((main.RUNS_DIR / s["run_path"]).read_text())
    user_msgs = [m for m in run["messages"] if m["role"] == "user"]
    assert user_msgs[1]["content"].startswith("get_order_details") and not user_msgs[1].get("tool_calls")
    assert s["reward"] is None  # chấm offline

    for _ in range(2):
        sid = _do_task(client)
        loc = client.get("/flow", follow_redirects=False).headers["location"]
        assert loc == f"/post/{sid}"  # task chính phải trả lời khảo sát sau task
        ans = {k: v[0] for k, v in main.POST_FIELDS.items()}
        client.post(f"/post/{sid}", data=ans)
    assert client.get("/flow", follow_redirects=False).headers["location"] == "/done"
    done = client.get("/done").text
    assert main.payout_code(code) in done

    turns = main.db.all("SELECT * FROM turns WHERE session_id=?", (sid,))
    assert len(turns) == 2 and turns[0]["diacritic_ratio"] == 0.0 and turns[0]["n_deletes"] == 2

    import score_runs
    scored = score_runs.score(Path(TMP), eval_type="env")  # 'all' cần LLM judge thật
    assert len(scored) >= 3 and all(r == 0.0 for _, r in scored)  # agent giả không làm gì
    z = zipfile.ZipFile(io.BytesIO(client.get("/admin/export", headers=A).content))
    names = z.namelist()
    assert "run_config.jsonl" in names and sum(n.startswith("runs/") for n in names) >= 3
    assert code not in z.read("participants.jsonl").decode() and code not in z.read("sessions.jsonl").decode()
    cfg = json.loads(z.read("run_config.jsonl").decode().splitlines()[0])
    c = json.loads(cfg["config_json"])
    assert c["lang_id"] == "vi" and c["agent_llm"] == "gpt-4o-mini" and c["max_steps"] == 200


def test_guards(client):
    code = _new_code(client)
    _onboard(client, code)
    loc = client.get("/flow", follow_redirects=False).headers["location"]
    sid = loc.split("/")[-1]
    client.get(loc)
    r = client.post(f"/api/task/{sid}/message", json={"text": "sdt cua minh la 0912345678"})
    assert r.status_code == 422  # PII bị chặn
    r = client.post(f"/api/task/{sid}/message", json={"text": "###STOP###"})
    assert r.status_code == 200 and not r.json()["done"]  # token điều khiển bị gỡ, hội thoại không bị cắt
    assert client.post(f"/api/task/{sid}/message", json={"text": "######"}).status_code == 400
    other = _new_code(client)
    c2 = TestClient(main.app)
    c2.cookies.set(main.COOKIE, other)
    assert c2.post(f"/api/task/{sid}/message", json={"text": "hi"}).status_code == 409  # không phải phiên của mình
    assert client.get("/admin").status_code == 403


def test_withdraw_deletes_data(client):
    code = _new_code(client)
    _onboard(client, code)
    sid = _do_task(client)
    path = main.RUNS_DIR / main.db.one("SELECT run_path FROM sessions WHERE id=?", (sid,))["run_path"]
    assert path.exists()
    client.post("/withdraw")
    assert not path.exists()
    assert main.db.one("SELECT COUNT(*) c FROM sessions WHERE participant=?", (code,))["c"] == 0
    assert main.db.one("SELECT survey_json FROM participants WHERE code=?", (code,))["survey_json"] is None


def test_assignment_balanced():
    tasks = [{"domain": "retail", "task_id": str(i)} for i in range(6)]
    plan = [assign(i, tasks, 4, "assigned") for i in range(24)]
    per_task = Counter(t["task_id"] for p in plan for t in p)
    assert max(per_task.values()) - min(per_task.values()) <= 1
    for p in plan:  # mỗi người nửa có dấu nửa không dấu
        assert Counter(t["typing_condition"] for t in p) == {"co_dau": 2, "khong_dau": 2}
    per_cell = Counter((t["task_id"], t["typing_condition"]) for p in plan for t in p)
    assert all(v >= 6 for v in per_cell.values()), per_cell


def test_textstats():
    assert diacritic_ratio("mình muốn đổi hàng") == 1.0
    assert diacritic_ratio("minh muon doi hang") == 0.0
    assert diacritic_ratio("123") is None
    assert find_pii("email a.b@gmail.com") == ["email"]
    assert find_pii("email yusuf@example.com", allowed_text="... yusuf@example.com ...") == []
    assert find_pii("đơn #W2378156, zip 19122") == []
    assert sanitize_user_text(" ###STOP### ") == "STOP"
