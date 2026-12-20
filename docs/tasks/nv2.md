<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# NV2: Hồ sơ xin kinh phí NCKH sinh viên cấp trường/khoa
- **Người phụ trách:** Trang
- **Hạng mục:** Nguồn vốn
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** NV1 (Bảng chi phí 3 kịch bản + điểm cắt)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Làm hồ sơ xin trường/khoa cấp kinh phí cho đề tài nghiên cứu của sinh viên.

Thông tư 26/2021 của Bộ GD&ĐT giao trường hỗ trợ kinh phí cho đề tài sinh viên. Đây là nguồn tiền mặt khả thi nhất để trả thù lao cho khoảng 98 người tham gia.

## Mục tiêu

Có nguồn tiền mặt cho thù lao người tham gia (khoản tín dụng API không trả được).

## Đầu vào

Thông tư 26/2021/TT-BGDĐT (trường hỗ trợ kinh phí cho đề tài NCKH sinh viên); quy định và biểu mẫu của ĐH Thủy lợi (chưa tìm thấy công khai, hỏi GVHD / phòng KHCN); đề cương (Claude Doc); bảng chi phí nv1.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/funding/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: soạn bản nháp hồ sơ đăng ký đề tài NCKH sinh viên theo biểu mẫu của trường (khi có biểu mẫu thì bám đúng mẫu). Nội dung lấy từ đề cương: tính cấp thiết, mục tiêu, phương pháp, sản phẩm (bài nộp EMNLP 2027, bộ dữ liệu), kinh phí theo kịch bản 'chuẩn' của nv1, tiến độ. Chuẩn bị thêm danh sách câu hỏi để hỏi GVHD: đợt nhận hồ sơ, mức hỗ trợ tối đa, khoản nào được chi (thù lao người tham gia, API nước ngoài), chứng từ cần có.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Hồ sơ đăng ký đề tài NCKH SV (bản nộp) | `docs/funding/nv2_school_application.md` |

## Tiêu chí nghiệm thu

- [ ] Bản nháp hồ sơ theo mẫu trường
- [ ] Danh sách câu hỏi cho GVHD đã được trả lời
- [ ] Kinh phí khớp kịch bản nv1

## Phần con người bắt buộc làm (AI không làm thay)

- Trang hỏi GVHD và phòng KHCN
- GVHD ký/xác nhận
- Đức duyệt trước khi nộp

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu.
