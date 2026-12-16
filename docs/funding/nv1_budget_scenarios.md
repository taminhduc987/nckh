# NV1: Chi phí 3 kịch bản + điểm cắt

Ngày lập: 2026-12-16 (Claude, theo yêu cầu của Đức). Trạng thái: **nháp chờ Đức duyệt**; chưa chi tiền, chưa gọi API.

## Cách tôi tư duy
- **Câu hỏi thật:** xin vốn cần một con số có căn cứ và một danh sách "cắt gì trước". Thiếu một trong hai thì hồ sơ xin vốn và quyết định lúc hụt tiền đều làm vội.
- **Nhận xét chính:** chi phí API rất nhỏ (khoảng 1,3 đến 2,0 triệu đồng) so với thù lao. Credit API chỉ giải quyết được phần nhỏ nhất. **Rủi ro vốn nằm ở tiền mặt**: thù lao và host.
- **Phương án cân nhắc:** (a) dựng 3 kịch bản theo N người và số trục; (b) dựng theo kịch bản "xin được/không xin được credit". Chọn (a) vì N quyết định power (xem QD3); credit chỉ là một dòng tách riêng.
- **Giả định tôi tự đặt (phải kiểm):** thù lao 120.000 đồng/người [Suy đoán, Đức/GVHD chốt; chưa có số chính thức]; host Render starter 7 USD/tháng [Khá chắc, nên kiểm lại giá]; Postgres dùng Neon free (0 đồng) [Khá chắc, nên kiểm lại]; tỉ giá 25.500 đồng/USD (như `sim/cost_estimator.py`); dự phòng 20% cho mọi dòng.

## Nguồn giá API (đã ghi trong `docs/decisions/qd1_agent_model.md`, tra 13 đến 16/12/2026)
Haiku 5.5 và GPT-6 Luna: 0,10 USD/1M token input, 0,50 USD/1M output. Mức "cao" (cận trên, chưa tính cache): khoảng 0,0255 USD/phiên người thật (12,5 USD cho 490 phiên) và 0,0255 USD/phiên sim (10,2 USD cho 400 phiên). Judge khoảng 1 đến 2 USD. Giá có thể đổi, phải kiểm lại trước khi nạp tiền. **Chưa tính user simulator** (phần của Hưng, dự kiến nhỏ nếu dùng DeepInfra; cần số thật từ sim2q).

## Ba kịch bản
| Dòng | Tối thiểu | Chuẩn | Đầy đủ |
|---|---|---|---|
| Mô tả | 40 người/nhóm kiểu gõ (N=80), 4 phiên/người, sim 3 họ model | N=98 như đề cương, 5 phiên/người (có practice) | Chuẩn + trục phương ngữ + RQ6 (improved sim) |
| Phiên người thật | 320 | 490 | 490 |
| Phiên sim | 1.200 | 1.200 | 2.000 |
| API agent + judge (USD, chưa dự phòng) | 40,8 | 45,1 | 65,5 |
| API + 20% dự phòng (USD) | 48,9 | 54,1 | 78,6 |
| **API (triệu đồng, tín dụng trả được)** | **1,25** | **1,38** | **2,00** |
| Host (Render starter, 3/4/5 tháng, +20%) (USD) | 25,2 | 33,6 | 42,0 |
| **Host (triệu đồng, chỉ tiền mặt)** | **0,64** | **0,86** | **1,07** |
| Thù lao (N × 120.000, +20%) (triệu đồng, **chỉ tiền mặt**) | 11,52 | 14,11 | 14,11 |
| **Tổng (triệu đồng)** | **13,4** | **16,4** | **17,2** |
| Trong đó cần tiền mặt | 12,2 | 15,0 | 15,2 |
| Trong đó credit có thể trả | 1,25 | 1,38 | 2,00 |

Đối chiếu ngân sách đề cương (khoảng 15,7 triệu đồng): kịch bản Chuẩn vượt khoảng 0,7 triệu nếu dự phòng 20% áp lên cả thù lao; nếu 15,7 triệu đã gồm dự phòng thì Chuẩn vừa khít. **Đức cần xác nhận điều này.** Nếu thù lao là 100.000 đồng thì Chuẩn còn khoảng 14,4 triệu.

Điều kiện đã tính: pilot nhỏ pl2 (trần khoảng 5 USD) và cổng pl0 (3 USD) nằm trong dòng API, không cộng thêm. Phần Qwen của RQ1 (sim2q, trần 2 USD) cũng vậy.

## Điểm cắt, theo thứ tự nên cắt trước
| # | Cắt | Tiết kiệm (triệu đồng) | Claim của paper bị yếu đi |
|---|---|---|---|
| 1 | Bỏ trục phương ngữ và RQ6 (Đầy đủ về Chuẩn) | khoảng 0,8 | Mất phần mở rộng; kết luận chính (có dấu/không dấu) không đổi. Paper vẫn đứng được. |
| 2 | Giảm số họ model sim từ 5 xuống 3 | dưới 0,3 | RQ1 hẹp hơn ("3 họ" thay vì "nhiều họ"), phải viết claim khiêm tốn hơn. Giữ bắt buộc mốc Qwen3-Instruct-2507. |
| 3 | Giảm N từ 98 xuống 80 | khoảng 2,6 | **Power cho hiệu ứng kiểu gõ giảm** (QD3: OR≈2 từ 0,76 xuống 0,70; OR≈1,5 vẫn dưới 0,3). Chỉ dám claim hiệu ứng vừa/lớn. |
| 4 | Bỏ practice hoặc giảm 4 xuống 3 task/người | khoảng 0,3 API, thù lao có thể giảm theo | Phá cân bằng ABBA (QD3). Cần chạy lại `scripts/design/qd3_balance_power.py` trước khi dùng. |
| 5 | Chỉ giữ một miền (retail) | nhỏ | Mất khả năng nói về tính tổng quát giữa miền; không nên làm trừ khi cạn tiền. |

**Không cắt:** consent/đạo đức, mốc Qwen, và chấm bằng cùng judge cho sim và real (cắt các thứ này làm hỏng tính hợp lệ chứ không chỉ yếu claim).

## Độ tin cậy
- Số API: [Khá chắc], dẫn từ qd1, là cận trên chưa tính cache; thật có thể thấp hơn 55 đến 60%.
- Thù lao 120.000 đồng/người và số tháng host: [Suy đoán]. Đây là hai dòng quyết định kết luận "vừa hay vượt ngân sách", nên cần Đức chốt trước khi xin vốn.
- Chi phí user simulator: chưa có số, xem sim2q.

## Việc cần Đức quyết
1. Mức thù lao thật và 15,7 triệu đã gồm dự phòng hay chưa.
2. Chọn kịch bản mục tiêu để nv2, nv3, nv4 xin đúng số.

QUYẾT ĐỊNH đề xuất: Xin vốn theo kịch bản Chuẩn (tiền mặt khoảng 15,0 triệu, credit API khoảng 1,4 triệu); kịch bản Tối thiểu (tiền mặt khoảng 12,2 triệu) là mức sàn; thứ tự cắt khi thiếu: phương ngữ/RQ6, bớt họ model sim, giảm N xuống 80.
