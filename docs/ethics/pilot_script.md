# PL2: Kịch bản pilot người thật (3–5 người)

- **Phụ trách:** Quỳnh. **Duyệt:** Đức (chi phí API, model, nhập key), GVHD (consent).
- **Trạng thái:** kịch bản do AI soạn ngày 2026-12-25. **Chưa chạy phiên nào.** Báo cáo `docs/pilot/pl2_report.md` chỉ viết khi có phiên thật.

## 1. Cách tôi tư duy

**Pilot trả lời ba câu:** luồng web có hỏng ở đâu; người ta có hiểu kịch bản và gõ đúng kiểu không; mất bao lâu. Nó **không** trả lời có dấu hay không dấu tốt hơn: 3–5 người quá ít, nên không so sánh hai điều kiện và không báo p-value.

**Quan sát thế nào.** Ngồi cạnh và bảo người ta nói ra suy nghĩ sẽ thấy nhiều lỗi hơn, nhưng làm sai lệch thời gian. Vì vậy chia hai kiểu:

| Kiểu | Số người | Để làm gì |
| --- | --- | --- |
| Có quan sát, vừa làm vừa nói | 2 người đầu | Tìm chỗ khó hiểu. **Không** dùng để tính thời gian |
| Tự làm như người tham gia thật | 1–3 người sau | Đo thời gian, kiểm hướng dẫn có tự đủ không |

Chỉ đạt "ít nhất 3 phiên hoàn tất" thì thời gian mới có một điểm dữ liệu. Nên làm đủ 5 người để có 3 số đo thời gian.

**Dữ liệu pilot không gộp vào phân tích chính**, và người làm pilot không tham gia đợt chính.

## 2. Điều kiện trước khi bắt đầu

Thiếu một dòng thì chưa chạy.

- [ ] PL0 xong, Đức đã chốt agent model.
- [ ] Đã thay model trên staging. Hiện `render.yaml` dùng model miễn phí và ghi rõ không cho người thật dùng, vì nhà cung cấp có thể lưu tin nhắn.
- [ ] `NCKH_CONSENT_VERSION` không còn là `staging-pilot`; các ô `NCKH_CONSENT_*` đã điền.
- [ ] GVHD đã duyệt consent. Trước đó chỉ thành viên nhóm được thử, bằng consent nội bộ.
- [ ] Người **ngoài nhóm** chỉ tham gia khi đã có văn bản ở DD2.
- [ ] Nút "Rút khỏi nghiên cứu" có ở mọi trang. Hiện chỉ có ở trang đồng ý và trang cuối.
- [ ] Staging dùng cơ sở dữ liệu riêng, tách khỏi dữ liệu thật.
- [ ] Đức đã duyệt chi API, trần 5 USD. Ước tính: 5 người × 5 hội thoại × 0,017–0,026 USD ≈ 0,4–0,6 USD.
- [ ] `NCKH_MAX_ACTIVE` đang là 2: xếp lịch tối đa 2 người cùng lúc.

**Thù lao pilot:** các ngoại lệ chi trước cổng vốn chỉ gồm tiền API. Vì vậy hoặc mời người tự nguyện không thù lao và nói rõ từ đầu, hoặc Đức duyệt riêng khoản này. Đề xuất: người ngoài nhóm được trả như đợt chính. [Đức quyết]

## 3. Ai tham gia

| Mã | Nên là ai | Kiểu |
| --- | --- | --- |
| P1 | Thành viên nhóm chưa làm phần web | Có quan sát |
| P2 | Người quen, dùng điện thoại, hay gõ không dấu | Có quan sát |
| P3 | Người quen, dùng máy tính, hay gõ có dấu | Tự làm |
| P4 | Người từ 30 tuổi, ít dùng công nghệ | Tự làm |
| P5 | Người miền Trung hoặc Nam | Tự làm |

Trong mọi ghi chép chỉ dùng P1–P5, không ghi tên, không ghi mã tham gia cạnh P1–P5. Năm mã có số thứ tự liên tiếp phủ đủ 20 nhiệm vụ, mỗi nhiệm vụ đúng một lần (đã kiểm bằng `app/assignment.py`), nên hãy phát mã theo thứ tự.

