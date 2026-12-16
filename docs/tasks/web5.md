<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB5: Host thu thật: chọn gói Render + Neon
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** QD1 (Chọn agent model trả phí cho pilot và thu thật)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chọn gói máy chủ để web chạy ổn định khi thu dữ liệu thật.

Gói miễn phí của Render 'ngủ' sau 15 phút không ai vào, người tham gia mở web sẽ phải chờ lâu hoặc lỗi. Thu thật cần máy chủ luôn bật và database bền.

## Mục tiêu

Server không ngủ giữa phiên, dữ liệu bền (Render free ngủ sau 15 phút, filesystem không bền).

## Đầu vào

Đề xuất trước: Neon free (Singapore) + Render starter khoảng $7/tháng; NCKH_MAX_ACTIVE khoảng 8 phiên trên 512 MB.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: render.yaml. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: tra giá hiện tại của Render và Neon (ghi nguồn + ngày), ước tính số phiên đồng thời cần cho đợt chính, đề xuất gói và chỉnh render.yaml (service production DEMO=0) để Đức chỉ việc bấm sync. Không đụng service đang chạy khi chưa được duyệt.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng chi phí host có nguồn | `docs/decisions/web5_hosting.md` |
| render.yaml cho bản thu thật | `render.yaml` |

## Tiêu chí nghiệm thu

- [ ] Bảng chi phí có nguồn
- [ ] PR render.yaml sẵn sàng

## Phần con người bắt buộc làm (AI không làm thay)

- Đức tạo/nâng gói, chi tiền, nhập secret trên dashboard

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR. Giá host tra trên trang chính thức của Render, Neon.
