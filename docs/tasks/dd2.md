<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# DD2: Hồ sơ chấp thuận đạo đức (IRB) với trường
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Đạo đức & tuyển người
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** DD1 (Soạn consent chính thức v1.0); DD3 (Kế hoạch quản lý dữ liệu (lưu trữ, ẩn danh, chia sẻ))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Xin trường hoặc GVHD chấp thuận về mặt đạo đức trước khi mời người thật tham gia.

Hội nghị như EMNLP yêu cầu mục Ethics Statement, phải nói nghiên cứu đã được xem xét đạo đức. 'IRB' là hội đồng đạo đức nghiên cứu; nếu trường không có thì cần văn bản xác nhận của GVHD.

## Mục tiêu

Có văn bản chấp thuận hoặc xác nhận miễn trừ của trường/GVHD trước khi thu dữ liệu thật; EMNLP Ethics Statement cần nêu.

## Đầu vào

Consent v1.0 (dd1), kế hoạch dữ liệu (dd3), mô tả thí nghiệm.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: soạn bộ hồ sơ xin chấp thuận đạo đức cho nghiên cứu có người tham gia: tóm tắt đề tài, quy trình, rủi ro và giảm thiểu, consent, quản lý dữ liệu, thù lao. Soạn email ngắn gửi GVHD hỏi trường có hội đồng đạo đức không và cần mẫu nào. Nếu trường không có hội đồng, đề xuất phương án: GVHD ký xác nhận + mô tả trong Ethics Statement.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Hồ sơ xin chấp thuận đạo đức | `docs/ethics/irb/` |
| Email hỏi GVHD (bản nháp) | `docs/ethics/irb/email_gvhd.md` |

## Tiêu chí nghiệm thu

- [ ] Hồ sơ đủ mục
- [ ] Email cho GVHD sẵn sàng gửi

## Phần con người bắt buộc làm (AI không làm thay)

- Quỳnh gửi email và làm việc trực tiếp với GVHD/trường
- Lưu văn bản chấp thuận (không đưa lên trang này nếu có chữ ký/thông tin cá nhân)

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu. Email gửi GVHD do bạn tự gửi từ hộp thư của mình.
