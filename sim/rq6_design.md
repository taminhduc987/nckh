# Thiết kế Improved User Simulator cho RQ6 (Training-Free Ablation Framework)

## 1. Động lực và căn cứ học thuật

Các kết quả thực nghiệm gần đây chỉ ra ba nguồn sai lệch chính giữa LLM-simulated users và người dùng thật trong đánh giá tool-using agent:

1. **Seshadri, P., Cahyawijaya, S., Odumakinde, A., Singh, S., & Goldfarb-Tarrant, S. (ACL 2026).** *Lost in Simulation: LLM-Simulated Users are Unreliable Proxies for Human Users in Agentic Evaluations.*
   - arXiv: https://arxiv.org/abs/2601.17087 · ACL Anthology: https://aclanthology.org/2026.acl-long.2192/
   - **Phát hiện cốt lõi:** Tỉ lệ thành công của agent biến thiên tới 9 điểm phần trăm chỉ khi đổi LLM đóng vai user; calibration error chênh lệch mạnh theo nhóm ngôn ngữ/phương ngữ và độ tuổi (AAVE, Indian English).
2. **Zhou, X., Sun, W., Ma, Q., Xie, Y., Liu, J., Du, W., Welleck, S., Yang, Y., Neubig, G., Wu, T., & Sap, M. (COLM 2026).** *Mind the Sim2Real Gap in User Simulation for Agentic Tasks.*
   - arXiv: https://arxiv.org/abs/2603.11245
   - **Phát hiện cốt lõi:**
     - **Behavioral Gap ("Easy Mode"):** User simulator quá hợp tác, quá lịch sự, ít chần chừ/bực bội → đẩy tỉ lệ thành công của agent lên cao giả tạo so với người thật.
     - **Stylistic Uniformity:** Độ biến thiên độ dài lượt nói (`VerbCV`) thấp — simulator viết đều tay, đầy đủ câu cú kiểu trợ lý thay vì xen kẽ lượt rất ngắn (`1–3` từ) và lượt giải thích dài như người thật.
     - **RLHF Persona Drift:** Chỉ prompt persona đơn giản dễ bị trôi ngược về hành vi "trợ lý ngoan ngoãn".
3. **Uhlig, K., Mokhtari, K., Arslan, A., Kim, Y., & Wuebker, J. (Nov 2026).** *τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks.*
   - arXiv: https://arxiv.org/abs/2611.07203 · GitHub: https://github.com/lilt/tau-bench-lilt
   - **Phát hiện cốt lõi:** Hướng dẫn per-language (`user_simulator/language_instructions/<locale>.md`) kiểm soát bảo toàn thực thể (entity preservation) và ngữ vực bản địa giúp giảm mạnh lỗi mô phỏng do dịch/chuyển ngữ.

Ngoài ra, khi đọc mã nguồn SEATauBench commit `312f3e6` (`src/tau2/user/user_simulator.py` + `data/tau2/user_simulator/simulation_guidelines.md`), phát hiện một **lỗi kỹ thuật quan trọng**:
- `UserSimulator.system_prompt` gọi `guidelines.replace("<PERSONA_GUIDELINES>", persona_guidelines)`, nhưng file `simulation_guidelines.md` (chế độ text) **không có placeholder `<PERSONA_GUIDELINES>`** (chỉ có trong `simulation_guidelines_voice.md`). Do đó mọi `PersonaConfig` ở chế độ text của SEATauBench mặc định bị bỏ qua âm thầm! Các file guideline trong `sim/guidelines/vi_*.md` đã khắc phục triệt để điểm này.

---

## 2. Ba trục cải thiện đề xuất cho RQ6 (Ablation có kiểm soát)

Thiết kế dưới dạng **3 mô-đun độc lập, bật/tắt được** để chạy ablation có kiểm soát (confirmatory vs exploratory):

### Trục A1 — Factored Vietnamese Persona & Anti-Cooperativeness (`ViPersonaProfile`)
- **Căn cứ:** Chống "Easy Mode" quá hợp tác (Zhou et al., 2026) và thiên lệch nhân khẩu/phương ngữ (Seshadri et al., 2026).
- **Thiết kế:** Kế thừa `tau2.data_model.persona.PersonaConfig`, tách thành 4 chiều trực giao (có thể gán tường minh hoặc lấy mẫu có trọng số theo phân bố mẫu thật ở tập train):
  1. `typing_style`: `diacritics` | `no_diacritics` (trục chính của đề tài).
  2. `cooperativeness`: `cooperative` | `guarded` (chỉ trả lời đúng câu hỏi, không gợi ý bước tiếp cho agent) | `frustrated_on_friction` (tỏ rõ sốt ruột/nghi ngờ nếu agent hỏi lặp hoặc từ chối chính sách).
  3. `register_dialect`: `neutral_north` | `casual_south` | `formal_older` | `code_mix_office` (trục phụ phương ngữ/tuổi).
  4. `disclosure_pace`: `strict_minimal` (tối đa 1 mẩu thông tin mỗi lượt) | `progressive`.