## 4. Chuẩn bị (người điều phối)

1. Mở web trước 5 phút. Gói miễn phí ngủ sau 15 phút nên lần mở đầu chậm.
2. Tự làm một lượt thử bằng mã riêng; ghi lại mã đó để loại khỏi số liệu.
3. Kiểm `/admin` không còn cảnh báo nào về consent, model, cơ sở dữ liệu.
4. Tạo 5 mã. Chuẩn bị form ở mục 7 và 8.

## 5. Lời dẫn

**Mở đầu (đọc nguyên văn):**

> Cảm ơn bạn đã giúp. Hôm nay nhóm thử trang web, không thử bạn. Chỗ nào khó hiểu là lỗi của trang web.
> Bạn sẽ đóng vai khách hàng và nhắn tin với một trợ lý AI. Mọi thông tin trong kịch bản là giả. Đừng nhập thông tin thật của bạn.
> Bạn dừng lúc nào cũng được, không cần nói lý do. Trước tiên bạn đọc phiếu thông tin, đồng ý thì mình bắt đầu.

**Thêm cho P1, P2:**

> Trong lúc làm, bạn cứ nói ra điều đang nghĩ. Mình sẽ ngồi im và ghi chép. Mình không ghi âm và không chụp màn hình.

**Nếu bị hỏi "làm thế này đúng không?":** "Bạn cứ làm như khi không có mình ở đây." Chỉ can thiệp khi web hỏng, khi họ sắp nhập thông tin thật, hoặc khi họ khó chịu.

**Không nói:** nhóm mong kết quả thế nào, trợ lý AI giỏi hay dở, nên trả lời câu khảo sát ra sao.

## 6. Checklist quan sát

Ghi có/không và một câu mô tả hành vi. Không chép tin nhắn của họ.

| Bước | Quan sát |
| --- | --- |
| Đăng nhập | Nhập mã được ngay? Trang có tải chậm? |
| Đồng ý | Có mở phiếu đầy đủ? Đọc bao lâu? Hiểu ô tùy chọn là không bắt buộc? |
| Khảo sát | Câu nào phải đọc lại? Có thiếu lựa chọn phù hợp? |
| Lượt thử | Hiểu mình đóng vai khách? Biết lúc nào bấm "Kết thúc"? |
| Kịch bản | Có bỏ sót yêu cầu? Đọc hết cả kịch bản trước khi nhắn? Trên điện thoại có mở lại được kịch bản đã thu gọn? |
| Kiểu gõ | **Có thấy dòng yêu cầu kiểu gõ?** Có đổi kiểu khi sang nhiệm vụ mới? Có quay về thói quen giữa chừng? Bộ gõ có tự thêm dấu? |
| Hội thoại | Chờ trả lời có sốt ruột? Có định dán? Có lúng túng khi AI đòi mã đơn, mã khách? |
| Kết thúc | Kết thúc sớm vì chán, vì xong hay vì bấm nhầm? |
| Câu hỏi sau | Hiểu "Việc đã được giải quyết?" theo nghĩa nào? |
| Trang cuối | Biết phải làm gì với mã thù lao? |
| Rút lui | Hỏi: "Nếu giờ muốn rút thì bạn làm thế nào?" Có tìm ra? |

Để ý thêm các nhiệm vụ QD2 đã đánh dấu là dài: retail/28, retail/55, airline/41, airline/42; và retail/76 vì nhiều nhánh.

## 7. Câu hỏi sau phiên (khoảng 10 phút)

1. Bạn kể lại mình vừa làm gì, bằng lời của bạn?
2. Chỗ nào khó hiểu nhất? Lúc đó bạn làm gì?
3. Có nhiệm vụ nào bạn không chắc mình phải đòi điều gì?
4. Bạn nhận ra yêu cầu kiểu gõ bằng cách nào? Có lúc nào quên không?
5. Gõ không dấu theo yêu cầu có giống cách bạn nhắn ngoài đời không? Khác ở đâu?
6. Theo bạn, dữ liệu nào được thu và ai đọc được? (kiểm consent có được hiểu đúng)
7. Có lúc nào muốn dừng mà vẫn làm tiếp? Vì sao?
8. Có kịch bản nào làm bạn khó chịu không?
9. Thời gian thấy dài, vừa hay ngắn? Mức thù lao [100.000 đồng] có hợp lý không?
10. Nếu sửa một thứ trên web, bạn sửa gì?

