# Hợp đồng dữ liệu export (data contract) — phiên bản schema `1.2`

File này mô tả **chính xác** những gì `/admin/export` (web thu dữ liệu) và `app/score_runs.py` xuất ra, để pipeline
phân tích (`analysis/`) đọc mà không phải đoán. Mọi thay đổi phá vỡ (xóa/đổi tên/đổi nghĩa/đổi thứ tự cột) phải:
1. tăng `EXPORT_SCHEMA_VERSION` trong `app/db.py`;
2. sửa `EXPORT_COLUMNS` trong `app/db.py` **và** bản sao trong `app/tests/test_app.py` (test khóa thứ tự cột);
3. cập nhật file này và báo người phụ trách `analysis/`.

Thêm cột mới ở **cuối** một bảng, hoặc thêm bảng/file mới, là thay đổi không phá vỡ (tăng phiên bản phụ `1.x`).

Nguồn sự thật trong code: `app/db.py` (`EXPORT_SCHEMA_VERSION`, `EXPORT_COLUMNS`, `SCORE_COLS`), `app/main.py`
(`admin_export`), `app/score_runs.py`. Test: `app/tests/test_app.py::test_full_flow_and_export`.

## 1. Cấu trúc file zip `nckh_export_<config_hash>_<YYYYmmdd-HHMM>.zip`

| File | Nội dung |
|---|---|
| `SCHEMA_VERSION` | một dòng, vd. `1.2` |
| `README.txt` | mô tả ngắn (tiếng Việt), trùng ý với file này |
| `run_config.jsonl` | mỗi dòng 1 cấu hình: `{"config_hash", "config_json", "created_at"}`; `config_json` là chuỗi JSON (mục 4) |
| `participants.csv/.jsonl` | 1 dòng / người tham gia chưa rút lui |
| `sessions.csv/.jsonl` | 1 dòng / (người × task), gồm cả task luyện tập |
| `turns.csv/.jsonl` | 1 dòng / tin nhắn của người tham gia |
| `post_task.csv/.jsonl` | 1 dòng / câu trả lời sau task chính |
| `scores.csv/.jsonl` | 1 dòng / phiên đã chấm offline (mục 3) |
| `withdrawn.csv/.jsonl` | (1.2) 1 dòng / phiên của người đã rút lui, cột duy nhất `session_id`. **Bắt buộc**: xóa các phiên này khỏi mọi bản export cũ đang giữ và loại khỏi phân tích |
| `runs/<session_id>.json` | `SimulationRun` JSON đầy đủ (định dạng của `tau2 run`, SEATauBench 312f3e6) của phiên kết thúc |
| `runs_partial/<session_id>.json` | `{"partial": true, "messages": [...]}`: lịch sử tới lượt cuối của phiên bị gián đoạn |

Quy ước chung:
- CSV mã hóa UTF-8 **có BOM** (đọc bằng `encoding="utf-8-sig"`), dấu phân cách `,`, giá trị rỗng = `NULL`.
- JSONL: cùng dữ liệu, giữ kiểu số; `NULL` là `null`.
- Thời gian: cột epoch giây UTC (`*_at`) và cột ISO-8601 UTC (`*_iso`, dạng `2026-12-08T13:00:00Z`).
- **Không có PII**: không tên, email, IP, mã tham gia thật. `pid` = `sha256(salt + mã tham gia)[:10]` với salt
  ngẫu nhiên **mới ở mỗi lần export** → `pid` KHÔNG ổn định giữa hai file export. Muốn nối hai lần export thì nối
  qua `sessions.id` (ổn định), không qua `pid`.
- Thứ tự cột CSV cố định như bảng dưới, kể cả khi DB cũ được migrate (cột lạ, nếu có, được nối **sau** cột đã cam kết).

## 2. Các bảng CSV

### `participants.csv`
| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `pid` | str(10) | mã giả, xem trên |
| `consent_version` | str | phiên bản trang consent đã đồng ý (vd. `v0.1-draft`) |
| `consent_iso` | ISO | lúc đồng ý |
| `finished` | 0/1 | đã làm xong mọi task |
| `age_band` | str | `18–22`, `23–29`, `30–39`, `40–49`, `50+` |
| `region` | str | `Bắc`, `Trung`, `Nam`, `Khác` (vùng phương ngữ tự khai) |
| `device` | str | `Điện thoại`, `Máy tính`, `Máy tính bảng` |
| `ime` | str | `Telex`, `VNI`, `Bàn phím điện thoại`, `Không dùng`, `Khác` |
| `habit` | str | thói quen gõ dấu: `Luôn có dấu` … `Luôn không dấu` (5 mức) |
| `shop_freq` | str | `Hàng tuần`, `Hàng tháng`, `Vài lần/năm`, `Hiếm khi` |
| `share_public` | 0/1 | (1.2) ô **tùy chọn** trong consent v1.0: 1 = đồng ý đưa hội thoại ẩn danh vào bộ dữ liệu công khai. 0 hoặc trống (người đồng ý trước 1.2) = **không** được công bố công khai, chỉ chia sẻ có kiểm soát (DMP) |

