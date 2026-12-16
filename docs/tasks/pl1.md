<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PL1: Pilot đường ống qua staging bằng model free
- **Người phụ trách:** Đức
- **Hạng mục:** Pilot
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chạy thử trên web với AI miễn phí (chưa có người thật) để xem toàn bộ quy trình chạy được không. Đã xong 9/12.

Pilot là buổi diễn tập. Bắt lỗi ở đây rẻ hơn nhiều so với phát hiện khi đã có 98 người tham gia. Kết quả: quy trình chạy trọn, nhưng model miễn phí quá chậm (8–115 giây/lượt) để dùng với người thật.

## Mục tiêu

Kiểm toàn luồng web với agent LLM thật + user simulator gốc, đo chi phí/phiên, kiểm score_runs.py.

## Đầu vào

app/pilot.py, service nckh-web-staging (DEMO=0, trần $2).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy python app/pilot.py không --yes để in ước tính chi phí, gửi Đức duyệt; sau khi Đức nhập key và duyệt, chạy 2 phiên, rồi score_runs.py chấm offline. Báo cáo: chi phí thật/phiên, số retry, lỗi, thời gian phản hồi agent, reward.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Báo cáo pilot agent: chi phí/phiên, lỗi, reward | `docs/pilot/pl1_report.md` |

## Tiêu chí nghiệm thu

- [ ] 2 phiên hoàn tất, có reward
- [ ] Chi phí thật so với ước tính
- [ ] Ghi model ID, ngày, temperature, seed, commit

## Phần con người bắt buộc làm (AI không làm thay)

- Đức nhập API key trên Render và duyệt chi phí

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
