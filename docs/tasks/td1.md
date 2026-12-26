<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# TD1: Tuyển và thu dữ liệu đợt chính
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Thu dữ liệu thật
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** DD2 (Hồ sơ chấp thuận đạo đức (IRB) với trường); DD4 (Kế hoạch tuyển khoảng 98 người tham gia); WEB6 (Đóng băng UI + config trước thu thật); PL4 (Tính power / cỡ mẫu từ pilot); WEB5 (Host thu thật: chọn gói Render + Neon)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Đợt thu dữ liệu chính: mời đủ người tham gia và theo dõi chỉ tiêu.

Đây là lúc lấy dữ liệu thật. Chỉ bắt đầu khi đạo đức đã duyệt, web đã khóa, cỡ mẫu đã chốt.

## Mục tiêu

Đủ cỡ mẫu đã chốt, cân bằng nhóm kiểu gõ và vùng miền.

## Đầu vào

Chấp thuận đạo đức (dd2), kế hoạch tuyển (dd4), web đã đóng băng (web6), cỡ mẫu (pl4).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: hỗ trợ điều phối đợt thu: soạn tin nhắn mời theo đợt, bảng theo dõi chỉ tiêu theo nhóm (chỉ dùng số đếm từ /admin, không tên), trả lời FAQ, nhắc người bỏ dở. Không đưa danh sách liên hệ của người tham gia cho AI.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng theo dõi chỉ tiêu (chỉ số đếm) | `docs/collection/progress.md` |
| Tin nhắn mời theo đợt | `docs/ethics/recruitment_messages.md` |

## Tiêu chí nghiệm thu

- [ ] Đạt chỉ tiêu mỗi nhóm
- [ ] Không có PII trong dữ liệu nghiên cứu

## Phần con người bắt buộc làm (AI không làm thay)

- Quỳnh giao tiếp trực tiếp với người tham gia
- Đức trả thù lao

## Công cụ gợi ý

AI chat bất kỳ để soạn tin nhắn và FAQ. Việc tuyển và liên hệ người tham gia là của con người.
