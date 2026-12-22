# DD3: Kế hoạch quản lý dữ liệu (Data Management Plan) — bản đề xuất

- **Người phụ trách:** Quỳnh. **Người duyệt:** Quỳnh + Đức; GVHD xem như một phần hồ sơ đạo đức (DD2).
- **Trạng thái:** bản đề xuất do AI soạn ngày 2026-12-16, đối chiếu với code `main` cùng ngày. **Chưa duyệt.**
- **Phải khớp với:** phiếu consent `docs/ethics/consent_v1.0.md` (DD1), hợp đồng dữ liệu `docs/data_contract.md`.

## 1. Cách tôi tư duy

**Câu hỏi thực sự:** không phải "viết một văn bản chính sách", mà là trả lời cho từng mẩu dữ liệu: *nó nằm ở đâu, ai mở được, khi nào bị xóa, và có cách nào nối nó về một người thật không*. Một DMP chỉ có giá trị nếu khớp với cái hệ thống thật sự làm, nên tôi đi từ code (db.py, main.py, textstats.py, score_runs.py, Dockerfile) ra, rồi mới viết quy tắc.

**Mô hình rủi ro (threat model) dùng để đánh giá.** Có ba đường nối dữ liệu về người thật:
1. **PII lọt vào nội dung** (người tham gia gõ tên, SĐT thật, hoặc ghi chú admin chứa thông tin thật).
2. **Liên kết qua mã**: mã tham gia ↔ mã thù lao (HMAC) ↔ thông tin nhận tiền (ngoài hệ thống).
3. **Định danh gián tiếp (quasi-identifier)**: nhóm tuổi + vùng miền + thiết bị + bộ gõ trong một mẫu nhỏ (khoảng 98 người, nhiều người cùng trường).