- **Cơ chế chống RLHF Persona Drift:** Mỗi khối persona gắn ràng buộc hành vi phủ định cụ thể (*không cảm ơn thừa mỗi lượt, không tự tóm tắt lại bước làm thay agent*).

### Trục A2 — Leakage-Safe Style-Only Few-Shot Retrieval (`LeakageSafeFewShotPool`)
- **Căn cứ:** Người thật có nhịp viết tắt, không dấu, ngắt ý và thái độ mà chỉ mô tả trừu tượng khó nắm bắt (Seshadri et al., 2026; Zhou et al., 2026).
- **Trạng thái hiện tại:** **CHỈ DỰNG KHUNG CODE — CHƯA CHẠY CHO ĐẾN KHI CÓ DỮ LIỆU NGƯỜI THẬT.**
- **Nguyên tắc chống rò rỉ tập đánh giá (Zero Data Leakage — bắt buộc theo CLAUDE.md §2.6):**
  1. **Participant-disjoint & Leave-One-Task-Out (LOTO) Split:** Khi mô phỏng `task_id = T` cho fold đánh giá `k`, hàm `select_examples(task_id=T, eval_participant_ids=...)` **loại bỏ cứng** toàn bộ hội thoại thuộc `task_id == T` VÀ toàn bộ hội thoại của người tham gia nằm trong tập test fold `k`.
  2. **Chỉ trích xuất câu thoại mang phong cách (Style-Only Utterances), KHÔNG nạp quỹ đạo giải nhiệm vụ:** Mỗi ví dụ few-shot chỉ là 2–4 câu nhắn ngắn của người thật đã được tẩy thực thể (`[ORDER_ID]`, `[EMAIL]`, `[NAME]`, `[ZIP]`) để simulator học *nhịp gõ, cách viết tắt, cách phản ứng* chứ không học thuộc cách giải task.
  3. **Khớp điều kiện gõ:** Chỉ lấy ví dụ cùng `typing_condition` (`diacritics` hoặc `no_diacritics`) để không làm nhiễu biến độc lập.

### Trục A3 — Turn-Length & Burstiness Calibration (`LengthCalibrationConfig`)
- **Căn cứ:** Metric `VerbCV` (hệ số biến thiên độ dài lượt nói) của Zhou et al. (`2603.11245`). LLM chuẩn tạo các câu dài đồng đều; người Việt chat CSKH thực tế thường xen kẽ các lượt siêu ngắn (`"ok shop"`, `"ko nho"`, `"19122"`) với các lượt yêu cầu vừa (`10–25` từ).
- **Thiết kế:**
  - Phân bố rời rạc 3 mức độ dài lượt (`micro`: 1–4 từ, `short`: 5–14 từ, `medium`: 15–30 từ), điều khiển qua seed tái lập.
  - Tham số mặc định trước khi có dữ liệu là **prior giả định (chưa hiệu chỉnh)**; sau khi thu dữ liệu thật, gọi `LengthCalibrationConfig.fit_from_human_turns(train_turns)` **chỉ trên tập huấn luyện** để khớp phân vị độ dài thật.
  - Tùy chọn gắn `max_tokens` mềm để ngăn simulator sinh đoạn văn dài kiểu trợ lý.

---

## 3. Lưu ý phản biện ("Reviewer 2") cần ghi rõ trong bài báo
- **Giới hạn của Prompting-only:** Zhou et al. (`2603.11245`) chỉ ra rằng prompt/persona/few-shot cải thiện hành vi bề mặt (`VerbCV`, sắc thái), nhưng có thể chưa xóa hết hoàn toàn Sim2Real gap so với preference fine-tuning trên dữ liệu người thật (vốn vượt ngân sách GPU hiện tại). Do đó trong paper nên định vị RQ6 là **đánh giá định lượng mức giảm sai lệch đạt được bằng các can thiệp training-free (không cần GPU)** và nêu fine-tuning là hướng mở rộng.
- **Tách Confirmatory vs Exploratory:**
  - *Confirmatory:* So sánh ECE (Expected Calibration Error), Kendall's $\tau$ xếp hạng agent, và chênh lệch `pass@1` giữa baseline SEATauBench vs biến thể có dấu/không dấu (`vi_diacritics`, `vi_no_diacritics`) vs `RQ6` (trên held-out fold).
  - *Exploratory:* Tác động riêng lẻ từng trục A1/A2/A3 và phân tổ theo phương ngữ (`register_dialect`).