### `sessions.csv`
| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `id` | str(16) | session id, ổn định, khóa nối với mọi bảng khác và `runs/` |
| `participant` | str | `pid` |
| `config_hash` | str(12) | → `run_config.jsonl` |
| `domain` | str | `retail` \| `airline` |
| `task_id` | str | id task SEATauBench (bản `vi`) |
| `position` | int | 0 = luyện tập, 1..k = thứ tự làm |
| `is_practice` | 0/1 | 1 = luyện tập, **loại khỏi phân tích chính** |
| `typing_condition` | str | `co_dau` \| `khong_dau` (gán) \| `tu_nhien` (luyện tập / chế độ natural) |
| `started_at`, `ended_at` | epoch | |
| `end_reason` | str | `user_end` \| `agent_end` \| `max_steps` \| `idle_timeout` \| `lost_session` \| `error:<lý do>` |
| `n_user_turns` | int | số tin nhắn người tham gia |
| `reward` | float | 0/1, điền bởi `score_runs.py` (trống = chưa chấm). Chi tiết ở `scores.csv` |
| `agent_cost` | float | USD theo litellm |
| `prompt_tokens`, `completion_tokens` | int | của agent |
| `agent_llm` | str | model litellm của agent |
| `error` | str | lỗi hệ thống (nếu có) |
| `started_iso`, `ended_iso` | ISO | |
| `llm_retries` | int | tổng số lần thử lại LLM agent do lỗi tạm thời (429/5xx/timeout) trong phiên; trống = phiên trước schema 1.1. Phiên có retry > 0 có độ trễ cao hơn: nên dùng làm covariate/báo cáo riêng khi phân tích độ trễ, hài lòng |

### `turns.csv`
`session_id, turn, sent_at, n_chars, diacritic_ratio, compose_ms, n_deletes, n_paste_blocked, agent_latency_ms, agent_cost, sent_iso, llm_retries`
- `diacritic_ratio`: tỉ lệ từ có dấu trong tin nhắn (`app/textstats.py`), 0..1 (biến kiểm tra tuân thủ điều kiện gõ).
- `compose_ms`: từ ký tự đầu tới lúc gửi; `n_deletes`: số lần xóa; `n_paste_blocked`: số lần dán bị chặn.
- `agent_latency_ms`: thời gian agent trả lời lượt đó; `agent_cost`: chi phí agent của riêng lượt đó (USD).
- `llm_retries`: số lần thử lại LLM trong lượt đó (`agent_latency_ms` đã gồm thời gian chờ backoff).
- Nội dung tin nhắn KHÔNG nằm ở đây mà trong `runs/`.

### `post_task.csv`
`session_id, solved, satisfaction, scenario_clear, followed_typing, comment, created_iso`
- `solved`: `Xong` | `Một phần` | `Chưa`; `satisfaction`: `1`..`5`; `scenario_clear`: `Rất dễ` | `Dễ` | `Hơi khó` | `Khó`;
  `followed_typing`: `Có` | `Phần lớn` | `Không`; `comment`: tự do (có thể rỗng).

## 3. `scores.csv` (kết quả chấm, `app/score_runs.py`)

Chấm bằng **đúng** `tau2.evaluator.evaluator.evaluate_simulation` của SEATauBench 312f3e6 với `lang_id` +
`lang_components` của phiên (giống `tau2 run --lang-id vi`): evaluator replay hội thoại trên DB tiếng Việt.

| Cột | Ý nghĩa |
|---|---|
| `session_id` | khóa |
| `scored_at` | ISO UTC |
| `scorer_version` | `nckh-scoring-1` (đổi khi đổi cách gọi evaluator) |
| `eval_type` | `all` (= tau2 run: DB/ENV + ACTION + COMMUNICATE + NL theo `reward_basis`) \| `env` (chỉ DB) |
| `judge_llm` | model judge NL_ASSERTION (`azure/gpt-4.1-mini` = mặc định upstream; `stub` = test, không hợp lệ cho phân tích) |
| `judge_args` | JSON args của judge (vd. `{"temperature": 0.0}`) |
| `judge_calls`, `judge_cost` | số lần gọi + USD của judge cho phiên này |
| `seatau_commit` | commit SEATauBench lúc chấm |
| `tau2_data_dir` | `TAU2_DATA_DIR` lúc chấm (rỗng = data gốc; overlay Việt hóa = `/opt/nckh_vi_data`...) |
| `termination_reason` | của SimulationRun: `user_stop`, `agent_stop`, `max_steps`, ... (khác `user_stop`/`agent_stop` → reward 0) |
| `reward` | 0/1, tích các thành phần thuộc `reward_basis` |
| `reward_basis` | vd. `DB,NL_ASSERTION` (retail), `DB,COMMUNICATE` (airline) |
| `db_reward`, `env_assertion_reward`, `action_reward`, `communicate_reward`, `nl_reward` | từng thành phần (trống = không áp dụng) |
| `n_nl_assertions`, `n_nl_met` | số NL assertion và số đạt (trống nếu task không chấm NL) |
| `language_correctness` | tỉ lệ lượt agent trả lời đúng ngôn ngữ (SEATauBench; không nằm trong reward) |

