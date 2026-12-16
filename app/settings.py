"""Cấu hình đọc từ biến môi trường. Mọi giá trị ảnh hưởng kết quả đều được ghi vào run_config."""
import json
import os
from pathlib import Path

APP_DIR = Path(__file__).parent
DATA_OUT = Path(os.environ.get("NCKH_DATA_DIR", APP_DIR / "data_out"))
SEATAU_DIR = Path(os.environ.get("SEATAU_DIR", "."))  # thư mục repo SEATauBench (để lấy commit)
# CSDL: Postgres nếu có DATABASE_URL (Neon/Render...), ngược lại SQLite trong NCKH_DATA_DIR.
# Render free: ổ đĩa bị xóa mỗi lần deploy/restart -> thu dữ liệu thật BẮT BUỘC dùng Postgres.
DATABASE_URL = os.environ.get("NCKH_DATABASE_URL") or os.environ.get("DATABASE_URL") or str(DATA_OUT / "nckh.sqlite3")
# Commit SEATauBench: lấy từ git, nếu image không có .git thì đọc biến này (Dockerfile đặt sẵn)
SEATAU_COMMIT = os.environ.get("SEATAU_COMMIT", "")

AGENT_LLM = os.environ.get("NCKH_AGENT_LLM", "gpt-4.1-mini")  # CHƯA CHỐT, xem kế hoạch
AGENT_LLM_ARGS = json.loads(os.environ.get("NCKH_AGENT_LLM_ARGS", '{"temperature": 0.0}'))
# Trần chi phí agent (USD, tổng mọi phiên). Vượt trần -> không mở phiên mới. 0 = không giới hạn.
BUDGET_USD = float(os.environ.get("NCKH_BUDGET_USD", "0"))
# DEMO: agent giả (không gọi API, không tốn tiền), có nút "Thử ngay" tự tạo mã. KHÔNG dùng cho người tham gia thật.
DEMO = os.environ.get("NCKH_DEMO", "0") == "1"
DEMO_REPLY = "Dạ, đây là bản demo nên em chỉ trả lời câu cố định này. Bản thật sẽ dùng mô hình ngôn ngữ để xử lý yêu cầu của anh/chị ạ."
if DEMO:
    AGENT_LLM_ARGS = {**AGENT_LLM_ARGS, "mock_response": DEMO_REPLY}
SEED = int(os.environ.get("NCKH_SEED", "300"))
LANG_ID = os.environ.get("NCKH_LANG_ID", "vi")

TASK_PLAN = Path(os.environ.get("NCKH_TASK_PLAN", APP_DIR / "task_plan.json"))
TASKS_PER_PARTICIPANT = int(os.environ.get("NCKH_TASKS_PER_PARTICIPANT", "4"))
# "assigned": gán kiểu gõ trong-chủ-thể (đề xuất); "natural": để người tham gia gõ tự nhiên
TYPING_MODE = os.environ.get("NCKH_TYPING_MODE", "assigned")

# Mỗi env ~20 MB RAM (đo 2026-12-08), nền ~230 MB. Render free 512 MB -> tối đa ~8.
MAX_ACTIVE_SESSIONS = int(os.environ.get("NCKH_MAX_ACTIVE", "8"))
IDLE_TIMEOUT_S = int(os.environ.get("NCKH_IDLE_TIMEOUT_S", "900"))
MAX_MSG_CHARS = 1000
ADMIN_TOKEN = os.environ.get("NCKH_ADMIN_TOKEN", "")  # bắt buộc đặt khi deploy
DEFAULT_SECRET = "dev-only-change-me"
# Mã thù lao = HMAC(SESSION_SECRET, mã tham gia): ĐỔI secret giữa chừng sẽ làm mã thù lao cũ không khớp.
SESSION_SECRET = os.environ.get("NCKH_SESSION_SECRET", DEFAULT_SECRET)
CONSENT_VERSION = os.environ.get("NCKH_CONSENT_VERSION", "v0.1-draft")  # đổi khi GVHD duyệt bản chính thức
# Các chỗ trống trong trang consent (điền khi đã chốt; để trống thì hiện "chưa chốt")
CONSENT_FIELDS = {
    "llm_provider": os.environ.get("NCKH_CONSENT_LLM_PROVIDER", ""),   # vd. "OpenAI (Mỹ)"
    "storage": os.environ.get("NCKH_CONSENT_STORAGE", ""),             # vd. "Neon Postgres, máy chủ Singapore"
    "retention": os.environ.get("NCKH_CONSENT_RETENTION", ""),         # vd. "5 năm sau khi công bố"
    "payment": os.environ.get("NCKH_CONSENT_PAYMENT", ""),             # vd. "50.000đ, chuyển khoản trong 7 ngày"
    "contact": os.environ.get("NCKH_CONSENT_CONTACT", ""),             # email nhóm / GVHD
    "duration": os.environ.get("NCKH_CONSENT_DURATION", "khoảng 30 phút"),
    "supervisor": os.environ.get("NCKH_CONSENT_SUPERVISOR", ""),       # tên + học hàm GVHD
    "cutoff": os.environ.get("NCKH_CONSENT_CUTOFF", ""),               # ngày chốt dữ liệu (hạn rút lui sau khi xong)
    "ethics_contact": os.environ.get("NCKH_CONSENT_ETHICS_CONTACT", ""),  # đầu mối đạo đức của trường, nếu có
}
CONSENT_OPTIONAL = {"ethics_contact"}  # để trống thì ẩn dòng, không cảnh báo
SCORE_ONLINE = os.environ.get("NCKH_SCORE_ONLINE", "0") == "1"  # mặc định chấm offline (score_runs.py)
LOG_LEVEL = os.environ.get("NCKH_LOG_LEVEL", "WARNING")  # INFO của tau2 in cả nội dung tin nhắn -> tắt


def config_warnings() -> list[str]:
    """Cảnh báo hiện trên trang admin khi cấu hình chưa an toàn cho thu dữ liệu thật."""
    w = []
    if DEMO:
        w.append("Đang ở chế độ DEMO (agent trả lời câu cố định). Không dùng cho người tham gia thật.")
    if not DATABASE_URL.startswith(("postgres://", "postgresql://")):
        w.append("Đang dùng SQLite trên ổ đĩa local. Trên Render free, dữ liệu mất khi deploy/restart: đặt DATABASE_URL.")
    if SESSION_SECRET == DEFAULT_SECRET:
        w.append("NCKH_SESSION_SECRET đang là giá trị mặc định.")
    if CONSENT_VERSION.endswith("draft"):
        w.append(f"Consent đang là bản nháp ({CONSENT_VERSION}); cần GVHD duyệt trước khi thu thật.")
    missing = [k for k, v in CONSENT_FIELDS.items() if not v and k not in CONSENT_OPTIONAL]
    if missing:
        w.append("Consent còn thiếu: " + ", ".join(missing) + " (biến NCKH_CONSENT_*).")
    if BUDGET_USD <= 0 and not DEMO:
        w.append("Chưa đặt trần chi phí NCKH_BUDGET_USD.")
    return w
