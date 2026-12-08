"""Web thu thập hội thoại người dùng Việt thật với tool agent SEATauBench.

Chạy local:  cd <SEATauBench> && SEATAU_DIR=$PWD NCKH_ADMIN_TOKEN=... \
             uvicorn main:app --app-dir <đường dẫn>/web/app --workers 1
(BẮT BUỘC 1 worker: env sống trong RAM của process.)
"""
import hashlib
import hmac
import io
import json
import secrets
import threading
import time
import zipfile

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from loguru import logger
from pydantic import BaseModel, Field

import settings
from assignment import COND_DAU, COND_KHONG_DAU, assign
from db import DB
from runtime import STOP_TOKEN, EnvManager, build_run_config
from textstats import diacritic_ratio, find_pii, sanitize_user_text

TASK_PLAN = json.loads(settings.TASK_PLAN.read_text(encoding="utf-8"))
RUNS_DIR = settings.DATA_OUT / "runs"
RUNS_DIR.mkdir(parents=True, exist_ok=True)
db = DB(settings.DATA_OUT / "nckh.sqlite3")
CONFIG_HASH, CONFIG = build_run_config(TASK_PLAN)
db.save_config(CONFIG_HASH, CONFIG)
envs = EnvManager()

app = FastAPI(title="NCKH - thu thập hội thoại", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=settings.APP_DIR / "static"), name="static")
tpl = Jinja2Templates(directory=settings.APP_DIR / "templates")
COOKIE = "nckh_code"

TYPING_TEXT = {
    COND_DAU: "Trong nhiệm vụ này, hãy gõ tiếng Việt CÓ DẤU.",
    COND_KHONG_DAU: "Trong nhiệm vụ này, hãy gõ KHÔNG DẤU (ví dụ: “minh muon doi hang”). Bạn có thể tắt bộ gõ.",
    "tu_nhien": "Hãy nhắn đúng như cách bạn vẫn nhắn tin với shop/hãng khi mua hàng online.",
}
DOMAIN_TEXT = {"retail": "bộ phận chăm sóc khách hàng của một cửa hàng online",
               "airline": "bộ phận chăm sóc khách hàng của một hãng hàng không"}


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
        return {"Kịch bản": ins}
    out = {}
    for key, label in (("reason_for_call", "Lý do bạn liên hệ"), ("known_info", "Thông tin bạn biết"),
                       ("unknown_info", "Thông tin bạn KHÔNG biết"), ("task_instructions", "Cách bạn cư xử")):
        v = getattr(ins, key, None)
        if v:
            out[label] = v
    return out


def finalize(sid: str, end_reason: str, info: dict | None = None, reward: float | None = None):
    live = envs.get(sid)
    run = live.env.simulation_run if live else None
    path = None
    cost = None
    if run is not None:
        path = RUNS_DIR / f"{sid}.json"
        path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        cost = run.agent_cost
    db.exec("UPDATE sessions SET ended_at=?, end_reason=?, reward=?, agent_cost=?, run_path=? WHERE id=?",
            (time.time(), end_reason, reward, cost, path.name if path else None, sid))
    envs.drop(sid)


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
    r = RedirectResponse("/flow", status_code=303)
    r.set_cookie(COOKIE, code, httponly=True, samesite="lax", max_age=6 * 3600)
    return r


def _create_participants(n: int) -> list[str]:
    mx = db.one("SELECT MAX(idx) m FROM participants")["m"]
    start = 0 if mx is None else mx + 1  # (không dùng `or -1`: idx 0 sẽ bị lặp)
    codes = []
    for i in range(start, start + n):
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
def demo_start():
    """Chỉ có ở chế độ DEMO: tạo mã mới và đăng nhập luôn."""
    if not settings.DEMO:
        return HTMLResponse("Not found", status_code=404)
    code = _create_participants(1)[0]
    r = RedirectResponse("/flow", status_code=303)
    r.set_cookie(COOKIE, code, httponly=True, samesite="lax", max_age=6 * 3600)
    return r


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
    return page(request, "consent.html", version=settings.CONSENT_VERSION, error=None)


