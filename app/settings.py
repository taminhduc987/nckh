"""Cấu hình đọc từ biến môi trường. Mọi giá trị ảnh hưởng kết quả đều được ghi vào run_config."""
import json
import os
from pathlib import Path

APP_DIR = Path(__file__).parent
DATA_OUT = Path(os.environ.get("NCKH_DATA_DIR", APP_DIR / "data_out"))
SEATAU_DIR = Path(os.environ.get("SEATAU_DIR", "."))  # thư mục repo SEATauBench (để lấy commit)

AGENT_LLM = os.environ.get("NCKH_AGENT_LLM", "gpt-4.1-mini")  # CHƯA CHỐT, xem kế hoạch
AGENT_LLM_ARGS = json.loads(os.environ.get("NCKH_AGENT_LLM_ARGS", '{"temperature": 0.0}'))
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

MAX_ACTIVE_SESSIONS = int(os.environ.get("NCKH_MAX_ACTIVE", "10"))
IDLE_TIMEOUT_S = int(os.environ.get("NCKH_IDLE_TIMEOUT_S", "900"))
MAX_MSG_CHARS = 1000
ADMIN_TOKEN = os.environ.get("NCKH_ADMIN_TOKEN", "")  # bắt buộc đặt khi deploy
SESSION_SECRET = os.environ.get("NCKH_SESSION_SECRET", "dev-only-change-me")
CONSENT_VERSION = "v0.1-draft"  # tăng khi GVHD duyệt bản chính thức
SCORE_ONLINE = os.environ.get("NCKH_SCORE_ONLINE", "0") == "1"  # mặc định chấm offline (score_runs.py)
