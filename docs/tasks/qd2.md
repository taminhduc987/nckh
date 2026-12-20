<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# QD2: Duyệt danh sách 20 task (task_plan.json)
- **Người phụ trách:** Đức
- **Hạng mục:** Quyết định nền
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chốt 20 tình huống mua sắm/đặt vé mà cả người thật lẫn người mô phỏng sẽ cùng làm.

Mỗi 'task' là một tình huống có đáp án chuẩn (ví dụ: đổi size áo trong đơn #123). So sánh chỉ công bằng khi hai bên làm đúng cùng bộ task. Hiện có 5/20 task mà agent không làm gì vẫn được tính đúng, nên chúng làm loãng kết quả.

## Mục tiêu

Chốt 20 task (12 retail, 8 airline) + task luyện tập retail/73 dùng cho cả người thật và sim.

## Đầu vào

app/task_plan.json (đề xuất, seed 300); cờ passive_db_pass: 5/20 task agent thụ động vẫn đạt DB reward.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/task_plan.json và app/select_tasks.py. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: rà 20 task đề xuất. Với từng task: tóm tắt kịch bản tiếng Việt, độ khó (p_en), số hành động gold, có passive_db_pass không. Đề xuất thay các task passive_db_pass nếu chúng làm loãng tín hiệu, hoặc giữ nhưng báo cáo riêng. Kiểm tra cân bằng retail/airline và rủi ro task leak (task τ²-Bench có thể đã nằm trong dữ liệu huấn luyện). Xuất bảng + PR nếu đổi task.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng 20 task kèm lý do giữ/thay | `docs/decisions/qd2_task_plan.md` |
| task_plan.json đã chốt | `app/task_plan.json` |
| Dòng QUYẾT ĐỊNH | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng 20 task có lý do giữ/thay
- [ ] task_plan.json mới (nếu đổi) vẫn qua test
- [ ] Ghi rõ cách xử lý 5 task passive_db_pass

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt danh sách cuối cùng

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
