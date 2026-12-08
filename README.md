# Web thu thập hội thoại người dùng Việt thật (NCKH)

Người tham gia đóng vai khách hàng, chat với tool agent của SEATauBench trên task retail/airline tiếng Việt.
Mỗi hội thoại lưu thành `SimulationRun` JSON (cùng định dạng output của `tau2 run`) để so 1-1 với simulated users.

## Cấu trúc
- `viet_gym/viet_gym_env.py` — `VietUserGymEnv`: subclass `UserGymEnv`, dựng orchestrator giống hệt
  `build_text_orchestrator` (đường của `tau2 run --lang-id vi`): policy/tools/DB/task/lời chào tiếng Việt,
  `max_steps=200`, evaluator có `lang_id`. `step()` nhận text thuần (không parse thành tool call).
- `viet_gym/test_viet_gym_env.py` — test parity với `tau2 run --lang-id vi`.
- `app/` — FastAPI + Jinja + JS thuần:
  - `main.py` luồng: mã tham gia → consent → khảo sát → task luyện tập → các task chính (+ câu hỏi sau task) → mã thù lao; rút lui = xóa dữ liệu; admin: tạo mã, tiến độ, chi phí, export zip.
  - `assignment.py` gán task xoay vòng + kiểu gõ trong-chủ-thể (ABBA/BAAB). `NCKH_TYPING_MODE=natural` để tắt.
  - `textstats.py` tỉ lệ từ có dấu, lọc PII (email/SĐT/CCCD không có trong kịch bản), gỡ token `###`.
  - `score_runs.py` chấm offline (mặc định web KHÔNG chấm online vì đa số task có NL_ASSERTION cần LLM judge).
  - `task_plan.json` danh sách task — THAY bằng 18–24 task đã Việt hóa.

## Chạy local
```bash
git clone https://github.com/SEACrowd/SEATauBench && cd SEATauBench   # đã kiểm tra ở commit 312f3e6
uv venv -p 3.12 && uv pip install -e ".[gym]" fastapi jinja2 python-multipart uvicorn
export SEATAU_DIR=$PWD NCKH_ADMIN_TOKEN=<bí mật> NCKH_SESSION_SECRET=<bí mật> \
       NCKH_AGENT_LLM=<model litellm> NCKH_DATA_DIR=$HOME/nckh_data  # + API key của nhà cung cấp
uvicorn main:app --app-dir <đường dẫn>/web/app --workers 1 --port 8000   # BẮT BUỘC 1 worker
# tạo mã: curl -X POST -H "x-admin-token: $NCKH_ADMIN_TOKEN" -d n=5 localhost:8000/admin/codes
# admin:  http://localhost:8000/admin?token=...
# chấm:   python <web>/app/score_runs.py --data-dir $NCKH_DATA_DIR
```
Thử không tốn API: `NCKH_AGENT_LLM_ARGS='{"temperature":0,"mock_response":"Dạ em kiểm tra ạ."}'`.

## Test
```bash
cd SEATauBench && python -m pytest <web>/viet_gym/test_viet_gym_env.py <web>/app/tests/test_app.py -q
```

## Chưa làm / cần quyết
- Consent là BẢN NHÁP (thời hạn lưu, thù lao, tên nhà cung cấp LLM chưa điền); cần GVHD duyệt.
- Chưa chốt agent model; chưa có HTTPS/deploy; chưa có SSE (agent trả lời một lần khi xong lượt).
- Script Việt hóa tên/địa chỉ task (phần c) chưa có: task hiện vẫn có tên kiểu "Yusuf Rossi".
- Env sống trong RAM: restart server làm mất hội thoại dở (được đánh dấu `lost_session`).
