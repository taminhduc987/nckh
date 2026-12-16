<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PP2: Khung paper theo khuôn ACL + kiểm hạn ARR
- **Người phụ trách:** Trang
- **Hạng mục:** Paper & novelty
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Dựng sẵn khung bài báo theo mẫu ACL và kiểm hạn nộp chính thức.

Có khung sớm thì mỗi việc khác biết mình đóng góp vào mục nào của paper. Hạn nộp phải lấy từ trang chính thức, không đoán.

## Mục tiêu

Có bản khung đủ mục (kể cả Limitations, Ethics Statement) để điền dần; biết chính xác hạn ARR cho EMNLP 2027.

## Đầu vào

Khuôn ACL chính thức; doc giải thích đề tài.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: paper/ (đề xuất) hoặc tài liệu riêng. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: kiểm hạn ARR/EMNLP 2027 trên trang chính thức (ghi link + ngày tra, không đoán). Dựng khung paper tiếng Anh theo ACL template: Introduction, Related Work, Setup (SEATauBench, task, điều kiện gõ), Data collection, Results, Analysis, Limitations, Ethics Statement. Mỗi mục ghi bullet nội dung dự kiến và việc nào trên bảng này cung cấp số liệu.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Khung paper ACL biên dịch được | `paper/` |
| Hạn ARR có nguồn chính thức | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Khung biên dịch được
- [ ] Hạn nộp có nguồn chính thức

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt nơi viết (Overleaf hay repo)

## Công cụ gợi ý

AI chat bất kỳ để dựng khung + Overleaf (LaTeX, khuôn ACL). Nếu để paper trong repo thì dùng AI lập trình như ở trên.
