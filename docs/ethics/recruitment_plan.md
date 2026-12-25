# DD4: Kế hoạch tuyển người tham gia (bản đề xuất)

- **Phụ trách:** Quỳnh. **Người duyệt:** Đức (mức thù lao, chi tiền), GVHD (kênh tuyển, lời mời).
- **Trạng thái:** AI soạn ngày 2026-12-25, **chưa duyệt, chưa mời ai**. Chỉ được mời người cho đợt chính khi đủ các điều kiện ở mục 9.
- **Phải khớp với:** `consent_v1.0.md` (DD1), `data_management_plan.md` (DD3), `docs/decisions/qd3_typing_assignment.md` (QD3), `docs/funding/nv1_budget_scenarios.md` (NV1).

## 1. Cách tôi tư duy

**Hiểu vấn đề.** Đề bài ghi "≥40 người mỗi nhóm kiểu gõ". QD3 đã chốt thiết kế trong-chủ-thể: mỗi người làm 2 nhiệm vụ có dấu và 2 nhiệm vụ không dấu. Vì vậy có hai khái niệm "nhóm" phải tách ra:

1. **Điều kiện gõ được gán** (biến chính): ai cũng thuộc cả hai điều kiện. N = 98 nghĩa là 98 người ở *mỗi* điều kiện, nên mốc 40 tự động đạt. Con số cần giữ là tổng N ≥ 80, tốt nhất 98.
2. **Thói quen gõ ngoài đời** (cột `habit`, chỉ là moderator, exploratory): đây mới là thứ phải cân bằng khi tuyển. Nếu tuyển toàn người luôn gõ có dấu thì "không dấu" chỉ là hành vi bị ép.

**Giả định.** Chưa có số liệu về tỉ lệ người Việt quen gõ không dấu khi nhắn với shop. Chỉ tiêu nhóm này là [Suy đoán], phải xem lại sau 30 người đầu. Mẫu là mẫu thuận tiện có chỉ tiêu (quota), **không** đại diện thống kê cho người Việt; paper phải ghi rõ điều này.

**Phương án đã cân nhắc.**

| Phương án | Kết luận |
| --- | --- |
| Đăng công khai link + mã | Loại: không kiểm được chỉ tiêu, dễ một người làm nhiều lần để lấy tiền |
| Chỉ tuyển sinh viên ĐH Thủy lợi | Loại: lệch tuổi, vùng, và dễ có áp lực ngầm với GVHD |
| Thuê công ty khảo sát | Loại ở mức ngân sách hiện tại |
| **Mời qua nhiều kênh, sàng lọc 5 câu, phát mã một lần theo chỉ tiêu** | **Chọn** |

## 2. Tiêu chí tham gia

**Nhận** khi đủ cả bốn:
- Từ 18 tuổi trở lên.
- Người Việt, dùng tiếng Việt là ngôn ngữ chính khi nhắn tin.
- Đã tự mua hàng hoặc đặt vé online ít nhất một lần trong 12 tháng qua.
- Có điện thoại hoặc máy tính nối mạng, gõ được cả có dấu và không dấu.

**Không nhận:**
- Thành viên nhóm, GVHD, người từng xem kịch bản hoặc danh sách nhiệm vụ.
- Người đã làm pilot PL2 (đã quen nhiệm vụ).
- Người đã tham gia đợt chính.
- Người đang được GVHD của đề tài chấm điểm trong học kỳ thu dữ liệu, **trừ khi** GVHD không biết họ có tham gia hay không. Mặc định là không mời.

## 3. Bảng chỉ tiêu theo nhóm

### 3.1 Theo điều kiện gõ (biến chính)

| Kịch bản | Tổng N | Người ở điều kiện có dấu | Người ở điều kiện không dấu | Nhiệm vụ chính |
| --- | --- | --- | --- | --- |
| Chuẩn | 98 | 98 | 98 | 392 |
| Tối thiểu | 80 | 80 | 80 | 320 |

