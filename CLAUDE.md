# CLAUDE.md — NCKH: Simulated users vs người dùng Việt thật

Đọc file này trước khi làm bất cứ việc gì trong repo. Trả lời Đức bằng **tiếng Việt**, giữ thuật ngữ kỹ thuật tiếng Anh. Paper viết tiếng Anh.

## 1. Đề tài
- Nhóm NCKH 5 sinh viên ĐH Thủy lợi, có GVHD. Đức là trưởng nhóm. Mục tiêu nộp **EMNLP 2027** qua ARR (hạn dự kiến khoảng cuối 5/2027, phải kiểm lại trên trang chính thức).
- Câu hỏi lõi: LLM-simulated users có dự đoán đúng hiệu năng của tool-using agent khi gặp người dùng Việt thật không? Sai lệch ở đâu, lớn cỡ nào?
- Trục chính: **kiểu gõ có dấu / không dấu**. Trục phụ: phương ngữ. Cần ≥40 người mỗi nhóm để kết luận chắc.
- Nền tảng: **SEATauBench** (fork τ²-Bench, MIT), commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`, miền retail (114 task) và airline (50 task), `tau2 run --lang-id vi`. **Python 3.12** (3.13 thiếu `audioop`).
- RQ1: 4–5 họ model đóng vai user. Mốc bắt buộc là **Qwen3-235B-A22B-Instruct-2507** (checkpoint 07/2025, non-thinking; KHÔNG phải bản gốc Qwen3-235B-A22B), vì SEATauBench dùng đúng bản này (FP8, temperature 0.0). Đường gọi (Đức duyệt 2026-12-16): `docs/decisions/user_sim_qwen_route.md`.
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
9. Khi chốt quyết định, kết thúc bằng một dòng `QUYẾT ĐỊNH: ...` để chép vào `docs/decision_log.md` (nhật ký quyết định dùng chung của nhóm, sửa qua PR).

## 2a. Thành viên dùng AI khác
File này là tài liệu bối cảnh chung: AI nào cũng đọc được (Claude Code, Copilot, Cursor, Codex…). Các thành viên không bắt buộc dùng Claude. Brief giao việc trên Bảng việc tự kèm khối "Bối cảnh đề tài", nên không giả định Claude Project, skill hay memory.

## 2b. Phân công thư mục (mỗi người giao việc cho AI riêng, KHÔNG sửa thư mục của người khác)
- `app/`, `viet_gym/`, `scripts/vietnamize/`, `docs/data_contract.md`, `render.yaml`, `Dockerfile`: web thu dữ liệu + chấm điểm (Đức / "AI A").
- `analysis/`: phân tích thống kê (Cường). Đọc export theo `docs/data_contract.md`; **giữ ổn định schema export** (test khóa cột).
- `sim/`: chạy simulated users (Hưng).
- `docs/ethics/`: consent, IRB, quy định dữ liệu (Quỳnh).
- **Ranh giới sim/ và analysis/ (QD5, 16/12/2026, chi tiết `docs/decisions/qd5_sim_analysis_boundary.md`):** `sim/` sở hữu mọi thứ *tạo ra* dữ liệu mô phỏng (hướng dẫn user simulator `sim/guidelines/`, cách cắm vào `tau2 run --lang-id vi`, schema đầu ra `sim-interface-v1`, cấu hình giá model). `analysis/` chỉ *đọc file* theo schema (không import `sim`) và làm thống kê. Không có `analysis/run_sim.py` hay `analysis/prompts/`.
- Làm việc qua branch + PR, không push thẳng `main` (push `main` = Render deploy).

## 3. Cấu trúc repo
- `viet_gym/viet_gym_env.py`: `VietUserGymEnv(UserGymEnv)`, dựng orchestrator giống hệt `build_text_orchestrator` (đường của `tau2 run --lang-id vi`).
- `viet_gym/llm_retry.py`: bọc `generate` của agent (pilot bọc thêm user simulator) để 429/5xx/timeout được thử lại với exponential backoff + jitter thay vì kết thúc phiên (`NCKH_LLM_RETRIES`, mặc định 6). Số retry ghi vào `usage.nckh_llm_retries` và cột export `llm_retries` (schema 1.1).
- `viet_gym/test_viet_gym_env.py`: test parity với `tau2 run --lang-id vi`, kèm test e2e bằng mock LLM.
- `app/`: FastAPI + Jinja2 + JS thuần. DB: Postgres qua `DATABASE_URL` (thu thật) hoặc SQLite (local/test), `db.py`. Mỗi hội thoại lưu thành `SimulationRun` JSON trong bảng `runs` (+ bản `partial` sau mỗi lượt).
  - `main.py`: luồng mã tham gia → consent → khảo sát → task → câu hỏi sau task → mã thù lao (HMAC). Có `/withdraw` để xóa dữ liệu (giữ tombstone `withdrawn_sessions(session_id)` → `withdrawn.csv` trong export, DMP G2). Ô góp ý sau task qua `find_pii` (G1). Consent v1.0: tóm tắt 5 dòng + `/consent/full` + ô tùy chọn `c_share` → `participants.share_public`. Admin: `/admin/login` (cookie), `/admin`, `/admin/codes` (mã + thù lao + đã trả), export zip CSV/JSONL/runs (pid đã salt). Trần chi phí `NCKH_BUDGET_USD`. `/healthz`.
  - `settings.py`: toàn bộ config qua biến môi trường `NCKH_*` (xem file).
  - `runtime.py`: EnvManager, mỗi phiên giữ env trong RAM, có idle reaper.
  - `assignment.py`: xoay vòng task; kiểu gõ gắn với task (đổi sau mỗi vòng) nên mỗi task gặp cả hai điều kiện, thứ tự ABBA/BAAB. Cân bằng chính xác khi số người là bội của 10 (20 task, 4 task/người).
  - `textstats.py`: tỉ lệ dấu, lọc PII, gỡ token `###`.
  - `score_runs.py`: chấm offline bằng evaluator gốc (`viet_gym/scoring.py`): DB + ACTION + COMMUNICATE + NL_ASSERTION, judge cấu hình được (`--judge-llm`/`NCKH_JUDGE_LLM`, mặc định upstream `azure/gpt-4.1-mini`; `stub` = không gọi API). Ghi `sessions.reward` + bảng `scores`. `--tau2-results` chấm lại run mô phỏng **cùng judge**. Luôn in ước tính chi phí, cần `--yes` mới gọi API.
  - `pilot.py`: pilot end-to-end qua đúng luồng web, agent LLM thật + user simulator gốc (không có người thật). Không `--yes` thì chỉ ước tính chi phí.
