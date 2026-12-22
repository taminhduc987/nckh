"""Web thu thập hội thoại người dùng Việt thật với tool agent SEATauBench.

Chạy local:  cd <SEATauBench> && SEATAU_DIR=$PWD NCKH_ADMIN_TOKEN=... \
             uvicorn main:app --app-dir <đường dẫn>/web/app --workers 1
(BẮT BUỘC 1 worker: env sống trong RAM của process.)
"""
import csv
import hashlib
import hmac
import io
import json
import secrets
import sys
import threading
import time
import traceback
import zipfile

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from loguru import logger
from pydantic import BaseModel, Field

import settings
from assignment import COND_DAU, COND_KHONG_DAU, assign
from db import DB, EXPORT_COLUMNS, EXPORT_SCHEMA_VERSION
from runtime import STOP_TOKEN, EnvManager, build_run_config, usage_totals
from textstats import diacritic_ratio, find_pii, sanitize_user_text

# tau2 log ở mức INFO in nguyên văn tin nhắn người tham gia ra log server -> chỉ giữ WARNING trở lên
logger.remove()
logger.add(sys.stderr, level=settings.LOG_LEVEL)

TASK_PLAN = json.loads(settings.TASK_PLAN.read_text(encoding="utf-8"))
db = DB(settings.DATABASE_URL)
CONFIG_HASH, CONFIG = build_run_config(TASK_PLAN)
db.save_config(CONFIG_HASH, CONFIG)
envs = EnvManager()
_codes_lock = threading.Lock()
# Env sống trong RAM: phiên đang dở lúc process trước tắt không thể tiếp tục -> đánh dấu ngay khi khởi động
# (bản 'partial' trong bảng runs vẫn được giữ để phân tích).
db.exec("UPDATE sessions SET ended_at=?, end_reason='lost_session' WHERE started_at IS NOT NULL AND ended_at IS NULL",
        (time.time(),))

app = FastAPI(title="NCKH - thu thập hội thoại", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=settings.APP_DIR / "static"), name="static")
tpl = Jinja2Templates(directory=settings.APP_DIR / "templates")
COOKIE = "nckh_code"

TYPING_TEXT = {
    COND_DAU: "Gõ có dấu",
    COND_KHONG_DAU: "Gõ không dấu · vd “minh muon doi hang”",
    "tu_nhien": "Nhắn như bạn vẫn nhắn với shop",
}
DOMAIN_TEXT = {"retail": "cửa hàng online", "airline": "hãng hàng không"}


# ---------------- helpers ----------------
def me(request: Request):
    code = request.cookies.get(COOKIE)
    if not code:
        return None
    p = db.one("SELECT * FROM participants WHERE code=?", (code,))
    return p if p and not p["withdrawn_at"] else None


def payout_code(code: str) -> str:
    """Mã nhận thù lao: HMAC của mã tham gia, KHÔNG lưu, admin tính lại để đối chiếu."""
    return hmac.new(settings.SESSION_SECRET.encode(), code.encode(), hashlib.sha256).hexdigest()[:8].upper()


def scenario_view(task) -> dict:
    ins = task.user_scenario.instructions
    if isinstance(ins, str):
        return {"Tình huống": ins}
    out = {}
    for key, label in (("reason_for_call", "Bạn cần"), ("known_info", "Bạn biết"),
                       ("unknown_info", "Bạn không biết"), ("task_instructions", "Tính cách")):
        v = (getattr(ins, key, None) or "").strip()
        if len(v.strip(" .")) >= 3:  # bỏ trường rỗng / chỉ có dấu chấm
            out[label] = v
    return out


def finalize(sid: str, end_reason: str, info: dict | None = None, reward: float | None = None):
    """Kết thúc phiên: lưu SimulationRun đầy đủ (cùng định dạng `tau2 run`) vào bảng runs."""
    live = envs.get(sid)
    run = live.env.simulation_run if live else None
    u = {"agent_cost": None, "prompt_tokens": None, "completion_tokens": None, "llm_retries": None}
    if run is not None:
        db.save_run(sid, "final", run.model_dump_json())
        u = usage_totals(run.messages)
    db.exec("UPDATE sessions SET ended_at=?, end_reason=?, reward=?, agent_cost=COALESCE(?, agent_cost), "
            "prompt_tokens=COALESCE(?, prompt_tokens), completion_tokens=COALESCE(?, completion_tokens), "
            "llm_retries=COALESCE(?, llm_retries), run_path=? WHERE id=? AND ended_at IS NULL",
            (time.time(), end_reason, reward, u["agent_cost"], u["prompt_tokens"], u["completion_tokens"],
             u["llm_retries"], "db:runs" if run is not None else None, sid))
    envs.drop(sid)


