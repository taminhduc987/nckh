<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PT2: Phân tích confirmatory + exploratory
- **Người phụ trách:** Cường
- **Hạng mục:** Phân tích
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** TD3 (Chấm offline toàn bộ (sim + real cùng judge)); PT1 (Đăng ký trước kế hoạch phân tích (pre-registration))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Phân tích dữ liệu để trả lời câu hỏi lõi: AI mô phỏng có dự đoán đúng kết quả với người Việt thật không.

Đây là kết quả chính của paper: sim lệch real bao nhiêu, ở loại task nào, kiểu gõ nào.

## Mục tiêu

Trả lời câu hỏi lõi: sim dự đoán đúng hiệu năng agent với người Việt thật không, sai ở đâu, lớn cỡ nào.

## Đầu vào

Dữ liệu đã chấm (td3), kế hoạch (pt1).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy đúng kế hoạch đã đăng ký; báo effect size + CI, p hiệu chỉnh Holm cho confirmatory; exploratory báo riêng (BH-FDR). Soi confound model × kiểu gõ, claim rộng hơn bằng chứng. Xuất bảng/số liệu có thể tái lập từ một lệnh.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng kết quả confirmatory + exploratory | `analysis/results/` |
| Lệnh tái lập một bước | `analysis/README.md` |

## Tiêu chí nghiệm thu

- [ ] Một lệnh tái lập toàn bộ kết quả
- [ ] Mọi số trong paper truy được về code

## Phần con người bắt buộc làm (AI không làm thay)

- Cường và Đức đọc kiểm kết luận
- GVHD góp ý

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
