# RQ6: simulator cải tiến (SIM3)

**Trạng thái (2026-12-27): chưa có kết quả.** Mới có code và test trên dữ liệu giả. Phần còn lại chờ hội thoại người thật và kết quả PT2.

## Cách tôi tư duy

- **Rủi ro lớn nhất là rò dữ liệu test.** Nếu PT2 đo sai lệch trên toàn bộ người thật rồi ta sửa simulator theo đó, tập test đã bị nhìn thấy dù code tách đúng. Vì vậy phải **chia người trước khi chạy PT2**, và chỉ dùng sai lệch đo trên train để chọn cách sửa.
- **So sánh công bằng:** bản gốc và bản cải tiến dùng cùng model, agent, judge, overlay, và được so với cùng những người thật.
- **Đã loại "mô phỏng lỗi gõ":** chưa có cách đo lỗi gõ từ chữ đã gửi, nên có sửa cũng không biết tốt lên không. Web có `n_deletes`, nhưng sim không có số tương ứng.

## Ba cải tiến

| Arm | Nội dung | Học từ train? |
| --- | --- | --- |
| `len` | Đưa phân bố độ dài lượt của người thật vào prompt, riêng từng kiểu gõ | Có |
| `style` | 3 ví dụ cách nhắn của người thật, cùng kiểu gõ, khác task đang chạy | Có |
| `persona` | Hồ sơ thận trọng, không khai trước thông tin | Không, đặt trước |
| `all` | Gộp cả ba | Có |

## Quy trình

1. Khóa dữ liệu người thật, rồi `split` (theo người, phân tầng theo vùng). File chia không ghi đè được.
2. `fit`: học từ train. Code không mở file hội thoại của người test.
3. **Người** đọc `fewshot_pool.jsonl`, sạch PII thì chạy `confirm-pii`.
4. Đức duyệt trần, chạy thử từng arm: `python sim/run_rq1.py --model qwen3-235b-a22b-instruct-2507 --agent <agent> --rq6-arm len --rq6-fit <dir> --trials 1 --yes`.
5. `train-gap` cho từng arm, chọn một arm, `freeze`.
6. Chạy arm đó đủ 4 trial, chấm, rồi `test-gap`.

Lệnh đầy đủ: `python -m sim.improved --help`. Trừ bước 4, 6 và lúc chấm, không bước nào gọi API.

**Chốt chặn trong code:** test chỉ mở khi cấu hình đã đóng băng, và chỉ cho một cấu hình (`test_access.jsonl` ghi lại mỗi lần mở). Có người train rút lui thì phải fit lại. Dữ liệu giả không chạy thật được. Các chốt này ngăn nhầm lẫn, không ngăn được người cố tình xóa file.

## Phép đo

- Mỗi phiên người thật so với trung bình các trial sim cùng task và kiểu gõ. `gap` = trị tuyệt đối của chênh lệch trung bình. Thu hẹp = gap gốc − gap cải tiến.
- CI 95%: bootstrap 2.000 lần, rút lại theo người và theo trial. Chỉ kết luận "thu hẹp" khi cận dưới > 0. Dưới 10 người thì không kết luận.
- Chỉ số: số từ mỗi lượt, độ biến thiên độ dài (VerbCV), số lượt, tỉ lệ dấu, tỉ lệ lượt có từ lịch sự (đếm thô), tỉ lệ hoàn thành task (chỉ khi cùng judge).

**Kiểm trên dữ liệu giả** (không phải kết quả nghiên cứu): cài sẵn mức thu hẹp khoảng 7 từ/lượt thì đo lại được trong sai số 1 từ. Khi hai bản sim giống hệt nhau, với 20 người, 17/200 lần (8,5%) vẫn báo có khác biệt, cao hơn mức 5% danh nghĩa. CI hơi hẹp khi ít người.

## Ước tính chi phí (user Qwen, agent Haiku 5.5, USD)

| Bước | Phiên | Thấp | Vừa | Cao |
| --- | ---: | ---: | ---: | ---: |
| Thử 4 arm × 1 trial | 160 | 1,77 | 2,49 | 3,33 |
| Arm được chọn, thêm 3 trial | 120 | 1,33 | 1,87 | 2,50 |
| **Tổng** | 280 | **3,10** | **4,36** | **5,82** |

Dùng lại kết quả SIM2Q làm bản gốc, với điều kiện litellm và agent không đổi. Prompt có ví dụ dài hơn nên có thể cao hơn chút. `rq6.approved_cap_usd` đang để trống, runner từ chối chạy thật.

## Hạn chế

1. **Chưa đo được bỏ cuộc và sửa lỗi**, dù đề bài SIM3 có nhắc. "Bỏ cuộc" của người (rời trang, hết giờ) chưa có định nghĩa tương ứng ở sim. Cần thống nhất với Cường.
2. `train-gap` ưu ái arm `style`, vì prompt chứa lời của chính những người đang so. Chọn arm phải tính tới điều này; `test-gap` không bị.
3. Chênh lệch trái dấu giữa các task có thể triệt tiêu nhau trong trung bình.
4. Nhiều chỉ số cùng lúc: phải chọn một chỉ số chính trong pre-registration (PT1); các chỉ số khác là exploratory.
5. Kết luận chỉ đúng cho 20 task này và một user model.

## Cần từ người khác

- **Quỳnh:** arm `style` gửi lời người tham gia tới nhà cung cấp user sim (DeepInfra). Phiếu consent v1.0 mới nói gửi tin nhắn để agent trả lời và để chấm điểm. Cần xác nhận hoặc bổ sung trước khi thu; nếu không thì bỏ `style` và `all`.
- **Cường:** đưa việc chia train/test và chỉ số chính vào pre-registration; PT2 báo sai lệch dùng cho RQ6 trên riêng train.
- **Đức:** duyệt trần chi phí; người kiểm PII.

QUYẾT ĐỊNH đề xuất: chia người 50/50 ngay sau khi khóa dữ liệu và trước PT2; RQ6 dùng một chỉ số chính ghi trong PT1.
