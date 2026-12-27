# Báo cáo pilot hướng dẫn User Simulator Tiếng Việt — SIM1

- **Nhiệm vụ:** SIM1 — *"Hướng dẫn user simulator tiếng Việt (b)"* (`docs/tasks/sim1.md`)
- **Người phụ trách:** Hưng (`sim/`)
- **Ngày lập báo cáo:** 2026-12-21 (cập nhật 2026-12-22: chạy mock với tau2 đầy đủ, ghi đúng trạng thái `name_lookup`; 2026-12-27: không tính token điều khiển vào `diacritic_ratio`, tắt judge trong lúc chạy, thêm `sim/check_pilot.py`)
- **Trạng thái hiện tại:** **Hoàn tất phần offline (guideline, hợp nhất QD5, kiểm tra mock ở cả chế độ tau2 đầy đủ lẫn standalone, đo `diacritic_ratio` trên mẫu câu); CHỜ Đức duyệt chi phí + cấp API key để chạy thật 2 task LLM và CHỜ 1 thành viên đọc 5 hội thoại mẫu.**

> **Cảnh báo trung thực dữ liệu:** Mọi số liệu chạy mô phỏng bên dưới đều là **dữ liệu mock (`is_mock: true`)** hoặc **đo trực tiếp trên tập câu ví dụ thực tế** bằng `app/textstats.py::diacritic_ratio`. Chưa có cuộc gọi API trả phí nào được thực hiện; không có số liệu LLM thật hoặc đánh giá con người bịa đặt trong báo cáo này.

---

## 1. Nguồn tham chiếu & hợp nhất theo QD5

