<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB1: Web thu dữ liệu + Postgres + admin (PR #1)
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Trang web để người thật đóng vai khách hàng chat với nhân viên AI. Đã xong.

Đây là công cụ thu dữ liệu chính: mỗi hội thoại của người thật được lưu lại để chấm điểm và so với người mô phỏng.

## Mục tiêu

Người thật đóng vai khách hàng chat với agent; lưu SimulationRun JSON, partial mỗi lượt, log token/chi phí.

## Đầu vào

SEATauBench commit 312f3e6, VietUserGymEnv.

## Nhiệm vụ (brief)

Đã xong. Muốn sửa tiếp web thì dùng brief dưới đây, rồi ghi rõ thay đổi cần làm.

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.



## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Web thu dữ liệu (PR #1 đã merge) | `app/` |

## Tiêu chí nghiệm thu

- [ ] Đã merge vào main
- [ ] Test app pass

## Phần con người bắt buộc làm (AI không làm thay)

- Đức merge

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
