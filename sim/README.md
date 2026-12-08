# `sim/` — User Simulator Tiếng Việt (b), Improved Simulator RQ6 (e) & Interface cho `analysis/`

Toàn bộ mã trong thư mục này **kế thừa trực tiếp `SEATauBench`** (commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`) mà **không sửa repo SEATauBench** và **không viết lại** `UserSimulator`, `Orchestrator`, hay `evaluate_simulation`.

---

## 1. Cấu trúc thư mục

| File | Vai trò |
|---|---|
| `guidelines/vi_diacritics.md` | Hướng dẫn user simulator tiếng Việt **có dấu** theo mẫu per-language của τ-bench-LILT |
| `guidelines/vi_no_diacritics.md` | Hướng dẫn user simulator tiếng Việt **không dấu** (kèm quy tắc viết tắt, lỗi gõ tự nhiên, giữ nguyên thực thể & token dừng) |
| `guidelines/vi_tools_addon.md` | Phụ lục tự động ghép khi `use_tools=True` |
| `guidelines_loader.py` | Đọc guideline, kiểm tra đủ token `###STOP###`/`###TRANSFER###`/`###OUT-OF-SCOPE###` + `<PERSONA_GUIDELINES>`, sinh `sha256` |
| `vi_user_simulator.py` | Subclass mỏng quanh `tau2.user.user_simulator.UserSimulator`, đăng ký vào `tau2.registry.registry`: `vi_user_diacritics`, `vi_user_no_diacritics`, `vi_user_rq6_improved` |
| `run_tau2_vi.py` | CLI wrapper mỏng cắm thẳng vào `tau2 run --lang-id vi` |
| `rq6_design.md` | Tài liệu thiết kế phương pháp cho RQ6 (3 trục A1/A2/A3 + quy tắc chống rò rỉ dữ liệu) |
| `improved_simulator.py` | Khung code RQ6: `ViPersonaProfile`, `LeakageSafeFewShotPool`, `LengthCalibrationConfig`, `ImprovedViUserConfig` |
| `cost_estimator.py` | Bộ ước tính chi phí API bắt buộc + chặn chạy thật nếu chưa có `--confirm-cost` |
| `interface.py` | Schema & loader chuẩn hóa (`SimRunRecord`, `SimTurnRecord`, `load_sim_runs`, `load_sim_turns`) cho Cường (`analysis/`) |
| `smoke_test.py` | Script kiểm tra nhanh 2 task (`retail/67`, `airline/17`) bằng mock LLM (0 USD) + in dự toán chi phí |

---

## 2. Nguồn tham chiếu chuẩn hóa

- **τ-bench-LILT (mẫu per-language `user_simulator/language_instructions/<locale>.md`):** Uhlig, K., Mokhtari, K., Arslan, A., Kim, Y., & Wuebker, J. (2026). *τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks*. [arXiv:2611.07203](https://arxiv.org/abs/2611.07203) · [github.com/lilt/tau-bench-lilt](https://github.com/lilt/tau-bench-lilt) · [huggingface.co/datasets/lilt-ai/tau-bench-lilt](https://huggingface.co/datasets/lilt-ai/tau-bench-lilt).
- **Lost in Simulation:** Seshadri, P., Cahyawijaya, S., Odumakinde, A., Singh, S., & Goldfarb-Tarrant, S. (ACL 2026). [arXiv:2601.17087](https://arxiv.org/abs/2601.17087) · [aclanthology.org/2026.acl-long.2192](https://aclanthology.org/2026.acl-long.2192/).
- **Mind the Sim2Real Gap:** Zhou, X., Sun, W., Ma, Q., Xie, Y., Liu, J., Du, W., Welleck, S., Yang, Y., Neubig, G., Wu, T., & Sap, M. (COLM 2026). [arXiv:2603.11245](https://arxiv.org/abs/2603.11245).

---

## 3. Cách cắm vào `tau2 run --lang-id vi`

Trong môi trường Python 3.12 đã cài SEATauBench commit `312f3e6`:

```bash
# Biến thể gõ CÓ DẤU (tương đương tau2 run --lang-id vi nhưng dùng guideline tiếng Việt)
python sim/run_tau2_vi.py run \
  --domain retail --lang-id vi \
  --user vi_user_diacritics \
  --user-llm openrouter/qwen/qwen3-235b-a22b \
  --agent-llm gpt-4.1-mini \
  --num-trials 1 --task-ids 67 80

# Biến thể gõ KHÔNG DẤU
python sim/run_tau2_vi.py run \
  --domain retail --lang-id vi \
  --user vi_user_no_diacritics \
  --user-llm openrouter/qwen/qwen3-235b-a22b \
  --agent-llm gpt-4.1-mini \
  --num-trials 1 --task-ids 67 80
```

> **Lưu ý về bug ở SEATauBench commit `312f3e6`:** File `data/tau2/user_simulator/simulation_guidelines.md` gốc thiếu placeholder `<PERSONA_GUIDELINES>`, nên `PersonaConfig` ở chế độ text bị bỏ qua âm thầm. Các file trong `sim/guidelines/vi_*.md` đã thêm sẵn `<PERSONA_GUIDELINES>` để `PersonaConfig` và RQ6 hoạt động đúng.

---

## 4. Kiểm tra nhanh (0 USD) & Ước tính chi phí trước khi chạy API thật

```bash
# Chạy kiểm tra 2 task (retail/67 + airline/17) với mock LLM và in dự toán chi phí RQ1:
python sim/smoke_test.py --seatau-dir <đường-dẫn-SEATauBench>
```

---

## 5. Interface bàn giao cho Cường (`analysis/`)

Mọi đợt chạy mô phỏng xuất ra cùng một thư mục chuẩn gồm:
- `manifest.json`: phiên bản schema (`sim-interface-v1`), commit SEATauBench, cờ `is_mock`.
- `sim_runs.jsonl`: **1 dòng = 1 phiên mô phỏng** (khớp bảng `sessions` của nhánh người thật trong `app/db.py`).
- `sim_turns.jsonl`: **1 dòng = 1 lượt tin nhắn** (khớp bảng `turns` + `diacritic_ratio` tính theo đúng hàm của `app/textstats.py`).
- `raw_runs/<run_id>.json`: `SimulationRun` JSON gốc của SEATauBench (có thể chấm lại trực tiếp bằng `tau2` evaluator hoặc `app/score_runs.py`).

### Cách đọc từ `analysis/`:

```python
import pandas as pd
from sim.interface import load_sim_runs, load_sim_turns

df_runs = pd.DataFrame(load_sim_runs("sim/outputs/<ten_dot_chay>"))
df_turns = pd.DataFrame(load_sim_turns("sim/outputs/<ten_dot_chay>"))

# Các cột khóa chính để ghép 1-1 với dữ liệu người thật (từ app/db.py export):
# - Định danh & ghép task: domain, task_id, typing_condition ("diacritics" | "no_diacritics")
# - Nguồn & biến thể:      source ("simulated"), sim_variant, user_llm, agent_llm, trial, seed
# - Chỉ số hiệu năng:      reward, db_reward, nl_reward, termination_reason
# - Chỉ số hành vi:        n_user_turns, mean_diacritic_ratio, verb_cv
# - Tái lập & chi phí:     seatau_commit, guideline_sha256, temperature, run_date_utc,
#                          agent_cost_usd, user_cost_usd, prompt_tokens, completion_tokens
```
