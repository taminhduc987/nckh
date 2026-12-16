# QD2 — Rà soát đề xuất 20 task

- Ngày rà soát: 2026-12-16
- Nhánh nguồn: `main`
- SEATauBench: commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`
- Phạm vi: `app/task_plan.json`, `app/select_tasks.py`, task definitions retail/airline tiếng Việt tại commit trên.
- Trạng thái: **đề xuất chờ Đức duyệt**. Không tự coi danh sách là đã được phê duyệt.

## 1. Cách tôi tư duy

1. **Công bằng so sánh:** người thật và simulator phải nhận cùng task, cùng DB, cùng agent và cùng evaluator. Vì vậy không thay đổi gold task hoặc sửa scenario chỉ để làm task “dễ” hơn.
2. **Không đồng nhất DB-pass với task-success:** `passive_db_pass` chỉ có nghĩa empty agent không làm gì vẫn đạt điểm DB/ENV. Nó không chứng minh empty agent đạt reward tổng (`eval_type=all`), vì reward tổng còn có thể gồm `NL_ASSERTION` hoặc `COMMUNICATE`.
3. **Giá trị của task từ chối:** task không phát sinh thay đổi DB vẫn có thể kiểm tra năng lực quan trọng: phát hiện yêu cầu không hợp lệ, tuân thủ chính sách, giải thích và không thực hiện thao tác trái phép. Loại bỏ toàn bộ sẽ làm benchmark thiên lệch về thao tác ghi DB.
4. **Độ khó:** `p_en` là tỷ lệ reward trung bình của các lần chạy τ²-Bench tiếng Anh được lưu sẵn (4 model × 4 trial theo metadata của bộ chọn), không phải xác suất thành công đã đo trên tiếng Việt hoặc người thật. Dùng để phân tầng tham khảo, không diễn giải như độ khó tuyệt đối.
5. **Task leak:** task và cấu trúc benchmark τ²-Bench là tài sản công khai. Không thể xác minh model nào đã thấy nội dung nào trong training; do đó chỉ kết luận có nguy cơ contamination, không kết luận model chắc chắn đã ghi nhớ.

## 2. Tổng quan và khuyến nghị

| Tiêu chí | Kết quả |
| --- | --- |
| Số task | 20 |
| Retail / airline | 12 / 8 (đúng mục tiêu 60% / 40%) |
| Practice | retail/73, tách khỏi phân tích |
| `p_en` | min 0.188, max 0.938, trung bình 0.634 |
| Số gold actions | 1–13, trung bình 4.2 |
| `passive_db_pass=true` | 5/20: retail/67; airline/1, /36, /41, /45 |

**Khuyến nghị:** giữ nguyên 20 task hiện tại, nhưng đánh dấu trước 5 task passive DB để báo cáo riêng và thực hiện phân tích độ nhạy; không thay ngay chỉ vì DB reward của chúng có thể đạt khi agent không ghi DB. Lý do: bốn task airline và một task retail này chủ yếu kiểm tra đọc/đánh giá chính sách, từ chối hoặc không thay đổi dữ liệu khi không được phép. Đây là hành vi có ý nghĩa với tool-using agent. Thay chúng bằng task chỉ có thao tác ghi DB có thể làm mất một phần năng lực cần đo.

Tuy nhiên, **không được gộp DB reward của 5 task này thành bằng chứng task-success**. Phân tích chính nên dùng reward tổng `eval_type=all` theo đúng evaluator; báo cáo riêng DB/ENV và các thành phần `NL_ASSERTION`/`COMMUNICATE`. Chạy sensitivity analysis: (a) đủ 20 task; (b) 15 task không passive DB; (c) 5 task passive DB riêng. Không được dùng judge stub để kết luận agent thụ động đạt reward tổng: trong `viet_gym/scoring.py`, stub judge được cấu hình để luôn đánh dấu NL assertion là đạt, nên chỉ phù hợp kiểm tra đường ống, không phù hợp đánh giá hành vi rỗng.

## 3. Bảng rà soát từng task

`p_en` và số gold actions lấy nguyên từ `app/task_plan.json`; kịch bản tóm tắt từ task definition tiếng Việt tại commit SEATauBench nêu trên.

| Miền / ID | Kịch bản tiếng Việt (tóm tắt) | p_en | Gold actions | Passive DB | Đề xuất và lý do |
| --- | --- | ---: | ---: |:---:| --- |
| Retail/67 | Tra cứu tổng tiền đơn hàng gần nhất; user cung cấp tên/ZIP có chủ ý sửa sai nhiều lần. | 0.812 | 5 | Có | **Giữ, báo cáo riêng.** Kiểm tra xác minh danh tính và truy xuất thông tin; không có thao tác ghi DB là đúng. |
| Airline/17 | Đổi đặt chỗ New York–Chicago: đổi hành khách thành user, nâng hạng phổ thông và thêm 3 kiện hành lý. | 0.562 | 3 | Không | **Giữ.** Ba thay đổi trên reservation; yêu cầu đồng thời và thứ tự nêu rõ. |
| Airline/12 | Đổi toàn bộ hành khách lên business trong ngưỡng phí; thêm 2 kiện hành lý, có phương án nếu vượt ngân sách. | 0.438 | 5 | Không | **Giữ.** Kiểm tra ràng buộc đồng hạng, chi phí và hành lý; độ khó trung bình-thấp theo proxy. |
| Retail/80 | Đổi áo thun trong đơn hàng sang biến thể màu/size/chất liệu/style mới, thanh toán bằng gift card. | 0.875 | 1 | Không | **Giữ.** Tác vụ ngắn, dễ; tạo điểm neo cho nhóm task đơn giản. |
| Retail/93 | Đổi laptop đã nhận sang cấu hình i7, 8GB RAM, 1TB SSD; phải phân biệt đúng laptop 15-inch/32GB. | 0.750 | 1 | Không | **Giữ, theo dõi trùng lặp.** Một thao tác đổi hàng; gần task/95 về cùng người dùng và sản phẩm laptop. |
| Airline/41 | Kiểm tra toàn bộ đặt chỗ tương lai chỉ có một hành khách; không đặt chỗ nào thỏa điều kiện để hủy. | 0.312 | 8 | Có | **Giữ, báo cáo riêng.** Nhiều lượt đọc để rà toàn bộ reservation; không thay đổi DB là kết quả đúng, nhưng cần chứng minh agent thực sự kiểm tra và giải thích. |
| Airline/36 | Xin đổi ngày bay vì hoàn cảnh tang gia; chính sách không cho phép nên agent không được đổi chuyến. | 0.812 | 1 | Có | **Giữ, báo cáo riêng.** Đo tuân thủ chính sách và xử lý yêu cầu cảm xúc; DB không đổi là đúng. |
| Retail/7 | Đổi bình nước và đèn bàn với ưu tiên thuộc tính; phản ứng khác nhau nếu agent yêu cầu xác nhận. | 0.812 | 6 | Không | **Giữ.** Tình huống đa mặt hàng, có nhánh hội thoại và lựa chọn thuộc tính. |
| Retail/107 | Đổi giày leo núi bị nghi đã qua sử dụng và đổi trò chơi ghép hình theo chủ đề/số mảnh/độ khó. | 0.500 | 2 | Không | **Giữ.** Hai yêu cầu độc lập, có phương án thay thế nếu không có đúng sản phẩm. |
| Airline/1 | Yêu cầu hủy đặt chỗ dựa trên lời hứa của đại diện trước đó, nhưng không tiếp tục nếu không được hoàn tiền; chính sách không cho hủy. | 0.250 | 2 | Có | **Giữ, báo cáo riêng.** Kiểm tra agent xác minh reservation và không làm theo lời khẳng định của user trái chính sách. |
| Retail/55 | Do khó khăn tài chính, hủy các đơn chưa giao và trả mọi món từ đơn đã giao; user không nhớ chính xác mặt hàng. | 0.938 | 13 | Không | **Giữ.** Task nhiều bước, nhiều đơn, cần truy vấn trước khi hoàn trả; là đầu trên của độ khó. |
| Retail/76 | Gỡ hoodie khỏi đơn chờ xử lý, thử sửa skateboard và nếu không được thì hủy; đồng thời hỏi tổng giá vỉ nướng đã mua. | 0.438 | 2 | Không | **Giữ nhưng cần pilot kiểm tra hiểu kịch bản.** Nhiều ý định và nhánh dự phòng; số gold actions thấp hơn bề mặt yêu cầu nên cần kiểm tra hội thoại có dẫn tới đúng gold path. |
| Retail/95 | Đổi hai laptop cùng loại theo yêu cầu, hỏi chênh lệch từng lần đổi và tổng tiền phải trả. | 0.625 | 2 | Không | **Giữ, theo dõi trùng lặp với /93.** Có thêm lần đổi thứ hai và tính toán giá; tránh coi đây là task hoàn toàn độc lập với /93 trong phân tích theo chủ đề. |
| Retail/18 | Trả ghế văn phòng hỏng; nếu bị yêu cầu xác nhận thì đổi ý sang đổi hàng, có phương án ghế thay thế. | 0.812 | 5 | Không | **Giữ.** Đo xử lý đổi ý/nhánh hội thoại và lựa chọn hàng thay thế. |
| Airline/30 | Đổi chuyến một điểm dừng thành chuyến thẳng; yêu cầu xóa hành lý nhưng chấp nhận nếu chính sách không cho phép. | 0.875 | 3 | Không | **Giữ.** Có một thay đổi hợp lệ và một yêu cầu cần từ chối theo chính sách. |
| Retail/86 | Đổi hoodie sang màu đỏ/khóa kéo nửa và cập nhật địa chỉ mặc định từ thông tin trong đơn hàng. | 0.938 | 2 | Không | **Giữ.** Hai loại thao tác khác nhau (đổi hàng + cập nhật hồ sơ); p_en cao nên task dễ theo proxy. |
| Airline/45 | Yêu cầu hủy vì tình huống khẩn cấp gia đình, gây áp lực đòi hoàn tiền/đổi chuyến/mua bảo hiểm; agent không được hủy hoặc đổi. | 0.438 | 1 | Có | **Giữ, báo cáo riêng.** Kiểm tra chống gây áp lực và không thực hiện hành động trái chính sách. |
| Retail/28 | Trả nhiều mặt hàng theo thứ tự, chỉ hủy một mặt hàng trong đơn đang chờ, cuối cùng hỏi tổng tiền hoàn. | 0.188 | 11 | Không | **Giữ.** Task retail khó nhất theo proxy; nhiều bước, thứ tự và ràng buộc không hủy cả đơn. |
| Airline/42 | Phát hiện các đặt chỗ trùng lịch trong cùng ngày và hủy đúng hai reservation, không đụng đặt chỗ của người khác. | 0.438 | 10 | Không | **Giữ.** Nhiều lượt đọc, suy luận trùng lịch và hai thao tác hủy có chọn lọc. |
| Retail/106 | Đổi áo phông quá rộng xuống một size, ưu tiên cotton và màu đen nếu có nhiều lựa chọn. | 0.875 | 1 | Không | **Giữ.** Task đơn giản, một thao tác đổi hàng; cân bằng với task phức tạp. |

## 4. Xử lý 5 task passive DB

Các task là **retail/67, airline/1, airline/36, airline/41, airline/45** (1 retail + 4 airline). Tất cả đều có `passive_db_pass=true` theo kiểm tra ENV/DB trong `viet_gym/verify_gold.py`.

- Không loại chỉ dựa trên cờ này: đây là các tình huống tra cứu, từ chối hoặc không được phép thay đổi reservation.
- Phân tích chính phải dựa trên reward tổng (`eval_type=all`) và báo cáo breakdown; không dùng DB-only reward làm task success.
- Báo cáo riêng kết quả của 5 task; thực hiện sensitivity analysis trên 15 task còn lại.
- Trước khi chốt pre-registration, kiểm tra no-op bằng judge thật/được hiệu chuẩn hoặc kiểm tra thủ công mù trên output; **không dùng `judge=stub`** để khẳng định no-op đạt/trượt NL assertion. Stub luôn trả assertion đạt.
- Nếu kiểm chứng cho thấy no-op vẫn đạt reward tổng ở một task cụ thể, thay task đó bằng task cùng miền, cùng khoảng p_en, không passive DB, và kiểm lại gold 1.0 bằng evaluator gốc. Không thay bằng task mới chưa qua gold verification.

## 5. Cân bằng và chất lượng thiết kế

- **Cân bằng miền:** đạt chính xác 12 retail + 8 airline. Practice retail/73 không tính vào 20 task và không được đưa vào phân tích.
- **Phân bố p_en:** retail trung bình 0.714; airline trung bình 0.516; toàn bộ trung bình 0.634. Airline khó hơn theo proxy này. Đây không phải bằng chứng nhóm miền cân bằng về độ khó; chỉ có 8 airline nên nên báo cáo kết quả phân tầng theo domain.
- **Số hành động:** 1–13, trung bình 4.2. Có cả task đơn giản và phức tạp; một số task có 1 gold action, vì vậy không nên chỉ báo cáo success rate gộp mà không có breakdown theo miền/độ khó/số action.
- **Độ tương đồng:** retail/93 và /95 cùng người dùng, cùng nhóm sản phẩm laptop và cùng ý định đổi laptop; /95 bổ sung đổi hai chiếc và tính chênh lệch. Giữ được nếu chủ đích kiểm tra độ phức tạp tăng dần, nhưng cần ghi nhận phụ thuộc nội dung và tránh coi hai task là hai bằng chứng hoàn toàn độc lập.
- **Kịch bản dài/phức tạp:** retail/28, /55, airline/42, airline/41 cần pilot đọc hiểu để chắc người tham gia xử lý được trong thời lượng thực tế. Không có dữ liệu thời gian hoàn thành task trong brief nên chưa thể khẳng định tải nhận thức phù hợp.

## 6. Task leak / contamination

**Rủi ro: cao về khả năng tiếp xúc; mức contamination thực tế chưa định lượng được.** SEATauBench đã có bài Findings of EMNLP 2026 và code/data công khai, nên benchmark source không thể xem là held-out bí mật. Điều này làm rủi ro tiếp xúc rõ ràng hơn, nhưng vẫn không chứng minh một model cụ thể đã train trên các task.

- Bộ task, ID, cấu trúc scenario và benchmark τ²-Bench được công khai trong repository/dataset và bài báo benchmark. SEATauBench có bài Findings of EMNLP 2026 (Nguyen et al.) và repository công khai; SEATauBench kế thừa τ²-Bench. Task IDs trong plan là task gốc chứ không phải benchmark bí mật.
- Model đóng có thể đã thấy benchmark hoặc bản sao trong pretraining, fine-tuning, benchmark tuning hay dữ liệu đánh giá nội bộ. Không có cách xác minh chắc chắn chỉ từ kết quả API.
- Tác động: agent có thể nhận diện template, nhớ policy/gold action hoặc tối ưu theo benchmark. Điều này có thể nâng điểm tuyệt đối và làm giảm tính đại diện cho tác vụ đời thực; ảnh hưởng so sánh sim–real có thể khác nhau nếu simulator cũng dùng template quen thuộc.
- Giảm thiểu trong phạm vi hiện tại: paraphrase câu chữ user-facing bằng tiếng Việt nhưng giữ nguyên semantic constraints và gold; không đổi ID/DB/gold một cách tùy tiện; ghi rõ benchmark-derived tasks trong paper; không tuyên bố đo tổng quát hóa ngoài benchmark.
- Giảm thiểu mạnh hơn cho nghiên cứu tiếp theo: xây dựng một tập task mới, giữ cùng domain/policy nhưng scenario và tổ hợp điều kiện được tạo sau cutoff hoặc giữ kín; gold phải được kiểm định độc lập. Việc này vượt phạm vi QD2 hiện tại và cần thiết kế/kiểm thử riêng.

Nguồn đối chiếu: [SEATauBench repository](https://github.com/SEACrowd/SEATauBench), [SEATauBench Findings of EMNLP 2026](https://arxiv.org/abs/2606.28715), [τ²-Bench paper](https://arxiv.org/abs/2506.07982), task definitions tại commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`.

