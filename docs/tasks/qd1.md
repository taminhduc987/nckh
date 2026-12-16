<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# QD1: Chọn agent model + judge (trên giấy, chưa chi tiền)
- **Người phụ trách:** Đức
- **Hạng mục:** Quyết định nền
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chọn mô hình AI đóng vai nhân viên chăm sóc khách hàng, dùng chung cho cả người thật lẫn người mô phỏng.

Trong thí nghiệm, 'agent' là nhân viên ảo trả lời khách. Muốn so người thật với người mô phỏng thì agent phải giống hệt nhau ở hai bên, nếu không mọi chênh lệch đều có thể do agent khác chứ không do người dùng. Model miễn phí đang bị giới hạn (lỗi 429 = gọi quá nhiều lần), nên pilot đứng im.

## Mục tiêu

Chốt một agent model (và tham số) dùng cố định cho cả người thật lẫn simulated users, và một judge thay gpt-4.1-mini. Chưa nạp tiền: chi tiền sau cổng vốn nv5.

## Đầu vào

Bảng giá model trên OpenRouter/nhà cung cấp; ước tính 1 phiên agent: gpt-4.1-mini khoảng $0.065, gpt-4.1 khoảng $0.33 (PR #3); ngân sách khoảng 15,7 triệu đồng. Bản so sánh 4 model có sẵn: docs/agent_model_choice.md trong PR #8. Judge mặc định gpt-4.1-mini ngừng trên OpenAI API 14/01/2027.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: không sửa code (chỉ phân tích). Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: so sánh 3–4 agent model trả phí cho pilot SEATauBench tiếng Việt (retail + airline). Với mỗi model: giá input/output hiện tại (tra web, ghi nguồn + ngày), khả năng tool calling, rate limit, chi phí ước tính cho 2 phiên pilot, 98 người × 4 task, và chạy sim RQ1 (5 model user × 20 task × 4 trial). Lưu ý agent phải giống hệt giữa sim và real. Đề xuất 1 model + phương án dự phòng. Chọn thêm judge thay gpt-4.1-mini (ngừng trên OpenAI API 14/01/2027) và kiểm litellm mà SEATauBench ghim có nhận model đó không. Ưu tiên model có chương trình credit nghiên cứu (xem nv3).

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng so sánh agent model, có nguồn giá và ngày tra | `docs/decisions/qd1_agent_model.md (PR #8)` |
| Dòng QUYẾT ĐỊNH: agent model + temperature + judge | `docs/decision_log.md (PR #8)` |

## Tiêu chí nghiệm thu

- [ ] Bảng so sánh có nguồn và ngày tra giá
- [ ] Tổng chi phí ước tính nằm trong ngân sách, có dòng dự phòng 20%
- [ ] Một dòng QUYẾT ĐỊNH: agent model = ..., temperature = ..., judge = ...

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt model + judge (chưa nạp tiền; nạp tiền sau cổng vốn nv5, trừ pilot nhỏ pl2)
- Đức tự nhập API key trên Render dashboard (không đưa key cho AI hay lên trang này)

## Công cụ gợi ý

AI có tra web và trích nguồn: ví dụ Claude Research, ChatGPT deep research, Gemini Deep Research, Perplexity. Tự mở trang giá chính thức để kiểm. Ước tính chi phí bằng app/pilot.py (không --yes) cần AI lập trình đọc được repo (Claude Code, Copilot, Cursor, Codex...).