def save_partial(sid: str, live, obs_msgs):
    """Sau mỗi lượt: lưu lịch sử hiện có + chi phí, để không mất dữ liệu nếu server restart giữa chừng."""
    msgs = [m.model_dump(mode="json") for m in obs_msgs]
    db.save_run(sid, "partial", json.dumps({"partial": True, "messages": msgs}, ensure_ascii=False))
    u = usage_totals(obs_msgs)
    db.exec("UPDATE sessions SET agent_cost=?, prompt_tokens=?, completion_tokens=?, llm_retries=? WHERE id=?",
            (u["agent_cost"], u["prompt_tokens"], u["completion_tokens"], u["llm_retries"], sid))
    return u


def total_cost() -> float:
    return db.one("SELECT COALESCE(SUM(agent_cost), 0) c FROM sessions")["c"] or 0.0


def set_code_cookie(request: Request, resp, code: str):
    resp.set_cookie(COOKIE, code, httponly=True, samesite="lax", max_age=6 * 3600,
                    secure=request.url.scheme == "https")
    return resp


def next_session(code: str):
    return db.one("SELECT * FROM sessions WHERE participant=? AND ended_at IS NULL ORDER BY position", (code,))


def page(request, name, **ctx):
    ctx.setdefault("demo", settings.DEMO)
    return tpl.TemplateResponse(request, name, ctx)


# ---------------- participant flow ----------------
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return page(request, "login.html", error=None)


@app.post("/login")
def login(request: Request, code: str = Form(...)):
    code = code.strip().upper()
    p = db.one("SELECT * FROM participants WHERE code=?", (code,))
    if not p or p["withdrawn_at"]:
        return page(request, "login.html", error="Mã không hợp lệ.")
    return set_code_cookie(request, RedirectResponse("/flow", status_code=303), code)


def _create_participants(n: int) -> list[str]:
    with _codes_lock:  # idx phải liên tục, không trùng (quyết định task + kiểu gõ)
        return _create_participants_locked(n)


def _create_participants_locked(n: int) -> list[str]:
    mx = db.one("SELECT MAX(idx) m FROM participants")["m"]
    start = 0 if mx is None else mx + 1  # (không dùng `or -1`: idx 0 sẽ bị lặp)
    codes = []
    for i in range(start, start + n):
        code = secrets.token_hex(4).upper()
        while db.one("SELECT 1 x FROM participants WHERE code=?", (code,)):
            code = secrets.token_hex(4).upper()
        db.exec("INSERT INTO participants (code, idx, created_at) VALUES (?,?,?)", (code, i, time.time()))
        pr = TASK_PLAN["practice"]
        db.exec("INSERT INTO sessions (id, participant, config_hash, domain, task_id, position, is_practice, "
                "typing_condition) VALUES (?,?,?,?,?,?,?,?)",
                (secrets.token_hex(8), code, "", pr["domain"], str(pr["task_id"]), 0, 1, "tu_nhien"))
        for pos, t in enumerate(assign(i, TASK_PLAN["tasks"], settings.TASKS_PER_PARTICIPANT,
                                       settings.TYPING_MODE), start=1):
            db.exec("INSERT INTO sessions (id, participant, config_hash, domain, task_id, position, is_practice, "
                    "typing_condition) VALUES (?,?,?,?,?,?,?,?)",
                    (secrets.token_hex(8), code, "", t["domain"], str(t["task_id"]), pos, 0, t["typing_condition"]))
        codes.append(code)
    return codes


@app.post("/demo/start")
def demo_start(request: Request):
    """Chỉ có ở chế độ DEMO: tạo mã mới và đăng nhập luôn."""
    if not settings.DEMO:
        return HTMLResponse("Not found", status_code=404)
    code = _create_participants(1)[0]
    return set_code_cookie(request, RedirectResponse("/flow", status_code=303), code)


@app.get("/healthz")
def healthz():
    db.one("SELECT 1 x")
    return {"ok": True, "config": CONFIG_HASH, "live": envs.count()}


@app.get("/flow")
def flow(request: Request):
    p = me(request)
    if not p:
        return RedirectResponse("/", status_code=303)
    if not p["consent_at"]:
        return RedirectResponse("/consent", status_code=303)
    if not p["survey_json"]:
        return RedirectResponse("/survey", status_code=303)
    pending_post = db.one("""SELECT s.id FROM sessions s LEFT JOIN post_task q ON q.session_id=s.id
        WHERE s.participant=? AND s.ended_at IS NOT NULL AND s.is_practice=0 AND q.session_id IS NULL
        AND s.end_reason IN ('user_end','agent_end','max_steps') ORDER BY s.position""", (p["code"],))
    if pending_post:
        return RedirectResponse(f"/post/{pending_post['id']}", status_code=303)
    s = next_session(p["code"])
    if s:
        return RedirectResponse(f"/task/{s['id']}", status_code=303)
    if not p["finished_at"]:
        db.exec("UPDATE participants SET finished_at=? WHERE code=?", (time.time(), p["code"]))
    return RedirectResponse("/done", status_code=303)