**Phương án cân nhắc.**
- Công bố toàn bộ hội thoại công khai (giấy phép mở): tối đa giá trị khoa học nhưng rủi ro (1) và (3) cao, và người tham gia chưa đồng ý riêng → **loại làm mặc định**.
- Không công bố gì: an toàn nhưng yếu về reproducibility, reviewer ACL/EMNLP sẽ hỏi → **loại**.
- **Chọn: hai tầng.** Tầng A (mặc định): chia sẻ có kiểm soát cho nghiên cứu (yêu cầu qua email, cam kết sử dụng). Tầng B (chỉ người tích ô tùy chọn trong consent): công bố công khai kèm paper sau khi rà PII hai lớp và kiểm k-anonymity trên trường khảo sát. Đây cũng là cách bộ τ-USI của Zhou et al. làm (gated, CC BY-NC 4.0, cấm dùng huấn luyện LLM: [huggingface.co/datasets/cmu-lti/tau-usi](https://huggingface.co/datasets/cmu-lti/tau-usi), tra 2026-12-16).

**Căn cứ pháp lý:** Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, hiệu lực 01/01/2026 [Chắc chắn]. Chi tiết về chuyển dữ liệu ra nước ngoài và nghị định hướng dẫn: **chưa đọc toàn văn** [Quỳnh/GVHD kiểm]. Thiết kế này cố ý giảm phụ thuộc vào luật bằng cách không thu PII ngay từ đầu.

## 2. Bảng dữ liệu: loại → nơi lưu → ai xem → thời hạn

| # | Loại dữ liệu | Nơi lưu (code) | Có thể nối về người thật? | Ai xem | Thời hạn | Xóa thế nào |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Mã tham gia, thời điểm consent/xong/rút/trả tiền, ghi chú admin | Bảng `participants` (Postgres/Neon) | Gián tiếp, qua sổ thù lao (#8) | Người giữ `NCKH_ADMIN_TOKEN` | Đến khi đối soát thù lao xong, **tối đa 6 tháng sau đợt thu cuối** | Xóa cả bảng sau khi đã export bản ẩn danh cuối |
| 2 | Khảo sát đầu (nhóm tuổi, vùng, thiết bị, bộ gõ, thói quen, mua sắm) | `participants.survey_json` | Quasi-identifier khi kết hợp | Admin; bản export cho nhóm phân tích | Như #1 trong DB; bản ẩn danh như #7 | `/withdraw` đặt NULL; xóa cùng #1 |
| 3 | Nội dung hội thoại (người + agent) | Bảng `runs` (SimulationRun JSON, cả `partial`) | Có nếu người tham gia gõ PII thật (bị chặn bởi `find_pii` nhưng không tuyệt đối) | Admin; export | Như #1 trong DB; bản ẩn danh như #7 | `/withdraw` xóa ngay |
| 4 | Số đo gõ phím mỗi lượt (độ dài, tỉ lệ dấu, thời gian soạn, số lần xóa, dán bị chặn) | Bảng `turns` | Không (không ghi từng phím) | Admin; export | Như #3 | `/withdraw` xóa ngay |
| 5 | Câu hỏi sau task, kể cả ô bình luận tự do (≤ 500 ký tự) | Bảng `post_task` | **Có thể**: ô bình luận **không** qua bộ lọc PII (khoảng trống G1) | Admin; export | Như #3 | `/withdraw` xóa ngay |
| 6 | Điểm chấm offline | Bảng `scores` | Không | Admin; export | Như #3 | `/withdraw` xóa ngay |
| 7 | Bản export ẩn danh (zip: CSV/JSONL/runs, `pid` salt mỗi lần export) | Máy thành viên phân tích (Cường) + thư mục dùng chung nhóm chỉ định | `pid` không truy ngược; `session_id` (16 hex ngẫu nhiên) giữ nguyên nên **nhóm** vẫn xóa được theo yêu cầu rút lui | Thành viên nhóm được Đức cấp | **5 năm sau khi công bố** (đề xuất, GVHD/trường có thể yêu cầu khác) | Theo danh sách session bị rút (khoảng trống G2) |
| 8 | Sổ thù lao: mã thù lao ↔ thông tin nhận tiền (STK/ví/SĐT) | **Ngoài hệ thống**, người phụ trách thanh toán (TD2) giữ riêng | **Có, trực tiếp** | Chỉ người trả tiền (+ phòng tài vụ nếu chứng từ bắt buộc) | Theo quy định chứng từ tài chính; **không bao giờ** để chung với #3 hay #7 | Xóa phần không bắt buộc ngay sau khi trả |
| 9 | Log kỹ thuật của host (IP, đường dẫn, thời gian) | Render (proxy + stdout uvicorn) | Có (IP) | Nhà cung cấp; người có quyền dashboard Render | Theo chính sách Render [cần kiểm] | Không kiểm soát được: giảm thiểu, xem G4 |
| 10 | Tin nhắn gửi tới dịch vụ AI (agent lúc chat, judge lúc chấm) | Anthropic / OpenAI (máy chủ nước ngoài) | Như #3 | Nhà cung cấp, theo chính sách API | Nhà cung cấp API thường giữ log để giám sát lạm dụng một thời gian (thường nhắc tới 30 ngày) [Khá chắc, nên kiểm trang chính sách từng nhà cung cấp] | Không kiểm soát được; đã nêu trong consent |
| 11 | Bản sao lưu / lịch sử của Neon (point-in-time restore) | Neon | Như #1–#6 | Chủ tài khoản Neon | Khoảng giữ lịch sử tùy gói Neon [cần kiểm khi chọn gói, web5] | Dữ liệu đã xóa còn trong khoảng này: consent nên nói "xóa khỏi hệ thống, bản sao lưu tự hết hạn sau {n} ngày" |
| 12 | Dữ liệu mô phỏng (sim, không phải người) | `sim/` đầu ra, schema `sim-interface-v1` | Không | Cả nhóm | Không giới hạn | Không cần |

## 3. Quyền truy cập

- **`NCKH_ADMIN_TOKEN`**: chỉ **Đức** (chủ dịch vụ, trưởng nhóm) và **một người dự phòng** do Đức chỉ định (đề xuất: Quỳnh, vì phụ trách đạo đức). Token đặt trên dashboard Render (`sync: false`), không gửi qua chat nhóm, không commit. Đổi token khi có người rời nhóm. Lưu ý: `NCKH_SESSION_SECRET` **không được đổi giữa đợt** (mã thù lao phụ thuộc giá trị này).
- **`DATABASE_URL`** (Neon): chỉ Đức. Không ai khác cần truy cập DB thô; mọi người làm việc trên export.
- **Export zip**: Đức tải từ `/admin/export`, đưa cho Cường (phân tích) qua kênh nhóm chỉ định (đề xuất: thư mục Google Drive của nhóm, chia sẻ đích danh, không bật "ai có link"). Không gửi qua Zalo/Messenger.
- **Sổ thù lao (#8)**: chỉ người trả tiền. Không chép vào repo, Bảng việc, hay thư mục chung.
- **Repo GitHub**: không bao giờ chứa dữ liệu người tham gia (kể cả export). Bảng việc và tab Tài liệu đã có quy tắc cấm dán link dữ liệu.

## 4. Ẩn danh và mã hóa

- **Không thu PII từ đầu** (hiện có trong code): không hỏi tên/email/SĐT; đăng nhập bằng mã ngẫu nhiên 8 ký tự hex; kịch bản dùng danh tính hư cấu (Việt hóa bằng overlay); `find_pii` chặn email, SĐT, số 12 chữ số (CCCD) trong tin nhắn chat, bỏ qua chuỗi có sẵn trong kịch bản.
- **Mã giả khi export**: `pid = sha256(salt ngẫu nhiên mỗi lần export + mã)[:10]` → không nối được về mã tham gia hay mã thù lao. Hệ quả cho Cường: `pid` **không ổn định giữa hai lần export**; muốn ghép nhiều lần export thì nối bằng `session_id` hoặc dùng một export cuối duy nhất.
- **Mã hóa khi truyền**: HTTPS (Render) + kết nối Postgres có TLS (Neon mặc định yêu cầu SSL [Khá chắc, nên kiểm chuỗi kết nối có `sslmode=require`]). **Mã hóa khi lưu**: dựa vào nhà cung cấp (Neon, Google Drive). Bản export trên máy cá nhân: để trong ổ có mật khẩu đăng nhập; xóa bản tạm sau khi dùng.
- **Trước khi công bố (tầng A hoặc B)**, hai lớp rà PII:
  1. Máy: chạy `find_pii` của `app/textstats.py` trên mọi tin nhắn người dùng **và** ô bình luận `post_task.comment`; mở rộng mẫu để bắt thêm số tài khoản, địa chỉ email viết tách, tên riêng không có trong kịch bản (so với danh sách tên trong overlay).
  2. Người: hai thành viên đọc độc lập một mẫu ngẫu nhiên (đề xuất 10% hội thoại, tối thiểu 30) + **toàn bộ** hội thoại có cờ ở lớp 1. Phát hiện PII thật → che bằng `[REDACTED]` và ghi vào nhật ký.
- **Định danh gián tiếp**: trước khi công bố, kiểm mỗi tổ hợp (nhóm tuổi × vùng × thiết bị × bộ gõ) có ít nhất 5 người (k = 5). Tổ hợp nhỏ hơn → gộp nhóm (ví dụ 40–49 và 50+ thành 40+) hoặc bỏ trường thiết bị/bộ gõ khỏi bản công bố.

## 5. Quy trình rút lui và xóa

1. **Trong phiên** (đã có code): nút "Rút khỏi nghiên cứu" → `delete_participant()` xóa `runs`, `turns`, `post_task`, `scores`, `sessions`, đặt `survey_json = NULL`, ghi `withdrawn_at`. Hàng `participants` còn lại chỉ có mã + thời điểm, cần để không phát lại mã và để đối soát thù lao.
2. **Sau khi xong, trước ngày chốt dữ liệu**: người tham gia gửi mã tham gia tới email nhóm → Đức dùng `/admin/withdraw/{code}`. Vì bản export cũ đã nằm ở máy Cường, cần thêm bước xóa bản sao theo `session_id` (khoảng trống G2).
3. **Sau ngày chốt dữ liệu**: kết quả tổng hợp đã tính giữ nguyên; hội thoại bị loại khỏi mọi bản chia sẻ/công bố sau đó.
4. **Ghi nhật ký** mỗi yêu cầu rút lui (ngày, mã đã xóa, người xử lý) ở nơi chỉ Đức/Quỳnh xem; không ghi lý do.
5. **Thời hạn xử lý đề xuất:** trong 7 ngày kể từ khi nhận yêu cầu. [Đề xuất; kiểm với luật 91/2025 và nghị định]

## 6. Thời hạn lưu và hủy

| Mốc | Việc |
| --- | --- |
| Hết đợt thu (TD1) + đối soát thù lao xong (TD2), tối đa 6 tháng | Export bản cuối; xóa toàn bộ DB Neon (gồm `participants`, tức là cắt mọi liên kết mã ↔ thù lao); xóa sổ thù lao phần không bắt buộc giữ |
| Sau khi xóa DB | Bản export ẩn danh là bản duy nhất còn lại |
| 5 năm sau khi công bố | Xóa bản export nội bộ (tầng A). Bản công bố công khai (tầng B, nếu có) giữ theo kho lưu trữ |

## 7. Công bố kèm paper

- **Tầng A (mặc định, mọi người tham gia):** dữ liệu đã ẩn danh, chia sẻ theo yêu cầu cho mục đích nghiên cứu phi thương mại, người nhận cam kết không tìm cách định danh, không dùng để huấn luyện mô hình thương mại.
- **Tầng B (chỉ người tích ô tùy chọn, cần sửa web: G5):** công bố công khai (ví dụ Hugging Face, chế độ gated). **Giấy phép đề xuất: CC BY-NC 4.0** kèm điều khoản cấm huấn luyện LLM, giống τ-USI. Lý do: tránh hội thoại người Việt bị đưa vào dữ liệu huấn luyện, vừa bảo vệ người tham gia vừa tránh task leak cho các nghiên cứu sau. [Đề xuất; GVHD và nhóm chốt]
- Kèm datasheet: nguồn, cách thu, consent version, cách ẩn danh, giới hạn.
- Dữ liệu SEATauBench gốc (MIT) và overlay Việt hóa công bố riêng theo giấy phép gốc.

## 8. Khoảng trống trong code (giao Đức, thư mục `app/`)

Tôi chỉ đọc, không sửa `app/` (thư mục của Đức). Thứ tự theo mức ưu tiên trước pilot người thật pl2.

| Mã | Khoảng trống | Vì sao quan trọng | Đề xuất sửa |
| --- | --- | --- | --- |
| G1 | Ô bình luận `post_task.comment` (main.py, khoảng dòng 405) **không** qua `find_pii` | Người tham gia có thể gõ SĐT/email vào ô góp ý | Gọi `find_pii` trên comment; nếu có thì yêu cầu sửa (giống tin nhắn chat) |
| G2 | Rút lui xóa sạch `sessions` nên **không còn biết `session_id` nào đã bị rút** để xóa ở các bản export cũ | Không thực hiện được lời hứa rút lui sau khi đã export | Thêm bảng tombstone `withdrawn_sessions(session_id, withdrawn_at)` (không có nội dung), xuất kèm export thành `withdrawn.csv`; `analysis/` loại các session này |
| G3 | Export không quét lại PII | Lớp máy của bước rà PII nên chạy tự động | Thêm `pii_report.csv` vào zip: session_id, turn, loại PII nghi ngờ (không chép nội dung) |
| G4 | uvicorn ghi access log (có IP sau proxy) ra stdout; `logger.exception` có thể in thông điệp lỗi của litellm chứa đoạn prompt | Log của Render giữ IP và có thể cả nội dung | Thêm `--no-access-log` vào CMD Dockerfile; cắt nội dung trong thông điệp lỗi trước khi log |
| G5 | Chưa có ô đồng ý tùy chọn chia sẻ công khai | Cần cho tầng B | Checkbox `c_share` + cột `participants.share_public` + cột export (tăng schema data contract, báo Cường) |
| G6 | Chưa có cơ chế nhắc hạn xóa DB | Dễ quên xóa sau 6 tháng | Cảnh báo trên `/admin` khi đã quá `NCKH_RETENTION_UNTIL` (biến mới) |
| G7 | `participants.note` là văn bản tự do của admin | Có thể vô tình ghi thông tin thật (tên, STK) | Ghi rõ trên form admin: "không ghi thông tin cá nhân"; hoặc giới hạn ký tự/mẫu |

Không phải khoảng trống (đã kiểm): cookie admin và cookie mã đều `httponly` và `secure` khi HTTPS; export bỏ `run_path`, chỉ lấy người chưa rút; log ứng dụng để mức WARNING để không in nội dung tin nhắn của tau2.

## 9. Phần con người bắt buộc

- **Quỳnh:** đọc, chịu trách nhiệm; kiểm luật 91/2025 + nghị định (thời hạn xử lý yêu cầu xóa, chuyển dữ liệu ra nước ngoài); hỏi phòng tài vụ về chứng từ thù lao (#8).
- **Đức:** duyệt; xử lý G1–G7 trước pl2 (ít nhất G1, G2, G4); chỉ định người dự phòng giữ admin token; chọn gói Neon và kiểm thời gian giữ lịch sử (web5).
- **GVHD:** xem như phần hồ sơ DD2; chốt thời hạn lưu 5 năm và giấy phép công bố.
- **Cường:** đọc mục 4 (pid không ổn định giữa các lần export) và G2 (loại session bị rút) để cập nhật loader `analysis/`.

QUYẾT ĐỊNH đề xuất: Áp dụng DMP hai tầng (`docs/ethics/data_management_plan.md`): DB có mã tham gia xóa chậm nhất 6 tháng sau đợt thu; bản ẩn danh giữ 5 năm sau công bố; chia sẻ có kiểm soát mặc định, công bố công khai (CC BY-NC 4.0, cấm huấn luyện LLM) chỉ với người đồng ý riêng; Đức xử lý khoảng trống G1, G2, G4 trước pilot người thật pl2.
