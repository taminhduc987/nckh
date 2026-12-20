<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# DD1: Soạn consent chính thức v1.0
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Đạo đức & tuyển người
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Viết phiếu đồng ý tham gia chính thức mà người tham gia đọc trước khi bắt đầu.

Nghiên cứu có người thật bắt buộc phải có 'informed consent': người tham gia hiểu mình làm gì, dữ liệu nào bị thu, và có quyền rút lui. Thiếu cái này thì không được thu dữ liệu và paper sẽ bị loại ở khâu đạo đức.

## Mục tiêu

Thay bản nháp v0.1-draft bằng phiếu đồng ý tham gia đầy đủ, rõ ràng, tiếng Việt.

## Đầu vào

Consent nháp trên web (NCKH_CONSENT_* chưa đặt); luồng web: mã tham gia → consent → khảo sát → task; có /withdraw; không thu PII.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: soạn phiếu consent tiếng Việt cho nghiên cứu: mục đích, việc người tham gia làm (chat với trợ lý AI trong vai khách hàng), thời gian ước tính, thù lao, rủi ro (thấp), dữ liệu thu (văn bản hội thoại, thời gian gõ, khảo sát ngắn; KHÔNG thu tên, SĐT, email), ẩn danh, quyền rút lui và xóa dữ liệu (/withdraw), thời hạn lưu trữ, chia sẻ dữ liệu khi công bố, liên hệ nhóm và GVHD (để trống chỗ GVHD điền). Kèm bản tóm tắt 5 dòng hiển thị trên web và giá trị đề xuất cho NCKH_CONSENT_VERSION.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Phiếu consent v1.0 + bản tóm tắt 5 dòng cho web | `docs/ethics/consent_v1.0.md` |

## Tiêu chí nghiệm thu

- [ ] Phiếu ≤ 1 trang A4, đọc được trong 2 phút
- [ ] Không yêu cầu bất kỳ PII nào
- [ ] Có mục rút lui + xóa dữ liệu
- [ ] PR vào docs/ethics/

## Phần con người bắt buộc làm (AI không làm thay)

- GVHD đọc và duyệt
- Quỳnh chịu trách nhiệm nội dung cuối

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu.
