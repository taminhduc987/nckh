<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB2: Chấm offline bằng evaluator gốc, Việt hóa overlay, data contract (PR #3)
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chấm điểm hội thoại bằng đúng bộ chấm gốc của SEATauBench. Đã xong.

Điểm của người thật và người mô phỏng phải được chấm cùng một cách, nếu không so sánh vô nghĩa.

## Mục tiêu

Chấm điểm cùng judge cho sim và real; gold vi 114/114 retail, 50/50 airline.

## Đầu vào

viet_gym/scoring.py, score_runs.py, scripts/vietnamize, docs/data_contract.md.

## Nhiệm vụ (brief)

Đã xong.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Chấm offline + Việt hóa + data contract (PR #3 đã merge) | `docs/data_contract.md` |

## Tiêu chí nghiệm thu

- [ ] Đã merge

## Phần con người bắt buộc làm (AI không làm thay)

- Đức merge

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