@app.get("/consent", response_class=HTMLResponse)
def consent_get(request: Request):
    if not me(request):
        return RedirectResponse("/", status_code=303)
    return page(request, "consent.html", version=settings.CONSENT_VERSION, c=settings.CONSENT_FIELDS, error=None)


@app.get("/consent/full", response_class=HTMLResponse)
def consent_full(request: Request):
    """Phiếu đầy đủ (docs/ethics/consent_v1.0.md mục 2). Công khai, không cần mã: đọc được trước khi nhận mã."""
    return page(request, "consent_full.html", version=settings.CONSENT_VERSION, c=settings.CONSENT_FIELDS)


@app.post("/consent")
async def consent_post(request: Request):
    p = me(request)
    if not p:
        return RedirectResponse("/", status_code=303)
    form = await request.form()
    needed = ["c_agree", "c_no_pii"]
    if not all(form.get(k) == "on" for k in needed):
        return page(request, "consent.html", version=settings.CONSENT_VERSION, c=settings.CONSENT_FIELDS,
                    error="Cần tick cả hai ô để tham gia.")
    # c_share: ô TÙY CHỌN (không tick vẫn tham gia được) cho phép đưa hội thoại ẩn danh vào bộ dữ liệu công khai
    db.exec("UPDATE participants SET consent_at=?, consent_version=?, share_public=? WHERE code=?",
            (time.time(), settings.CONSENT_VERSION, int(form.get("c_share") == "on"), p["code"]))
    return RedirectResponse("/flow", status_code=303)


SURVEY_FIELDS = {
    "age_band": ["18–22", "23–29", "30–39", "40–49", "50+"],
    "region": ["Bắc", "Trung", "Nam", "Khác"],
    "device": ["Điện thoại", "Máy tính", "Máy tính bảng"],
    "ime": ["Telex", "VNI", "Bàn phím điện thoại", "Không dùng", "Khác"],
    "habit": ["Luôn có dấu", "Thường có dấu", "Nửa nọ nửa kia", "Thường không dấu", "Luôn không dấu"],
    "shop_freq": ["Hàng tuần", "Hàng tháng", "Vài lần/năm", "Hiếm khi"],
}


@app.get("/survey", response_class=HTMLResponse)
def survey_get(request: Request):
    if not me(request):
        return RedirectResponse("/", status_code=303)
    return page(request, "survey.html", fields=SURVEY_FIELDS, error=None)


@app.post("/survey")
async def survey_post(request: Request):
    p = me(request)
    if not p:
        return RedirectResponse("/", status_code=303)
    form = await request.form()
    ans = {k: form.get(k) for k in SURVEY_FIELDS}
    if any(ans[k] not in SURVEY_FIELDS[k] for k in SURVEY_FIELDS):
        return page(request, "survey.html", fields=SURVEY_FIELDS, error="Vui lòng trả lời tất cả câu hỏi.")
    db.exec("UPDATE participants SET survey_json=? WHERE code=?", (json.dumps(ans, ensure_ascii=False), p["code"]))
    return RedirectResponse("/flow", status_code=303)


def _own_session(request: Request, sid: str):
    p = me(request)
    if not p:
        return None, None
    s = db.one("SELECT * FROM sessions WHERE id=? AND participant=?", (sid, p["code"]))
    return p, s


@app.get("/task/{sid}", response_class=HTMLResponse)
def task_page(request: Request, sid: str):
    p, s = _own_session(request, sid)
    if not s or not p["survey_json"]:
        return RedirectResponse("/flow", status_code=303)
    if s["ended_at"]:
        return RedirectResponse("/flow", status_code=303)
    live = envs.get(sid)
    if live is None:
        if s["started_at"]:  # server restart / mất env -> không khôi phục được hội thoại
            db.exec("UPDATE sessions SET ended_at=?, end_reason='lost_session' WHERE id=?", (time.time(), sid))
            return RedirectResponse("/flow", status_code=303)
        if settings.BUDGET_USD > 0 and total_cost() >= settings.BUDGET_USD:
            logger.warning("Đã chạm trần chi phí NCKH_BUDGET_USD, không mở phiên mới")
            return page(request, "message.html", title="Tạm dừng",
                        body="Nghiên cứu đang tạm dừng. Vui lòng liên hệ nhóm nghiên cứu.", retry=True)
        try:
            live, _ = envs.start(sid, s["domain"], s["task_id"])
        except RuntimeError:
            return page(request, "message.html", title="Hệ thống đang bận",
                        body="Đang có nhiều người tham gia cùng lúc. Vui lòng thử lại sau vài phút.", retry=True)
        db.exec("UPDATE sessions SET started_at=?, config_hash=?, agent_llm=? WHERE id=?",
                (time.time(), CONFIG_HASH, settings.AGENT_LLM, sid))
    total = db.one("SELECT COUNT(*) c FROM sessions WHERE participant=? AND is_practice=0", (p["code"],))["c"]
    return page(request, "task.html", sid=sid, s=s, scenario=scenario_view(live.env._get_task()),
                typing_text=TYPING_TEXT[s["typing_condition"]], domain_text=DOMAIN_TEXT.get(s["domain"], ""),
                transcript=live.transcript, total=total, max_chars=settings.MAX_MSG_CHARS)


