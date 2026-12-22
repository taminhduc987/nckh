<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PP1: Theo dõi novelty và related work
- **Người phụ trách:** Trang
- **Hạng mục:** Paper & novelty
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Theo dõi xem có nhóm nào khác vừa công bố đề tài giống mình không.

Novelty (tính mới) là rủi ro số một: nếu ai đó công bố trước, paper khó được nhận. Phát hiện sớm thì kịp đổi hướng nhấn mạnh.

## Mục tiêu

Không bị bài khác đi trước mà không biết; cập nhật bảng 15 bài đã rà.

## Đầu vào

Doc rà soát related work; việc chưa làm: duyệt cited-by của Seshadri et al. và Zhou et al., kiểm dữ liệu τ-USI có công khai không.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: paper/ (đề xuất) hoặc tài liệu riêng. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Xem phần Related work trong khối BỐI CẢNH ĐỀ TÀI. Nhiệm vụ: tra arXiv, ACL Anthology, Semantic Scholar các bài mới về simulated users cho tool-using agent, đa ngôn ngữ/tiếng Việt, người dùng thật; duyệt cited-by của 'Lost in Simulation' và 'Mind the Sim2Real Gap'. Mỗi bài ghi đủ tác giả, venue, năm, link và mức trùng (thấp/vừa/cao) với trục có dấu/không dấu. Không bịa paper; không chắc thì ghi không chắc.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng related work cập nhật | `Doc rà soát related work (tab Tài liệu)` |
| Cảnh báo bài trùng mức cao | `Ghi chú của việc + tab Bản tin` |

## Tiêu chí nghiệm thu

- [ ] Bảng cập nhật có link kiểm được
- [ ] Cảnh báo ngay cho Đức nếu có bài mức trùng cao

## Phần con người bắt buộc làm (AI không làm thay)

- Người phụ trách đọc lướt bài mức trùng cao

## Công cụ gợi ý

AI có tra web và trích nguồn: ví dụ Claude Research, ChatGPT deep research, Gemini Deep Research, Perplexity. Luôn tự mở từng link trên arXiv / ACL Anthology / Semantic Scholar để kiểm, vì AI có thể bịa paper.
