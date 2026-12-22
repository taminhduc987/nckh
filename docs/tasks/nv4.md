<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# NV4: Nguồn khác: quỹ, doanh nghiệp, thù lao thay thế
- **Người phụ trách:** Đức
- **Hạng mục:** Nguồn vốn
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** NV1 (Bảng chi phí 3 kịch bản + điểm cắt)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Tìm thêm nguồn tiền dự phòng: quỹ, doanh nghiệp, hoặc thù lao không bằng tiền mặt.

Nếu trường và các hãng AI không cấp đủ, cần sẵn phương án khác để không phải cắt cỡ mẫu. Thù lao thay thế phải đúng đạo đức: không ép buộc, ai rút lui vẫn giữ quyền lợi.

## Mục tiêu

Có phương án dự phòng nếu kinh phí trường và credit không đủ.

## Đầu vào

Bảng chi phí nv1; kế hoạch tuyển (dd4).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/funding/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: liệt kê các nguồn khác có thật (quỹ khoa/bộ môn, quỹ hỗ trợ nghiên cứu, doanh nghiệp công nghệ Việt quan tâm tiếng Việt / chatbot CSKH), mỗi nguồn có link và điều kiện. Soạn thư ngỏ tài trợ 1 trang. Đánh giá phương án thù lao không bằng tiền mặt (quà, chứng nhận) theo góc đạo đức: không được ép buộc, người rút lui không mất quyền lợi. Không bịa tên quỹ hay chương trình.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Danh sách nguồn khác + thư ngỏ tài trợ | `docs/funding/nv4_other_sources.md` |

## Tiêu chí nghiệm thu

- [ ] Danh sách nguồn có link + điều kiện
- [ ] Thư ngỏ tài trợ 1 trang
- [ ] Đánh giá đạo đức của thù lao thay thế

## Phần con người bắt buộc làm (AI không làm thay)

- Đức liên hệ trực tiếp nhà tài trợ
- Quỳnh xem phần đạo đức của thù lao thay thế

## Công cụ gợi ý

AI có tra web và trích nguồn (Claude Research, ChatGPT deep research, Gemini Deep Research, Perplexity). Tự mở từng link để kiểm, vì AI có thể bịa tên quỹ.
