<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# SIM4: Hoàn thiện và merge PR #2 pipeline analysis
- **Người phụ trách:** Cường
- **Hạng mục:** Simulated users
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** QD5 (Thống nhất ranh giới sim/ (Hưng) và analysis/run_sim.py (Cường))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Hoàn thiện và gộp code phân tích của Cường (PR #2) vào repo chính.

Code phân tích phải đọc được đúng dữ liệu web xuất ra. PR #2 được viết trước khi có hợp đồng dữ liệu chính thức, nên cần chỉnh cho khớp.

## Mục tiêu

Pipeline đọc export thật + kết quả sim về một bảng chung, chạy được test.

## Đầu vào

PR #2 tạo trước docs/data_contract.md (v1.0 → schema 1.1 có cột llm_retries).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: rebase PR #2 lên main mới, chuyển loader sang đọc theo docs/data_contract.md (schema 1.1, có llm_retries), bỏ phần trùng với sim/ theo qd5, đổi agent mặc định theo qd1, chạy pytest analysis/tests. Không sửa app/ hay viet_gym/.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| PR #2 đã merge, test pass | `analysis/` |

## Tiêu chí nghiệm thu

- [ ] Test analysis pass
- [ ] Loader khớp data_contract schema 1.1
- [ ] Không còn file trùng vai trò với sim/

## Phần con người bắt buộc làm (AI không làm thay)

- Đức review và merge

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
