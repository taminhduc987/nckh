# Vị trí chính thức của prompt/guideline user simulator (`sim/guidelines/`)

Theo quyết định **QD5** (`docs/decisions/qd5_sim_analysis_boundary.md`, mục 2, ngày 2026-12-16):

- **Nguồn duy nhất (single source of truth)** cho toàn bộ hướng dẫn user simulator tiếng Việt là thư mục **`sim/guidelines/`** (không nhân bản file sang `sim/prompts/` để tránh lệch phiên bản):
  - `co_dau` (biến thể chính — có dấu): `../guidelines/vi_diacritics.md`
  - `khong_dau` (biến thể chính — không dấu thuần, đã bỏ yêu cầu viết tắt để tránh confound): `../guidelines/vi_no_diacritics.md`
  - `khong_dau_abbrev` (điều kiện thứ ba tùy chọn, chỉ exploratory): `../guidelines/vi_no_diacritics_chat_abbrev.md`
  - Phụ lục user tools: `../guidelines/vi_tools_addon.md`
- Lý do giữ con trỏ tại `sim/prompts/README.md`: tài liệu `docs/tasks/sim1.md` (sinh tự động từ Bảng việc) ghi đường dẫn đề xuất `sim/prompts/`, còn quyết định kỹ thuật QD5 và `CLAUDE.md` §2b chốt `sim/guidelines/*.md`. Giữ 1 nguồn duy nhất trong `sim/guidelines/` đảm bảo SHA-256 trong `run_manifest.json` / `sim_runs.jsonl` luôn nhất quán.
