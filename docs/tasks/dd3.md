<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# DD3: Kế hoạch quản lý dữ liệu (lưu trữ, ẩn danh, chia sẻ)
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Đạo đức & tuyển người
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Quy định dữ liệu người tham gia được cất ở đâu, ai được xem, giữ bao lâu, công bố thế nào.

Dữ liệu hội thoại có thể vô tình chứa thông tin cá nhân. Cần quy tắc rõ để bảo vệ người tham gia và để khi công bố dataset kèm paper không lộ ai.

## Mục tiêu

Quy định rõ dữ liệu nằm ở đâu, ai được xem, giữ bao lâu, công bố dạng nào.

## Đầu vào

Kiến trúc hiện tại: Postgres (Neon) cho staging, export zip có pid đã salt, textstats.py lọc PII, /withdraw.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: viết data management plan 1–2 trang: các loại dữ liệu, nơi lưu, quyền truy cập (ai giữ NCKH_ADMIN_TOKEN), mã hóa/ẩn danh, quy trình xóa khi người tham gia rút, thời hạn lưu, phiên bản công bố kèm paper (lọc lại PII bằng textstats.py + kiểm tay mẫu), giấy phép dữ liệu. Đối chiếu với code hiện có trong app/ để chỉ ra chỗ còn thiếu.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kế hoạch quản lý dữ liệu (DMP) | `docs/ethics/data_management_plan.md` |

## Tiêu chí nghiệm thu

- [ ] Có bảng 'loại dữ liệu → nơi lưu → ai xem → thời hạn'
- [ ] Danh sách khoảng trống trong code (nếu có) giao lại cho Đức

## Phần con người bắt buộc làm (AI không làm thay)

- Quỳnh + Đức duyệt
- GVHD xem như phần của hồ sơ dd2

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu. Muốn AI đối chiếu với code trong app/ thì dùng AI lập trình đọc được repo (Claude Code, Copilot, Cursor, Codex...).
