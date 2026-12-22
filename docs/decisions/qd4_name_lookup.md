# QD4: Tra cứu tên người dùng khi gõ không dấu

Ngày: 2026-12-16. Người soạn: Claude (theo yêu cầu của Đức). Trạng thái: **đã chọn phương án B (Claude chốt theo ủy quyền "tự quyết định tối ưu" của Đức, 16/12) và đã cài đặt** ở `viet_gym/name_lookup.py` (xem `docs/vietnamize_notes.md`). Đức có thể đảo lại bằng `NCKH_NAME_LOOKUP=exact`.

## Cách tôi tư duy
- **Vấn đề:** sau Việt hóa, DB lưu tên có dấu (vd. "Bảo", "Phạm"). Tool `find_user_id_by_name_zip` so khớp CÓ DẤU, không phân biệt hoa thường. Người dùng gõ không dấu ("Pham", "Quoc Bao") sẽ không được tìm thấy, ngay cả khi agent làm đúng. Test `test_lookup_is_diacritic_sensitive_documented` đã ghi nhận: với tên có dấu đúng và chữ thường thì tìm thấy; bỏ dấu hoặc chỉ lấy tên cuối thì không.
- **Vì sao quan trọng:** đề tài đo xem *ngôn ngữ người dùng* (có dấu/không dấu) ảnh hưởng agent ra sao. Nếu tool từ chối tên không dấu thì chênh lệch đo được có một phần do **tool quá cứng** chứ không do agent hiểu sai: confound cơ học bất lợi cho điều kiện không dấu. Agent phải tự khôi phục dấu, trong khi người dùng thật không có cách nào biết dấu chính xác của tên trong DB.
- **Phương án:**

| | Mô tả | Công bằng | Giữ nguyên upstream | Chi phí | Nhận xét |
|---|---|---|---|---|---|
| A | Giữ nguyên | Kém: điều kiện không dấu bị phạt cơ học | Có | 0 | Kết quả "không dấu tệ hơn" không giải thích được |
| B | Tra cứu bỏ dấu, áp dụng cho cả sim và real | Tốt: cả hai điều kiện cùng tool | Không (cần vá) | Thấp: chuẩn hóa NFD + `đ`→`d` ở cả hai vế khi so khớp | **Chọn** |
| C | Lưu tên trong DB không dấu | Đảo ngược bất công: điều kiện có dấu bị phạt | Không | Trung bình (đổi cả task, gold) | Loại |

- **Phản biện phương án B:** (1) nó che mất một khó khăn *thật* của hệ thống tiếng Việt (nhiều hệ thống thật khớp chặt); (2) tên bỏ dấu có thể trùng nhau ("Bảo" và "Bào"), nhưng cùng zip nên xác suất va chạm thấp, và kiểm lại được bằng script; (3) phải vá cả hai đường chạy (web và `sim/`), nếu chỉ vá một đường thì sim và real lệch nhau, hỏng toàn bộ so sánh. Cách giảm: ghi rõ trong Limitations; thêm một phân tích exploratory đếm số lần tool trả lỗi "không tìm thấy" theo điều kiện.
- **Độ tin cậy:** phân tích cơ chế [Chắc chắn, theo test hiện có]. Mức độ ảnh hưởng thực tế lên hiệu năng [Suy đoán], cần đo ở pl2 (pilot nhỏ).

## Thiết kế cài đặt (ĐÃ LÀM 16/12: `viet_gym/name_lookup.py`, `viet_gym/tau2_vi.py`, test trong `scripts/vietnamize/`; mục 5 dưới đây vẫn cần Hưng gọi wrapper phía sim)
1. Logic bỏ dấu (NFD + `đ`→`d`, bỏ ký tự Mn) đã có ở `slug()` trong `scripts/vietnamize/vietnamize.py`. `slug` còn xóa cả khoảng trắng và ký tự không phải chữ-số, nên khi dùng cho tên nhiều từ cần một biến thể chuẩn hóa khoảng trắng; tái dùng phần bỏ dấu, không viết lại.
2. Vá tool `find_user_id_by_name_zip` bằng cách bọc ở `viet_gym/` (web) và đăng ký cùng bản vá cho đường `tau2 run` của `sim/`, **cùng một module** để hai đường không lệch.
3. Test: cập nhật `test_lookup_is_diacritic_sensitive_documented` thành "khớp cả có dấu lẫn không dấu"; kiểm lại gold 114/114 retail và 50/50 airline (tool tolerant không được làm hỏng gold).
4. Ghi vào bảng tái lập: bản vá, commit, và việc sim/real cùng dùng.
5. Việc này **không** thuộc hạng mục đã tự cài đặt hôm nay vì chạm `sim/` của Hưng; cần Hưng hoặc AI của Hưng áp bản vá phía sim (xem `docs/decisions/qd5_sim_analysis_boundary.md`).

QUYẾT ĐỊNH: Chọn phương án B (tra cứu tên bỏ dấu, dùng chung một module cho web và sim); cài đặt ở web4 kèm test gold 114/114 và 50/50, và báo Hưng áp bản vá phía `sim/`.