## 8. Form ghi chép

**Mỗi phiên:**

| Trường | Giá trị |
| --- | --- |
| Người | P_ |
| Ngày, kiểu (quan sát / tự làm) | |
| Thiết bị, trình duyệt | |
| Phút: tổng / đọc phiếu / khảo sát / từng nhiệm vụ | |
| Hoàn thành mấy nhiệm vụ, có rút không | |
| Số lần người điều phối phải can thiệp | |

**Mỗi lỗi:**

| Mã lỗi | Người | Trang / nhiệm vụ | Điều xảy ra | Mong đợi | Mức | Lặp lại được? | Giao |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | | | | | | | |

- **Mức:** *Chặn* (không làm tiếp được, mất dữ liệu, lộ thông tin), *Nặng* (làm sai nhiệm vụ hoặc sai kiểu gõ), *Nhẹ* (khó chịu, chính tả).
- **Giao:** giao diện, luồng, agent → Đức; thiếu hoặc sai cột dữ liệu → Cường; phiếu, lời mời, thù lao → người phụ trách đạo đức.
- Có lỗi *Chặn* thì dừng, sửa xong mới mời người tiếp theo.
- Người tham gia nhập thông tin thật: dừng, báo Đức xóa phiên đó, chỉ ghi loại thông tin, không ghi nội dung.

## 9. Kiểm dữ liệu sau mỗi phiên (Đức hoặc Cường)

- Đủ 5 phiên, `end_reason` hợp lệ, không có `lost_session`.
- Tỉ lệ dấu (`diacritic_ratio`) ở nhiệm vụ có dấu cao hơn hẳn nhiệm vụ không dấu, trong cùng một người.
- `followed_typing` (tự khai) khớp với tỉ lệ dấu đo được.
- `agent_latency_ms` trung vị, số lần thử lại, chi phí thật so với ước tính.
- Số mã thù lao khớp ở `/admin/codes`.
- Thử rút lui bằng một mã thử, rồi kiểm `withdrawn.csv` trong export.

## 10. Tiêu chí qua pilot

| Tiêu chí | Ngưỡng đề xuất | Không đạt thì |
| --- | --- | --- |
| Phiên hoàn tất | ≥ 3 người | Mời thêm |
| Lỗi Chặn còn mở | 0 | Sửa, thử lại |
| Hiểu kịch bản ("Rất dễ" hoặc "Dễ") | ≥ 80% số nhiệm vụ | Xem lại lời kịch bản |
| Gõ đúng kiểu | ≥ 90% số nhiệm vụ, không ai bỏ sót dòng yêu cầu | Làm dòng yêu cầu nổi hơn |
| Kể đúng dữ liệu nào được thu, cách rút lui | Tất cả | Sửa consent |
| Thời gian trung vị (P3–P5) | ≤ 45 phút | Sửa con số "30 phút" và xem lại thù lao |

Các ngưỡng là [Đề xuất], chưa có căn cứ thống kê. Với 3–5 người, một người lệch cũng đáng xem.

## 11. Khung báo cáo sau pilot

`docs/pilot/pl2_report.md`, chỉ viết từ ghi chép thật: (1) đã chạy gì (ngày, model, cấu hình, số người); (2) bảng đối chiếu mục 10; (3) thời gian từng người P3–P5, trung vị; (4) danh sách lỗi có người nhận; (5) đề xuất sửa trước khi đóng băng web; (6) con số cập nhật cho consent, thù lao. Không ghi tên, tuổi chính xác hay trích tin nhắn.

`docs/pilot/` nằm ngoài `docs/ethics/`, nên báo Đức khi thêm file này.

QUYẾT ĐỊNH đề xuất: Pilot 5 người (2 có quan sát, 3 tự làm), không gộp vào dữ liệu chính; người ngoài nhóm chỉ tham gia sau khi có văn bản đạo đức; chỉ sang đợt chính khi đạt bảng ở mục 10.
