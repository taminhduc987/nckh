# `analysis/` — Pipeline phân tích so sánh Simulated Users vs Người dùng Việt thật (SEATauBench)

Thư mục này chứa pipeline nạp dữ liệu thống nhất (`sim` + `real`), phân tích thống kê (bám sát metric của **SEATauBench / τ²-Bench**), và kiểm thử bằng dữ liệu giả. Không chỉnh sửa mã nguồn web (`app/`, `viet_gym/`) và không import mã của `sim/` (theo `docs/decisions/qd5_sim_analysis_boundary.md`).

## 1. Kiến trúc thư mục

- `metrics.py`: Công thức chuẩn τ²-Bench / SEATauBench (`is_successful`, `pass_hat_k` tổ hợp không chệch $\binom{c}{k}/\binom{n}{k}$, macro-average theo task + cluster bootstrap 95% CI, và `diacritic_ratio` đồng nhất với `app/textstats.py`).
- `loader.py`: Loader đọc chung cả **web export thật** (`.zip` hoặc thư mục giải nén từ `/admin/export`, khớp `docs/data_contract.md` schema `1.2`) và **kết quả simulated user** (`sim-interface-v1`: `sim_runs.jsonl`, `sim_turns.jsonl`, `manifest.json` do `sim/` sinh ra, hoặc fallback `tau2` Results JSON) về một bảng chuẩn hóa (`UNIFIED_COLUMNS`).
- `stats_analysis.py`: Pipeline phân tích thống kê tách bạch **Confirmatory** và **Exploratory**:
  - **Confirmatory** (hiệu chỉnh **Holm-Bonferroni** trên họ giả thuyết chính):
    - `H1`: Chênh lệch overall success rate giữa anchor sim (`Qwen3-235B-A22B`) và người thật (`real`).
    - `H2a` / `H2b`: Ảnh hưởng kiểu gõ (`co_dau` vs `khong_dau`) trên người thật và trên anchor sim.
    - `H3`: Tương tác `source × condition` trong **mixed-effects logistic regression** (`success ~ source * condition + (1 | participant_id) + (1 | task_key)` dùng `BinomialBayesMixedGLM.fit_vb()`, kèm xuất `glmer_input.csv` + `verify_glmer.R` để đối chiếu Laplace/AGQ bằng `lme4::glmer`).
    - `H4`: Tương quan sim–real theo task (Spearman $\rho$, kèm Pearson $r$, Kendall $\tau$, MAE, bias) với bootstrap 95% CI.
    - Effect size: Risk Difference, Cohen's $h$, Odds Ratio + cluster bootstrap 95% CI.
  - **Exploratory** (tách riêng, không gộp vào họ FWER confirmatory; báo cáo BH-FDR riêng):
    - So sánh toàn bộ 5 họ model user × kiểu gõ, chia theo miền (`retail` vs `airline`), manipulation check (`mean_diacritic_ratio`), phân nhóm người thật (`region`, `device`, `ime`, `habit`, `position`), lý do kết thúc phiên.
- `synthetic_data.py` & `tests/`: Bộ sinh dữ liệu giả khớp `docs/data_contract.md` (schema `1.2`) + QD1 (`anthropic/claude-haiku-5-5`, judge `gpt-6-luna`) và test suite `pytest`.
- `power_sim.py`: Mô phỏng power / cỡ mẫu & MDE (`pl4`) có seed cố định, nhận tham số từ export pilot (`--pilot-real`) và xuất `analysis/reports/power.md`.
- `preregistration.md`: Bản nháp kế hoạch phân tích đăng ký trước (`pt1`) cho OSF.

## 2. Hợp đồng dữ liệu đầu vào

- **Dữ liệu thật (web export):** đọc theo `docs/data_contract.md` (schema `1.0`–`1.2`), gồm `llm_retries` (1.1), `share_public` (1.2), tự động loại các phiên trong `withdrawn.csv/.jsonl` (1.2), và loại phiên `is_practice=1` mặc định.
- **Dữ liệu mô phỏng (`sim/`):** đọc qua file theo `docs/decisions/qd5_sim_analysis_boundary.md` (`sim_runs.jsonl`, `sim_turns.jsonl`, `manifest.json`, chuẩn hóa `diacritics`/`no_diacritics` → `co_dau`/`khong_dau`), không import `sim`.

## 3. Cách chạy

```bash
# Cài dependencies (Python 3.12)
pip install -r analysis/requirements.txt

# 1. Chạy bộ test trên dữ liệu giả (không tốn API, không đụng dữ liệu thật)
pytest analysis/tests -v

# 2. Chạy pipeline phân tích thống kê
python -m analysis.stats_analysis \
  --real /path/to/nckh_export.zip \
  --sim /path/to/sim_outputs \
  --task-plan app/task_plan.json \
  --out analysis/report_out
```
