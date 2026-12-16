"""Test web end-to-end, không gọi API thật (litellm mock_response).
Chạy từ thư mục repo SEATauBench: python -m pytest <web/app/tests> -q
Chạy trên Postgres thật: NCKH_TEST_DATABASE_URL=postgresql://... (CÁC BẢNG SẼ BỊ XÓA).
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
os.environ.pop("DATABASE_URL", None)
if os.environ.get("NCKH_TEST_DATABASE_URL"):  # DB test riêng: xóa sạch trước khi chạy
    import psycopg
    with psycopg.connect(os.environ["NCKH_TEST_DATABASE_URL"], autocommit=True) as _c:
        for _t in ("run_config", "participants", "sessions", "turns", "post_task", "runs", "scores", "withdrawn_sessions"):
            _c.execute(f"DROP TABLE IF EXISTS {_t}")
    os.environ["NCKH_DATABASE_URL"] = os.environ["NCKH_TEST_DATABASE_URL"]
else:
    os.environ.pop("NCKH_DATABASE_URL", None)
sys.path.insert(0, str(APP))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from assignment import assign  # noqa: E402
from textstats import diacritic_ratio, find_pii, sanitize_user_text  # noqa: E402

A = {"x-admin-token": "test-admin"}

# Thứ tự cột CSV export đã cam kết trong docs/data_contract.md. Đổi ở đây = đổi hợp đồng (phải tăng
# EXPORT_SCHEMA_VERSION và báo người dùng pipeline analysis/).
EXPORT_COLUMNS = {
    "participants": ["pid", "consent_version", "consent_iso", "finished",
                     "age_band", "region", "device", "ime", "habit", "shop_freq", "share_public"],  # 1.2
    "sessions": ["id", "participant", "config_hash", "domain", "task_id", "position", "is_practice",
                 "typing_condition", "started_at", "ended_at", "end_reason", "n_user_turns", "reward",
                 "agent_cost", "prompt_tokens", "completion_tokens", "agent_llm", "error",
                 "started_iso", "ended_iso", "llm_retries"],
    "turns": ["session_id", "turn", "sent_at", "n_chars", "diacritic_ratio", "compose_ms", "n_deletes",
              "n_paste_blocked", "agent_latency_ms", "agent_cost", "sent_iso", "llm_retries"],
    "post_task": ["session_id", "solved", "satisfaction", "scenario_clear", "followed_typing", "comment",
                  "created_iso"],
    "scores": ["session_id", "scored_at", "scorer_version", "eval_type", "judge_llm", "judge_args",
               "judge_calls", "judge_cost", "seatau_commit", "tau2_data_dir", "termination_reason",
               "reward", "reward_basis", "db_reward", "env_assertion_reward", "action_reward",
               "communicate_reward", "nl_reward", "n_nl_assertions", "n_nl_met", "language_correctness"],
    "withdrawn": ["session_id"],  # 1.2 (G2)
}


@pytest.fixture()
def client():
    return TestClient(main.app)


def _new_code(client):
    r = client.post("/admin/codes", data={"n": 1}, headers=A)
    assert r.status_code == 200
    return r.json()["codes"][0]


def _onboard(client, code, share=False):
    r = client.post("/login", data={"code": code}, follow_redirects=False)
    assert r.status_code == 303
    consent = {k: "on" for k in ["c_agree", "c_no_pii"] + (["c_share"] if share else [])}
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
    assert s["agent_llm"] == "gpt-4o-mini" and s["agent_cost"] is not None
    r = main.db.one("SELECT status, run_json FROM runs WHERE session_id=?", (practice,))
    assert r["status"] == "final"
    run = json.loads(r["run_json"])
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
    # eval 'all' như tau2 run; judge stub (mock_response) để không gọi API
    scored = score_runs.score(main.settings.DATABASE_URL, eval_type="all", judge_llm="stub")
    # agent giả không làm gì: task cần ghi DB phải 0; task kiểu "từ chối" (không có write action) có thể đạt 1
    assert len(scored) >= 3 and all(r in (0.0, 1.0) for _, r in scored) and any(r == 0.0 for _, r in scored)
    sc = main.db.all("SELECT * FROM scores")
    assert len(sc) == len(scored) and all(r["judge_llm"] == "stub" and r["eval_type"] == "all" for r in sc)
    assert all(r["db_reward"] in (0.0, 1.0) for r in sc)
    assert score_runs.score(main.settings.DATABASE_URL, judge_llm="stub") == []  # đã chấm thì bỏ qua
    z = zipfile.ZipFile(io.BytesIO(client.get("/admin/export", headers=A).content))
    names = z.namelist()
    assert "run_config.jsonl" in names and sum(n.startswith("runs/") for n in names) >= 3
    assert code not in z.read("participants.jsonl").decode() and code not in z.read("sessions.jsonl").decode()
    assert code not in z.read("sessions.csv").decode("utf-8-sig")
    assert "README.txt" in names and "turns.csv" in names and "post_task.csv" in names
    import csv as _csv
    parts = list(_csv.DictReader(io.StringIO(z.read("participants.csv").decode("utf-8-sig"))))
    assert parts and "region" in parts[0] and "pid" in parts[0]  # khảo sát được trải thành cột
    sess = list(_csv.DictReader(io.StringIO(z.read("sessions.csv").decode("utf-8-sig"))))
    assert {"typing_condition", "agent_cost", "prompt_tokens", "config_hash", "end_reason"} <= set(sess[0])
    for name, cols in EXPORT_COLUMNS.items():  # hợp đồng dữ liệu: docs/data_contract.md
        header = next(_csv.reader(io.StringIO(z.read(f"{name}.csv").decode("utf-8-sig"))))
        assert header == cols, (name, header)
    assert z.read("SCHEMA_VERSION").decode().strip() == "1.2"
    assert list(main.SURVEY_FIELDS) == EXPORT_COLUMNS["participants"][4:10]  # đổi khảo sát = đổi hợp đồng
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
    assert client.get("/admin", follow_redirects=False).status_code == 303  # chưa đăng nhập admin
    assert client.post("/admin/codes", data={"n": 1}).status_code == 403


def test_withdraw_deletes_data(client):
    code = _new_code(client)
    _onboard(client, code)
    sid = _do_task(client)
    assert main.db.one("SELECT 1 x FROM runs WHERE session_id=?", (sid,))
    import score_runs
    score_runs.score(main.settings.DATABASE_URL, eval_type="env")
    assert main.db.one("SELECT 1 x FROM scores WHERE session_id=?", (sid,))
    client.post("/withdraw")
    assert not main.db.one("SELECT 1 x FROM runs WHERE session_id=?", (sid,))
    assert not main.db.one("SELECT 1 x FROM scores WHERE session_id=?", (sid,))  # rút lui xóa cả điểm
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


def test_assignment_counterbalanced_real_plan():
    """Với task_plan thật (20 task, 4 task/người): mỗi task gặp CẢ HAI kiểu gõ, chênh lệch <= 1 sau mỗi bội
    số 10 người, và kiểu gõ cân bằng theo vị trí làm (không confound kiểu gõ x task / x thứ tự)."""
    tasks = json.loads((APP / "task_plan.json").read_text(encoding="utf-8"))["tasks"]
    assert len(tasks) % 2 == 0
    for n_people in (10, 20, 40, 80):
        plan = [assign(i, tasks, 4, "assigned") for i in range(n_people)]
        for p in plan:
            assert Counter(t["typing_condition"] for t in p) == {"co_dau": 2, "khong_dau": 2}
            assert len({(t["domain"], t["task_id"]) for t in p}) == 4
        cell = Counter(((t["domain"], t["task_id"]), t["typing_condition"]) for p in plan for t in p)
        for t in tasks:
            key = (t["domain"], t["task_id"])
            a, b = cell[(key, "co_dau")], cell[(key, "khong_dau")]
            assert a >= 1 and b >= 1 and abs(a - b) <= 1, (key, a, b, n_people)
        pos = Counter((j, t["typing_condition"]) for p in plan for j, t in enumerate(p))
        for j in range(4):
            assert pos[(j, "co_dau")] == pos[(j, "khong_dau")], (j, pos)  # ABBA/BAAB: cân bằng đúng


def test_textstats():
    assert diacritic_ratio("mình muốn đổi hàng") == 1.0
    assert diacritic_ratio("minh muon doi hang") == 0.0
    assert diacritic_ratio("123") is None
    assert find_pii("email a.b@gmail.com") == ["email"]
    assert find_pii("email yusuf@example.com", allowed_text="... yusuf@example.com ...") == []
    assert find_pii("đơn #W2378156, zip 19122") == []
    assert sanitize_user_text(" ###STOP### ") == "STOP"


def test_partial_run_and_lost_session(client):
    """Mỗi lượt lưu bản partial; phiên dở khi process chết -> lost_session, vẫn giữ partial."""
    code = _new_code(client)
    _onboard(client, code)
    sid = client.get("/flow", follow_redirects=False).headers["location"].split("/")[-1]
    client.get(f"/task/{sid}")
    assert client.post(f"/api/task/{sid}/message", json={"text": "xin chao"}).status_code == 200
    r = main.db.one("SELECT status, run_json FROM runs WHERE session_id=?", (sid,))
    assert r["status"] == "partial"
    msgs = json.loads(r["run_json"])["messages"]
    assert any(m["role"] == "user" and m["content"] == "xin chao" for m in msgs)
    main.envs.drop(sid)  # giả lập server restart (env trong RAM mất)
    client.get(f"/task/{sid}", follow_redirects=False)
    s = main.db.one("SELECT end_reason FROM sessions WHERE id=?", (sid,))
    assert s["end_reason"] == "lost_session"
    assert main.db.one("SELECT status FROM runs WHERE session_id=?", (sid,))["status"] == "partial"


def test_admin_ui_codes_paid_budget(client):
    assert client.post("/admin/login", data={"token": "sai"}).status_code == 200
    r = client.post("/admin/login", data={"token": "test-admin"}, follow_redirects=False)
    assert r.status_code == 303 and main.ADMIN_COOKIE in r.cookies
    r = client.post("/admin/codes", data={"n": 2}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/admin/codes?new=")
    new = r.headers["location"].split("=")[1].split(",")
    page = client.get("/admin/codes").text
    assert all(c in page for c in new)
    assert "Chi phí agent" in client.get("/admin").text
    assert new[0] in client.get("/admin/codes.csv").text
    assert client.get("/healthz").json()["ok"]
    # đánh dấu đã trả
    client.post(f"/admin/paid/{new[0]}")
    assert main.db.one("SELECT paid_at FROM participants WHERE code=?", (new[0],))["paid_at"]
    # trần chi phí: vượt trần thì không mở phiên mới
    old = main.settings.BUDGET_USD
    main.settings.BUDGET_USD = 1e-9
    main.db.exec("UPDATE sessions SET agent_cost=1 WHERE id=(SELECT MIN(id) FROM sessions)")
    try:
        c2 = TestClient(main.app)
        _onboard(c2, new[1])
        loc = c2.get("/flow", follow_redirects=False).headers["location"]
        assert "Tạm dừng" in c2.get(loc).text
    finally:
        main.settings.BUDGET_USD = old


def test_llm_429_is_retried_not_session_ending(client, monkeypatch):
    """Upstream 429 ở lượt đầu (sự cố pilot 2A371423): phiên KHÔNG kết thúc, số lần retry vào turns/sessions/export."""
    import litellm
    import llm_retry
    import tau2.agent.llm_agent as agent_mod

    monkeypatch.setattr(llm_retry, "_sleep", lambda s: None)
    llm_retry.install()
    inner = agent_mod.generate.__wrapped__
    fails = {"n": 0}

    def flaky(*a, **k):
        if fails["n"] > 0:
            fails["n"] -= 1
            raise litellm.RateLimitError("upstream 429", llm_provider="openrouter", model="m")
        return inner(*a, **k)

    monkeypatch.setattr(agent_mod, "generate", llm_retry.with_retry(flaky))
    _onboard(client, _new_code(client))
    loc = client.get("/flow", follow_redirects=False).headers["location"]
    sid = loc.split("/")[-1]
    client.get(loc)
    fails["n"] = 2  # hai lần 429 liên tiếp ở lượt người dùng đầu tiên
    r = client.post(f"/api/task/{sid}/message", json={"text": "chao shop"})
    assert r.status_code == 200, r.text
    assert r.json() == {"agent_messages": ["Dạ em kiểm tra giúp anh/chị ạ."], "done": False}
    fails["n"] = 1
    r = client.post(f"/api/task/{sid}/message", json={"text": "minh muon doi hang"})
    assert r.status_code == 200 and not r.json()["done"]
    t = main.db.all("SELECT turn, llm_retries FROM turns WHERE session_id=? ORDER BY turn", (sid,))
    assert [(x["turn"], x["llm_retries"]) for x in t] == [(1, 2), (2, 1)]
    assert client.post(f"/api/task/{sid}/end").json()["done"]
    s = main.db.one("SELECT end_reason, llm_retries, error FROM sessions WHERE id=?", (sid,))
    assert s["end_reason"] == "user_end" and s["llm_retries"] == 3 and not s["error"]
    run = json.loads(main.db.one("SELECT run_json FROM runs WHERE session_id=?", (sid,))["run_json"])
    assert sum((m.get("usage") or {}).get("nckh_llm_retries", 0) for m in run["messages"]) == 3


# ---------------- DMP G1, G2, G4 + consent v1.0 (docs/ethics) ----------------
def _finish_task_to_post(client):
    sid = _do_task(client)
    assert client.get("/flow", follow_redirects=False).headers["location"] == f"/post/{sid}"
    return sid


def test_post_comment_pii_blocked(client):
    """G1: ô góp ý sau task qua find_pii; có PII thì không lưu, giữ lại câu trả lời để sửa."""
    code = _new_code(client)
    _onboard(client, code)
    _do_task(client)  # practice
    sid = _finish_task_to_post(client)
    ans = {k: v[1] for k, v in main.POST_FIELDS.items()}
    r = client.post(f"/post/{sid}", data={**ans, "comment": "goi minh qua 0912345678 nhe"}, follow_redirects=False)
    assert r.status_code == 200 and "thông tin cá nhân" in r.text
    assert "0912345678" in r.text  # giữ nguyên để người dùng tự xóa
    assert f'value="{ans["solved"]}" required checked' in r.text  # không bắt chọn lại
    assert not main.db.one("SELECT 1 x FROM post_task WHERE session_id=?", (sid,))
    r = client.post(f"/post/{sid}", data={**ans, "comment": "  tro ly tra loi cham  "}, follow_redirects=False)
    assert r.status_code == 303
    saved = json.loads(main.db.one("SELECT answers_json FROM post_task WHERE session_id=?", (sid,))["answers_json"])
    assert saved["comment"] == "tro ly tra loi cham" and saved["solved"] == ans["solved"]


def test_withdraw_tombstone_and_export(client):
    """G2: rút lui để lại session_id (không gì khác) và xuất withdrawn.csv để xóa bản export cũ."""
    code = _new_code(client)
    _onboard(client, code, share=True)
    assert main.db.one("SELECT share_public FROM participants WHERE code=?", (code,))["share_public"] == 1
    sid = _do_task(client)
    sids = {r["id"] for r in main.db.all("SELECT id FROM sessions WHERE participant=?", (code,))}
    old = zipfile.ZipFile(io.BytesIO(client.get("/admin/export", headers=A).content))
    assert sid in old.read("sessions.csv").decode("utf-8-sig")  # bản export cũ có phiên này
    client.post("/withdraw")
    tomb = {r["session_id"] for r in main.db.all("SELECT * FROM withdrawn_sessions")}
    assert sids <= tomb
    cols = main.db._columns("withdrawn_sessions")
    assert cols == {"session_id"}  # không mã tham gia, không thời điểm -> không nối về người thật
    z = zipfile.ZipFile(io.BytesIO(client.get("/admin/export", headers=A).content))
    import csv as _csv
    w = {r["session_id"] for r in _csv.DictReader(io.StringIO(z.read("withdrawn.csv").decode("utf-8-sig")))}
    assert sids <= w
    assert sid not in z.read("sessions.csv").decode("utf-8-sig") and code not in z.read("withdrawn.jsonl").decode()
    main.delete_participant(code)  # rút lại lần nữa (admin) không lỗi, không nhân đôi
    assert main.db.one("SELECT COUNT(*) c FROM withdrawn_sessions WHERE session_id=?", (sid,))["c"] == 1


def test_share_public_optional(client):
    code = _new_code(client)
    _onboard(client, code)  # không tick ô tùy chọn vẫn tham gia được
    assert main.db.one("SELECT share_public FROM participants WHERE code=?", (code,))["share_public"] == 0
    z = zipfile.ZipFile(io.BytesIO(client.get("/admin/export", headers=A).content))
    import csv as _csv
    rows = list(_csv.DictReader(io.StringIO(z.read("participants.csv").decode("utf-8-sig"))))
    assert {r["share_public"] for r in rows} <= {"0", "1", ""} and "0" in {r["share_public"] for r in rows}


def test_consent_v1_pages(client):
    code = _new_code(client)
    client.post("/login", data={"code": code})
    page = client.get("/consent").text
    assert "Đọc phiếu đầy đủ" in page and 'href="/consent/full"' in page and 'name="c_share"' in page
    assert "Không thu tên, email, SĐT, IP" not in page  # lời hứa tuyệt đối cũ đã bỏ
    assert "nhật ký kỹ thuật tạm thời (gồm IP)" in page
    assert page.count("<dt>") == 5  # tóm tắt 5 dòng (consent_v1.0.md mục 3)
    full = TestClient(main.app).get("/consent/full")  # đọc được cả khi chưa có mã
    assert full.status_code == 200 and "Tự nguyện và rút lui" in full.text and "ngày chốt dữ liệu" in full.text
    r = client.post("/consent", data={"c_agree": "on", "c_share": "on"}, follow_redirects=False)
    assert r.status_code == 200 and "Cần tick" in r.text  # ô tùy chọn không thay được ô bắt buộc


def test_no_ip_or_prompt_in_logs():
    """G4: Docker không ghi access log; log lỗi không chứa thông điệp (có thể là tin nhắn người tham gia)."""
    cmd = next(l for l in (APP.parent / "Dockerfile").read_text().splitlines() if l.startswith("CMD"))
    assert "--no-access-log" in cmd
    secret = "litellm error: messages=[{'role': 'user', 'text': 'sdt toi " + "0912" + "345678'}]"
    try:
        raise RuntimeError(secret)  # dựng chuỗi động: stack in dòng mã nguồn, không in giá trị
    except RuntimeError as e:
        out = []
        hid = main.logger.add(out.append, level="ERROR")  # app dùng loguru
        try:
            main._log_exc("step failed", e)
        finally:
            main.logger.remove(hid)
    text = "".join(out)
    assert "RuntimeError" in text and "step failed" in text
    assert "0912345678" not in text and "'role'" not in text
