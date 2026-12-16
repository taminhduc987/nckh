# QD5: Ranh giới `sim/` (Hưng) và `analysis/` (Cường)

- Ngày: 2026-12-16
- Trạng thái: **đã quyết (Đức ủy quyền "tự quyết định tối ưu" ngày 16/12/2026)**. Cần Hưng và Cường thực hiện theo mục 5.
- Nguồn đã đọc: [PR #2](https://github.com/taminhduc987/nckh/pull/2) (Cường, nhánh `analysis/sim-real-pipeline`, đang mở, fork `mhczbz/nckh2026`) và nhánh `feat/sim-vi-guidelines-rq6` (Hưng, đã push, **chưa có PR**, 14 file trong `sim/`).

## 1. Cách tôi tư duy

**Vấn đề thật là gì.** Hai người đã cùng viết ba thứ giống nhau: (1) hướng dẫn user simulator tiếng Việt, (2) cách "cắm" hướng dẫn đó vào `tau2 run --lang-id vi`, (3) định dạng file kết quả mô phỏng. Nếu để vậy, hai bộ kết quả sẽ không so sánh được với nhau, và người thật sẽ được so với bộ nào cũng không rõ. Đích đến: **một nguồn duy nhất cho mỗi thứ**, và analysis chỉ đọc file, không phụ thuộc mã của sim.

**Đối chiếu hai bên (đã đọc code):**

| Thứ | `analysis/` (Cường, PR #2) | `sim/` (Hưng, nhánh `feat/sim-vi-guidelines-rq6`) |
| --- | --- | --- |
| Hướng dẫn có dấu / không dấu | `analysis/prompts/user_instructions_{co_dau,khong_dau}.md` (19–20 dòng) | `sim/guidelines/vi_{diacritics,no_diacritics}.md` (33–42 dòng, theo mẫu τ-bench-LILT, có `<PERSONA_GUIDELINES>`) |
| Cách cắm vào tau2 | vá hàm riêng `_prepend_user_system_instruction` ngay lúc chạy | đăng ký lớp con `UserSimulator` vào `tau2.registry` (`vi_user_diacritics`, `vi_user_no_diacritics`), có CLI `sim/run_tau2_vi.py` |
| Chạy mô phỏng | `analysis/run_sim.py` + `configs/sim_models.yaml` (giá token, danh sách model) | `sim/run_tau2_vi.py`, `sim/cost_estimator.py` |
| Định dạng đầu ra | `run_manifest.json` + Results JSON của tau2 | `manifest.json` + `sim_runs.jsonl` + `sim_turns.jsonl` (schema `sim-interface-v1`) |
| Đọc dữ liệu | `analysis/loader.py` đọc cả web export lẫn kết quả sim | `sim/interface.py` (`load_sim_runs`) |
| Thống kê, metric | `metrics.py`, `stats_analysis.py` (H1–H4, Holm) | không có |

**Phương án cân nhắc:**
- (A) Giữ cả hai, nối bằng bộ chuyển đổi: loại, vì vẫn có hai bản hướng dẫn khác nhau, tức hai "người dùng mô phỏng" khác nhau.
- (B) Gộp hết vào `analysis/`: loại, vì CLAUDE.md giao `sim/` cho Hưng và `analysis/` cho Cường, và Cường chưa làm phần RQ6.
- (C) **Chọn:** `sim/` sở hữu mọi thứ *tạo ra dữ liệu mô phỏng*, `analysis/` sở hữu mọi thứ *đọc và phân tích*. Giao diện giữa hai bên là **file** (không import mã của nhau).

**Vì sao `sim/` thắng ở phần hướng dẫn và cách cắm:** (i) `sim/` có `<PERSONA_GUIDELINES>`, mà theo ghi chú của Hưng thì file hướng dẫn gốc của SEATauBench thiếu placeholder này nên persona bị bỏ qua âm thầm, RQ6 cần nó; (ii) đăng ký qua `tau2.registry` là cơ chế công khai, còn vá hàm có tiền tố `_` dễ vỡ khi nâng phiên bản; (iii) `sim/` đã có sẵn schema đầu ra và hàm `diacritic_ratio` khớp `app/textstats.py`.

## 2. Bảng "ai sở hữu file nào"

| Thư mục / file | Chủ | Ghi chú |
| --- | --- | --- |
| `sim/guidelines/*.md` | Hưng | **Nguồn duy nhất** của hướng dẫn user simulator. Mọi thay đổi ghi sha256 vào manifest |
| `sim/vi_user_simulator.py`, `sim/run_tau2_vi.py`, `sim/guidelines_loader.py` | Hưng | Cách cắm vào `tau2 run --lang-id vi` |
| `sim/cost_estimator.py` + cấu hình model, giá token | Hưng | `analysis/configs/sim_models.yaml` chuyển về `sim/configs/` |
| `sim/improved_simulator.py`, `sim/rq6_design.md` | Hưng | RQ6 |
| `sim/interface.py`, schema `sim-interface-v1` | Hưng | Hợp đồng đầu ra, đổi schema thì tăng phiên bản và báo Cường |
| `analysis/loader.py` | Cường | Đọc `sim_runs.jsonl` / `sim_turns.jsonl` / `manifest.json` theo schema, **không import `sim`** |
| `analysis/metrics.py`, `stats_analysis.py`, `tests/` | Cường | |
| `analysis/run_sim.py`, `analysis/prompts/` | **bỏ** | Trùng với `sim/`; Cường xóa khỏi PR #2 |
| `app/`, `viet_gym/`, `docs/data_contract.md` | Đức | Cường phụ thuộc schema export, test khóa cột |

## 3. Phản biện chủ động (Reviewer 2 sẽ hỏi)

1. **Confound ngôn ngữ trong biến thể "không dấu".** `sim/guidelines/vi_no_diacritics.md` yêu cầu thêm **viết tắt kiểu chat** (`ko`, `dc`, `dh`, `sdt`, `tks`...). Người thật ở nhóm không dấu của ta *không* được yêu cầu viết tắt. Vậy hai nhóm khác nhau ở hai trục (dấu **và** độ viết tắt) và chênh lệch sim–real có thể do viết tắt, không do dấu. Khuyến nghị: bỏ mục viết tắt khỏi biến thể chính; nếu muốn, tách thành điều kiện thứ ba để khảo sát riêng.
2. **Cấu hình cũ trong cả hai nơi.** Cả hai còn ghi agent và judge `gpt-4.1-mini` (bị OpenAI ngừng 14/01/2027) và user model `qwen/qwen3-235b-a22b`. Quyết định đã chốt: agent `claude-haiku-5-5`, judge `gpt-6-luna`, user `Qwen3-235B-A22B-Instruct-2507` qua DeepInfra (xem `qd1_agent_model.md`, `user_sim_qwen_route.md`). Chỉ đổi sau cổng pilot pl0.
3. **Kiểm tra thao tác (manipulation check).** Cả hai đều dùng ngưỡng `diacritic_ratio` (có dấu > 0.9, không dấu < 0.05). Giữ làm tiêu chí nghiệm thu của sim1, và áp cùng ngưỡng cho người thật.
4. **Tên đặt khác nhau:** `co_dau/khong_dau` (analysis, web) và `diacritics/no_diacritics` (sim). Chuẩn hóa về giá trị của web export (`typing_condition`) khi ghi `sim_runs.jsonl` để ghép 1-1.

## 4. Kiểm chứng và độ tin cậy

- Hai nguồn trên đã đọc trực tiếp (mã và README); chưa chạy được vì thiếu SEATauBench trong môi trường này, nên chưa kiểm tra việc đăng ký `vi_user_*` thực sự chạy. [Khá chắc, nên kiểm tra khi chạy pilot]
- Việc hai thứ "giống nhau" dựa trên so sánh thủ công các file; Hưng và Cường nên xác nhận không có phần nào của mình bị bỏ sót ở bảng mục 2.

## 5. Việc cần làm (giao cho từng người, mỗi người giao AI của mình)

**Hưng:** mở PR cho nhánh `feat/sim-vi-guidelines-rq6` (hiện chưa có PR); bỏ phần viết tắt khỏi biến thể không dấu hoặc tách thành điều kiện riêng; ghi `typing_condition` theo giá trị của web (`co_dau`/`khong_dau`); chuyển `sim_models.yaml` từ `analysis/` sang `sim/configs/`.
**Cường:** rebase PR #2 lên `main`, xóa `analysis/run_sim.py` và `analysis/prompts/`, đổi `loader.py` đọc `sim_runs.jsonl`, `sim_turns.jsonl`, `manifest.json`, đọc export web theo `docs/data_contract.md` (schema 1.1, có cột `llm_retries`).
**Đức:** duyệt hai PR sau khi xong, không đổi `app/` vì việc này.

QUYẾT ĐỊNH: `sim/` sở hữu mọi thứ tạo ra dữ liệu mô phỏng (hướng dẫn, cách cắm vào tau2, schema đầu ra `sim-interface-v1`, cấu hình giá model); `analysis/` chỉ đọc file theo schema và không import `sim`. Xóa `analysis/run_sim.py` và `analysis/prompts/`. Bỏ phần viết tắt khỏi biến thể không dấu chính để tránh confound.
