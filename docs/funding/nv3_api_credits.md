# NV3: Hồ sơ xin credit API (bản nháp, CHƯA nộp)

Ngày: 2026-12-16. Soạn: Claude cho Đức. Trạng thái: nháp. **Không nộp thay Đức/GVHD.** Cần GVHD đứng tên và Đức duyệt nội dung.

## Cách tôi tư duy
- Tổng API chỉ khoảng 1,3 đến 2,0 triệu đồng (nv1), nên credit **không quyết định** đề tài; nó là phần thưởng nhỏ. Vì vậy không để thời hạn xét credit chặn tiến độ: nếu không kịp, trả bằng tiền mặt (khoảng 50 đến 80 USD) hoặc dùng ngoại lệ pilot.
- Hai chương trình có người đứng tên học thuật là điều kiện, nên GVHD là người nộp. Chọn theo mức hợp lệ chứ không theo mức tiền.
- Nguồn dưới đây lấy từ lần tra ngày 13 đến 16/12/2026 (ghi trong `docs/decisions/qd1_agent_model.md` mục 7). Điều kiện và lịch xét có thể đổi, phải đọc lại trang trước khi nộp. [Khá chắc, nên kiểm tra]

## Bảng chương trình
| Chương trình | Hạn mức, thời hạn | Điều kiện/nhịp xét | Hợp lệ với đề tài? | Nguồn |
|---|---|---|---|---|
| OpenAI Researcher Access Program | tới 10.000 USD, 12 tháng | xét vào tháng 4, 8, 12; kết quả sau 4 đến 6 tuần; cần affiliation học thuật nên GVHD đứng tên | **Hợp lệ nhất** (đánh giá mô hình) | [FAQ](https://help.openai.com/en/articles/10139500-researcher-access-program-faq) |
| Anthropic AI for Science | tới 20.000 USD, 6 tháng | xét thứ Hai đầu tháng; trang nghiêng về khoa học sự sống | **Chưa rõ**: trang liệt kê CS nhưng nhấn sinh học | [Trang](https://support.claude.com/en/articles/11199177-anthropic-s-ai-for-science-program) |
| Google Cloud research credits | theo trang | chỉ giảng viên, nghiên cứu sinh, postdoc; Việt Nam đủ điều kiện | Chỉ khi GVHD là người nộp | cần tra lại trang chính thức trước khi nộp |

**Hệ quả lịch:** đợt tháng 12 của OpenAI có thể đã gần hoặc qua hạn; kết quả có thể đến sau mốc cổng vốn nv5 (khoảng 05/02/2027). [Suy đoán, cần kiểm trang]. Vì vậy nv5 **không được phụ thuộc** vào credit.

## Khung đơn (điền thật, ngắn)
**Tiêu đề:** Đánh giá độ lệch giữa người dùng mô phỏng bằng LLM và người dùng Việt Nam thật khi kiểm tra tool-using agent.
**Tóm tắt (khoảng 120 từ):** Các benchmark agent (τ²-Bench và bản tiếng Việt SEATauBench) thường dùng LLM đóng vai người dùng. Chưa rõ kết quả đó có dự đoán đúng hiệu năng agent với người Việt thật không, đặc biệt khi gõ có dấu hay không dấu. Nhóm so sánh các user simulator của nhiều họ model với khoảng 80 đến 98 người tham gia thật trong cùng môi trường, chấm cùng judge, và đo sai lệch cùng kích thước hiệu ứng. Kết quả giúp chọn simulator hợp lý cho đánh giá tiếng Việt và công bố dữ liệu ẩn danh (nếu đạo đức cho phép).
**Vì sao cần credit:** chạy khoảng 490 phiên người thật và 1.200 đến 2.000 phiên mô phỏng bằng một agent giá rẻ; ước tính dưới 80 USD kể cả dự phòng (nv1).
**Dùng cho:** gọi API agent (Claude Haiku 5.5 hoặc GPT-6 Luna) và judge; không dùng cho mục đích khác.
**Dữ liệu và đạo đức:** consent, ẩn danh, không thu PII; IRB/chấp thuận đạo đức: **[GVHD điền; hiện chưa có]**. Không nói là đã có.
**Kết quả công bố:** bài ARR cho EMNLP 2027 (mục tiêu), mã nguồn MIT, dữ liệu ẩn danh nếu được phép.

## Việc cần người thật
- GVHD: đồng ý đứng tên, cung cấp affiliation và email học thuật, nộp.
- Đức: duyệt tóm tắt, quyết định có nộp Anthropic hay không (rủi ro lệch trọng tâm).
- Không đưa API key hay thông tin cá nhân vào hồ sơ này.

QUYẾT ĐỊNH đề xuất: Nộp OpenAI Researcher Access qua GVHD ở đợt gần nhất; Anthropic AI for Science chỉ nộp nếu GVHD đồng ý đứng tên sau khi hỏi lại được mức hợp lệ của đề tài; nv5 không chờ credit.
