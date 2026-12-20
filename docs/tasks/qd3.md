<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# QD3: Chốt thiết kế gán kiểu gõ trong-chủ-thể (ABBA/BAAB)
- **Người phụ trách:** Đức
- **Hạng mục:** Quyết định nền
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Quyết mỗi người tham gia gõ cả có dấu lẫn không dấu, hay chỉ một kiểu.

Đây là trục chính của đề tài. 'Trong-chủ-thể' (mỗi người làm cả hai kiểu) cần ít người hơn vì so được trên chính người đó, nhưng có thể bị ảnh hưởng thứ tự (làm kiểu trước quen tay cho kiểu sau). 'Giữa-chủ-thể' (mỗi người một kiểu) sạch hơn nhưng cần nhiều người hơn.

## Mục tiêu

Quyết mỗi người làm cả hai điều kiện có dấu/không dấu (trong-chủ-thể) hay chỉ một (giữa-chủ-thể).

## Đầu vào

app/assignment.py (đã sửa confound task × kiểu gõ trong PR #3); yêu cầu ≥40 người mỗi nhóm.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: không sửa code (chỉ phân tích), hoặc app/assignment.py nếu Đức đổi thiết kế. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: so sánh within-subject (ABBA/BAAB, 4 task/người) với between-subject cho trục có dấu/không dấu: power với ~98 người, carry-over effect, người quen gõ có dấu bị ép gõ không dấu (tính tự nhiên), cách phân tích (mixed-effects có random effect người + task). Mô phỏng power bằng dữ liệu giả với effect size giả định 10–15 điểm phần trăm.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| So sánh 2 thiết kế gán kiểu gõ | `docs/decisions/qd3_typing_assignment.md` |
| Dòng QUYẾT ĐỊNH về NCKH_TYPING_MODE | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng trade-off 2 thiết kế
- [ ] Kết quả mô phỏng power có seed
- [ ] Dòng QUYẾT ĐỊNH về NCKH_TYPING_MODE

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt, có thể hỏi GVHD

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