@app.post("/consent")
async def consent_post(request: Request):
    p = me(request)
    if not p:
        return RedirectResponse("/", status_code=303)
    form = await request.form()
    needed = ["c_purpose", "c_data", "c_no_pii", "c_withdraw", "c_age", "c_third_party"]
    if not all(form.get(k) == "on" for k in needed):
        return page(request, "consent.html", version=settings.CONSENT_VERSION,
                    error="Bạn cần đồng ý tất cả các mục để tham gia.")
    db.exec("UPDATE participants SET consent_at=?, consent_version=? WHERE code=?",
            (time.time(), settings.CONSENT_VERSION, p["code"]))
    return RedirectResponse("/flow", status_code=303)


SURVEY_FIELDS = {
    "age_band": ["18-22", "23-29", "30-39", "40-49", "50+"],
    "region": ["Bắc", "Trung", "Nam", "Khác/không muốn nói"],
    "device": ["Điện thoại", "Máy tính", "Máy tính bảng"],
    "ime": ["Telex", "VNI", "Bàn phím điện thoại mặc định", "Không dùng bộ gõ tiếng Việt", "Khác"],
    "habit": ["Hầu như luôn có dấu", "Thường có dấu", "Nửa nọ nửa kia", "Thường không dấu", "Hầu như luôn không dấu"],
    "shop_freq": ["Hàng tuần", "Hàng tháng", "Vài lần một năm", "Hiếm khi"],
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
        try:
            live, _ = envs.start(sid, s["domain"], s["task_id"])
        except RuntimeError:
            return page(request, "message.html", title="Hệ thống đang bận",
                        body="Đang có nhiều người tham gia cùng lúc. Vui lòng thử lại sau vài phút.", retry=True)
        db.exec("UPDATE sessions SET started_at=?, config_hash=? WHERE id=?", (time.time(), CONFIG_HASH, sid))
    total = db.one("SELECT COUNT(*) c FROM sessions WHERE participant=? AND is_practice=0", (p["code"],))["c"]
    return page(request, "task.html", sid=sid, s=s, scenario=scenario_view(live.env._get_task()),
                typing_text=TYPING_TEXT[s["typing_condition"]], domain_text=DOMAIN_TEXT.get(s["domain"], ""),
                transcript=live.transcript, total=total, max_chars=settings.MAX_MSG_CHARS)


class MsgIn(BaseModel):
    text: str = Field(max_length=settings.MAX_MSG_CHARS * 2)
    compose_ms: int | None = None
    n_deletes: int | None = None
    n_paste_blocked: int | None = None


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
        db.exec("INSERT OR REPLACE INTO turns VALUES (?,?,?,?,?,?,?,?,?)",
                (sid, live.n_turns, t0, len(text), diacritic_ratio(text), body.compose_ms, body.n_deletes,
                 body.n_paste_blocked, latency))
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
        logger.exception("step failed")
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
        _, reward, done, _, info = live.env.step(STOP_TOKEN)
        finalize(sid, "user_end", reward=reward if settings.SCORE_ONLINE else None)
    return {"done": True}


POST_FIELDS = {
    "solved": ["Đã giải quyết xong", "Giải quyết được một phần", "Chưa giải quyết"],
    "satisfaction": ["1", "2", "3", "4", "5"],
    "scenario_clear": ["Rất dễ hiểu", "Dễ hiểu", "Hơi khó hiểu", "Khó hiểu"],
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
        return page(request, "post.html", sid=sid, fields=POST_FIELDS, error="Vui lòng trả lời tất cả câu hỏi.")
    ans["comment"] = (form.get("comment") or "")[:500]
    db.exec("INSERT OR REPLACE INTO post_task VALUES (?,?,?)", (sid, json.dumps(ans, ensure_ascii=False), time.time()))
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
    for s in db.all("SELECT id, run_path FROM sessions WHERE participant=?", (code,)):
        envs.drop(s["id"])
        if s["run_path"]:
            (RUNS_DIR / s["run_path"]).unlink(missing_ok=True)
        db.exec("DELETE FROM turns WHERE session_id=?", (s["id"],))
        db.exec("DELETE FROM post_task WHERE session_id=?", (s["id"],))
    db.exec("DELETE FROM sessions WHERE participant=?", (code,))
    db.exec("UPDATE participants SET withdrawn_at=?, survey_json=NULL WHERE code=?", (time.time(), code))


# ---------------- admin ----------------
def _admin_ok(request: Request) -> bool:
    tok = request.headers.get("x-admin-token") or request.query_params.get("token") or ""
    return bool(settings.ADMIN_TOKEN) and hmac.compare_digest(tok, settings.ADMIN_TOKEN)


@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    per_task = db.all("""SELECT domain, task_id, typing_condition, COUNT(*) n,
        SUM(ended_at IS NOT NULL) ended, AVG(reward) mean_reward, SUM(agent_cost) cost
        FROM sessions WHERE is_practice=0 GROUP BY domain, task_id, typing_condition ORDER BY domain, task_id""")
    parts = db.one("""SELECT COUNT(*) n, SUM(consent_at IS NOT NULL) consented, SUM(finished_at IS NOT NULL) finished,
        SUM(withdrawn_at IS NOT NULL) withdrawn FROM participants""")
    total_cost = db.one("SELECT SUM(agent_cost) c FROM sessions")["c"] or 0
    return page(request, "admin.html", per_task=per_task, parts=parts, total_cost=total_cost,
                config_hash=CONFIG_HASH, config=json.dumps(CONFIG, indent=2, ensure_ascii=False),
                live=envs.count(), token=request.query_params.get("token", ""))


@app.post("/admin/codes")
def admin_codes(request: Request, n: int = Form(...)):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    n = max(1, min(n, 200))
    return JSONResponse({"codes": _create_participants(n)})


@app.get("/admin/payout/{code}")
def admin_payout(request: Request, code: str):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    return {"code": code, "payout": payout_code(code.upper())}


@app.post("/admin/withdraw/{code}")
def admin_withdraw(request: Request, code: str):
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    delete_participant(code.upper())
    return {"ok": True}


@app.get("/admin/export")
def admin_export(request: Request):
    """Zip: run_config, bảng CSV/JSONL, và toàn bộ SimulationRun JSON. Không có mã tham gia thật:
    thay bằng mã giả (pid) để dữ liệu chia sẻ không truy ngược được về mã thù lao."""
    if not _admin_ok(request):
        return HTMLResponse("Forbidden", status_code=403)
    salt = secrets.token_hex(8)  # mỗi lần export một salt -> pid không ổn định giữa các lần chia sẻ
    pid = lambda c: hashlib.sha256((salt + c).encode()).hexdigest()[:10]  # noqa: E731
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("run_config.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in db.all("SELECT * FROM run_config")))
        rows = db.all("SELECT * FROM participants WHERE withdrawn_at IS NULL")
        z.writestr("participants.jsonl", "\n".join(json.dumps(
            {"pid": pid(r["code"]), "survey": json.loads(r["survey_json"] or "null"),
             "consent_version": r["consent_version"], "finished": r["finished_at"] is not None},
            ensure_ascii=False) for r in rows))
        sess = db.all("SELECT * FROM sessions")
        z.writestr("sessions.jsonl", "\n".join(json.dumps(dict(r, participant=pid(r["participant"])),
                                                         ensure_ascii=False) for r in sess))
        z.writestr("turns.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in db.all("SELECT * FROM turns")))
        z.writestr("post_task.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in db.all("SELECT * FROM post_task")))
        for f in RUNS_DIR.glob("*.json"):
            z.write(f, f"runs/{f.name}")
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": f"attachment; filename=nckh_export_{CONFIG_HASH}.zip"})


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
            except Exception:  # noqa: BLE001
                logger.exception("reaper")
            finalize(sid, "idle_timeout")


threading.Thread(target=_reaper, daemon=True).start()
