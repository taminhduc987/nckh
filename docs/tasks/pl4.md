<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PL4: Tính power / cỡ mẫu từ pilot
- **Người phụ trách:** Cường
- **Hạng mục:** Pilot
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PL3 (Chạy pipeline phân tích trên dữ liệu pilot); QD3 (Chốt thiết kế gán kiểu gõ trong-chủ-thể (ABBA/BAAB))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Tính xem cần bao nhiêu người thì kết luận thống kê đủ chắc.

'Power' là xác suất phát hiện được khác biệt nếu nó thật sự tồn tại. Quá ít người thì dù có khác biệt cũng không chứng minh được; quá nhiều thì tốn tiền. Dùng số liệu pilot để tính cho sát.

## Mục tiêu

Kiểm tra ≥40 người mỗi nhóm có đủ phát hiện effect mong đợi không.

## Đầu vào

Phương sai từ pilot, thiết kế đã chốt (qd3).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: mô phỏng power cho các giả thuyết confirmatory (H1 sim vs real, H2 kiểu gõ, H3 tương tác) với mixed-effects logistic, dùng phương sai từ pilot, với 40/50/60 người mỗi nhóm. Có seed, báo effect size tối thiểu phát hiện được (MDE).

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Power simulation + MDE | `analysis/reports/power.md` |
| Script mô phỏng có seed | `analysis/power_sim.py` |

## Tiêu chí nghiệm thu

- [ ] Bảng power theo cỡ mẫu có seed
- [ ] Khuyến nghị cỡ mẫu cuối cùng

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt cỡ mẫu (ảnh hưởng ngân sách)

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR. Mô phỏng power chạy được trên laptop bằng Python/R.
