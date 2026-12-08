# `analysis/` — Pipeline so sánh Simulated Users vs Người dùng Việt thật (SEATauBench)

Thư mục này chứa toàn bộ pipeline chạy simulated user, nạp dữ liệu thống nhất (`sim` + `real`), phân tích thống kê (bám sát metric của **SEATauBench / τ²-Bench**), và kiểm thử bằng dữ liệu giả. Không chỉnh sửa mã nguồn web (`app/`, `viet_gym/`).

## 1. Kiến trúc thư mục

- `configs/sim_models.yaml`: Cấu hình tái lập (commit SEATauBench `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`, `lang_id: vi`, `max_steps: 200`, `seed: 300`, `num_trials: 4`, 5 họ model user bắt buộc có `Qwen3-235B-A22B`, bảng giá token để ước tính chi phí API, tập pilot 2 task).
- `prompts/user_instructions_co_dau.md` & `prompts/user_instructions_khong_dau.md`: Biến thể hướng dẫn user simulator tiếng Việt có dấu / không dấu (theo khung τ²-Bench / τ-bench-LILT, giữ nguyên control token `###STOP###`, `###OUT-OF-SCOPE###`, `###TRANSFER###`).
- `run_sim.py`: Runner chạy simulated user trên cùng `app/task_plan.json`, cùng `agent_llm`, cùng commit SEATauBench (`tau2 run --lang-id vi`). Hỗ trợ `--estimate-cost`, `--dry-run`, `--pilot` (2 task: `retail/67` + `airline/17`). Tiêm biến thể `co_dau`/`khong_dau` ở runtime mà **không sửa file trong repo SEATauBench**, xuất `run_manifest.json` đầy đủ để tái lập.
- `metrics.py`: Công thức chuẩn τ²-Bench / SEATauBench (`is_successful`, `pass_hat_k` tổ hợp không chệch $\binom{c}{k}/\binom{n}{k}$, macro-average theo task + cluster bootstrap 95% CI, và `diacritic_ratio` đồng nhất với `app/textstats.py`).
- `loader.py`: Loader đọc chung cả **web export thật** (`.zip` hoặc thư mục giải nén từ `/admin/export`) và **kết quả simulated user** (`run_manifest.json` + `tau2` Results JSON) về một bảng chuẩn hóa (`UNIFIED_COLUMNS`).
- `stats_analysis.py`: Pipeline phân tích thống kê tách bạch **Confirmatory** và **Exploratory**:
  - **Confirmatory** (hiệu chỉnh **Holm-Bonferroni** trên họ giả thuyết chính):
    - `H1`: Chênh lệch overall success rate giữa anchor sim (`Qwen3-235B-A22B`) và người thật (`real`).
    - `H2a` / `H2b`: Ảnh hưởng kiểu gõ (`co_dau` vs `khong_dau`) trên người thật và trên anchor sim.
    - `H3`: Tương tác `source × condition` trong **mixed-effects logistic regression** (`success ~ source * condition + (1 | participant_id) + (1 | task_key)` dùng `BinomialBayesMixedGLM.fit_vb()`, kèm xuất `glmer_input.csv` + `verify_glmer.R` để đối chiếu Laplace/AGQ bằng `lme4::glmer`).
    - `H4`: Tương quan sim–real theo task (Spearman $\rho$, kèm Pearson $r$, Kendall $\tau$, MAE, bias) với bootstrap 95% CI.
    - Effect size: Risk Difference, Cohen's $h$, Odds Ratio + cluster bootstrap 95% CI.
  - **Exploratory** (tách riêng, không gộp vào họ FWER confirmatory; báo cáo BH-FDR riêng):
    - So sánh toàn bộ 5 họ model user × kiểu gõ, chia theo miền (`retail` vs `airline`), manipulation check (`mean_diacritic_ratio`), phân nhóm người thật (`region`, `device`, `ime`, `habit`, `position`), lý do kết thúc phiên.
- `synthetic_data.py` & `tests/`: Bộ sinh dữ liệu giả đúng schema export thật + `tau2 run` và test suite `pytest`.

## 2. Data Contract suy ra từ Web Export (`app/main.py:/admin/export`)

Vì chưa có `docs/data_contract.md`, schema đầu vào của dữ liệu thật được suy trực tiếp từ `app/main.py`, `app/db.py`, `app/runtime.py`, và `app/tests/test_app.py`:

| File trong zip export | Các cột chính | Ghi chú |
|---|---|---|
| `run_config.jsonl` | `config_hash`, `config_json` (JSON string), `created_at` | Chứa `seatau_commit`, `agent_llm`, `seed`, `lang_id`, `max_steps`, `task_plan` |
| `participants.csv/.jsonl` | `pid`, `consent_version`, `consent_iso`, `finished`, `age_band`, `region`, `device`, `ime`, `habit`, `shop_freq` | `pid` là SHA-256 có salt ngẫu nhiên mỗi lần export |
| `sessions.csv/.jsonl` | `id`, `participant` (`=pid`), `config_hash`, `domain`, `task_id`, `position`, `is_practice`, `typing_condition`, `started_at`, `ended_at`, `end_reason`, `n_user_turns`, `reward`, `agent_cost`, `prompt_tokens`, `completion_tokens`, `agent_llm`, `error` | `is_practice=1` bị loại mặc định khỏi phân tích chính |
| `turns.csv/.jsonl` | `session_id`, `turn`, `sent_at`, `n_chars`, `diacritic_ratio`, `compose_ms`, `n_deletes`, `n_paste_blocked`, `agent_latency_ms`, `agent_cost` | Dùng cho manipulation check kiểu gõ & covariate |
| `post_task.csv/.jsonl` | `session_id`, `solved`, `satisfaction`, `scenario_clear`, `followed_typing`, `comment` | Khảo sát sau mỗi task chính |
| `runs/<session_id>.json` | `SimulationRun` JSON chuẩn `tau2 run` | Dùng làm fallback lấy `reward_info.reward` nếu `sessions.reward` trống |

## 3. Cách chạy

```bash
# Cài dependencies (Python 3.12)
pip install -r analysis/requirements.txt

# 1. Chạy bộ test trên dữ liệu giả (không tốn API, không đụng dữ liệu thật)
pytest analysis/tests -v

# 2. Ước tính chi phí API cho pilot (2 task) và full (20 task)
python -m analysis.run_sim --estimate-cost

# 3. Dry-run pilot 2 task (xuất manifest + lệnh tau2, chưa gọi API)
python -m analysis.run_sim --pilot --dry-run --out-dir analysis/out_pilot_dry

# 4. Chạy pilot 2 task thật (cần cài SEATauBench ở commit 312f3e6 và set API key)
python -m analysis.run_sim --pilot --seatau-dir /path/to/SEATauBench --out-dir analysis/out_pilot

# 5. Chạy pipeline phân tích thống kê
python -m analysis.stats_analysis \
  --real /path/to/nckh_export.zip \
  --sim analysis/out_sim \
  --task-plan app/task_plan.json \
  --out analysis/report_out
```
