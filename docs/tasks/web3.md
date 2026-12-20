<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB3: Retry LLM khi 429/5xx + model free cho staging (PR #4, #5, #6)
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Web tự thử lại khi AI bị lỗi tạm thời, để phiên chat không bị cắt. Đã xong.

Nếu agent lỗi giữa chừng, người tham gia mất công và dữ liệu hỏng. Thử lại tự động giảm rủi ro này.

## Mục tiêu

Phiên không chết khi API trả 429/5xx; staging dùng Neon Postgres.

## Đầu vào

viet_gym/llm_retry.py, cột export llm_retries (schema 1.1).

## Nhiệm vụ (brief)

Đã xong.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Retry LLM + staging (PR #5 đã merge) | `viet_gym/llm_retry.py` |

## Tiêu chí nghiệm thu

- [ ] Đã merge

## Phần con người bắt buộc làm (AI không làm thay)

- Đức merge

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
