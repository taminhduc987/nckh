<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PL2: Pilot người thật nhỏ (3–5 người)
- **Người phụ trách:** Quỳnh
- **Hạng mục:** Pilot
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PL1 (Pilot đường ống qua staging bằng model free); DD1 (Soạn consent chính thức v1.0); QD1 (Chọn agent model + judge (trên giấy, chưa chi tiền)); PL0 (Cổng pilot agent: Haiku 5.5 vs GPT-6 Luna (sim, không người thật))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Mời 3–5 người thật dùng thử web để xem họ có hiểu đề và gõ đúng kiểu không.

Người thật luôn làm những điều ta không lường trước: đọc nhầm đề, gõ sai kiểu, bỏ dở. Pilot nhỏ cho biết hướng dẫn có rõ không và mỗi người mất bao lâu để tính thù lao.

## Mục tiêu

Bắt lỗi luồng, đo thời gian, xem hướng dẫn kiểu gõ có dễ hiểu không, trước đợt chính.

## Đầu vào

Staging (pl1), agent model cuối đã qua cổng pilot (pl0; theo qd1 là claude-haiku-5-5 hoặc gpt-6-luna), consent (dd1) hoặc consent nội bộ cho thành viên nhóm. Ngoại lệ trước cổng vốn: Đức tự bỏ tối đa khoảng $5 tiền API cho pilot này (1 phiên agent khoảng $0.017 với Haiku 5.5 / GPT-6 Luna). Consent phải nêu lời nhắn được gửi tới nhà cung cấp API ở Mỹ.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/ethics/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: soạn kịch bản pilot: ai tham gia (ưu tiên thành viên nhóm và người quen đã đồng ý), checklist quan sát, câu hỏi phỏng vấn sau, form ghi lỗi. Sau pilot, tổng hợp lỗi thành danh sách việc cho Đức (UI) và Cường (schema). Không ghi tên người pilot vào báo cáo.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kịch bản + checklist pilot người thật | `docs/ethics/pilot_script.md` |
| Báo cáo lỗi sau pilot (không ghi tên) | `docs/pilot/pl2_report.md` |

## Tiêu chí nghiệm thu

- [ ] Ít nhất 3 phiên hoàn tất
- [ ] Danh sách lỗi đã giao người
- [ ] Thời gian trung bình/người để tính thù lao

## Phần con người bắt buộc làm (AI không làm thay)

- Quỳnh điều phối người pilot trực tiếp
- Người tham gia đồng ý trước
- Đức duyệt chi phí (trần $5), tự nhập key

## Công cụ gợi ý

AI chat bất kỳ (Claude, ChatGPT, Gemini...) để soạn. Bản cả nhóm cùng sửa để ở Google Docs hoặc Claude Docs, dán link vào tab Tài liệu.