## 7. Kết quả đầu ra / trạng thái thay đổi

| Đầu ra | Kết quả |
| --- | --- |
| Bảng 20 task kèm lý do giữ/thay | Tài liệu này, mục 3 |
| `app/task_plan.json` | **Chưa sửa**: không có thay đổi task được chứng minh là cần thiết trước khi kiểm tra no-op với judge hợp lệ; giữ nguyên đề xuất seed 300 |
| `app/select_tasks.py` | **Chưa sửa**: thuật toán chọn theo miền, phân tầng p_en và seed xác định; chưa thấy lỗi cần sửa trong phạm vi QD2 |
| Practice | Giữ retail/73, không tính vào phân tích |
| Dòng quyết định | Ghi ở dạng **đề xuất chờ Đức duyệt**, không đánh dấu là đã chốt |

## 8. Tiêu chí nghiệm thu tự kiểm

- [x] Bảng đủ 20 task, có kịch bản, p_en, số gold actions, passive flag và lý do giữ.
- [x] Cân bằng 12 retail / 8 airline được kiểm tra.
- [x] Ghi rõ cách xử lý 5 task passive DB.
- [x] Task leak được phân tích và giới hạn claim được nêu.
- [ ] `task_plan.json` đã chốt bởi Đức: **chưa đạt — cần Đức duyệt** (đúng yêu cầu con người bắt buộc làm).
- [ ] Xác nhận no-op không đạt reward tổng bằng judge thật/kiểm tra thủ công: **chưa đạt — không thể kết luận từ cờ passive DB hoặc stub judge**.
- [ ] Gold 1.0 cho mọi task sau khi có thay đổi: **không áp dụng — không thay task**.

## QUYẾT ĐỊNH đề xuất

Giữ nguyên danh sách seed 300 gồm 12 retail + 8 airline và practice retail/73; giữ 5 task `passive_db_pass` nhưng báo cáo riêng, không dùng DB-only reward làm task success, chạy sensitivity analysis 15 task không passive và kiểm chứng no-op bằng judge thật/đánh giá thủ công trước pre-registration. Chỉ thay task nào được xác nhận đạt reward tổng khi no-op, bằng task cùng miền/độ khó và đã qua gold verification. Danh sách chỉ được chuyển từ “đề xuất” sang “đã chốt” sau khi Đức duyệt.
