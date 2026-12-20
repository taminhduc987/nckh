<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PT1: Đăng ký trước kế hoạch phân tích (pre-registration)
- **Người phụ trách:** Cường
- **Hạng mục:** Phân tích
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PL4 (Tính power / cỡ mẫu từ pilot)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Viết trước kế hoạch phân tích và khóa lại trước khi nhìn dữ liệu thật.

Nếu xem dữ liệu rồi mới chọn cách phân tích, rất dễ vô tình chọn cách cho kết quả đẹp (p-hacking). Đăng ký trước giúp reviewer tin kết quả. 'Confirmatory' là các giả thuyết đã cam kết trước; 'exploratory' là phần khám phá thêm.

## Mục tiêu

Khóa giả thuyết confirmatory H1–H4, metric, kiểm định, hiệu chỉnh Holm trước khi xem dữ liệu thật.

## Đầu vào

stats_analysis.py trong PR #2; power (pl4).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: viết analysis plan: IV/DV, metric (task success, pass^k, tương quan sim–real theo task), mô hình mixed-effects, effect size, hiệu chỉnh multiple comparisons, tiêu chí loại phiên, cách xử lý task passive_db_pass. Tách rõ confirmatory/exploratory. Đề xuất nơi đăng ký (ví dụ OSF) để Đức quyết.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kế hoạch phân tích đăng ký trước (+ link OSF) | `analysis/preregistration.md` |

## Tiêu chí nghiệm thu

- [ ] Tài liệu có timestamp trước ngày thu thật
- [ ] Code phân tích chạy được trên dữ liệu giả đúng như plan

## Phần con người bắt buộc làm (AI không làm thay)

- Đức + GVHD duyệt
- Đức quyết có đăng ký công khai không

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu. Phần code kiểm kế hoạch dùng AI lập trình đọc được repo (Claude Code, Copilot, Cursor, Codex...).