- `viet_gym/scoring.py`, `viet_gym/verify_gold.py`: gold trajectory vi đạt 114/114 retail, 50/50 airline; đánh dấu task `passive_db_pass` (agent thụ động vẫn đạt DB) vào `task_plan.json`.
- `scripts/vietnamize/`: Việt hóa tên/địa chỉ retail (114 task) + tên airline (50 task) thành overlay `TAU2_DATA_DIR` (không sửa SEATauBench); gold vẫn 114/114, 50/50. Tool tra cứu tên so khớp CÓ DẤU (test ghi nhận rủi ro cho điều kiện không dấu). Docker build sẵn ở `/opt/nckh_vi_data` (chỉ dùng khi đặt `TAU2_DATA_DIR`).
- `docs/data_contract.md`: hợp đồng schema export (hiện `1.2`). `select_tasks.py` sinh `task_plan.json`: hiện là **đề xuất** 20 task (12 retail, 8 airline) + practice retail/73, Đức chưa duyệt.
  - `templates/`, `static/`: UI v2 (không dùng font hay CDN ngoài để không lộ IP người tham gia).
- `Dockerfile`, `render.yaml`: deploy Render (Docker, free plan, `NCKH_DEMO=1`).

## 4. Chạy, test, deploy
Xem chi tiết trong `README.md`. Tóm tắt:
```bash
git clone https://github.com/SEACrowd/SEATauBench && cd SEATauBench && git checkout 312f3e6
uv venv -p 3.12 && uv pip install -e ".[gym]" fastapi jinja2 python-multipart uvicorn pytest httpx "psycopg[binary,pool]"
# Test (không tốn API nhờ mock_response/judge stub; ~8 phút vì kiểm gold 164 task + overlay; thêm NCKH_TEST_DATABASE_URL=... để chạy app test trên Postgres):
python -m pytest <repo>/viet_gym/test_viet_gym_env.py <repo>/viet_gym/test_llm_retry.py <repo>/app/tests/test_app.py <repo>/scripts/vietnamize/test_vietnamize.py -q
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
- Chấm **offline** bằng `score_runs.py`: 112/114 task retail có `NL_ASSERTION` trong reward_basis (thực tế 40 task có assertion, cần LLM judge `azure/gpt-4.1-mini` mặc định), nên web để `SCORE_ONLINE=0`. Airline: DB + COMMUNICATE, không cần judge.
- Sim và real phải chấm cùng judge + cùng `TAU2_DATA_DIR`.
- UI v2 (commit `0b9521c`) là **bản ứng viên để đóng băng** trước pilot. Không đổi UI trong lúc thu dữ liệu, vì sẽ thành confound.
- Gán kiểu gõ **trong-chủ-thể** (`NCKH_TYPING_MODE=assigned`, ABBA/BAAB) là thiết kế chính (QD3, chốt 2026-12-16 theo ủy quyền của Đức); kiểu gõ tự nhiên chỉ exploratory; mục tiêu N ≥ 80. Chi tiết: `docs/decisions/qd3_typing_assignment.md`.
- **Tra cứu tên không phân biệt dấu** (QD4, chốt 2026-12-16): `NCKH_NAME_LOOKUP=fold` cho web, sim và chấm điểm (`viet_gym/name_lookup.py`); `exact` chỉ để ablation. Staging bật `TAU2_DATA_DIR=/opt/nckh_vi_data` + `fold` (WEB4, chờ duyệt).
- **Danh sách 20 task** (QD2, Đức duyệt 2026-12-16): giữ nguyên `task_plan.json` (seed 300) + practice retail/73, giữ cả 5 task `passive_db_pass`. Chi tiết: `docs/decisions/qd2_task_plan.md`.
- Consent: template web theo `docs/ethics/consent_v1.0.md` (biến `NCKH_CONSENT_*`, thêm `SUPERVISOR`, `CUTOFF`, `ETHICS_CONTACT`); version vẫn `*-draft` tới khi GVHD duyệt. Log: Docker chạy `--no-access-log`, lỗi chỉ log loại + stack, không log thông điệp (G4).
- **Paper viết trong repo `paper/`** (2026-12-16), sửa qua PR; Overleaf chỉ là bản sao để đọc/biên dịch khi cần.
- **Agent + judge (Đức duyệt 2026-12-16, trên giấy):** agent `claude-haiku-5-5` (không gửi temperature, tắt thinking), dự phòng `gpt-6-luna` (`reasoning_effort=none`), cuối cùng `gpt-5.4-mini`. Judge `gpt-6-luna`, luôn khác họ với agent. Model cuối chốt sau cổng pilot sim tiếng Việt. litellm mà SEATauBench pin (<1.82.7) chưa biết Haiku 5.5/GPT-6 Luna, phải kiểm ở cổng pilot. `gpt-4.1-mini` (mặc định cũ của agent và judge) bị OpenAI tắt ngày 14/01/2027. Chi tiết: `docs/decisions/qd1_agent_model.md`.
- **User sim mốc (Đức duyệt 2026-12-16):** `Qwen3-235B-A22B-Instruct-2507`, FP8, `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507`, chốt cứng provider, temperature 0.0, top_p 1.0. Dự phòng Parasail → Bedrock → tự host vLLM. Không trộn provider trong một điều kiện. litellm 1.82.6 ghi giá Qwen cũ, phải `register_model` giá thật. Vertex MaaS, Together serverless, Alibaba đã gỡ Instruct-2507. Chi tiết: `docs/decisions/user_sim_qwen_route.md`.
- **Cổng vốn (Đức duyệt 2026-12-16):** xin vốn sớm, chi tiền muộn. Mọi khoản chi thật (API trả phí, host trả phí, thù lao) chỉ sau cổng vốn nv5 trên Bảng việc. Ba ngoại lệ: pl0 (sim, trần 3 USD), pl2 (pilot nhỏ, trần khoảng 5 USD), sim2q (phần Qwen của RQ1, sim, trần 2 USD).

## 7. Việc còn mở
- Cổng pilot agent pl0 (Haiku 5.5 vs GPT-6 Luna, sim, không người thật, user Qwen3-Instruct-2507 qua DeepInfra) + kiểm litellm (cả đăng ký giá thật cho Qwen); sau đó mới đổi `NCKH_AGENT_LLM`/`NCKH_JUDGE_LLM` trong `render.yaml` và config `sim/`, `analysis/`.
- Consent chính thức và IRB/chấp thuận đạo đức (hỏi GVHD).
- Việt hóa: đã bật trên staging (WEB4), chờ người duyệt trên Bảng việc.
- No-op/empty-run evaluation cho 5 task `passive_db_pass` bằng judge hợp lệ trước pre-registration (theo QD2).
- Host thu thật: code đã hỗ trợ Postgres; Đức cần tạo DB (đề xuất Neon free, Singapore) + chọn gói Render (free ngủ 15 phút).
- Hướng dẫn user simulator tiếng Việt (b): SIM1 chờ người duyệt trên Bảng việc, chưa có trên `main`. Script thống kê (d), improved simulator (e).

## 8. Related work (tóm tắt)
- Doc rà soát (15 bài): https://claude.ai/artifact/EXFALH9WNUjJCF8ykoVzer
- Tài liệu nền: Seshadri et al., "Lost in Simulation" (ACL 2026); Zhou et al., "Mind the Sim2Real Gap" (arXiv 2603.11245).
- Bài gần, có rủi ro trùng: J-tau, τ-bench-LILT, CUE, RealUserSim.
- Kết luận lần rà đầu: chưa thấy bài nào kết hợp **tiếng Việt + người dùng thật + tool agent**. Trục có dấu/không dấu là điểm khác biệt chính. Phương ngữ chỉ là mở rộng, vì Seshadri et al. đã làm phương ngữ tiếng Anh.
- Rủi ro: Samuel Cahyawijaya là đồng tác giả cả Lost in Simulation lẫn SEATauBench, nên có thể làm hướng này trước và cũng có thể là reviewer.
- Chưa làm: duyệt cited-by của Seshadri và Zhou; kiểm tra dữ liệu τ-USI có công khai không.

## 9. Tài liệu khác
- Kế hoạch web: https://claude.ai/artifact/5YadvS98SWs9dgm4EjaN4Y
