# Thiết kế Improved User Simulator cho RQ6 (Training-Free Ablation Framework)

> Quy trình chạy, chống rò dữ liệu và cách đo: `sim/results/rq6/README.md`.

## 1. Động lực và căn cứ học thuật

Các kết quả thực nghiệm gần đây chỉ ra ba nguồn sai lệch chính giữa LLM-simulated users và người dùng thật trong đánh giá tool-using agent:

1. **Seshadri, P., Cahyawijaya, S., Odumakinde, A., Singh, S., & Goldfarb-Tarrant, S. (ACL 2026).** *Lost in Simulation: LLM-Simulated Users are Unreliable Proxies for Human Users in Agentic Evaluations.* [arXiv:2601.17087](https://arxiv.org/abs/2601.17087) · [ACL Anthology](https://aclanthology.org/2026.acl-long.2192/)
2. **Zhou, X., Sun, W., Ma, Q., Xie, Y., Liu, J., Du, W., Welleck, S., Yang, Y., Neubig, G., Wu, T., & Sap, M. (COLM 2026).** *Mind the Sim2Real Gap in User Simulation for Agentic Tasks.* [arXiv:2603.11245](https://arxiv.org/abs/2603.11245)
3. **Uhlig, K., Mokhtari, K., Arslan, A., Kim, Y., & Wuebker, J. (Nov 2026).** *τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks.* [arXiv:2611.07203](https://arxiv.org/abs/2611.07203) · [github.com/lilt/tau-bench-lilt](https://github.com/lilt/tau-bench-lilt)

Phát hiện kỹ thuật tại SEATauBench commit `312f3e6`: `UserSimulator.system_prompt` gọi `.replace("<PERSONA_GUIDELINES>", ...)`, nhưng file `simulation_guidelines.md` (chế độ text) **thiếu placeholder `<PERSONA_GUIDELINES>`** nên `PersonaConfig` bị bỏ qua âm thầm. Các file trong `sim/guidelines/` đã bổ sung sẵn placeholder này.

## 2. Ba trục cải thiện (Ablation độc lập, đồng bộ `co_dau`/`khong_dau` theo QD5)

- **A1 — Factored Vietnamese Persona (`ViPersonaProfile`):** 4 chiều trực giao (`typing_condition`, `cooperativeness` chống "Easy Mode", `register_dialect`, `disclosure_pace`).
- **A2 — Leakage-Safe Style-Only Few-Shot (`LeakageSafeFewShotPool`):** Chỉ là khung code chờ dữ liệu người thật (sau `pt2`), áp cứng Leave-One-Task-Out + Participant-Disjoint + `scrub_task_entities()` tẩy `[ORDER_ID]`/`[EMAIL]`/`[PHONE]`/`[ID_NUMBER]`/`[ZIP]`.
- **A3 — Burstiness / Turn-Length Calibration (`LengthCalibrationConfig`):** Nhắm tới metric `VerbCV` của Zhou et al. (`2603.11245`), có `fit_from_human_turns()` chỉ hiệu chỉnh trên tập train người thật.

> Lưu ý QD5: Biến thể có viết tắt/lỗi gõ nhanh (`vi_no_diacritics_chat_abbrev.md` / `khong_dau_abbrev`) được tách khỏi điều kiện chính `khong_dau` để tránh confound giữa trục dấu và trục viết tắt; chỉ dùng cho phân tích **exploratory**.
