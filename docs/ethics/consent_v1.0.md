# DD1: Phiếu đồng ý tham gia (consent) v1.0 — bản đề xuất

- **Người phụ trách:** Quỳnh (chịu trách nhiệm nội dung cuối). **Người duyệt:** GVHD.
- **Trạng thái:** bản đề xuất do AI soạn ngày 2026-12-16, **chưa được GVHD duyệt**. Chưa dùng với người tham gia thật.
- **Thay thế:** consent `v0.1-draft` đang hiển thị trên web (`app/templates/consent.html`).
- **Đi cùng:** kế hoạch quản lý dữ liệu `docs/ethics/data_management_plan.md` (DD3). Hai file phải khớp nhau về thời hạn lưu và cách rút lui.

## 1. Cách tôi tư duy

**Hiểu vấn đề.** Consent phải đủ để người tham gia quyết định có hiểu biết (informed), nhưng ngắn (≤ 1 trang A4, đọc trong 2 phút). Nó còn phải *đúng với hệ thống thật*: hứa điều web không làm được là lỗi đạo đức nặng hơn thiếu một mục. Vì vậy tôi đối chiếu từng câu với code trong `app/` (main.py, db.py, textstats.py, Dockerfile).

**Giả định và căn cứ.**
- Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15, Quốc hội thông qua 26/06/2025, hiệu lực 01/01/2026, cho chủ thể dữ liệu quyền đồng ý, rút lại sự đồng ý, yêu cầu xóa dữ liệu ([luatvietnam.vn](https://luatvietnam.vn/tin-van-ban-moi/da-co-luat-bao-ve-du-lieu-ca-nhan-2025-so-91-2025-qh15-186-102925-article.html), [hatinh.gov.vn](https://hatinh.gov.vn/vi/bai-viet/luat-bao-ve-du-lieu-ca-nhan-chinh-thuc-co-hieu-luc-thi-hanh-tu-ngay-112026)). [Chắc chắn về số hiệu và ngày hiệu lực]. Điều khoản chi tiết về chuyển dữ liệu ra nước ngoài, nghị định hướng dẫn và ngoại lệ cho nghiên cứu: **tôi chưa đọc toàn văn**, nên consent nói rõ việc gửi tin nhắn sang dịch vụ AI ở nước ngoài thay vì dựa vào ngoại lệ. [Quỳnh/GVHD cần kiểm]
- Hệ thống không lưu tên, email, SĐT, IP trong CSDL (db.py) [Chắc chắn, đã đọc code]. Nhưng **nhà cung cấp hosting và proxy vẫn có thể ghi IP trong log kỹ thuật** (uvicorn chạy `--proxy-headers`, Render có log truy cập). Bản cũ viết "Không thu ... IP" là hứa quá. Bản mới viết: nhóm không lưu IP; nhà cung cấp máy chủ có thể ghi tạm theo chính sách của họ. [Khá chắc, nên kiểm chính sách log của Render]
- Tin nhắn đi qua **hai** bên thứ ba: dịch vụ AI của agent (Anthropic nếu chốt `claude-haiku-5-5`, hoặc OpenAI nếu dùng dự phòng, theo QD1) và dịch vụ chấm điểm offline (judge `gpt-6-luna`, OpenAI). Bản cũ chỉ nhắc một bên. Tên nhà cung cấp chốt sau cổng pl0, nên để trong biến `NCKH_CONSENT_LLM_PROVIDER`.
- Rút lui **sau khi đã xong**: dữ liệu export dùng `pid` salt ngẫu nhiên mỗi lần export, nhưng `session_id` giữ nguyên, nên nhóm vẫn xóa được các bản sao nếu người tham gia gửi lại mã. Tôi đặt mốc "trước ngày chốt dữ liệu phân tích" vì sau khi kết quả tổng hợp đã tính và công bố thì không rút ngược được. [Suy luận từ code; DMP mô tả quy trình]
- Thù lao: mức chưa chốt (nv1 giả định 120.000 đ, [Suy đoán]); để trống trong biến `NCKH_CONSENT_PAYMENT`.
- Người tham gia có thể là sinh viên cùng trường, GVHD có thể là giảng viên của họ → rủi ro ép buộc ngầm. Thêm câu "không ảnh hưởng điểm số, học tập".

**Phương án cân nhắc.**
- (A) Một trang dài đủ mọi chi tiết pháp lý: đầy đủ nhưng không ai đọc. (B) **Phiếu 1 trang + tóm tắt 5 dòng trên web + link tới bản đầy đủ** (chọn): tóm tắt hiện ngay trên màn hình consent, phiếu đầy đủ mở được bằng link/in ra. (C) Chỉ tóm tắt: không đủ cho hồ sơ đạo đức dd2.
- Tách ô đồng ý: giữ 2 ô hiện có (đồng ý + ≥18 tuổi; cam kết không nhập thông tin thật) và đề xuất thêm 1 ô *tùy chọn* cho chia sẻ dữ liệu ẩn danh công khai. Lý do: ACL/EMNLP khuyến khích công bố dữ liệu, nhưng người tham gia nên được chọn riêng. **Thêm ô này cần sửa `app/` (phần của Đức)**, xem mục 5.

## 2. Phiếu đồng ý tham gia (bản đầy đủ, ≤ 1 trang A4)

> Các chỗ `{…}` lấy từ biến môi trường `NCKH_CONSENT_*` (xem mục 4). Đã đo: khoảng 580 từ (kể cả tiêu đề và ô xác nhận), 1 trang A4 cỡ chữ 11 (xem mục 6).

**PHIẾU THÔNG TIN VÀ ĐỒNG Ý THAM GIA NGHIÊN CỨU**
**"Người dùng Việt và trợ lý AI chăm sóc khách hàng"** · Phiên bản {NCKH_CONSENT_VERSION}

**Ai thực hiện.** Nhóm nghiên cứu khoa học sinh viên Trường Đại học Thủy lợi, dưới sự hướng dẫn của {tên giảng viên hướng dẫn}.

**Mục đích.** Trợ lý AI thường được kiểm thử bằng "người dùng mô phỏng" do máy tạo. Chúng tôi kiểm tra kết quả đó có đúng với người Việt thật không, cả khi gõ có dấu và không dấu.

**Bạn sẽ làm gì.** Bạn đóng vai khách theo kịch bản **hư cấu** (đổi hàng, đặt vé…), nhắn tin với một trợ lý AI (không phải người): 1 lượt thử và 4 nhiệm vụ, mỗi nhiệm vụ yêu cầu gõ có dấu hoặc không dấu, kèm vài câu hỏi ngắn. Tổng thời gian: {NCKH_CONSENT_DURATION}.

**Dữ liệu được thu.** Tin nhắn hai bên; thời gian soạn, số lần xóa; khảo sát (nhóm tuổi, vùng miền, thiết bị, bộ gõ, thói quen gõ dấu, mức mua sắm trực tuyến) và câu hỏi sau nhiệm vụ. **Chúng tôi không hỏi và không lưu** họ tên, email, số điện thoại, IP; nhà cung cấp máy chủ có thể tự ghi nhật ký kỹ thuật tạm thời (gồm IP). Tin nhắn có vẻ chứa số điện thoại, email, số căn cước sẽ bị chặn.

**Bên thứ ba và nơi lưu.** Để trả lời và chấm điểm, tin nhắn được gửi tới dịch vụ AI có máy chủ ở nước ngoài: {NCKH_CONSENT_LLM_PROVIDER}. Dữ liệu lưu tại {NCKH_CONSENT_STORAGE}; chỉ người được giao quản lý dữ liệu truy cập.

**Ẩn danh và công bố.** Bạn dùng một mã ngẫu nhiên; khi phân tích, mã được thay bằng mã giả không truy ngược được. Kết quả công bố dạng tổng hợp; bộ dữ liệu ẩn danh có thể được chia sẻ cho nghiên cứu sau khi rà lại thông tin cá nhân. Thời hạn lưu: {NCKH_CONSENT_RETENTION}.

**Rủi ro và lợi ích.** Rủi ro rất thấp (mất thời gian, khó chịu nếu trợ lý trả lời sai; đừng làm theo lời khuyên của trợ lý ngoài đời). Không có lợi ích trực tiếp ngoài thù lao.

**Thù lao.** {NCKH_CONSENT_PAYMENT}. Bạn nhận mã thù lao ở bước cuối.

**Tự nguyện và rút lui.** Tham gia là tự nguyện, không ảnh hưởng điểm số, học tập hay quan hệ với giảng viên. Bạn có thể dừng bất cứ lúc nào bằng nút **"Rút khỏi nghiên cứu"**, không cần lý do: mọi dữ liệu gắn với mã của bạn bị xóa ngay. Đã hoàn thành rồi vẫn yêu cầu xóa được bằng cách gửi mã tham gia tới địa chỉ liên hệ trước ngày chốt dữ liệu ({ngày chốt dữ liệu}); sau ngày đó kết quả tổng hợp không rút lại được, nhưng hội thoại của bạn vẫn bị loại khỏi bộ dữ liệu chia sẻ.

**Liên hệ.** {NCKH_CONSENT_CONTACT}. Thắc mắc về quyền của người tham gia: {đầu mối đạo đức của trường, nếu có}.

**Xác nhận** (bắt buộc):
- [ ] Tôi đã đọc thông tin trên, đồng ý tham gia và tôi từ 18 tuổi trở lên.
- [ ] Tôi sẽ chỉ dùng thông tin trong kịch bản, không nhập thông tin thật của mình hay người khác.

**Tùy chọn** (không ảnh hưởng việc tham gia, cần sửa web mới có):
- [ ] Tôi đồng ý cho hội thoại đã ẩn danh của tôi được đưa vào bộ dữ liệu công khai kèm bài báo.

## 3. Bản tóm tắt 5 dòng cho web

Hiển thị trên đầu trang `/consent`, kèm link "Đọc phiếu đầy đủ".

1. **Bạn làm gì:** đóng vai khách theo kịch bản hư cấu, nhắn tin với trợ lý AI (1 lượt thử + 4 nhiệm vụ, có nhiệm vụ yêu cầu gõ không dấu), khoảng {thời lượng}.
2. **Thu gì:** tin nhắn, thời gian soạn, khảo sát ngắn. Không hỏi và không lưu tên, email, SĐT, IP; đừng nhập thông tin thật.
3. **Ai thấy:** tin nhắn được gửi tới dịch vụ AI ({nhà cung cấp}, máy chủ ở nước ngoài); dữ liệu lưu tại {nơi lưu}, chỉ nhóm quản lý dữ liệu truy cập.
4. **Công bố:** chỉ ở dạng ẩn danh, phục vụ nghiên cứu; lưu {thời hạn}.
5. **Quyền của bạn:** tự nguyện, không ảnh hưởng học tập; rút lui bất cứ lúc nào bằng nút "Rút khỏi nghiên cứu", dữ liệu bị xóa ngay. Thù lao: {mức}.

## 4. Giá trị đề xuất cho biến môi trường

| Biến | Giá trị đề xuất | Trạng thái |
| --- | --- | --- |
| `NCKH_CONSENT_VERSION` | `v1.0-draft` khi đang chờ GVHD; đổi thành `v1.0` **chỉ khi GVHD đã duyệt** | `settings.config_warnings()` cảnh báo mọi version kết thúc bằng `draft`, nên giữ hậu tố này tới lúc duyệt |
| `NCKH_CONSENT_DURATION` | `khoảng 30 phút` (giữ mặc định) | Đo lại ở pilot pl2 rồi sửa |
| `NCKH_CONSENT_LLM_PROVIDER` | `Anthropic (Mỹ) để trả lời; OpenAI (Mỹ) để chấm điểm sau phiên` | Chờ cổng pl0 chốt agent. Nếu agent là `gpt-6-luna` thì `OpenAI (Mỹ) để trả lời và chấm điểm` |
| `NCKH_CONSENT_STORAGE` | `Cơ sở dữ liệu Neon Postgres, máy chủ Singapore` | Chờ web5 (Đức chọn host); kiểm vùng khi tạo DB |
| `NCKH_CONSENT_RETENTION` | `dữ liệu có mã tham gia: đến khi trả thù lao và đối soát xong, tối đa 6 tháng sau đợt thu; dữ liệu đã ẩn danh: 5 năm sau khi công bố` | Theo DMP (DD3); GVHD/trường có thể yêu cầu khác |
| `NCKH_CONSENT_PAYMENT` | `{mức} đồng cho người hoàn thành, trả trong {n} ngày` | Chờ nv1/nv5 chốt mức thù lao |
| `NCKH_CONSENT_CONTACT` | email chung của nhóm (không dùng email cá nhân của sinh viên) + email GVHD | Quỳnh tạo email nhóm; GVHD đồng ý cho ghi email |

## 5. Khoảng trống phải sửa ở web (giao Đức, thư mục `app/`)

Tôi không sửa `app/` vì đó là thư mục của Đức (CLAUDE.md mục 2b).
1. **Template consent** (`app/templates/consent.html`): thay khối 8 dòng bằng tóm tắt 5 dòng ở mục 3 + link "Đọc phiếu đầy đủ" (trang tĩnh render phiếu mục 2). Sửa câu "Không thu tên, email, SĐT, IP" thành câu ở mục 2 (log của nhà cung cấp máy chủ).
2. **Ô tùy chọn chia sẻ công khai**: thêm checkbox `c_share` không bắt buộc, lưu cột mới (ví dụ `participants.share_public`) và xuất ra export. Đổi cột export = đổi data contract (tăng schema, báo Cường). Nếu không làm, bỏ câu tùy chọn khỏi phiếu và chỉ chia sẻ dữ liệu có kiểm soát (theo DMP).
3. **Ngày chốt dữ liệu** (`{ngày chốt dữ liệu}`): cần một biến cấu hình, ví dụ `NCKH_CONSENT_CUTOFF`, hoặc ghi cứng sau khi Đức chốt lịch phân tích.
4. Không đổi UI trong lúc thu dữ liệu (CLAUDE.md mục 6): mọi sửa ở trên phải xong **trước** web6 (đóng băng).

## 6. Đối chiếu tiêu chí nghiệm thu

| Tiêu chí (docs/tasks/dd1.md) | Kết quả |
| --- | --- |
| Phiếu ≤ 1 trang A4, đọc được trong 2 phút | Khoảng 580 từ phần phiếu, kể cả tiêu đề và ô xác nhận (đếm bằng split khoảng trắng); render thử A4, lề 2 cm, chữ 11pt bằng pandoc + pdflatex: **1 trang**. Tốc độ đọc tiếng Việt khoảng 200–250 từ/phút [Suy đoán], nên mất khoảng 2,5 phút; phần thân (bỏ tiêu đề, ô xác nhận, chỗ trống) khoảng 2 phút. Muốn chặt hơn thì rút gọn mục "Bên thứ ba". |
| Không yêu cầu bất kỳ PII nào | Đạt: chỉ hỏi nhóm tuổi, vùng miền (Bắc/Trung/Nam), thiết bị, bộ gõ. Lưu ý: nhóm tuổi + vùng miền là quasi-identifier, DMP có bước kiểm trước khi công bố. Thanh toán thù lao có thể cần thông tin nhận tiền: xử lý ngoài hệ thống, xem DMP mục 5. |
| Có mục rút lui + xóa dữ liệu | Đạt: nút trên web (xóa ngay, đúng với `delete_participant()` trong main.py) + đường yêu cầu sau khi xong. |
| PR vào docs/ethics/ | PR này. |

## 7. Phần con người bắt buộc

- **GVHD** đọc, sửa, duyệt; điền tên GVHD và đầu mối đạo đức của trường.
- **Quỳnh** chịu trách nhiệm nội dung cuối; tạo email liên hệ chung của nhóm; hỏi phòng tài vụ xem chứng từ chi thù lao có bắt buộc ghi họ tên/chữ ký không (ảnh hưởng mục ẩn danh).
- **Đức** sửa web theo mục 5; chốt nhà cung cấp AI (pl0), nơi lưu (web5), mức thù lao (nv5), ngày chốt dữ liệu.

QUYẾT ĐỊNH đề xuất: Dùng phiếu consent v1.0 trong `docs/ethics/consent_v1.0.md` (1 trang + tóm tắt 5 dòng trên web), đặt `NCKH_CONSENT_VERSION=v1.0-draft` cho tới khi GVHD duyệt; nêu rõ cả dịch vụ AI trả lời và dịch vụ chấm điểm ở nước ngoài; bỏ lời hứa "không thu IP" tuyệt đối.
