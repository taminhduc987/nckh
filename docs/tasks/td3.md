<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# TD3: Chấm offline toàn bộ (sim + real cùng judge)
- **Người phụ trách:** Đức
- **Hạng mục:** Thu dữ liệu thật
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** TD1 (Tuyển và thu dữ liệu đợt chính); SIM2 (Chạy RQ1: 4–5 họ model đóng vai user)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chấm điểm toàn bộ hội thoại người thật và mô phỏng bằng cùng một bộ chấm.

Một số tiêu chí cần AI làm giám khảo (judge). Phải dùng cùng judge cho hai bên, và kiểm tay một ít để chắc judge chấm đúng.

## Mục tiêu

Có reward cho mọi phiên thật và sim với cùng judge, cùng TAU2_DATA_DIR.

## Đầu vào

app/score_runs.py, kết quả sim (sim2). Judge theo qd1: gpt-6-luna (nếu agent cuối là gpt-6-luna thì judge là claude-haiku-5-5). Kiểm judge bằng 2 người chấm trên khoảng 50 run tiếng Việt (Cohen's κ).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy score_runs.py không --yes để in ước tính chi phí judge cho toàn bộ phiên thật + sim, chờ Đức duyệt, rồi chạy với --yes. Ghi judge model ID, ngày, chi phí. Kiểm ngẫu nhiên 10 phiên NL_ASSERTION bằng tay.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Điểm mọi phiên (sim + real, cùng judge) | `analysis/results/scores/` |
| Ghi chép judge + chi phí | `analysis/results/scores/README.md` |

## Tiêu chí nghiệm thu

- [ ] Mọi phiên có reward
- [ ] Judge giống nhau cho sim và real
- [ ] Có kiểm tay 10 phiên

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt chi phí judge
- Một người đọc kiểm 10 phiên

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
