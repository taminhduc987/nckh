<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# QD4: Quyết cách tra cứu tên khi người dùng gõ không dấu
- **Người phụ trách:** Đức
- **Hạng mục:** Quyết định nền
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Quyết cách xử lý khi khách gõ tên không dấu mà hệ thống chỉ tìm được tên có dấu.

Sau khi Việt hóa dữ liệu, công cụ tra cứu khách hàng so khớp đúng từng dấu. Người gõ 'Nguyen Van An' sẽ không tìm thấy 'Nguyễn Văn An'. Nếu để vậy, nhóm không dấu thua vì lỗi cài đặt chứ không vì cách gõ, và kết luận của paper sai.

## Mục tiêu

Tránh bất lợi cơ học: sau Việt hóa, tool find_user_id_by_name_zip so khớp CÓ DẤU nên tên gõ không dấu không tìm thấy user.

## Đầu vào

Test trong scripts/vietnamize ghi nhận rủi ro; 3 phương án: giữ nguyên / tra cứu bỏ dấu (áp cho cả sim) / tên DB không dấu.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: scripts/vietnamize/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: đánh giá 3 phương án xử lý tra cứu tên không dấu. Với mỗi phương án: ảnh hưởng tới validity của trục có dấu/không dấu (đây là hiện tượng thật cần đo hay là nhiễu do cài đặt?), phải sửa gì ở overlay, sim có dùng cùng DB không, gold trajectory còn 114/114 và 50/50 không. Viết test chứng minh.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Phân tích 3 phương án tra cứu tên không dấu | `docs/decisions/qd4_name_lookup.md` |
| Test cho phương án chọn | `scripts/vietnamize/` |
| Dòng QUYẾT ĐỊNH | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Phân tích 3 phương án có kết luận
- [ ] Gold vẫn 114/114 retail, 50/50 airline
- [ ] Dòng QUYẾT ĐỊNH

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt phương án (ảnh hưởng claim của paper)

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