Đã chạy `app/assignment.py` với 20 task: ở N = 80, 90, 100 số lượt mỗi task × kiểu gõ bằng nhau tuyệt đối; ở N = 98 lệch tối đa 1. [Chắc chắn] Nếu tiền cho phép, 100 người gọn hơn 98.

### 3.2 Theo vùng × thói quen gõ (chỉ tiêu tuyển)

N = 98:

| Vùng lớn lên | Quen có dấu | Nửa nọ nửa kia | Quen không dấu | Tổng |
| --- | --- | --- | --- | --- |
| Bắc | 15 | 8 | 11 | 34 |
| Trung | 14 | 8 | 10 | 32 |
| Nam | 15 | 8 | 9 | 32 |
| **Tổng** | **44** | **24** | **30** | **98** |

N = 80:

| Vùng lớn lên | Quen có dấu | Nửa nọ nửa kia | Quen không dấu | Tổng |
| --- | --- | --- | --- | --- |
| Bắc | 12 | 7 | 9 | 28 |
| Trung | 12 | 7 | 7 | 26 |
| Nam | 12 | 6 | 8 | 26 |
| **Tổng** | **36** | **20** | **24** | **80** |

Cách quy đổi từ khảo sát web: "Luôn/Thường có dấu" → quen có dấu; "Nửa nọ nửa kia" → giữa; "Thường/Luôn không dấu" → quen không dấu. Người chọn vùng "Khác" vẫn được nhận, tính vào tổng nhưng không vào ô vùng nào.

**Thứ tự ưu tiên khi không đủ:** (1) tổng N, (2) tổng theo thói quen gõ, (3) tổng theo vùng, (4) từng ô. Không dừng cả đợt chỉ vì thiếu một ô.

**Giới hạn phải nói thẳng:** khoảng 32 người mỗi vùng là **dưới mốc 40 người mỗi nhóm**. Trục phương ngữ chỉ được báo cáo dạng exploratory. Muốn đủ 40 mỗi vùng cần ít nhất 120 người, tức vượt ngân sách.

### 3.3 Trần để tránh lệch mẫu

- Sinh viên ĐH Thủy lợi: tối đa 40% (39 người ở N = 98).
- Nhóm 18–22 tuổi: tối đa 60%.
- Từ 30 tuổi trở lên: ít nhất 20 người.
- Thiết bị: ít nhất 30 người dùng điện thoại và 30 người dùng máy tính.

Các mức trần là [Đề xuất], chọn theo khả năng tuyển chứ không từ phép tính power. Khảo sát web không hỏi nghề hay trường, nên trần sinh viên chỉ theo dõi được bằng số đếm lúc sàng lọc.

## 4. Kênh tuyển

| Kênh | Nhắm tới | Mục tiêu (N = 98) | Lưu ý |
| --- | --- | --- | --- |
| Nhóm sinh viên trong trường | 18–22, chủ yếu Bắc | ≤ 39 | Không mời qua lớp GVHD đang dạy; không gắn với điểm |
| Bạn bè, đồng hương ở trường miền Trung và miền Nam | Trung, Nam | khoảng 30 | Cần 1–2 đầu mối mỗi vùng |
| Người đi làm, người thân ngoài nhóm nghiên cứu | 30 tuổi trở lên | khoảng 20 | Người mời không đứng cạnh khi họ làm |
| Nhóm mua bán, cộng đồng trên Facebook/Zalo | Quen gõ không dấu | khoảng 9 | Xin phép quản trị nhóm trước khi đăng |

Dự phòng bỏ dở: chuẩn bị mời khoảng 115 người để có 98 người hoàn thành (giả định 15% bỏ dở [Suy đoán], cập nhật theo pilot).

## 5. Quy trình tuyển, từng bước

