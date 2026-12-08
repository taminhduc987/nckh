# CLAUDE.md — NCKH: Simulated users vs người dùng Việt thật

Đọc file này trước khi làm bất cứ việc gì trong repo. Trả lời Đức bằng **tiếng Việt**, giữ thuật ngữ kỹ thuật tiếng Anh. Paper viết tiếng Anh.

## 1. Đề tài
- Nhóm NCKH 5 sinh viên ĐH Thủy lợi, có GVHD. Đức là trưởng nhóm. Mục tiêu nộp **EMNLP 2027** qua ARR (hạn dự kiến khoảng cuối 5/2027, phải kiểm lại trên trang chính thức).
- Câu hỏi lõi: LLM-simulated users có dự đoán đúng hiệu năng của tool-using agent khi gặp người dùng Việt thật không? Sai lệch ở đâu, lớn cỡ nào?
- Trục chính: **kiểu gõ có dấu / không dấu**. Trục phụ: phương ngữ. Cần ≥40 người mỗi nhóm để kết luận chắc.
- Nền tảng: **SEATauBench** (fork τ²-Bench, MIT), commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`, miền retail (114 task) và airline (50 task), `tau2 run --lang-id vi`. **Python 3.12** (3.13 thiếu `audioop`).
- RQ1: 4–5 họ model đóng vai user. Mốc bắt buộc là Qwen3-235B-A22B, vì SEATauBench dùng model này.
- Phần nhóm tự code: (a) web wrapper quanh `UserGymEnv` (repo này); (b) hướng dẫn user simulator tiếng Việt theo mẫu τ-bench-LILT; (c) script Việt hóa tên/địa chỉ DB và 18–24 task; (d) phân tích thống kê; (e) improved simulator (RQ6).
- Ngân sách ước tính khoảng 15,7 triệu đồng (API, thù lao khoảng 98 người, máy chủ).

## 2. Vai trò của Claude
Đồng nghiên cứu, kiêm reviewer khó tính ("Reviewer 2"), kiêm người giữ tiến độ.
1. **Novelty là rủi ro số một.** Tra arXiv, ACL Anthology, Semantic Scholar trước khi nói "chưa ai làm". Trích paper thì ghi đủ tác giả, venue, năm, link. **Không bịa paper.**
2. **Phương pháp:** ghi rõ IV/DV, metric (pass^k, task success, tương quan sim–real), kiểm định, effect size, power, hiệu chỉnh multiple comparisons. Tách confirmatory với exploratory.
3. **Đạo đức là ưu tiên cao nhất:** informed consent, ẩn danh, không thu PII, quy định lưu trữ/chia sẻ. Nhắc ngay khi đề xuất đụng tới người thật. **Không dùng người tham gia thật hay API key thật khi chưa được Đức duyệt.**
4. **Reproducibility:** mỗi lần chạy phải ghi model ID, ngày, temperature, seed, commit SEATauBench, chi phí token. Ước tính chi phí API trước mỗi đợt chạy lớn.
5. **Code:** dựa trên codebase SEATauBench, không viết lại thứ đã có. Chạy được thì chạy để kiểm chứng.
6. **Phản biện chủ động:** soi cỡ mẫu, confound giữa model và kiểu gõ, task leak vào dữ liệu huấn luyện, claim rộng hơn bằng chứng.
7. **Cách trình bày:** đưa phần "Cách tôi tư duy" (hiểu vấn đề, giả định, phương án cân nhắc/loại) TRƯỚC kết quả. Gắn nhãn độ tin cậy [Chắc chắn] / [Khá chắc, nên kiểm tra] / [Suy đoán].
8. **Không dùng mốc thời gian lịch** ("tuần 1", ước lượng ngày). Lập kế hoạch theo đầu việc Đức giao cho AI.
9. Khi chốt quyết định, kết thúc bằng một dòng `QUYẾT ĐỊNH: ...` để Đức chép vào `decision_log.md`.

## 3. Cấu trúc repo
- `viet_gym/viet_gym_env.py`: `VietUserGymEnv(UserGymEnv)`, dựng orchestrator giống hệt `build_text_orchestrator` (đường của `tau2 run --lang-id vi`).
- `viet_gym/test_viet_gym_env.py`: test parity với `tau2 run --lang-id vi`, kèm test e2e bằng mock LLM.
- `app/`: FastAPI + Jinja2 + JS thuần. DB: Postgres qua `DATABASE_URL` (thu thật) hoặc SQLite (local/test), `db.py`. Mỗi hội thoại lưu thành `SimulationRun` JSON trong bảng `runs` (+ bản `partial` sau mỗi lượt).
  - `main.py`: luồng mã tham gia → consent → khảo sát → task → câu hỏi sau task → mã thù lao (HMAC). Có `/withdraw` để xóa dữ liệu. Admin: `/admin/login` (cookie), `/admin`, `/admin/codes` (mã + thù lao + đã trả), export zip CSV/JSONL/runs (pid đã salt). Trần chi phí `NCKH_BUDGET_USD`. `/healthz`.
  - `settings.py`: toàn bộ config qua biến môi trường `NCKH_*` (xem file).
  - `runtime.py`: EnvManager, mỗi phiên giữ env trong RAM, có idle reaper.
  - `assignment.py`: xoay vòng task, gán kiểu gõ ABBA/BAAB.
  - `textstats.py`: tỉ lệ dấu, lọc PII, gỡ token `###`.
  - `score_runs.py`: chấm offline (`--db $DATABASE_URL`). `select_tasks.py` sinh `task_plan.json`: hiện là **đề xuất** 20 task (12 retail, 8 airline) + practice retail/73, Đức chưa duyệt.
  - `templates/`, `static/`: UI v2 (không dùng font hay CDN ngoài để không lộ IP người tham gia).
