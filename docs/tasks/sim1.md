<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# SIM1: Hướng dẫn user simulator tiếng Việt (b)
- **Người phụ trách:** Hưng
- **Hạng mục:** Simulated users
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** QD5 (Thống nhất ranh giới sim/ (Hưng) và analysis/run_sim.py (Cường))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Viết hướng dẫn để AI đóng vai một khách hàng Việt Nam, gõ có dấu hoặc không dấu.

'Simulated user' là AI đóng vai khách hàng thay cho người thật. Câu hỏi lõi của đề tài là: AI đóng vai này có giống người Việt thật không. Muốn vậy, trước hết AI phải được hướng dẫn nói tiếng Việt tự nhiên và đúng kiểu gõ.

## Mục tiêu

Simulator nói tiếng Việt tự nhiên như người thật, có hai biến thể có dấu/không dấu, theo mẫu per-language của τ-bench-LILT.

## Đầu vào

Hướng dẫn user simulator gốc của SEATauBench; analysis/prompts/ trong PR #2 (bản của Cường, cần hợp nhất theo qd5).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: sim/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: viết file hướng dẫn user simulator tiếng Việt (có dấu và không dấu) dựa trên guideline gốc của SEATauBench và cách τ-bench-LILT tổ chức per-language guideline. Giữ nguyên control token ###STOP###, ###TRANSFER###, ###OUT-OF-SCOPE###. Không sửa repo SEATauBench, tiêm ở runtime. Chạy thử 2 task bằng model rẻ với trần chi phí nhỏ đã được Đức duyệt và đo tỉ lệ dấu (textstats.py) để kiểm biến thể không dấu thật sự không dấu.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Hướng dẫn simulator có dấu / không dấu | `sim/prompts/` |
| Báo cáo chạy thử 2 task + tỉ lệ dấu | `sim/results/guideline_pilot.md` |

## Tiêu chí nghiệm thu

- [ ] Hai file hướng dẫn trong sim/
- [ ] Tỉ lệ dấu: có dấu > 0.9, không dấu < 0.05 trên 2 task thử
- [ ] Không trùng với analysis/prompts sau qd5

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt chi phí chạy thử
- Một người trong nhóm đọc 5 hội thoại mẫu xem có tự nhiên không

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