class MsgIn(BaseModel):
    text: str = Field(max_length=settings.MAX_MSG_CHARS * 2)
    compose_ms: int | None = None
    n_deletes: int | None = None
    n_paste_blocked: int | None = None


def _log_exc(what: str, e: BaseException):
    """G4 (DMP): log loại lỗi + stack, KHÔNG log thông điệp lỗi (lỗi của litellm có thể chứa đoạn prompt,
    tức tin nhắn người tham gia). Log stdout bị Render giữ ngoài tầm kiểm soát của nhóm."""
    stack = "".join(traceback.format_tb(e.__traceback__))
    logger.error("{}: {}.{}\n{}", what, type(e).__module__, type(e).__name__, stack)


@app.post("/api/task/{sid}/message")
def api_message(request: Request, sid: str, body: MsgIn):
    p, s = _own_session(request, sid)
    live = envs.get(sid)
    if not s or s["ended_at"] or live is None:
        return JSONResponse({"error": "Phiên đã kết thúc.", "done": True}, status_code=409)
    text = sanitize_user_text(body.text)[: settings.MAX_MSG_CHARS]
    if not text:
        return JSONResponse({"error": "Tin nhắn trống."}, status_code=400)
    task = live.env._get_task()
    pii = find_pii(text, allowed_text=json.dumps(task.user_scenario.model_dump(), ensure_ascii=False))
    if pii:
        return JSONResponse({"error": "Tin nhắn có vẻ chứa thông tin cá nhân thật (" + ", ".join(pii)
                             + "). Chỉ dùng thông tin trong kịch bản."}, status_code=422)
    if not live.busy.acquire(blocking=False):
        return JSONResponse({"error": "Đang chờ phản hồi, vui lòng đợi."}, status_code=429)
    try:
        t0 = time.time()
        _, reward, done, _, info = live.env.step(text)
        latency = int((time.time() - t0) * 1000)
        live.last_active = time.time()
        live.n_turns += 1
        live.transcript.append(("user", text))
        live.transcript += [("agent", t) for t in info.get("agent_messages", [])]
        prev_cost, prev_retries = live.cost, live.retries
        if done:
            run = live.env.simulation_run
            if run is not None:
                ut = usage_totals(run.messages)
                live.cost, live.retries = ut["agent_cost"], ut["llm_retries"]
        else:
            ut = save_partial(sid, live, live.env._user.observation)
            live.cost, live.retries = ut["agent_cost"], ut["llm_retries"]
        db.upsert("turns", {"session_id": sid, "turn": live.n_turns, "sent_at": t0, "n_chars": len(text),
                            "diacritic_ratio": diacritic_ratio(text), "compose_ms": body.compose_ms,
                            "n_deletes": body.n_deletes, "n_paste_blocked": body.n_paste_blocked,
                            "agent_latency_ms": latency,
                            "agent_cost": round(live.cost - prev_cost, 8),
                            "llm_retries": live.retries - prev_retries},
                  ["session_id", "turn"])
        db.exec("UPDATE sessions SET n_user_turns=? WHERE id=?", (live.n_turns, sid))
        if done:
            run = live.env.simulation_run
            reason = "agent_end"
            if run is not None and run.termination_reason.value == "max_steps":
                reason = "max_steps"
            elif run is not None and run.termination_reason.value not in ("agent_stop", "user_stop"):
                reason = "error:" + run.termination_reason.value
            finalize(sid, reason, reward=reward if settings.SCORE_ONLINE else None)
        return {"agent_messages": info.get("agent_messages", []), "done": done}
    except Exception as e:  # noqa: BLE001
        _log_exc("step failed", e)
        db.exec("UPDATE sessions SET error=? WHERE id=?", (repr(e)[:500], sid))
        return JSONResponse({"error": "Có lỗi hệ thống, vui lòng thử gửi lại."}, status_code=500)
    finally:
        live.busy.release()


