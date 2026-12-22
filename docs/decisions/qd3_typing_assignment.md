# QD3: Cách gán kiểu gõ (có dấu / không dấu)

Ngày: 2026-12-16. Người soạn: Claude (theo yêu cầu của Đức). Trạng thái: đề xuất để Đức duyệt trên Bảng việc.

## Cách tôi tư duy
- **Vấn đề:** trục chính của đề tài là kiểu gõ. Nếu để người tham gia tự chọn kiểu gõ, kiểu gõ lẫn với tuổi, nơi sống, thiết bị, thói quen. Mọi chênh lệch hiệu năng sẽ không quy được cho kiểu gõ (confound).
- **Phương án:**
  1. *Tự nhiên (natural):* ai gõ sao ghi vậy. Dễ, nhưng confound với đặc điểm người. Loại làm thiết kế chính.
  2. *Gán giữa-chủ-thể (between):* mỗi người một kiểu. Cần nhiều người hơn, vì mất lợi thế so sánh cùng người.
  3. *Gán trong-chủ-thể (within, `assigned`):* mỗi người làm cả hai điều kiện, thứ tự ABBA/BAAB. Mỗi người tự làm đối chứng của mình. **Chọn.**
- **Kiểm chứng đã chạy** (`scripts/design/qd3_balance_power.py`, seed cố định, không gọi API): với 20 task và 4 task/người, mỗi người nhận đúng 2 task có dấu và 2 task không dấu ở N = 40, 60, 80, 98, 100; cả 20 task đều xuất hiện ở cả hai điều kiện; lệch tối đa của một task là 0 (và 1 ở N=98); cân bằng vị trí chính xác. [Chắc chắn, đã chạy]
- **Phát hiện phản trực giác:** "≥40 người mỗi nhóm" không đủ power cho hiệu ứng kiểu gõ trong thiết kế within. Mô phỏng Monte Carlo (1.500 lần lặp, kiểm định t ghép cặp ở mức người, alpha 0,05, chưa hiệu chỉnh Holm):

| N người | OR 1,5 | OR 2,0 | OR 2,5 |
|---|---|---|---|
| 40 | 0,14 | 0,38 | 0,59 |
| 60 | 0,19 | 0,49 | 0,78 |
| 80 | 0,28 | 0,70 | 0,87 |
| 98 | 0,31 | 0,76 | 0,94 |

Giả định (đều là tôi đặt, **chưa có dữ liệu**): xác suất thành công nền 0,6; độ lệch chuẩn giữa người 0,8 và giữa task 1,0 (thang logit). Nếu pilot cho phương sai khác, phải chạy lại script. [Suy đoán về tham số, Chắc chắn về cách tính]
- **Phản biện:** within-subject có rủi ro *carry-over* (làm xong task có dấu rồi người ta nhớ cách làm) và người nhận ra mục đích. Giảm bằng ABBA/BAAB, task khác nhau, và đưa vị trí + điều kiện trước vào mô hình. Thêm nữa: ép gõ không dấu có thể không phản ánh người vốn quen gõ có dấu; đây là hạn chế phải ghi trong Limitations, và `habit` trong khảo sát dùng làm moderator.

## Bảng trade-off: trong-chủ-thể (within) so với giữa-chủ-thể (between)
Power mô phỏng bằng `scripts/design/qd3_balance_power.py` (seed 300, 1.500 lần lặp, cùng giả định ở trên, chưa Holm). OR 2,0 ở N = 98: within 0,76, between 0,63; OR 2,5: 0,94 so với 0,83. [Chắc chắn về cách tính, Suy đoán về tham số]

| Tiêu chí | Within (`assigned`, ABBA/BAAB) | Between (mỗi người một kiểu) |
|---|---|---|
| Power N=98, OR 2,0 / 2,5 | 0,76 / 0,94 | 0,63 / 0,83 |
| Power N=80, OR 2,0 / 2,5 | 0,70 / 0,87 | 0,54 / 0,74 |
| Confound với đặc điểm người | Thấp (mỗi người là đối chứng của chính mình) | Cao hơn, chỉ ngẫu nhiên hóa mới cân bằng |
| Carry-over, người đoán ra mục đích | Có; giảm bằng ABBA/BAAB, task khác nhau | Không |
| Ép gõ không dấu với người quen gõ có dấu | Mọi người đều bị ép một nửa số phiên | Chỉ nhóm không dấu bị ép |
| Thời gian mỗi người, chi phí thù lao | Như nhau (4 task) | Như nhau |
| Phân tích | GLMM chéo (người, task ngẫu nhiên) | GLMM, hiệu ứng giữa người |
| Kết luận | **Chọn** | Loại làm thiết kế chính |

## Thiết kế chốt
1. Giữ `NCKH_TYPING_MODE=assigned` (ABBA/BAAB, gán theo task) làm thiết kế **confirmatory**.
2. Kiểu gõ tự nhiên chỉ là **exploratory**: so sánh `habit` (khảo sát) với kiểu gõ được gán.
3. Kiểm tra thao tác bắt buộc đăng ký trước: `followed_typing` và `diacritic_ratio` (đã có trong export). Quy tắc loại phiên không tuân thủ phải ghi trong tiền đăng ký **trước** khi thu dữ liệu.
4. Phân tích: GLMM chéo (random intercept theo người và theo task), hiệu ứng cố định gồm kiểu gõ, vị trí, điều kiện trước, miền; giữ `habit` làm moderator. Hiệu chỉnh Holm cho họ kiểm định confirmatory.
5. **Cỡ mẫu:** đặt mục tiêu N ≥ 80, tốt nhất 98 để có power khoảng 0,70 đến 0,76 cho OR≈2. Con số "40 mỗi nhóm" trong đề cương chỉ đúng với thiết kế between; với within thì cần đọc lại là "80 đến 98 người, mỗi người cả hai điều kiện". Nếu chỉ kiếm được 40 người, claim phải hạ xuống "khám phá, không đủ power".
6. Chạy lại script cân bằng mỗi khi đổi số task, số task/người, hoặc N không phải bội của 10.

## Ảnh hưởng tới việc khác
- nv1: N=80 và N=98 là hai kịch bản chi phí.
- web4/QD4: kết quả tra tên (QD4) phải được quyết trước khi thu, vì nó làm lệch điều kiện không dấu.
- Tiền đăng ký (prereg): dùng mục 3 và 4 làm nội dung.

QUYẾT ĐỊNH: Giữ gán kiểu gõ trong-chủ-thể (`assigned`, ABBA/BAAB) làm thiết kế chính; kiểu gõ tự nhiên chỉ để exploratory; mục tiêu N ≥ 80 (tốt nhất 98), không phải "40 mỗi nhóm"; phân tích bằng GLMM chéo với Holm cho họ confirmatory.
