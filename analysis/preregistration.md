# Kế hoạch phân tích đăng ký trước (Pre-registration Plan — `pt1`)

- **Trạng thái:** Bản nháp v1.0 (chờ cập nhật cỡ mẫu cuối từ `pl4`, Đức + GVHD duyệt, sau đó đóng băng và đăng ký trước khi xem dữ liệu thu thập chính `td3`).
- **Đề tài:** *Do Simulated Users Speak Vietnamese? Validating LLM User Simulators for Tool-Using Agent Evaluation with Real Users*
- **Người phụ trách phân tích (`TV4`):** Cường (`analysis/`)
- **Nơi đăng ký đề xuất:** OSF Registries (Open Science Framework — Preregistration Challenge / AsPredicted template) để có timestamp công khai trước ngày thu dữ liệu chính. **Đức quyết định** có công khai ngay hay embargo tới khi nộp ARR tháng 5/2027.

---

## 1. Câu hỏi nghiên cứu (RQ1–RQ6) và Giả thuyết

### 1.1. Giả thuyết Confirmatory (kiểm định chính, hiệu chỉnh Holm-Bonferroni)
Toàn bộ họ giả thuyết confirmatory dưới đây dùng **anchor user simulator** (`Qwen3-235B-A22B-Instruct-2507`, theo quyết định ngày 16/12/2026) so với **người dùng Việt thật** trên cùng bộ 20 task (`app/task_plan.json`, 2 miền `retail` và `airline`), cùng agent và cùng judge:

- **H1 (Validity — Chênh lệch Sim vs. Real):** Tỉ lệ hoàn thành task (`task success` / `pass@1`) giữa anchor simulator và người dùng thật có khác biệt có ý nghĩa thống kê ($\Delta = p_{\text{sim}} - p_{\text{real}} \neq 0$).
- **H2a (Kiểu gõ trên người thật):** Trên người dùng thật, điều kiện gõ **không dấu** (`khong_dau`) cho tỉ lệ thành công khác biệt (kỳ vọng thấp hơn) so với điều kiện gõ **có dấu** (`co_dau`).
- **H2b (Kiểu gõ trên anchor simulator):** Trên anchor simulator, điều kiện gõ `khong_dau` cho tỉ lệ thành công khác biệt so với `co_dau`.
- **H3 (Tương tác `source × condition`):** Mức độ suy giảm hiệu năng khi chuyển từ `co_dau` sang `khong_dau` khác nhau giữa người dùng thật và simulator (hệ số tương tác $\beta_{\text{sim} \times \text{khong\_dau}} \neq 0$ trong mô hình mixed-effects logistic regression).
- **H4 (Tương quan theo task):** Tỉ lệ thành công theo từng task giữa anchor simulator và người thật có tương quan hạng Spearman $\rho$ (báo cáo kèm Pearson $r$, Kendall $\tau$, MAE và bias).