@app.post("/api/task/{sid}/end")
def api_end(request: Request, sid: str):
    p, s = _own_session(request, sid)
    live = envs.get(sid)
    if not s or s["ended_at"] or live is None:
        return {"done": True}
    with live.busy:
        reward = None
        try:
            _, reward, done, _, info = live.env.step(STOP_TOKEN)
        except Exception as e:  # noqa: BLE001
            _log_exc("end step failed", e)
        finalize(sid, "user_end", reward=reward if settings.SCORE_ONLINE else None)
    return {"done": True}


POST_FIELDS = {
    "solved": ["Xong", "Một phần", "Chưa"],
    "satisfaction": ["1", "2", "3", "4", "5"],
    "scenario_clear": ["Rất dễ", "Dễ", "Hơi khó", "Khó"],
    "followed_typing": ["Có", "Phần lớn", "Không"],
}


@app.get("/post/{sid}", response_class=HTMLResponse)
def post_get(request: Request, sid: str):
    p, s = _own_session(request, sid)
    if not s:
        return RedirectResponse("/flow", status_code=303)
    return page(request, "post.html", sid=sid, fields=POST_FIELDS, error=None)


@app.post("/post/{sid}")
async def post_post(request: Request, sid: str):
    p, s = _own_session(request, sid)
    if not s:
        return RedirectResponse("/flow", status_code=303)
    form = await request.form()
    ans = {k: form.get(k) for k in POST_FIELDS}
    if any(ans[k] not in POST_FIELDS[k] for k in POST_FIELDS):
        return page(request, "post.html", sid=sid, fields=POST_FIELDS, ans=ans, comment=form.get("comment") or "",
                    error="Vui lòng trả lời tất cả câu hỏi.")
    comment = (form.get("comment") or "").strip()[:500]
    # G1 (DMP): ô góp ý tự do cũng qua bộ lọc PII như tin nhắn chat; có PII thì yêu cầu sửa, KHÔNG lưu.
    pii = find_pii(comment)
    if pii:
        return page(request, "post.html", sid=sid, fields=POST_FIELDS, ans=ans, comment=comment,
                    error="Góp ý có vẻ chứa thông tin cá nhân thật (" + ", ".join(pii)
                    + "). Vui lòng xóa phần đó rồi gửi lại.")
    ans["comment"] = comment
    db.upsert("post_task", {"session_id": sid, "answers_json": json.dumps(ans, ensure_ascii=False),
                            "created_at": time.time()}, ["session_id"])
    return RedirectResponse("/flow", status_code=303)


@app.get("/done", response_class=HTMLResponse)
def done(request: Request):
    p = me(request)
    if not p:
        return RedirectResponse("/", status_code=303)
    return page(request, "done.html", payout=payout_code(p["code"]))


@app.post("/withdraw")
def withdraw(request: Request):
    p = me(request)
    if p:
        delete_participant(p["code"])
    r = page(request, "message.html", title="Đã rút khỏi nghiên cứu",
             body="Toàn bộ dữ liệu gắn với mã của bạn đã được xóa. Cảm ơn bạn.", retry=False)
    r.delete_cookie(COOKIE)
    return r


def delete_participant(code: str):
    for s in db.all("SELECT id FROM sessions WHERE participant=?", (code,)):
        envs.drop(s["id"])
        # G2: giữ lại DUY NHẤT session_id (tombstone) để xóa được bản sao trong các file export cũ.
        db.upsert("withdrawn_sessions", {"session_id": s["id"]}, ["session_id"], update=False)
        db.exec("DELETE FROM runs WHERE session_id=?", (s["id"],))
        db.exec("DELETE FROM turns WHERE session_id=?", (s["id"],))
        db.exec("DELETE FROM post_task WHERE session_id=?", (s["id"],))
        db.exec("DELETE FROM scores WHERE session_id=?", (s["id"],))
    db.exec("DELETE FROM sessions WHERE participant=?", (code,))
    db.exec("UPDATE participants SET withdrawn_at=?, survey_json=NULL WHERE code=?", (time.time(), code))


# ---------------- admin ----------------
ADMIN_COOKIE = "nckh_admin"


def _admin_ok(request: Request) -> bool:
    tok = (request.headers.get("x-admin-token") or request.cookies.get(ADMIN_COOKIE)
           or request.query_params.get("token") or "")
    return bool(settings.ADMIN_TOKEN) and hmac.compare_digest(tok, settings.ADMIN_TOKEN)


def _forbidden(request: Request):
    if request.method == "GET":
        return RedirectResponse("/admin/login", status_code=303)
    return HTMLResponse("Forbidden", status_code=403)


@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_get(request: Request):
    return page(request, "admin_login.html", error=None)