1. **SEATauBench gốc (commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`):** `data/tau2/user_simulator/simulation_guidelines.md` (chỉ đọc tham chiếu, không sửa repo SEATauBench; tiêm qua `tau2.registry` tại runtime).
   - *Phát hiện kỹ thuật:* bản text-mode gốc của SEATauBench thiếu placeholder `<PERSONA_GUIDELINES>` trong khi `UserSimulator.system_prompt` gọi `.replace("<PERSONA_GUIDELINES>", ...)`, làm cấu hình persona bị bỏ qua âm thầm. Các file trong `sim/guidelines/` đã bổ sung `<PERSONA_GUIDELINES>`.
2. **τ-bench-LILT:** Uhlig, K., Mokhtari, K., Arslan, A., Kim, Y., & Wuebker, J. (2026). *τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks*. [arXiv:2611.07203](https://arxiv.org/abs/2611.07203) · [github.com/lilt/tau-bench-lilt](https://github.com/lilt/tau-bench-lilt) · [huggingface.co/datasets/lilt-ai/tau-bench-lilt](https://huggingface.co/datasets/lilt-ai/tau-bench-lilt).
3. **QD5 (`docs/decisions/qd5_sim_analysis_boundary.md`, 2026-12-16):**
   - **Nguồn duy nhất:** `sim/guidelines/*.md` (giữ con trỏ tại `sim/prompts/README.md` vì thẻ `docs/tasks/sim1.md` đề xuất `sim/prompts/` — không nhân bản nội dung để giữ nhất quán SHA-256).
   - **Hợp nhất từ PR #2 của Cường (`origin/nguyenmanhcuong:analysis/prompts/`):** tích hợp quy tắc chống quay lại gõ có dấu giữa chừng vào `vi_no_diacritics.md`; chuyển `analysis/configs/sim_models.yaml` về `sim/configs/sim_models.yaml` và cập nhật theo QD1/QD2/QD4/Qwen route.
   - **Khử confound viết tắt (QD5 §3.1):** đã **gỡ** yêu cầu viết tắt kiểu chat (`ko`, `k`, `dc`, `dh`, `sdt`, `tks`...) và lỗi gõ cố ý khỏi biến thể chính `khong_dau` (`sim/guidelines/vi_no_diacritics.md`), tách thành điều kiện exploratory riêng (`sim/guidelines/vi_no_diacritics_chat_abbrev.md`).
   - **Chuẩn hóa nhãn `typing_condition`:** đổi sang giá trị khớp web export (`co_dau`, `khong_dau`, `khong_dau_abbrev`) trong `sim/interface.py` (`sim-interface-v1.1`).
   - *Việc phía Cường (ngoài phạm vi `sim/`):* xóa `analysis/run_sim.py` và `analysis/prompts/` khỏi PR #2, cập nhật `analysis/loader.py` đọc `sim_runs.jsonl` / `sim_turns.jsonl` / `manifest.json` mà không import `sim`.
4. **QD1, QD2, QD4 & Qwen route (2026-12-16):**
   - Agent: `anthropic/claude-haiku-5-5` (không gửi `temperature`, `thinking: {type: "disabled"}`); dự phòng `gpt-6-luna` (`reasoning_effort: "none"`), cuối cùng `gpt-5.4-mini`. Loại bỏ `gpt-4.1`, `gpt-4.1-mini`, `gpt-4o-mini` (OpenAI ngừng hỗ trợ 2027-01-14).
   - Judge: `gpt-6-luna` (khác họ với agent).
   - User simulator mốc bắt buộc: `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507` (FP8, `temperature: 0.0`, `top_p: 1.0`, chốt cứng provider).
   - Task chạy thử SIM1: **`retail/7`** và **`airline/17`** (cả hai đều `passive_db_pass: false` theo `app/task_plan.json` / QD2; không chọn `retail/67` vì `passive_db_pass: true`).
   - Tra cứu tên (QD4): `sim/run_tau2_vi.py` gọi `viet_gym/name_lookup.py` (chế độ đọc/import) với `NCKH_NAME_LOOKUP=fold`. *Đồng bộ nhánh:* `hungtiqi` đã gộp `origin/main` (`c7f4e4f`) ở merge `897f019` nên đã có `viet_gym/name_lookup.py`. `name_lookup_mode` / `name_lookup_version` trong `sim_runs.jsonl` là `null` khi chưa nạp, và chỉ có giá trị khi module đã được nạp thật.

---

## 2. Kiểm tra file guideline & smoke test (`sim/smoke_test.py`)

Chạy lệnh (không gọi API, exit code `0`):

```powershell
# Trong venv Python 3.12 đã cài SEATauBench 312f3e6: chạy với tau2 đầy đủ (mục 2.3)
python sim/smoke_test.py --out-dir <thư_mục_tạm>

# Không cần tau2: chế độ Standalone Mock (mục 2.2)
python sim/smoke_test.py --standalone-mock --seatau-dir <đường_dẫn_SEATauBench> --out-dir <thư_mục_tạm>
```

### 2.1. Định danh phiên bản guideline

| Điều kiện (`typing_condition`) | Vai trò | File chính thức | Độ dài (ký tự) | `sha256` (12 ký tự đầu) | Token điều khiển & `<PERSONA_GUIDELINES>` |
| --- | --- | --- | ---: | --- | --- |
| `co_dau` | Confirmatory | `sim/guidelines/vi_diacritics.md` | 5,305 | `65fbc6a3327d` | Đạt (`###STOP###`, `###TRANSFER###`, `###OUT-OF-SCOPE###`, `<PERSONA_GUIDELINES>`) |
| `khong_dau` | Confirmatory | `sim/guidelines/vi_no_diacritics.md` | 5,483 | `387c6c282eea` | Đạt (đã bỏ viết tắt/lỗi gõ theo QD5 §3.1) |
| `khong_dau_abbrev` | Exploratory | `sim/guidelines/vi_no_diacritics_chat_abbrev.md` | 2,691 | `9368c1740a7a` | Đạt (tách riêng khảo sát phụ) |

*(Phụ lục `sim/guidelines/vi_tools_addon.md` được nối thêm khi `use_tools=True`. Thư mục `sim/prompts/README.md` chỉ là con trỏ về `sim/guidelines/`.)*

### 2.2. Kết quả smoke test ở chế độ Standalone Mock (`is_mock: true`)

Chế độ này không cần `tau2`: script đọc đề bài tiếng Việt thật từ SEATauBench (`retail/7`, `airline/17`) và ghép với hội thoại mẫu viết sẵn. Chạy lại ngày 2026-12-27 trên Python 3.12.16 bằng `--standalone-mock`. `diacritic_ratio` và `verb_cv` khác bản 22/12 vì giờ `###STOP###` không còn bị đếm là một từ không dấu (mục 2.5); câu mẫu không đổi. Chế độ này không nạp `name_lookup` nên `name_lookup_mode` và `name_lookup_version` đều là `null`.

- `[OK]` QD5 kiểm tra confound: `khong_dau` chính sạch viết tắt; viết tắt đã tách sang `khong_dau_abbrev`.
- `[OK]` RQ6 `LeakageSafeFewShotPool`: chặn đúng `same-task`, `held-out participant`, và tẩy PII/ID.
- `[OK]` Xuất 8 phiên mock ra `--out-dir` (mặc định `sim/outputs/smoke_mock/`, không đưa lên git) (`manifest.json`, `sim_runs.jsonl`, `sim_turns.jsonl`, schema `sim-interface-v1.1`).

| Task | Biến thể | `typing_condition` | `turns` | `diacritic_ratio` (mock) | `verb_cv` (mock) | Nguồn |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `retail/7` | `vi_user_co_dau` | `co_dau` | 3 | `0.8899` | `0.5237` | Mock (không phải LLM thật) |
| `retail/7` | `vi_user_khong_dau` | `khong_dau` | 3 | `0.0` | `0.5237` | Mock (không phải LLM thật) |
| `retail/7` | `vi_user_khong_dau_abbrev` | `khong_dau_abbrev` | 3 | `0.0` | `0.5449` | Mock (không phải LLM thật) |
| `retail/7` | `vi_user_rq6_improved` | `khong_dau` | 3 | `0.0` | `0.5237` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_co_dau` | `co_dau` | 3 | `0.8899` | `0.5237` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_khong_dau` | `khong_dau` | 3 | `0.0` | `0.5237` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_khong_dau_abbrev` | `khong_dau_abbrev` | 3 | `0.0` | `0.5449` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_rq6_improved` | `khong_dau` | 3 | `0.0` | `0.5237` | Mock (không phải LLM thật) |

### 2.3. Kết quả smoke test với tau2 đầy đủ (`is_mock: true`, chạy lại ngày 2026-12-27)

Môi trường: Windows 11, venv riêng Python 3.12.16, SEATauBench `312f3e6` cài editable với extra `[gym]`. Không đặt API key; LiteLLM trả `mock_response` cố định, không gọi API thật.

- `[OK]` `sim/configs/sim_models.yaml` đọc được bằng `yaml.safe_load`.
- `[OK]` Đăng ký vào `tau2.registry`: `vi_user_co_dau`, `vi_user_khong_dau`, `vi_user_khong_dau_abbrev`, `vi_user_rq6_improved` và 2 alias cũ `vi_user_diacritics`, `vi_user_no_diacritics`.
- `[OK]` `install_qd4_name_lookup()` nạp được; script kiểm tra tool `find_user_id_by_name_zip` đã được thay thật, rồi mới ghi mode/version vào bản ghi.

| Task | Biến thể | `typing_condition` | `turns` | `diacritic_ratio` (mock) | `verb_cv` (mock) | `name_lookup` (mode / version) | Nguồn |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `retail/7` | `vi_user_co_dau` | `co_dau` | 1 | `1.0` | — | `fold` / `name-lookup-1` | Mock (không phải LLM thật) |
| `retail/7` | `vi_user_khong_dau` | `khong_dau` | 1 | `0.0` | — | `fold` / `name-lookup-1` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_co_dau` | `co_dau` | 1 | `1.0` | — | `fold` / `name-lookup-1` | Mock (không phải LLM thật) |
| `airline/17` | `vi_user_khong_dau` | `khong_dau` | 1 | `0.0` | — | `fold` / `name-lookup-1` | Mock (không phải LLM thật) |

**Giới hạn:** mỗi phiên chỉ có **1 lượt user** và câu trả lời viết sẵn trong script, nên `diacritic_ratio` ở đây là của câu viết sẵn và `verb_cv` không tính được. Bảng này chỉ cho thấy phần nối với tau2 chạy được, **không** cho thấy guideline khiến LLM gõ đúng kiểu.

### 2.4. Kết quả pytest (cùng venv, code ở merge `897f019`, không gọi API thật)

| File | Kết quả |
| --- | --- |
| `viet_gym/test_viet_gym_env.py` | 7/7 đạt |
| `viet_gym/test_llm_retry.py` | 7/7 đạt |
| `app/tests/test_app.py` | 14/14 đạt |
| `scripts/vietnamize/test_vietnamize.py` | **Chưa chạy được**: 8/8 lỗi ở khâu chuẩn bị, `OSError: [WinError 1314]` do tài khoản Windows không có quyền tạo symlink. Cần chạy trên Linux/WSL hoặc bật Developer Mode |

### 2.5. Hai lỗi đã sửa ngày 2026-12-27 (cần báo Cường)

1. **`###STOP###` bị đếm là một từ không dấu.** `diacritic_ratio`, `n_words`, `n_chars` của lượt user trong `sim_turns.jsonl` tính cả token điều khiển, còn người thật trên web không gõ token này. Sim vì vậy bị kéo xuống ở lượt cuối của mọi phiên (câu mẫu ở mục 2.3: `0.9286`, đúng ra là `1.0`). Giờ token được bỏ trước khi đếm; `content` vẫn giữ nguyên văn. Tên cột không đổi. Ai tự tính lại từ `content` thì cũng phải bỏ token.
2. **`tau2 run` gọi judge ngay trong lúc chạy.** Mặc định là `azure/gpt-4.1-mini`, không phải judge đã duyệt. Không có key Azure thì phiên có NL assertion bị chạy lại 3 lần rồi mất hội thoại. `sim/run_tau2_vi.py` giờ chỉ chấm phần DB lúc chạy; điểm chính thức lấy từ `app/score_runs.py --tau2-results`. Hai task thử của SIM1 không có lần gọi judge nào (`retail/7` không có assertion, airline không dùng NL), nhưng 6/20 task của SIM2Q thì có.

Test: `sim/tests/test_sim1.py`, 8/8 đạt (không gọi API).

---

## 3. Đo `diacritic_ratio` bằng `origin/main:app/textstats.py` trên mẫu câu thực tế

Hàm `diacritic_ratio()` tính **tỉ lệ số từ chữ cái có ít nhất một ký tự mang dấu** (`_VI_MARKED`), chuẩn hóa NFC trước khi đếm.

| Nhóm | `diacritic_ratio` | Câu mẫu |
| --- | ---: | --- |
| `co_dau` | `0.8000` | *"Mình muốn đổi đôi giày sang size 41 được không ạ?"* *(chính là câu ví dụ trong đề SIM1)* |
| `co_dau` | `0.7143` | *"Chào bạn, mình cần đổi chiếc áo trong đơn #W2378156 sang cỡ L nhé."* |
| `co_dau` | `0.9231` | *"Mình là Trần Văn Hùng, mã bưu điện 19122, email thì mình không nhớ."* |
| `co_dau` | `1.0000` | *"Đúng rồi ạ, bạn thực hiện đổi giúp mình luôn nhé."* |
| `co_dau` | `1.0000` | *"Cảm ơn bạn nhiều lắm ạ!"* |
| `co_dau` | `0.8750` | *"Tôi muốn kiểm tra tình trạng đơn hàng và đổi sang màu đen nếu còn hàng."* |
| `co_dau` | `0.6875` | *"Chào shop, mình muốn đổi bàn phím cơ sang switch clicky không đèn nền RGB nhé."* |
| `co_dau` | `0.6667` | *"Dạ em muốn hủy chuyến bay mã ABC123 ạ."* |
| `khong_dau` | `0.0000` | *"minh muon doi doi giay sang size 41 duoc khong a"* |
| `khong_dau` | `0.0000` | *"chao ban, minh can doi chiec ao trong don #W2378156 sang co L nhe."* |
| `khong_dau` | `0.0000` | *"minh la Tran Van Hung, ma buu dien 19122, email thi minh khong nho."* |
| `khong_dau` | `0.0000` | *"dung roi a, ban thuc hien doi giup minh luon nhe."* |

- **Tổng hợp:**
  - `co_dau` (n = 8): **trung bình `0.8333`** (`min = 0.6667`, `max = 1.0000`).
  - `khong_dau` (n = 4): **trung bình `0.0000`** (`min = 0.0000`, `max = 0.0000`).

### Phát hiện phương pháp luận quan trọng về ngưỡng `co_dau > 0.9`

- Ngay cả **câu ví dụ chuẩn có dấu trong brief SIM1** (*"Mình muốn đổi đôi giày sang size 41 được không ạ?"*) chỉ đạt `0.8000` — thấp hơn `0.90`! Lý do: tiếng Việt tự nhiên chứa nhiều từ vốn không mang dấu (vd `em`, `anh`, `cho`, `sang`, `trong`, `khi`, `hay`, `bay`) và các từ/tên tiếng Anh bắt buộc giữ nguyên (`size`, `shop`, `email`, `switch`, `clicky`, `RGB`).
- Chính docstring của `app/textstats.py` cũng cảnh báo rõ: *"từ vốn không có dấu (vd 'em', 'cho') luôn tính là không dấu, nên ngưỡng phân nhóm phải hiệu chỉnh trên dữ liệu pilot rồi pre-register."*
- **Khuyến nghị (Proposal):** Không ép prompt viết văn phong khiên cưỡng để đẩy `diacritic_ratio` lên trên `0.90` (sẽ làm hỏng độ tự nhiên). Giữ nguyên ngưỡng `khong_dau < 0.05` (nghiêm ngặt) và **hiệu chỉnh ngưỡng `co_dau`** trên dữ liệu pilot thật (đề xuất tham khảo ban đầu: `>= 0.70`, sau đó kiểm lại phân phối ở pilot `pl0` / `sim1` và pre-register).

---

## 4. Dự toán chi phí chạy thật (CHƯA CHẠY — CHỜ ĐỨC DUYỆT)

Tính từ `sim/cost_estimator.py` theo giá & giả định token của QD1 / `user_sim_qwen_route.md` (không tính prompt caching; agent `150,000` input / `3,000` output tok/phiên; user `15,000` / `1,000` tok/phiên; judge `3,500` / `300` tok trên 85% task; tỉ giá `25,500 VND/USD`):

| Đợt chạy | Cấu hình | Agent (`claude-haiku-5-5`) | User (`deepinfra/Qwen3-235B-A22B-Instruct-2507`) | Judge (`gpt-6-luna`, giả định 85% task) | Tổng ước tính |
| --- | --- | ---: | ---: | ---: | ---: |
| **SIM1 Pilot** | 2 task (`retail/7`, `airline/17`) × 2 kiểu gõ × 1 trial = **4 phiên** | `$0.0660` | `$0.0076` | `$0.0017` | **`$0.0753 USD` (~1,920 VND)** |
| **SIM2Q (tham chiếu)** | 20 task × 2 kiểu gõ × 4 trial = **160 phiên** | `$2.6400` | `$0.3040` | `$0.0680` | **`$3.0120 USD` (~76,806 VND)** |

*Lưu ý:* giá provider cần kiểm tra lại tại thời điểm chạy thật; khi gọi DeepInfra qua LiteLLM phải gọi `litellm.register_model` với giá thật (`$0.09/$0.55` per 1M token). Đức tự nhập API key trên môi trường chạy (không gửi API key qua chat hay lưu vào repo).

### Lệnh chạy thật sau khi Đức duyệt (trong venv Python 3.12 có SEATauBench `312f3e6`)

```bash
# Kiểm tra cú pháp YAML trước khi chạy
python -c "import yaml; yaml.safe_load(open('sim/configs/sim_models.yaml', encoding='utf-8')); print('OK')"

# Chạy 2 task × 2 kiểu gõ (lặp lại cho domain airline, task-ids 17 và vi_user_khong_dau)
TAU2_DATA_DIR=/opt/nckh_vi_data NCKH_NAME_LOOKUP=fold \
python sim/run_tau2_vi.py run --domain retail --lang-id vi \
    --user vi_user_co_dau \
    --user-llm deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507 \
    --user-llm-args '{"temperature": 0.0, "top_p": 1.0}' \
    --agent-llm anthropic/claude-haiku-5-5 \
    --agent-llm-args '{"thinking": {"type": "disabled"}}' \
    --num-trials 1 --task-ids 7
```

---

## 5. Bảng ghi kết quả chạy thật 2 task LLM (CHỜ ĐIỀN — CHƯA CÓ DỮ LIỆU)

Sau khi chạy thật và chuyển kết quả sang `sim_runs.jsonl`, chạy `python sim/check_pilot.py <thư mục>`: script in bảng này theo đúng ngưỡng của Bảng việc và không bao giờ tính phiên mock là đạt.

| Task | `typing_condition` | `user_llm` | `agent_llm` | `turns` | `diacritic_ratio` | `verb_cv` | `cost_usd` | Termination | Đạt ngưỡng? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `retail/7` | `co_dau` | *(chờ chạy)* | *(chờ chạy)* | — | — | — | — | — | Chờ chạy |
| `retail/7` | `khong_dau` | *(chờ chạy)* | *(chờ chạy)* | — | — | — | — | — | Chờ chạy |
| `airline/17` | `co_dau` | *(chờ chạy)* | *(chờ chạy)* | — | — | — | — | — | Chờ chạy |
| `airline/17` | `khong_dau` | *(chờ chạy)* | *(chờ chạy)* | — | — | — | — | — | Chờ chạy |

---

## 6. Phiếu đọc đánh giá tự nhiên 5 hội thoại mẫu (PHẦN CON NGƯỜI — CHƯA THỰC HIỆN)

| # | Task / `run_id` | `typing_condition` | Người đọc | Xưng hô & văn phong (1–5) | Giữ đúng kiểu gõ & không quay lại có dấu? | Bảo toàn mã/entity? | Ghi chú lỗi / đề xuất sửa prompt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | — | — | — | — | — | — | — |
| 2 | — | — | — | — | — | — | — |
| 3 | — | — | — | — | — | — | — |
| 4 | — | — | — | — | — | — | — |
| 5 | — | — | — | — | — | — | — |

---

## 7. Việc còn mở & kiểm tra môi trường

- [x] Đồng bộ `origin/main` (`c7f4e4f`) vào `hungtiqi` để có `viet_gym/name_lookup.py` (QD4): merge `897f019`, 2026-12-22.
- [x] `sim/configs/sim_models.yaml` đọc được bằng `PyYAML` và `vi_user_*` đăng ký được trong venv Python 3.12.16 (mục 2.3).
- [x] `sim_runs.jsonl` ghi đúng trạng thái `name_lookup`: giá trị thật khi đã nạp, `null` khi chưa nạp.
- [ ] Chạy `scripts/vietnamize/test_vietnamize.py` trên máy tạo được symlink (mục 2.4).
- [ ] Đức duyệt dự toán chạy thử SIM1 (`~$0.0753 USD`) và chạy thử nghiệm với API key do Đức tự cấp.
- [ ] Một thành viên trong nhóm đọc 5 hội thoại mẫu và điền mục 6.
- [ ] **Đức quyết định** hiệu chỉnh ngưỡng `diacritic_ratio` cho nhóm `co_dau` (thay vì ép `> 0.9`).
- [ ] Cường hoàn tất phía PR #2 theo QD5 (xóa `analysis/run_sim.py` và `analysis/prompts/`, chuyển `analysis/loader.py` đọc file theo `sim-interface-v1.1`).

**Ngưỡng nghiệm thu chưa đổi:** có dấu > 0.9, không dấu < 0.05, như Bảng việc. Số ở mục 3 cho thấy câu tiếng Việt đủ dấu vẫn có thể dưới 0.9, nên tiêu chí có dấu có thể trượt dù simulator gõ đúng.

QUYẾT ĐỊNH đề xuất: giữ ngưỡng không dấu < 0.05; hiệu chỉnh ngưỡng có dấu trên dữ liệu chạy thử thật rồi pre-register (điểm khởi đầu gợi ý ≥ 0.70, mới dựa trên 8 câu mẫu).