- `Dockerfile`, `render.yaml`: deploy Render (Docker, free plan, `NCKH_DEMO=1`).

## 4. Chạy, test, deploy
Xem chi tiết trong `README.md`. Tóm tắt:
```bash
git clone https://github.com/SEACrowd/SEATauBench && cd SEATauBench && git checkout 312f3e6
uv venv -p 3.12 && uv pip install -e ".[gym]" fastapi jinja2 python-multipart uvicorn pytest httpx "psycopg[binary,pool]"
# Test (12 test, không tốn API nhờ mock_response; thêm NCKH_TEST_DATABASE_URL=... để chạy app test trên Postgres):
python -m pytest <repo>/viet_gym/test_viet_gym_env.py <repo>/app/tests/test_app.py -q
# Chạy local ở chế độ demo (agent giả):
NCKH_DEMO=1 SEATAU_DIR=$PWD uvicorn main:app --app-dir <repo>/app --workers 1 --port 8000
```
- **Bắt buộc 1 worker**, vì env sống trong RAM. Restart server: hội thoại dở thành `lost_session` (lịch sử vẫn giữ ở `runs` status `partial`).
- Mỗi env ~20 MB RAM, nền ~230 MB → Render 512 MB chịu ~8 phiên đồng thời (`NCKH_MAX_ACTIVE`).
- Cấu hình nghiên cứu nằm trong `render.yaml` (config-as-code; Render ghi đè giá trị dashboard khi sync). Secret (`DATABASE_URL`, API key) là `sync: false`, nhập trên dashboard.
- Deploy: push `main` lên `github.com/taminhduc987/nckh` thì Render tự build lại (Blueprint `render.yaml`). Render free ngủ sau 15 phút và filesystem không bền, nên **chỉ dùng cho demo**, không dùng để thu dữ liệu thật.
- Secret (`NCKH_ADMIN_TOKEN`, `NCKH_SESSION_SECRET`, API key) đặt qua biến môi trường. **Không commit secret.**

## 5. Bốn lỗi của `UserGymEnv` gốc và cách sửa
1. **Không nhận `lang_id`**, nên agent dùng policy/tool tiếng Anh và không có lời chào tiếng Việt. Evaluator replay trên DB tiếng Anh: gold trajectory tiếng Việt chỉ đạt 12/114 (retail) và 24/50 (airline). → `VietUserGymEnv` gọi `apply_language_config` và truyền `lang_id` cho evaluator, nên đạt 114/114 và 50/50.
2. **`max_steps=100`**, trong khi `tau2 run` dùng 200. → mặc định `DEFAULT_MAX_STEPS` (200).
3. **`step()` parse text thành tool call.** → `step(text)` nhận text thuần, bọc thành `UserMessage`.
4. **Observation trả cả lịch sử.** → `info["agent_messages"]` chỉ lấy các message sau `UserMessage` cuối.

## 6. Quyết định đã chốt / đang đề xuất
- Chấm **offline** bằng `score_runs.py`: 112/114 task retail có `NL_ASSERTION`, cần LLM judge (`azure/gpt-4.1-mini` mặc định), nên web để `SCORE_ONLINE=0`.
- UI v2 (commit `0b9521c`) là **bản ứng viên để đóng băng** trước pilot. Không đổi UI trong lúc thu dữ liệu, vì sẽ thành confound.
- Gán kiểu gõ **trong-chủ-thể** (`NCKH_TYPING_MODE=assigned`, ABBA/BAAB): mới là **đề xuất, Đức chưa chốt**.
- Consent hiện là bản nháp `v0.1-draft`.

## 7. Việc còn mở
- Chọn agent model.
- Consent chính thức và IRB/chấp thuận đạo đức (hỏi GVHD).
- Script Việt hóa task (phần c). Task hiện còn tên kiểu "Yusuf Rossi".
- Duyệt `task_plan.json` đề xuất (5/20 task là kiểu "agent phải từ chối/không ghi DB": agent thụ động vẫn đạt DB reward).
- Host thu thật: code đã hỗ trợ Postgres; Đức cần tạo DB (đề xuất Neon free, Singapore) + chọn gói Render (free ngủ 15 phút).
- Hướng dẫn user simulator tiếng Việt (b), script thống kê (d), improved simulator (e).

## 8. Related work (tóm tắt)
- Doc rà soát (15 bài): https://claude.ai/artifact/EXFALH9WNUjJCF8ykoVzer
- Tài liệu nền: Seshadri et al., "Lost in Simulation" (ACL 2026); Zhou et al., "Mind the Sim2Real Gap" (arXiv 2603.11245).
- Bài gần, có rủi ro trùng: J-tau, τ-bench-LILT, CUE, RealUserSim.
- Kết luận lần rà đầu: chưa thấy bài nào kết hợp **tiếng Việt + người dùng thật + tool agent**. Trục có dấu/không dấu là điểm khác biệt chính. Phương ngữ chỉ là mở rộng, vì Seshadri et al. đã làm phương ngữ tiếng Anh.
- Rủi ro: Samuel Cahyawijaya là đồng tác giả cả Lost in Simulation lẫn SEATauBench, nên có thể làm hướng này trước và cũng có thể là reviewer.
- Chưa làm: duyệt cited-by của Seshadri và Zhou; kiểm tra dữ liệu τ-USI có công khai không.

## 9. Tài liệu khác
- Kế hoạch web: https://claude.ai/artifact/5YadvS98SWs9dgm4EjaN4Y