@app.post("/admin/login")
def admin_login_post(request: Request, token: str = Form(...)):
    if not (settings.ADMIN_TOKEN and hmac.compare_digest(token.strip(), settings.ADMIN_TOKEN)):
        return page(request, "admin_login.html", error="Sai token.")
    r = RedirectResponse("/admin", status_code=303)
    r.set_cookie(ADMIN_COOKIE, token.strip(), httponly=True, samesite="strict", max_age=12 * 3600,
                 secure=request.url.scheme == "https")
    return r


@app.post("/admin/logout")
def admin_logout():
    r = RedirectResponse("/admin/login", status_code=303)
    r.delete_cookie(ADMIN_COOKIE)
    return r


def _n(x):
    return x or 0


@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    if not _admin_ok(request):
        return _forbidden(request)
    per_task = db.all("""SELECT domain, task_id, typing_condition, COUNT(*) n,
        SUM(CASE WHEN end_reason IN ('user_end','agent_end','max_steps') THEN 1 ELSE 0 END) ended,
        SUM(CASE WHEN end_reason IS NOT NULL AND end_reason NOT IN ('user_end','agent_end','max_steps')
                 THEN 1 ELSE 0 END) failed,
        AVG(reward) mean_reward, AVG(n_user_turns) mean_turns, SUM(agent_cost) cost
        FROM sessions WHERE is_practice=0 GROUP BY domain, task_id, typing_condition
        ORDER BY domain, task_id, typing_condition""")
    parts = db.one("""SELECT COUNT(*) n,
        SUM(CASE WHEN consent_at IS NOT NULL AND withdrawn_at IS NULL THEN 1 ELSE 0 END) consented,
        SUM(CASE WHEN finished_at IS NOT NULL AND withdrawn_at IS NULL THEN 1 ELSE 0 END) finished,
        SUM(CASE WHEN withdrawn_at IS NOT NULL THEN 1 ELSE 0 END) withdrawn,
        SUM(CASE WHEN paid_at IS NOT NULL THEN 1 ELSE 0 END) paid FROM participants""")
    reasons = db.all("""SELECT COALESCE(end_reason, CASE WHEN started_at IS NULL THEN 'chưa bắt đầu'
        ELSE 'đang chạy' END) reason, COUNT(*) n FROM sessions GROUP BY 1 ORDER BY 2 DESC""")
    tok = db.one("SELECT SUM(prompt_tokens) p, SUM(completion_tokens) c, COUNT(agent_cost) n_cost, "
                 "AVG(CASE WHEN is_practice=0 AND end_reason IS NOT NULL THEN agent_cost END) avg_cost FROM sessions")
    errors = db.all("SELECT id, domain, task_id, error FROM sessions WHERE error IS NOT NULL ORDER BY started_at DESC "
                    "LIMIT 10")
    return page(request, "admin.html", per_task=per_task, parts={k: _n(v) for k, v in parts.items()},
                total_cost=total_cost(), budget=settings.BUDGET_USD, tok=tok, reasons=reasons, errors=errors,
                warnings=settings.config_warnings(), db_kind=db.kind, agent_llm=settings.AGENT_LLM,
                config_hash=CONFIG_HASH, config=json.dumps(CONFIG, indent=2, ensure_ascii=False),
                live=envs.count(), max_live=settings.MAX_ACTIVE_SESSIONS)


def _participant_rows():
    return db.all("""SELECT p.code, p.idx, p.created_at, p.consent_at, p.finished_at, p.withdrawn_at, p.paid_at,
        p.note,
        SUM(CASE WHEN s.is_practice=0 THEN 1 ELSE 0 END) n_tasks,
        SUM(CASE WHEN s.is_practice=0 AND s.ended_at IS NOT NULL THEN 1 ELSE 0 END) n_done
        FROM participants p LEFT JOIN sessions s ON s.participant=p.code
        GROUP BY p.code, p.idx, p.created_at, p.consent_at, p.finished_at, p.withdrawn_at, p.paid_at, p.note
        ORDER BY p.idx""")


def _status(r) -> str:
    if r["withdrawn_at"]:
        return "rút lui"
    if r["paid_at"]:
        return "đã trả thù lao"
    if r["finished_at"]:
        return "hoàn thành"
    if r["consent_at"]:
        return "đang làm"
    return "chưa dùng"


@app.get("/admin/codes", response_class=HTMLResponse)
def admin_codes_page(request: Request):
    if not _admin_ok(request):
        return _forbidden(request)
    rows = _participant_rows()
    for r in rows:
        r["status"] = _status(r)
        r["payout"] = payout_code(r["code"]) if r["finished_at"] and not r["withdrawn_at"] else ""
    new = [c for c in request.query_params.get("new", "").split(",") if c]
    return page(request, "admin_codes.html", rows=rows, new=new)