1. **Mời** bằng tin nhắn ở mục 7. Bài đăng không chứa mã.
2. **Sàng lọc 5 câu** qua tin nhắn riêng: đủ 18 tuổi? lớn lên ở miền nào? khi nhắn với shop thường gõ có dấu, không dấu hay lẫn lộn? 12 tháng qua có mua hàng hoặc đặt vé online không? đã tham gia nghiên cứu này chưa? Không hỏi tên, ngày sinh, trường, địa chỉ.
3. **Chỉ ghi số đếm** vào bảng chỉ tiêu (ví dụ "Trung, quen không dấu: 4/10"). Không lập danh sách người kèm câu trả lời. Người không đủ tiêu chí thì cảm ơn, không lưu gì.
4. **Phát một mã** từ `/admin/codes`, theo đúng thứ tự cột `#`, và **trộn các vùng** thay vì phát hết miền Bắc rồi mới đến miền Trung. Lý do: task và thứ tự kiểu gõ gắn với số thứ tự của mã.
5. **Tạo mã theo lô 10.** Người bỏ dở thì mời người mới với mã mới, không dùng lại mã cũ.
6. **Nhắc tối đa một lần** với người đã nhận mã mà chưa làm. Không hỏi lý do.
7. **Xem chỉ tiêu sau mỗi 10 người.** Trang `/admin` hiện chỉ có số hoàn thành, chưa đếm theo vùng và thói quen; Đức cần lấy số đếm từ export (xem mục 10, R3).

**Ngưỡng dừng để xem lại:** lỗi hệ thống trên 5% số phiên (theo TD2), hơn 20% người bỏ dở, hoặc có một khiếu nại về đạo đức.

## 6. Thù lao

### 6.1 Mức đề xuất: 100.000 đồng/người

| Mức/người | N = 80 | N = 98 | N = 98 + dự phòng 20% | Tổng kịch bản Chuẩn (API 1,38 + host 0,86) |
| --- | --- | --- | --- | --- |
| 80.000 đ | 6,40 tr | 7,84 tr | 9,41 tr | 11,65 tr |
| **100.000 đ** | **8,00 tr** | **9,80 tr** | **11,76 tr** | **14,00 tr** |
| 120.000 đ (giả định của NV1) | 9,60 tr | 11,76 tr | 14,11 tr | 16,35 tr |

