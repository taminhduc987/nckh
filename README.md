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
  - `db.py` một lớp DB cho cả SQLite (local/test) và PostgreSQL (`DATABASE_URL`, thu dữ liệu thật).
    Bảng `runs` giữ SimulationRun JSON đầy đủ (`final`) và bản `partial` cập nhật sau mỗi lượt,
    nên server restart giữa chừng không làm mất hội thoại (phiên đó thành `lost_session`).
  - `score_runs.py` chấm offline bằng evaluator gốc SEATauBench (DB + ACTION + COMMUNICATE + NL_ASSERTION), judge
    cấu hình được, ghi bảng `scores`; `--tau2-results` chấm lại run mô phỏng cùng judge (xem `docs/data_contract.md`).
  - `pilot.py` pilot end-to-end (agent LLM thật + user simulator gốc, không có người thật), in ước tính chi phí trước.
- `viet_gym/scoring.py`, `viet_gym/verify_gold.py` — gold trajectory vi: 114/114 retail, 50/50 airline.
- `scripts/vietnamize/` — Việt hóa tên/địa chỉ retail + tên airline thành overlay `TAU2_DATA_DIR` (gold vẫn 114/114, 50/50).
- `docs/data_contract.md` — schema export (v1.0), khóa bằng test.
  - `select_tasks.py` sinh `task_plan.json` theo tiêu chí ghi trong docstring (độ khó τ² gốc, độ dài kịch bản,
    phân tầng, seed). `task_plan.json` hiện là ĐỀ XUẤT 20 task (12 retail + 8 airline) + 1 practice.
  - Admin (`/admin`, đăng nhập bằng token): tiến độ theo task × kiểu gõ, chi phí/token, cảnh báo cấu hình,
    tạo mã, danh sách mã + mã thù lao + đánh dấu đã trả (`/admin/codes`), export zip (CSV + JSONL + runs + README).

## Biến môi trường chính
| Biến | Ý nghĩa |
|---|---|
| `DATABASE_URL` | Postgres (Neon/Render...). Trống = SQLite trong `NCKH_DATA_DIR` (mất khi Render deploy lại). |
| `NCKH_DEMO` | `1` = agent trả lời câu cố định, có nút "Thử bản demo". `0` = gọi LLM thật. |
| `NCKH_AGENT_LLM`, `NCKH_AGENT_LLM_ARGS` | model litellm của agent + args (temperature...). + API key của nhà cung cấp. |
| `NCKH_BUDGET_USD` | trần chi phí agent toàn đợt; vượt thì không mở phiên mới. |
| `NCKH_LLM_RETRIES`, `NCKH_LLM_BACKOFF_BASE_S`, `NCKH_LLM_BACKOFF_MAX_S` | retry LLM khi 429/5xx/timeout (mặc định 6 lần, backoff 2 s × 2^n, trần 60 s, full jitter). Xem `viet_gym/llm_retry.py`. |
| `NCKH_SEED`, `NCKH_TYPING_MODE`, `NCKH_TASKS_PER_PARTICIPANT`, `NCKH_MAX_ACTIVE` | xem `settings.py`. |
| `NCKH_ADMIN_TOKEN`, `NCKH_SESSION_SECRET` | secret. KHÔNG đổi SESSION_SECRET giữa đợt (mã thù lao phụ thuộc). |
| `NCKH_CONSENT_VERSION`, `NCKH_CONSENT_*` | phiên bản + các chỗ trống của trang consent (nhà cung cấp LLM, nơi lưu, thời hạn, thù lao, liên hệ). |

Mọi tham số ảnh hưởng kết quả (commit SEATauBench, commit app, model, args, seed, lang_id, max_steps,
task_plan, hash tài sản tiếng Việt, phiên bản litellm) gộp vào `run_config` → `config_hash`; mỗi phiên ghi
`config_hash`, `agent_llm`, `agent_cost`, `prompt_tokens`, `completion_tokens`; mỗi lượt ghi `agent_cost`.

## Chạy local
```bash
git clone https://github.com/SEACrowd/SEATauBench && cd SEATauBench   # đã kiểm tra ở commit 312f3e6
uv venv -p 3.12 && uv pip install -e ".[gym]" fastapi jinja2 python-multipart uvicorn
export SEATAU_DIR=$PWD NCKH_ADMIN_TOKEN=<bí mật> NCKH_SESSION_SECRET=<bí mật> \
       NCKH_AGENT_LLM=<model litellm> NCKH_DATA_DIR=$HOME/nckh_data  # + API key của nhà cung cấp
uvicorn main:app --app-dir <đường dẫn>/web/app --workers 1 --port 8000 --no-access-log   # BẮT BUỘC 1 worker; không ghi IP vào log
# tạo mã: curl -X POST -H "x-admin-token: $NCKH_ADMIN_TOKEN" -d n=5 localhost:8000/admin/codes
# admin:  http://localhost:8000/admin?token=...
# chấm:   python <web>/app/score_runs.py --db "$DATABASE_URL"   (hoặc --data-dir $NCKH_DATA_DIR)
```
Thử không tốn API: `NCKH_AGENT_LLM_ARGS='{"temperature":0,"mock_response":"Dạ em kiểm tra ạ."}'`.

## Test
```bash
cd SEATauBench && python -m pytest <repo>/viet_gym/test_viet_gym_env.py <repo>/viet_gym/test_llm_retry.py <repo>/app/tests/test_app.py \
    <repo>/scripts/vietnamize/test_vietnamize.py -q        # ~8 phút, không gọi API
# chạy test app trên Postgres thật (XÓA các bảng trong DB đó):
NCKH_TEST_DATABASE_URL=postgresql://... python -m pytest <web>/app/tests/test_app.py -q
```

## Chưa làm / cần quyết
- Consent là BẢN NHÁP (thời hạn lưu, thù lao, tên nhà cung cấp LLM chưa điền); cần GVHD duyệt.
- Chưa chốt agent model; chưa có SSE (agent trả lời một lần khi xong lượt).
- Việt hóa: retail + airline xong (overlay, chưa bật trên web); chờ Đức duyệt quy ước tên + cách tra cứu tên không dấu.
- Env sống trong RAM: restart server làm hội thoại dở không tiếp tục được (`lost_session`), nhưng lịch sử tới
  lượt cuối vẫn còn trong bảng `runs` (status `partial`). Render free ngủ/deploy lại → dùng gói trả phí khi thu thật.