### 1.2. Phân tích Exploratory (tách riêng, báo cáo BH-FDR riêng, không gộp vào FWER confirmatory)
- **RQ1 (Robustness giữa các simulator):** So sánh 4–5 họ LLM user simulator × điều kiện gõ (`pass@1`, `pass^k` với $k \in \{1..4\}$, khoảng biến thiên).
- **RQ2 & RQ3 (Calibration & Fairness):** Human–LLM **Expected Calibration Error (ECE)** theo độ khó task và theo phân nhóm nhân khẩu học (`region`: Bắc/Trung/Nam, `device`, `ime`, `habit`, `age_band`).
- **RQ4 (Hành vi hội thoại):** Số lượt (`n_user_turns`), độ dài tin nhắn, tỉ lệ dấu (`mean_diacritic_ratio`), phân loại lỗi hội thoại + kiểm định độ đồng thuận LLM judge bằng 2 người chấm trên ~50 run tiếng Việt (**Cohen's $\kappa$**).
- **RQ5 (Đảo thứ hạng agent):** Kiểm tra đảo thứ hạng giữa các agent bằng **Kendall's $\tau$** (khi có ≥2 agent được chạy song song).
- **RQ6 (Cải thiện simulator):** Đánh giá simulator có persona & ràng buộc hành vi trên người dùng held-out bằng **ECE** và **User-Sim Index (USI) / User Fidelity Score**.
- **Phân tích phụ (Phương án C — Token & Chi phí):** So sánh `prompt_tokens`, `completion_tokens`, `agent_cost` giữa người Việt thật, sim tiếng Việt và chuẩn tiếng Anh.

---

## 2. Biến số, Cấu hình đóng băng & Hợp đồng dữ liệu

- **Nguồn dữ liệu thật:** Export zip từ `/admin/export`, đọc theo `docs/data_contract.md` (schema `1.2`).
- **Nguồn dữ liệu mô phỏng:** Thư mục `sim-interface-v1` (`sim_runs.jsonl`, `sim_turns.jsonl`, `manifest.json`) từ `sim/` theo `docs/decisions/qd5_sim_analysis_boundary.md`. `analysis/` chỉ đọc file, không import `sim`.
- **Cấu hình đóng băng giữa sim và real (QD1):**
  - Agent chính: `anthropic/claude-haiku-5-5` (không gửi `temperature`, tắt `thinking`; dự phòng `gpt-6-luna` với `reasoning_effort="none"` — chốt sau cổng pilot `pl0`).
  - Judge `NL_ASSERTION`: `gpt-6-luna` (luôn khác họ với agent).
  - Commit SEATauBench: `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`, cùng `TAU2_DATA_DIR` (bản Việt hóa).
  - Hàm `check_sim_real_parity()` trong `analysis/loader.py` kiểm tra tự động sự trùng khớp `seatau_commit`, `judge_llm`, `tau2_data_dir`, `agent_llm` trước khi chạy thống kê.
- **Biến phụ thuộc (DV):** `success` $\in \{0, 1\}$ (từ `reward` đã chấm bởi `app/score_runs.py`, cùng evaluator của SEATauBench).
- **Biến độc lập (IV):** `source` $\in \{\text{real}, \text{sim}\}$, `condition` $\in \{\text{co\_dau}, \text{khong\_dau}\}$.
- **Kiểm tra thao tác (Manipulation check):** `mean_diacritic_ratio` (đồng nhất công thức với `app/textstats.py`): kỳ vọng `co_dau > 0.90` và `khong_dau < 0.05` (theo QD5 §3).

---

## 3. Tiêu chí loại phiên & Xử lý trường hợp đặc biệt

1. **Bắt buộc loại khỏi phân tích chính:**
   - Phiên luyện tập (`is_practice == 1`).
   - Toàn bộ `session_id` nằm trong `withdrawn.csv/.jsonl` (người tham gia rút lui, schema `1.2`).
   - Phiên chấm bằng `judge_llm == "stub"` (chỉ dùng cho test kỹ thuật).
2. **Phiên lỗi hệ thống / gián đoạn (`completed == 0`):** Báo cáo tỉ lệ bỏ dở theo từng nhóm; phân tích chính chạy trên toàn bộ phiên có điểm hợp lệ, kèm phân tích độ nhạy chỉ giữ `completed == 1`.
3. **Cờ task `passive_db_pass` (`docs/data_contract.md` §5):** 5/20 task (`retail:67`, `airline:41`, `airline:36`, `airline:1`, `airline:45`) có đặc điểm agent không ghi DB vẫn đạt điểm DB. Mọi kết quả `task success` và H1–H4 sẽ được báo cáo **song song**: (a) toàn bộ 20 task và (b) tách riêng 15 task non-passive vs. 5 task `passive_db_pass`.
4. **Covariate `llm_retries` (schema `1.1`):** Các phiên có `llm_retries > 0` có độ trễ cao hơn do backoff; dùng `llm_retries` làm covariate hoặc báo cáo tách riêng khi phân tích `mean_agent_latency_ms` và `satisfaction`.
5. **Trùng họ model giữa agent và user simulator (QD1 §5):** Báo cáo RQ1 cả khi giữ đầy đủ và khi bỏ user simulator cùng họ với agent.

---

## 4. Mô hình thống kê, Effect Size & Tái lập

- **Mô hình chính (H3):** Mixed-effects logistic regression với random intercepts chéo:
  $$\text{logit}\,P(\text{success}_{ij} = 1) = \beta_0 + \beta_1 \text{source}_i + \beta_2 \text{condition}_{ij} + \beta_3 (\text{source}_i \times \text{condition}_{ij}) + u_{\text{participant}_i} + u_{\text{task}_j}$$
  Ước lượng bằng `statsmodels` (`BinomialBayesMixedGLM.fit_vb()`) và xuất `glmer_input.csv` + `verify_glmer.R` để đối chiếu Laplace/AGQ bằng `lme4::glmer` trong R.
- **Effect size & Khoảng tin cậy:** Báo cáo đầy đủ **Risk Difference (RD)**, **Cohen's $h$**, **Odds Ratio (OR)** kèm **cluster bootstrap 95% CI** (resample theo `participant_id`, `seed = 300`, `n_boot = 2000`).
- **Hiệu chỉnh kiểm định bội:** **Holm-Bonferroni** trên họ confirmatory ($\alpha = 0.05$); **Benjamini–Hochberg FDR** cho các kiểm định exploratory.
- **Cỡ mẫu:** Sẽ chốt số cuối cùng sau `pl4` (`analysis/power_sim.py` chạy trên phương sai pilot `pl3`).
- **Xác minh code trước khi xem dữ liệu thật:** Toàn bộ pipeline (`analysis/loader.py`, `analysis/metrics.py`, `analysis/stats_analysis.py`, `analysis/power_sim.py`) được kiểm thử end-to-end trên dữ liệu giả bằng `pytest analysis/tests -v`.