- 100.000 đồng nằm trong ngân sách 15,7 triệu kể cả dự phòng; 120.000 đồng vượt khoảng 0,65 triệu.
- So với lương tối thiểu giờ vùng I từ 01/01/2027 là 27.400 đồng ([Nghị định 399/2026/NĐ-CP, theo LSVN](https://lsvn.vn/chinh-thuc-tang-luong-toi-thieu-tu-ngay-01-01-2027-doi-voi-nguoi-lao-dong-lam-viec-theo-hop-dong-a181983.html)): kể cả khi mất 60 phút, 100.000 đồng vẫn gấp hơn 3 lần. Đây chỉ là mốc so sánh, không phải quan hệ lao động.
- Mức này không quá cao đến mức khiến người ta nhận lời dù không muốn. [Đánh giá chủ quan, GVHD xem]
- Nếu pilot cho thời gian trung vị trên 60 phút, xem lại mức trước khi mời đợt chính.
- NV1 ghi kịch bản Chuẩn ở mức 100.000 đồng là "khoảng 14,4 triệu"; tính lại ra **14,0 triệu**. Đức nên kiểm dòng này.

### 6.2 Ai được trả bao nhiêu

| Trường hợp | Trả | Kiểm bằng gì |
| --- | --- | --- |
| Làm xong cả 5 lượt (1 thử + 4 chính) | 100.000 đ | Mã thù lao ở trang cuối |
| Xong rồi mới rút dữ liệu | 100.000 đ | `finished_at` vẫn còn sau khi rút |
| Dừng giữa chừng, không rút | 20.000 đ + 20.000 đ mỗi nhiệm vụ chính đã kết thúc | Cột "Task xong" ở `/admin/codes` |
| Bấm rút giữa chừng | 40.000 đ cố định | Hệ thống đã xóa số nhiệm vụ nên không tính theo phần được |
| Lỗi hệ thống làm mất phiên | Tính như đã làm xong nhiệm vụ đó | Nhật ký lỗi |

Thù lao **không** phụ thuộc trợ lý AI có giải quyết được yêu cầu hay không, và không bị trừ vì gõ sai kiểu. Lý do trả một phần: nếu dừng là mất hết thì quyền rút lui chỉ còn trên giấy.

**Mâu thuẫn cần sửa:** consent v1.0 mục 4 đang đề xuất "{mức} đồng cho người hoàn thành". Nếu duyệt bảng trên, đổi `NCKH_CONSENT_PAYMENT` thành: `100.000 đồng khi hoàn thành; dừng giữa chừng vẫn nhận một phần (từ 20.000 đồng); trả trong 7 ngày`.

### 6.3 Quy trình trả bằng mã HMAC, không lộ danh tính

Nguyên tắc: **không ai cùng lúc biết "người này là ai" và "người này đã viết gì"**. Muốn vậy phải có hai vai tách nhau.

| Vai | Biết | Không được biết |
| --- | --- | --- |
| **Người giữ dữ liệu** (Đức, có admin token) | Mã tham gia, mã thù lao, nội dung | Mã đó là của ai |
| **Người trả tiền** (đề xuất Quỳnh, **không** giữ admin token) | Liên hệ, thông tin nhận tiền, mã thù lao | Nội dung hội thoại, khảo sát trên web |

Các bước:

1. Làm xong, web hiện mã thù lao 8 ký tự. Mã này là `HMAC-SHA256(NCKH_SESSION_SECRET, mã tham gia)` rút gọn, không suy ngược ra mã tham gia nếu không có secret.
2. Người tham gia gửi **mã thù lao** và cách nhận tiền cho người trả tiền. Không gửi ảnh màn hình hội thoại.
3. Người trả tiền gom **chỉ các mã thù lao** theo đợt và gửi cho Đức, không kèm tên.
4. Đức đối chiếu ở `/admin/codes`, trả lời "hợp lệ / không / đã trả" kèm số tiền, rồi bấm "Đã trả". Ô ghi chú không ghi tên hay số tài khoản.
5. Người trả tiền chuyển khoản trong 7 ngày. Nội dung chuyển khoản: "Thu lao NCKH", không ghi mã.
6. Sổ thù lao (mã thù lao, cách nhận tiền, số tiền, ngày) nằm riêng ở máy người trả tiền, có mật khẩu. Không đưa lên repo, Bảng việc, thư mục chung hay AI.
7. Đối soát xong thì xóa phần không bắt buộc giữ theo DMP mục 6.

Trường hợp dừng giữa chừng không có mã thù lao trên màn hình: người tham gia gửi **mã tham gia**; Đức xác nhận số tiền. Đây là ngoại lệ làm lộ liên kết với người trả tiền, nên người trả tiền xóa tin nhắn đó sau khi trả.

**Lỗ hổng còn lại:** người phát mã biết mã nào gửi cho ai. Vì vậy người phát mã cũng không được có admin token, và xóa tin nhắn chứa mã sau khi đối soát.

**Hai chỗ tài liệu hiện có đang lệch nguyên tắc này, Đức cần chốt:**
- Bảng việc ghi "Đức trả thù lao", nhưng Đức giữ admin token. Đề xuất: Đức duyệt và cấp tiền, người khác chuyển.
- DMP mục 3 đề xuất Quỳnh làm người dự phòng giữ admin token. Nếu Quỳnh trả tiền thì phải chọn người dự phòng khác.

**Chứng từ và thuế.** Nếu tiền đi qua trường, phòng tài vụ có thể đòi họ tên và chữ ký; khi đó consent phải nói thêm điều này. Theo [VCCI](https://vcci.com.vn/tin-tuc/thu-nhap-vang-lai-tren-5-trieu-dong-moi-phai-khau-tru-thue-tncn), Nghị định 253/2026/NĐ-CP chỉ yêu cầu khấu trừ 10% với khoản chi từ 5 triệu đồng/lần, nên 100.000 đồng dưới ngưỡng. [Khá chắc, phòng tài vụ xác nhận]

## 7. Tin nhắn mời mẫu

Chỗ trong `[...]` do người gửi điền.

**Bản ngắn (tin nhắn riêng):**

> Chào bạn, nhóm sinh viên ĐH Thủy lợi đang làm nghiên cứu về cách người Việt nhắn tin với trợ lý AI chăm sóc khách hàng. Nhóm cần người từ 18 tuổi, từng mua hàng hoặc đặt vé online.
>
> Bạn sẽ đóng vai khách theo kịch bản có sẵn và nhắn tin trên web, khoảng [30 phút, cập nhật sau pilot]. Thù lao [100.000 đồng]. Trên web không hỏi tên, email hay số điện thoại; nhóm chỉ cần cách nhận tiền để trả thù lao và giữ riêng phần này.
>
> Tham gia là tự nguyện, dừng lúc nào cũng được. Bạn quan tâm thì nhắn lại, mình gửi 5 câu hỏi nhanh và phiếu thông tin để bạn đọc trước.

**Bản đăng nhóm:**

> [Đã được quản trị nhóm cho phép] Tìm người tham gia nghiên cứu: nhắn tin với trợ lý AI trong vai khách hàng.
> • Ai: từ 18 tuổi, người Việt, từng mua hàng hoặc đặt vé online. Rất cần bạn lớn lên ở miền Trung, miền Nam, và bạn hay nhắn tin không dấu.
> • Làm gì: 1 lượt thử và 4 nhiệm vụ trên web, khoảng [30 phút].
> • Thù lao: [100.000 đồng], trả trong 7 ngày.
> • Không cần cung cấp tên, email, số điện thoại trên web nghiên cứu.
> Nhắn riêng cho [tài khoản liên hệ của nhóm]. Xin đừng để lại thông tin cá nhân ở phần bình luận.
> Nhóm NCKH sinh viên Trường ĐH Thủy lợi, GVHD [tên]. Liên hệ: [email nhóm].

**Tin gửi mã (sau khi sàng lọc):**

> Cảm ơn bạn. Đây là phiếu thông tin: [link /consent/full]. Bạn đọc trước, đồng ý thì vào [link web] và nhập mã [mã]. Mã chỉ dùng cho một người, đừng chuyển cho ai.
> Nên làm ở chỗ yên tĩnh, một mạch. Có thể nghỉ giữa hai nhiệm vụ, nhưng trong một nhiệm vụ đừng để quá 15 phút không nhắn vì phiên sẽ tự đóng.
> Làm xong, bạn gửi mình mã thù lao ở trang cuối và cách nhận tiền. Đừng gửi ảnh chụp hội thoại.

**Tin nhắc (một lần duy nhất):**

> Chào bạn, mã của bạn vẫn dùng được đến [ngày]. Nếu bạn đổi ý thì không cần làm gì cả, cảm ơn bạn đã quan tâm.

## 8. FAQ

1. **Tôi có phải nhắn với người thật không?** Không. Bên kia là trợ lý AI. Kịch bản, đơn hàng và chuyến bay đều hư cấu.
2. **Mất bao lâu?** Khoảng [30 phút, cập nhật sau pilot], gồm 1 lượt thử và 4 nhiệm vụ.
3. **Có phải trả tiền hay mua gì không?** Không. Không nhập thông tin thẻ hay tài khoản thật trên web.
4. **Nhóm có biết tôi viết gì không?** Người trả thù lao biết liên hệ của bạn nhưng không mở được hội thoại. Người giữ dữ liệu mở được hội thoại nhưng chỉ thấy mã.
5. **Tin nhắn của tôi đi đâu?** Tới dịch vụ AI ở nước ngoài để trả lời và chấm điểm, và lưu trong cơ sở dữ liệu của nhóm. Chi tiết trong phiếu thông tin.
6. **Sao có lúc bắt tôi gõ không dấu?** Vì nhóm muốn biết trợ lý AI phục vụ hai cách gõ có như nhau không. Bạn cứ nhắn tự nhiên theo đúng kiểu được yêu cầu.
7. **Trợ lý trả lời sai thì sao?** Không sao cả, đó là điều nhóm cần biết. Không ảnh hưởng thù lao.
8. **Tôi muốn dừng?** Cứ đóng trang. Muốn xóa dữ liệu thì bấm "Rút khỏi nghiên cứu" hoặc gửi mã tham gia cho nhóm. Bạn vẫn nhận phần thù lao như đã nêu.
9. **Rớt mạng hoặc lỡ đóng trang?** Mở lại web và nhập lại mã. Quá 15 phút không nhắn thì nhiệm vụ đó đóng, bạn làm tiếp nhiệm vụ sau.
10. **Làm hai lần được không?** Không, mỗi người một lần.
11. **Tôi là sinh viên của thầy/cô hướng dẫn, có ảnh hưởng điểm không?** Không. Thầy/cô không được biết ai tham gia hay từ chối.
12. **Bao giờ có kết quả?** Khi có bài báo, nhóm đăng tóm tắt ở [nơi đăng]; nhóm không gửi riêng vì không lưu liên hệ của bạn.

## 9. Chống tham gia hai lần

| Lớp | Cách làm |
| --- | --- |
| Mã một lần | Mỗi mã gắn một người; xong rồi vào lại chỉ thấy trang cuối |
| Chỉ phát mã qua tin riêng | Không đăng mã công khai |
| Hỏi khi sàng lọc | "Bạn đã tham gia nghiên cứu này chưa?" |
| Đối chiếu khi trả tiền | Một tài khoản nhận tiền chỉ nhận một lần; nếu trùng thì hỏi lại trước khi trả (người nhà có thể dùng chung) |
| Phát hiện muộn | Giữ lượt đầu, loại lượt sau; quy tắc này phải nằm trong pre-registration |

Không dùng IP, cookie theo dõi hay vân tay thiết bị, vì trái với consent. Cách trên giảm chứ không loại hết được trùng.

**Điều kiện trước khi mời đợt chính:** consent được GVHD duyệt; có văn bản chấp thuận đạo đức (DD2); pilot PL2 xong; web đóng băng (WEB6); cổng vốn NV5 đã qua; Đức duyệt mức thù lao.

## 10. Việc giao người khác

| Mã | Việc | Ai |
| --- | --- | --- |
| R1 | **Nút "Rút khỏi nghiên cứu" chỉ có ở trang đồng ý và trang cuối**, không có ở khảo sát, nhiệm vụ, câu hỏi sau. Consent hứa "dừng bất cứ lúc nào bằng nút". Thêm nút vào mọi trang, trước PL2 | Đức |
| R2 | Trang sau khi rút không nói gì về thù lao. Thêm câu hướng dẫn nhận phần thù lao | Đức |
| R3 | `/admin` đếm số người hoàn thành theo vùng, thói quen gõ, tuổi, thiết bị (chỉ số đếm) | Đức |
| R4 | Tách người giữ dữ liệu và người trả tiền; chọn người dự phòng giữ token | Đức |
| R5 | Mức thù lao và cách trả một phần | Đức duyệt |
| R6 | Email chung, tài khoản liên hệ của nhóm; đầu mối miền Trung và miền Nam | Người phụ trách tuyển |
| R7 | Hỏi phòng tài vụ về chứng từ | Người phụ trách tuyển |

## 11. Đối chiếu tiêu chí nghiệm thu

| Tiêu chí | Ở đâu |
| --- | --- |
| Bảng chỉ tiêu theo nhóm | Mục 3 |
| Tin nhắn mời + FAQ | Mục 7, 8 |
| Quy trình trả thù lao bằng mã HMAC không lộ danh tính | Mục 6.3 |

QUYẾT ĐỊNH đề xuất: Tuyển 98 người (sàn 80) theo chỉ tiêu vùng × thói quen gõ ở mục 3.2, trục vùng miền chỉ exploratory; thù lao 100.000 đồng/người, dừng giữa chừng vẫn được trả một phần; người trả tiền và người giữ admin token là hai người khác nhau.