@app.get("/admin/codes.csv")
def admin_codes_csv(request: Request):
    """Danh sách mã để phát cho người tham gia (dữ liệu vận hành, KHÔNG đưa vào bộ dữ liệu chia sẻ)."""
    if not _admin_ok(request):
        return _forbidden(request)
    rows = _participant_rows()
    out = [{"code": r["code"], "idx": r["idx"], "status": _status(r), "n_done": _n(r["n_done"]),
            "n_tasks": _n(r["n_tasks"]),
            "payout_code": payout_code(r["code"]) if r["finished_at"] and not r["withdrawn_at"] else "",
            "paid_at": _iso(r["paid_at"]), "note": r["note"] or ""} for r in rows]
    return _csv_response(out, "nckh_codes.csv")


@app.post("/admin/codes")
async def admin_codes(request: Request, n: int = Form(...)):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    n = max(1, min(n, 200))
    codes = _create_participants(n)
    if request.headers.get("x-admin-token"):  # gọi bằng script/curl
        return JSONResponse({"codes": codes})
    return RedirectResponse("/admin/codes?new=" + ",".join(codes), status_code=303)


@app.get("/admin/payout/{code}")
def admin_payout(request: Request, code: str):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    return {"code": code, "payout": payout_code(code.upper())}


@app.post("/admin/paid/{code}")
async def admin_paid(request: Request, code: str):
    """Đánh dấu đã trả thù lao (chỉ lưu thời điểm, không lưu thông tin ngân hàng/tên)."""
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    form = await request.form()
    db.exec("UPDATE participants SET paid_at=?, note=? WHERE code=?",
            (time.time(), (form.get("note") or "")[:100], code.upper()))
    if request.headers.get("x-admin-token"):
        return {"ok": True}
    return RedirectResponse("/admin/codes", status_code=303)


@app.post("/admin/withdraw/{code}")
def admin_withdraw(request: Request, code: str):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    delete_participant(code.upper())
    if request.headers.get("x-admin-token"):
        return {"ok": True}
    return RedirectResponse("/admin/codes", status_code=303)


def _iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)) if ts else ""


def _csv_bytes(rows: list[dict], cols: list[str] | None = None) -> bytes:
    buf = io.StringIO()
    if cols:  # cột cố định trước (hợp đồng dữ liệu), cột lạ (nếu có) nối sau, không bao giờ bị bỏ
        cols = cols + [k for k in dict.fromkeys(k for r in rows for k in r) if k not in cols]
    else:
        cols = list(dict.fromkeys(k for r in rows for k in r)) if rows else []
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    return ("﻿" + buf.getvalue()).encode("utf-8")  # BOM: Excel đọc đúng tiếng Việt


def _csv_response(rows, filename):
    return StreamingResponse(io.BytesIO(_csv_bytes(rows)), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f"attachment; filename={filename}"})


EXPORT_README = """Bộ dữ liệu NCKH: người dùng Việt thật x tool agent SEATauBench (đã ẩn danh)
================================================================================
pid          : mã giả = sha256(salt ngẫu nhiên MỖI LẦN export + mã tham gia)[:10]. Không truy ngược
               được về mã tham gia / mã thù lao. pid KHÔNG ổn định giữa hai lần export.
participants : khảo sát đầu (age_band, region, device, ime, habit, shop_freq), consent_version, finished.
sessions     : 1 dòng = 1 task của 1 người. is_practice=1 là lượt thử (loại khỏi phân tích chính).
               typing_condition: co_dau | khong_dau | tu_nhien. end_reason: user_end | agent_end | max_steps |
               idle_timeout | lost_session | error:*. reward: điền bởi score_runs.py (chấm offline).
               agent_cost (USD), prompt_tokens, completion_tokens: theo litellm. config_hash -> run_config.
turns        : 1 dòng = 1 tin nhắn người tham gia. diacritic_ratio = tỉ lệ từ có dấu. compose_ms: thời gian
               từ ký tự đầu tới lúc gửi. n_deletes: số lần xóa. n_paste_blocked: số lần dán bị chặn.
               agent_latency_ms: thời gian agent trả lời lượt đó. (Không ghi từng phím.)
post_task    : câu hỏi sau mỗi task chính (solved, satisfaction 1-5, scenario_clear, followed_typing, comment).
scores       : kết quả chấm offline (score_runs.py, evaluator gốc SEATauBench): reward + từng thành phần
               (db/action/communicate/nl), judge_llm, judge_args, chi phí judge. Xem docs/data_contract.md.
run_config   : mọi tham số ảnh hưởng kết quả: commit SEATauBench, model agent + args (temperature...), seed,
               lang_id, max_steps, task_plan, sha256 của policy/tools/db/tasks tiếng Việt.
runs/        : SimulationRun JSON đầy đủ (cùng định dạng `tau2 run`) của phiên kết thúc bình thường.
withdrawn    : session_id của phiên đã rút lui (schema 1.2). XÓA các phiên này khỏi MỌI bản export cũ đang giữ.
               Chỉ có session_id: không mã tham gia, không thời điểm.
participants.share_public: 1 = đồng ý đưa hội thoại ẩn danh vào bộ dữ liệu công khai; 0/trống = KHÔNG công bố.
runs_partial/: lịch sử đến lượt cuối của phiên bị gián đoạn (lost_session...), {"partial": true, "messages": [...]}.
Thời gian: epoch giây (UTC) và cột *_iso. Schema: file SCHEMA_VERSION; mô tả đầy đủ ở docs/data_contract.md.
"""


