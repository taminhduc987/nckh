<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# DD4: Kế hoạch tuyển khoảng 98 người tham gia
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Đạo đức & tuyển người
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** DD1 (Soạn consent chính thức v1.0)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Lên kế hoạch tìm khoảng 98 người tham gia, đủ cả hai kiểu gõ và các vùng miền.

Cần ít nhất 40 người mỗi nhóm thì kết luận thống kê mới chắc. Nếu toàn sinh viên một trường, một vùng thì kết quả không đại diện cho người Việt nói chung.

## Mục tiêu

Đủ ≥40 người mỗi nhóm kiểu gõ, có phân bố vùng miền cho trục phụ phương ngữ.

## Đầu vào

Ngân sách thù lao trong khoảng 15,7 triệu đồng; khảo sát đầu vào trên web (vùng, thiết bị, bộ gõ, thói quen gõ).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: lập kế hoạch tuyển: tiêu chí (≥18 tuổi, người Việt, quen mua sắm/đặt vé online), kênh tuyển, mức thù lao/người (tính từ ngân sách), cách cân bằng vùng miền và thói quen gõ có dấu/không dấu, cách tránh người tham gia hai lần, tin nhắn mời mẫu, FAQ. Không yêu cầu PII trong form đăng ký ngoài mức tối thiểu để trả thù lao, và tách khỏi dữ liệu nghiên cứu.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kế hoạch tuyển + tin nhắn mời + FAQ | `docs/ethics/recruitment_plan.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng chỉ tiêu theo nhóm
- [ ] Tin nhắn mời + FAQ
- [ ] Quy trình trả thù lao bằng mã HMAC không lộ danh tính

## Phần con người bắt buộc làm (AI không làm thay)

- Quỳnh liên hệ kênh tuyển
- Đức duyệt mức thù lao và chi tiền

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu.
