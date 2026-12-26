<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# SIM3: Improved simulator cho RQ6
- **Người phụ trách:** Hưng
- **Hạng mục:** Simulated users
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PT2 (Phân tích confirmatory + exploratory)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Làm một AI đóng vai khách hàng giống người Việt thật hơn, dựa trên những chỗ lệch đã đo (RQ6).

Sau khi biết AI mô phỏng lệch người thật ở đâu (ví dụ quá lịch sự, quá kiên nhẫn), ta thử sửa và đo xem khoảng cách thu hẹp được bao nhiêu. Đây là phần 'giải pháp' của paper.

## Mục tiêu

Simulator sát hành vi người Việt thật hơn (cách gõ, độ dài, sửa lỗi, bỏ cuộc) và đo mức thu hẹp khoảng cách sim–real.

## Đầu vào

Kết quả phân tích sai lệch sim–real (pt2); hội thoại thật đã ẩn danh.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: sim/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: từ các sai lệch sim–real đã đo, đề xuất 2–3 cải tiến simulator (ví dụ few-shot từ hội thoại thật tách tập train/test theo người, điều kiện hóa theo hồ sơ gõ, mô phỏng lỗi gõ). Đánh giá trên tập người thật held-out, tránh rò dữ liệu test. Ước tính chi phí trước khi chạy.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Simulator cải tiến | `sim/improved/` |
| Đánh giá trên tập giữ lại | `sim/results/rq6/` |

## Tiêu chí nghiệm thu

- [ ] Có tách train/test theo người
- [ ] Báo cáo thu hẹp khoảng cách kèm CI
- [ ] Không dùng hội thoại test để tinh chỉnh

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt chi phí
- Kiểm tra lại dữ liệu đưa vào prompt đã sạch PII

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