@app.get("/admin/export")
def admin_export(request: Request):
    """Zip: README, run_config, bảng CSV + JSONL, và toàn bộ SimulationRun JSON (lấy từ DB).
    Không có mã tham gia thật: thay bằng pid đã salt, để dữ liệu chia sẻ không truy ngược về mã thù lao."""
    if not _admin_ok(request):
        return _forbidden(request)
    salt = secrets.token_hex(8)  # mỗi lần export một salt -> pid không ổn định giữa các lần chia sẻ
    pid = lambda c: hashlib.sha256((salt + c).encode()).hexdigest()[:10]  # noqa: E731
    live_codes = {r["code"] for r in db.all("SELECT code FROM participants WHERE withdrawn_at IS NULL")}

    participants = []
    for r in db.all("SELECT * FROM participants WHERE withdrawn_at IS NULL ORDER BY idx"):
        row = {"pid": pid(r["code"]), "consent_version": r["consent_version"],
               "consent_iso": _iso(r["consent_at"]), "finished": int(r["finished_at"] is not None)}
        row.update(json.loads(r["survey_json"] or "{}"))
        row["share_public"] = r.get("share_public")
        participants.append(row)
    sessions = []
    for r in db.all("SELECT * FROM sessions ORDER BY participant, position"):
        if r["participant"] not in live_codes:
            continue
        r = dict(r, participant=pid(r["participant"]), started_iso=_iso(r["started_at"]),
                 ended_iso=_iso(r["ended_at"]))
        r.pop("run_path", None)
        sessions.append(r)
    sids = {r["id"] for r in sessions}
    turns = [dict(r, sent_iso=_iso(r["sent_at"])) for r in db.all("SELECT * FROM turns ORDER BY session_id, turn")
             if r["session_id"] in sids]
    post = []
    for r in db.all("SELECT * FROM post_task ORDER BY session_id"):
        if r["session_id"] in sids:
            post.append({"session_id": r["session_id"], **json.loads(r["answers_json"]), "created_iso": _iso(r["created_at"])})
    scores = [r for r in db.all("SELECT * FROM scores ORDER BY session_id") if r["session_id"] in sids]
    withdrawn = db.all("SELECT session_id FROM withdrawn_sessions ORDER BY session_id")  # G2, sắp theo id
    tables = {"participants": participants, "sessions": sessions, "turns": turns, "post_task": post,
              "scores": scores, "withdrawn": withdrawn}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", EXPORT_README)
        z.writestr("SCHEMA_VERSION", EXPORT_SCHEMA_VERSION + "\n")
        z.writestr("run_config.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in db.all("SELECT * FROM run_config")))
        for name, rows in tables.items():
            z.writestr(f"{name}.csv", _csv_bytes(rows, EXPORT_COLUMNS.get(name)))
            z.writestr(f"{name}.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
        for r in db.all("SELECT session_id, status, run_json FROM runs"):
            if r["session_id"] in sids:
                folder = "runs" if r["status"] == "final" else "runs_partial"
                z.writestr(f"{folder}/{r['session_id']}.json", r["run_json"])
    buf.seek(0)
    stamp = time.strftime("%Y%m%d-%H%M", time.gmtime())
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": f"attachment; filename=nckh_export_{CONFIG_HASH}_{stamp}.zip"})


# ---------------- idle reaper ----------------
def _reaper():
    while True:
        time.sleep(30)
        for sid in envs.idle(settings.IDLE_TIMEOUT_S):
            live = envs.get(sid)
            try:
                if live and live.busy.acquire(blocking=False):
                    live.env.step(STOP_TOKEN)
                    live.busy.release()
            except Exception as e:  # noqa: BLE001
                _log_exc("reaper", e)
            finalize(sid, "idle_timeout")


threading.Thread(target=_reaper, daemon=True).start()