**Chấm lại run mô phỏng (simulated users)**: `score_runs.py --tau2-results <file> --out sim_scores.csv` xuất CSV với
các cột `source, results_file, task_id, trial, seed, original_reward` + toàn bộ cột `scores` ở trên + `error`.
`session_id` = id của simulation. **So sim–real chỉ hợp lệ khi `judge_llm`, `judge_args`, `seatau_commit`,
`tau2_data_dir` trùng nhau giữa hai nguồn.**

## 4. `run_config` (`config_json`)
Các khóa: `seatau_commit, app_commit, python, litellm, demo, agent_llm, agent_llm_args, seed, lang_id,
lang_components, max_steps, max_errors, typing_mode, tasks_per_participant, task_plan, asset_sha256_16, vietnamize`.
- `asset_sha256_16`: sha256[:16] của `policy.md, tools.json, db.json, tasks.json` bản `vi` mỗi domain → biết chắc
  dùng bản gốc hay bản Việt hóa.
- `vietnamize`: `null` (data gốc) hoặc `{version, seed, domains, lang, out{<domain>{db.json,tasks.json sha256}}, vi_names_sha256}`.
- `task_plan`: nguyên văn `app/task_plan.json`, gồm cờ `passive_db_pass` (mục 5).
- Đổi bất kỳ khóa nào → `config_hash` mới. Phân tích nên lọc theo `config_hash`.

## 5. Cờ task `passive_db_pass` (báo cáo riêng)
`app/task_plan.json` có `passive_db_pass: true` cho task mà **agent không làm gì vẫn đạt điểm DB** (task "phải từ
chối / chỉ trả lời", gold không ghi DB). Sinh bởi `viet_gym/verify_gold.py --annotate-task-plan`. Với task plan đề
xuất hiện tại có 5/20 task: `retail/67, airline/41, airline/36, airline/1, airline/45`.
Toàn bộ benchmark: 11/114 retail, 24/50 airline. Phân tích chính nên báo cáo task success **tách riêng** nhóm này
(hoặc chỉ tính khi `reward_basis` có thành phần phân biệt được như NL_ASSERTION/COMMUNICATE).

## 6. Dữ liệu Việt hóa (`scripts/vietnamize/`)
Overlay `TAU2_DATA_DIR` chỉ thay `tau2/domains/{retail,airline}/vi/{db.json,tasks.json}`; ánh xạ ghi ở
`<overlay>/nckh_vietnamize_manifest.json` (theo domain). Retail: tên, user_id/email (đổi phần chữ, giữ phần số),
địa chỉ (giữ zip). Airline: chỉ tên (user, saved_passengers, passengers), user_id, email; địa chỉ và thành phố
sân bay giữ nguyên. `task_id`, order/reservation/item/product/payment id không đổi. Trong `runs/` của phiên dùng
overlay, tên/địa chỉ là bản Việt. `run_config.vietnamize` cho biết phiên có dùng overlay hay không.

## 7. Lịch sử phiên bản
- `1.0` (PR "Nối agent thật và chấm điểm gốc"): khóa cột 5 bảng CSV, thêm `scores.csv`, `SCHEMA_VERSION`;
  các bảng cũ giữ nguyên cột và thứ tự như trước PR (DB tạo mới).
- `1.1` (PR retry 429/5xx): thêm cột `llm_retries` vào CUỐI `sessions.csv` và `turns.csv` (cột cũ giữ nguyên thứ tự).
  Trong `runs/`, `AssistantMessage.usage.nckh_llm_retries` ghi số retry của từng lời gọi.
- `1.2` (PR sửa DMP G1/G2/G4 + consent v1.0): thêm cột `share_public` vào CUỐI `participants.csv` (sau các cột
  khảo sát); thêm file `withdrawn.csv/.jsonl` (`session_id` của phiên đã rút lui: DB giữ tombstone, không mã tham
  gia, không thời điểm). `post_task.comment` từ bản này đã qua bộ lọc PII (bản cũ thì chưa: vẫn phải rà tay).
