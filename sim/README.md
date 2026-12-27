# `sim/` — User Simulator Tiếng Việt (SIM1/b), Cấu hình RQ1 (SIM2Q/SIM2) & Khung RQ6 (e)

Toàn bộ mã trong `sim/` **kế thừa trực tiếp SEATauBench** (commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`) và **dùng chung `viet_gym/name_lookup.py` (QD4)** mà không sửa repo SEATauBench hay thư mục của thành viên khác (`app/`, `viet_gym/`, `analysis/`).

---

## 1. Cấu trúc thư mục (đồng bộ QD5 — `docs/decisions/qd5_sim_analysis_boundary.md`)

| File | Vai trò |
|---|---|
| `guidelines/vi_diacritics.md` | **Nguồn duy nhất** cho điều kiện chính **`co_dau`** (theo mẫu τ-bench-LILT + SEATauBench, giữ nguyên `<PERSONA_GUIDELINES>` và 3 token dừng) |
| `guidelines/vi_no_diacritics.md` | **Nguồn duy nhất** cho điều kiện chính **`khong_dau`** (**đã bỏ yêu cầu viết tắt & lỗi gõ cố ý** để tránh confound theo QD5) |
| `guidelines/vi_no_diacritics_chat_abbrev.md` | Điều kiện thứ 3 tùy chọn (**`khong_dau_abbrev`**, **chỉ exploratory**) |
| `guidelines/vi_tools_addon.md` | Phụ lục tự động ghép khi `use_tools=True` |
| `prompts/README.md` | Con trỏ tới `sim/guidelines/` (tránh trùng lặp với đường dẫn đề xuất trong `docs/tasks/sim1.md`) |
| `configs/sim_models.yaml` | Cấu hình model, giá token & 2 task pilot (`retail/7`, `airline/17`) — chuyển từ `analysis/configs/sim_models.yaml` theo QD5, cập nhật theo QD1 & Qwen route |
| `guidelines_loader.py` | Đọc guideline, chuẩn hóa `typing_condition` (`co_dau`/`khong_dau`/`khong_dau_abbrev`), kiểm tra token dừng + `<PERSONA_GUIDELINES>`, tính `sha256` |
| `vi_user_simulator.py` | Subclass mỏng quanh `UserSimulator`, đăng ký vào `tau2.registry`: `vi_user_co_dau`, `vi_user_khong_dau`, `vi_user_khong_dau_abbrev`, `vi_user_rq6_improved` (giữ alias cũ `vi_user_diacritics`, `vi_user_no_diacritics`) |
| `run_tau2_vi.py` | CLI wrapper mỏng: cài `viet_gym/name_lookup.py` (QD4, `NCKH_NAME_LOOKUP=fold`) + đăng ký `vi_user_*` rồi gọi `tau2.cli.main()` |
| `cost_estimator.py` | Bộ ước tính chi phí API bắt buộc (theo giả định token QD1 & Qwen route) + `require_cost_approval()` |
| `interface.py` | Schema **`sim-interface-v1.1`** (`manifest.json`, `sim_runs.jsonl`, `sim_turns.jsonl`, `raw_runs/`) để Cường (`analysis/`) đọc file mà không import `sim/` |
| `improved_simulator.py`, `rq6_design.md` | Khung 3 trục ablation RQ6 (`ViPersonaProfile`, `LeakageSafeFewShotPool`, `LengthCalibrationConfig`) |
| `improved/` | RQ6 (SIM3): chia train/test theo người, học cải tiến từ train, khóa tập test, đo thu hẹp kèm CI. Xem `results/rq6/README.md` |
| `smoke_test.py` | Kiểm tra nhanh 2 task không passive DB (`retail/7`, `airline/17`) bằng mock LLM (0 USD): chạy qua tau2 đầy đủ nếu đã cài, không thì Standalone Mock (`--standalone-mock` để ép) + in dự toán SIM1/SIM2Q |
| `run_rq1.py` | Runner RQ1 (SIM2Q/SIM2): mặc định chỉ in ước tính, trần chi phí cứng, khóa cấu hình, ghi `run_manifest.json`. Xem `results/rq1/README.md` |
| `budget.py` | Đếm tiền từng lời gọi LLM và chặn trước khi vượt trần |
| `tau2_to_interface.py` | Chuyển `results.json` của tau2 thành `sim_runs.jsonl` / `sim_turns.jsonl` / `manifest.json` |
| `score_rq1.py` | Gọi `app/score_runs.py --tau2-results`, gộp `scores.csv`, gắn reward vào `sim_runs.jsonl` |
| `index_rq1.py` | Gom các đợt RQ1 đã chấm, từ chối nếu khác điều kiện chung, đánh dấu user sim cùng họ với agent |
| `check_pilot.py` | Đối chiếu kết quả chạy thử với ngưỡng `diacritic_ratio` của SIM1 (không gọi API, không tính phiên mock) |
| `tests/` | Test của `sim/`, không gọi API |
| `results/guideline_pilot.md` | Báo cáo đầu ra SIM1 (đã kiểm chứng mock + phép đo `textstats.diacritic_ratio`, chờ Đức duyệt chạy API thật & 1 người đọc 5 hội thoại mẫu) |

---

## 2. Nguồn tham chiếu

- **τ-bench-LILT:** Uhlig, K., Mokhtari, K., Arslan, A., Kim, Y., & Wuebker, J. (2026). *τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks*. [arXiv:2611.07203](https://arxiv.org/abs/2611.07203) · [github.com/lilt/tau-bench-lilt](https://github.com/lilt/tau-bench-lilt) · [huggingface.co/datasets/lilt-ai/tau-bench-lilt](https://huggingface.co/datasets/lilt-ai/tau-bench-lilt).
- **Lost in Simulation:** Seshadri, P., Cahyawijaya, S., Odumakinde, A., Singh, S., & Goldfarb-Tarrant, S. (ACL 2026). [arXiv:2601.17087](https://arxiv.org/abs/2601.17087) · [aclanthology.org/2026.acl-long.2192](https://aclanthology.org/2026.acl-long.2192/).
- **Mind the Sim2Real Gap:** Zhou, X., Sun, W., Ma, Q., Xie, Y., Liu, J., Du, W., Welleck, S., Yang, Y., Neubig, G., Wu, T., & Sap, M. (COLM 2026). [arXiv:2603.11245](https://arxiv.org/abs/2603.11245).

---

## 3. Cắm vào `tau2 run --lang-id vi` (kèm QD4 `name_lookup`)

```bash
TAU2_DATA_DIR=/opt/nckh_vi_data NCKH_NAME_LOOKUP=fold \
python sim/run_tau2_vi.py run \
  --domain retail --lang-id vi \
  --user vi_user_khong_dau \
  --user-llm deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507 \
  --user-llm-args '{"temperature": 0.0, "top_p": 1.0}' \
  --agent-llm anthropic/claude-haiku-5-5 \
  --agent-llm-args '{"thinking": {"type": "disabled"}}' \
  --num-trials 1 --task-ids 7
```

---

## 4. Hợp đồng dữ liệu với `analysis/` (`sim-interface-v1.1`, không import `sim/`)

- `manifest.json`: `schema_version`, `seatau_commit`, `generated_at_utc`, `n_runs`, `n_turns`, `is_mock`, `typing_conditions`, `files`.
- `sim_runs.jsonl`: 1 dòng = 1 phiên mô phỏng (`typing_condition` dùng đúng **`co_dau` / `khong_dau` / `khong_dau_abbrev`** như web export `docs/data_contract.md`, kèm `provider`, `quantization`, `temperature`, `top_p`, `litellm_version`, `name_lookup_mode`, `name_lookup_version` (cả hai là `null` nếu phiên chạy không nạp `name_lookup`), `guideline_sha256`, `input_tokens`, `output_tokens`, `estimated_cost_usd`).
- `sim_turns.jsonl`: 1 dòng = 1 lượt (`diacritic_ratio` tính theo đúng công thức của `app/textstats.py`).
- `raw_runs/<run_id>.json`: `SimulationRun` JSON gốc để chấm lại bằng `app/score_runs.py --tau2-results` cùng judge với dữ liệu người thật.
