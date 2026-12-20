<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# NV3: Xin tín dụng API nghiên cứu (GVHD đứng tên)
- **Người phụ trách:** Đức
- **Hạng mục:** Nguồn vốn
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** NV1 (Bảng chi phí 3 kịch bản + điểm cắt)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Xin các hãng AI tặng tín dụng (credit) dùng API cho nghiên cứu.

OpenAI, Anthropic và Google đều có chương trình tặng credit cho nhà nghiên cứu. Credit trả được tiền chạy agent, người dùng mô phỏng và chấm điểm. Thời gian xét kéo dài nhiều tuần nên phải nộp sớm, dù tiền chỉ dùng về sau.

## Mục tiêu

Trả phần API (agent, sim RQ1, judge) bằng credit thay vì tiền túi.

## Đầu vào

OpenAI Researcher Access: tối đa $10k, dùng 12 tháng, xét vào tháng 4/8/12, kết quả khoảng 4–6 tuần sau. Anthropic AI for Science: tối đa $20k, dùng 6 tháng, xét thứ Hai đầu mỗi tháng, trượt không được báo. Google Cloud research credits: chỉ giảng viên/NCS/postdoc (Việt Nam đủ điều kiện), nên GVHD đứng tên. Agent model chốt ở qd1.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/funding/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: với từng chương trình, mở trang chính thức kiểm lại điều kiện và hạn (ghi ngày kiểm), rồi soạn bản nháp đơn: tóm tắt đề tài 150–300 từ, vì sao cần model đó, số token ước tính (từ nv1), đóng góp khoa học, cam kết đạo đức (không gửi PII người tham gia). Ưu tiên chương trình khớp agent model đã chọn ở qd1. Không điền form thay người nộp.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Đơn xin credit từng chương trình + ngày nộp + kết quả | `docs/funding/nv3_api_credits.md` |

## Tiêu chí nghiệm thu

- [ ] Đơn đã nộp cho ít nhất 2 chương trình, ghi ngày nộp
- [ ] Ghi kết quả từng chương trình vào ghi chú việc này

## Phần con người bắt buộc làm (AI không làm thay)

- GVHD đồng ý đứng tên
- Đức (hoặc GVHD) tự nộp form
- Không đưa key/tài khoản cho AI

## Công cụ gợi ý

AI có tra web và trích nguồn (Claude Research, ChatGPT deep research, Gemini Deep Research, Perplexity). Tự mở trang chính thức của từng chương trình để xác nhận.
