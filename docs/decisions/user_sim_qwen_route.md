# Đề xuất: đường gọi user simulator mốc Qwen3-235B (RQ1, pl0)

Trạng thái: **ĐÃ DUYỆT (Đức, 2026-12-16), gồm cả việc chạy sớm phần Qwen (sim2q, trần 2 USD).** Tài liệu chỉ phân tích: không sửa code, không gọi API thật, không dùng người tham gia.
Ngày tra: 2026-12-16. Mọi trang đều đọc trực tiếp bằng trình duyệt hôm nay, không dùng bản cache. Giá và lịch gỡ model có thể đổi: kiểm lại trước khi nạp tiền.

## 1. Cách tôi tư duy

**Câu hỏi thật sự.** RQ1 cần Qwen3 "đúng như SEATauBench dùng", để số sim của ta nối được với số SEATauBench đã công bố.
Vì vậy trước khi tìm chỗ gọi, phải hỏi: **SEATauBench thật ra dùng checkpoint nào?** Thông báo "Qwen3-235B-A22B bị gỡ"
chỉ quan trọng nếu SEATauBench dùng đúng checkpoint đó.

**Phát hiện chính (đổi hẳn bài toán).** SEATauBench **không dùng** bản gốc `Qwen3-235B-A22B` (hybrid thinking, 04/2025).
Họ dùng **`Qwen3-235B-A22B-Instruct-2507`**: checkpoint 07/2025, chỉ có chế độ non-thinking. [Chắc chắn]
Bằng chứng, ở commit `312f3e6`:
- `src/tau2/config.py`: `DEFAULT_LLM_USER = "openrouter/qwen/qwen3-235b-a22b-2507"` (slug OpenRouter của Instruct-2507).
- Paper (`SEATauBench_v1.pdf`) §4: user LLM là "Qwen3-235B-A22B-Inst", chú thích trỏ tới HF `Qwen/Qwen3-235B-A22B-Instruct-2507`. Bảng 7: temperature 0.0, top_p 1.0, không đặt max tokens. Phụ lục D: họ tự host Instruct-2507 trên 8×A100 40GB.
- `src/seatau/analysis/cost_analysis.md`: user simulator là `vertex_ai/qwen/qwen3-235b-a22b-instruct-2507-maas`, `{"temperature": 0.0}`.
- `data/seatau/experiments.csv`: **ở đúng setting của ta (L2 Domain, `vi`, retail + airline), user simulator là `Qwen3-235B-A22B-Instruct-2507-FP8` tự host.** Các setting khác lẫn nhiều đường gọi: Vertex MaaS, Together `-tput`, OpenRouter.

Nên việc bản gốc bị gỡ (Alibaba 10/10/2026, OpenRouter không còn provider) **không ảnh hưởng tới đề tài**.
Câu hỏi đúng là: **Instruct-2507 bản FP8 còn gọi được ở đâu, và giữ được tới khi xong sim không?**

**Giả định.**
- Token user simulator mỗi phiên: tính từ `cost_analysis.md`. Retail khoảng 8,0k input và 0,39k output (51,3M / 6.384 phiên trial-0), airline khoảng 7,0k và 0,37k. Nhân 1,44 cho tiếng Việt thì được khoảng 11,5k và 0,55k. Để dự phòng, tôi dùng **15k input và 1k output** mỗi phiên. [Khá chắc, nên kiểm bằng pl0]
- Khối lượng có Qwen làm user: pl0 = 2 agent × 20 task × 1 trial = **40 phiên**. Phần Qwen của RQ1 (sim2) = 20 task × 4 trial × 2 kiểu gõ = **160 phiên**. Kiểm tra đường gọi (§5, tùy chọn) = 164 phiên. Cộng thêm 30% cho chạy lại.

**Phương án đã cân nhắc.**
1. *Đổi sang Qwen3.7-Plus hay Qwen đời mới:* **loại.** Không còn là simulator SEATauBench dùng, nên mất mốc của RQ1.
2. *Dùng bản gốc Qwen3-235B-A22B (tự host):* **loại.** Checkpoint này SEATauBench không dùng làm user, nên chọn nó là *lệch* khỏi mốc.
3. *Gọi Instruct-2507 qua API còn sống:* **chọn làm hướng chính** (§3). Rẻ, nhanh, cùng checkpoint, cùng độ chính xác FP8.
4. *Tự host Instruct-2507-FP8 bằng vLLM:* **giữ làm phương án cuối** (§4). Luôn làm được nhờ trọng số Apache-2.0, nhưng đắt hơn API khoảng 50–100 lần và tốn công vận hành.

## 2. Ai còn phục vụ Instruct-2507 (tra 2026-12-16)

| Đường gọi | Tình trạng | Giá USD/1M (in / out) | Tool calling | Giới hạn | Nguồn |
| --- | --- | --- | --- | --- | --- |
| **DeepInfra** (trực tiếp, hoặc qua OpenRouter) | **Còn**, FP8, ctx 262k, zero retention | 0,09 / 0,55 (chuẩn); Flex 0,072 / 0,44; Priority 0,135 / 0,825 | Có (`tools`, `tool_choice` auto/none) | 200 request đồng thời mỗi model | [DeepInfra model](https://deepinfra.com/Qwen/Qwen3-235B-A22B-Instruct-2507), [rate limits](https://docs.deepinfra.com/account/rate-limits), [OpenRouter endpoints](https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints) |
| **Parasail** (qua OpenRouter) | **Còn**, FP8, ctx 131k | 0,14 / 0,80 (cache 0,05) | Có | Không ghi | [OpenRouter endpoints](https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints) |
| **Amazon Bedrock** `qwen.qwen3-235b-a22b-2507-v1:0` | Có trong danh sách model hỗ trợ; không nằm trong bảng Legacy/EOL | Chưa kiểm giá hiện tại (litellm 1.82.6 ghi 0,22 / 0,88) | Có (theo litellm) | Theo quota AWS | [Supported models](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html), [Lifecycle (Legacy)](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle-legacy.html) |
| Google Vertex MaaS `qwen3-235b-a22b-instruct-2507-maas` (đường SEATauBench dùng) | **Đã gỡ** 21/10/2026 | | | | [Open model deprecations](https://docs.cloud.google.com/gemini/platform/models/deprecations/open-models) |
| Together `Qwen3-235B-A22B-Instruct-2507-tput` | **Gỡ serverless** 10/07/2026; vẫn có thể thuê dedicated endpoint | Theo giờ GPU | | | [Together deprecations](https://docs.together.ai/docs/deprecations) |
| Alibaba Model Studio `qwen3-235b-a22b-instruct-2507` | **Đã gỡ** 10/10/2026 (cùng đợt với bản gốc) | | | | [Model Studio offline list](https://www.alibabacloud.com/help/en/model-studio/model-depreciation) |
| OpenRouter, bản gốc `qwen/qwen3-235b-a22b` | Còn slug nhưng `endpoints: []` | | | | [OpenRouter endpoints](https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b/endpoints) |

Nhận xét [Chắc chắn, từ bảng trên]: trong 7 tháng qua, **3/4 đường gọi SEATauBench dùng đã chết** (Together 07/2026, Alibaba và Vertex 10/2026).
DeepInfra là nơi cuối có giá rẻ. Rủi ro lớn nhất vì vậy không nằm ở giá. Nó nằm ở chỗ **model có thể bị gỡ trước khi ta chạy xong sim.**

## 3. Hướng chính: DeepInfra, chốt cứng provider, chạy sớm

**Cấu hình đề xuất** (ghi vào `run_manifest.json` mỗi lần chạy):
- Model: `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507` (litellm 1.82.6 mà SEATauBench pin đã biết model này, có giá và cờ `supports_function_calling`). [Chắc chắn, đã đọc bảng giá trong wheel litellm 1.82.6]
- Tham số: `{"temperature": 0.0, "top_p": 1.0}`, giống bảng 7 của SEATauBench. Thêm `seed` nếu đường `tau2` cho truyền xuống (DeepInfra nhận `seed`). Không đặt `max_tokens`.
- Tầng: **chuẩn**, không dùng Flex. Flex rẻ hơn 20% nhưng có thể bị xếp hàng/từ chối khi tải cao, gây timeout giữa phiên. [Suy đoán từ tên tầng; tài liệu Flex chưa đọc]
- Đường tương đương nếu muốn dùng chung key OpenRouter đang có: `openrouter/qwen/qwen3-235b-a22b-2507` **kèm chốt provider** `{"provider": {"order": ["deepinfra/fp8"], "allow_fallbacks": false}}`. Không chốt thì OpenRouter có thể chuyển sang Parasail giữa chừng, và hai server khác nhau sẽ cho output khác nhau. Cần kiểm ở pl0 xem `tau2` có chuyển `extra_body`/`provider` xuống litellm không. [Khá chắc, nên kiểm tra]
- **Đăng ký lại giá** bằng `litellm.register_model`. Bảng giá litellm 1.82.6 ghi slug OpenRouter là 0,071 / 0,10, nhưng giá thật hôm nay là 0,09 / 0,55. Nếu không sửa, cost tracking và `NCKH_BUDGET_USD` báo output **thấp khoảng 5,5 lần**. [Chắc chắn]

**Chi phí** (DeepInfra tầng chuẩn; 15k input + 1k output ≈ **0,0019 USD/phiên**):

| Đợt | Phiên | User sim | Ghi chú |
| --- | ---: | ---: | --- |
| pl0 (cổng pilot agent) | 40 | 0,08 USD | Agent tính riêng trong ngân sách pl0 (trần 3 USD) |
| sim2, phần Qwen | 160 | 0,30 USD | |
| Chạy lại +30% | 60 | 0,11 USD | |
| **Cộng** | 260 | **khoảng 0,5 USD** | Dù token gấp 5 lần dự kiến cũng chỉ khoảng 2,5 USD |

**Vì sao chọn hướng này:**
- **Cùng checkpoint** (Instruct-2507) và **cùng độ chính xác** (FP8) với user simulator SEATauBench dùng ở setting L2 Domain `vi`. [Chắc chắn]
- Chi phí gần như bằng 0 so với ngân sách 15,7 triệu đồng, nên phần Qwen không bị cổng vốn chặn về mặt tiền.
- Có tool calling và context 262k (phiên dài nhất vẫn dư).

## 4. Phương án dự phòng, theo thứ tự

| Thứ tự | Phương án | Khi nào dùng | Chi phí phần Qwen | Ảnh hưởng validity |
| --- | --- | --- | --- | --- |
| B | Parasail qua OpenRouter (chốt `parasail/fp8`) | DeepInfra gỡ model hoặc lỗi kéo dài | khoảng 0,8 USD | Cùng checkpoint FP8, khác server. Phải chạy **toàn bộ** phần Qwen trên một provider, không trộn |
| C | Amazon Bedrock `qwen.qwen3-235b-a22b-2507-v1:0` | Cả hai provider trên đều mất | khoảng 1–2 USD (giá cần kiểm) | Cùng checkpoint, chưa rõ độ chính xác. Cần tài khoản AWS + quota |
| D | **Tự host** `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8` bằng vLLM | Không còn API nào | **khoảng 100–150 USD** mỗi đợt chạy | Giống cách SEATauBench tự host nhất. Tốn công vận hành, phải đặt sau cổng vốn |

**Ước tính tự host (phương án D)** [Suy đoán về thời gian, giá GPU đã kiểm]:
- Bộ nhớ: trọng số FP8 khoảng 235 GB, cộng KV cache. Cấu hình hợp lý là **4×H200 141GB** (564 GB). RunPod: 5,29 USD/GPU/giờ, tức **21,16 USD/giờ** ([RunPod pricing](https://www.runpod.io/pricing), cập nhật 11/12/2026). Phương án rẻ hơn: 8×A100 80GB = 8 × 2,19 = 17,52 USD/giờ. A100 không có FP8 gốc, vLLM phải chạy FP8 dạng weight-only nên chậm hơn. [Khá chắc, nên kiểm tra]
- Thời gian một đợt: tải trọng số và nạp model khoảng 1 giờ. 260 phiên với 20 phiên song song: nút thắt là độ trễ của **agent API**, không phải GPU, nên mất khoảng 2–3 giờ. Cộng thêm khoảng 1–2 giờ dò lỗi, tổng **4–6 giờ ≈ 85–130 USD**, chưa kể ổ lưu (khoảng 300 GB × 0,10 USD/tháng).
- Mỗi đợt (pl0, sim2, RQ6) phải dựng lại một lần. Vì vậy D đắt hơn hướng chính khoảng **200 lần**, và có rủi ro kỹ thuật (vLLM tool parser, OOM).

## 5. Ảnh hưởng tới validity và tới số SEATauBench công bố

1. **So sánh trực tiếp với số công bố là không hợp lệ dù đường gọi y hệt**, vì ta khác ở: tập 20 task con, overlay Việt hóa tên (`TAU2_DATA_DIR`), agent khác (Haiku 5.5/GPT-6 Luna, không phải GPT-5-mini), judge khác (GPT-6 Luna, không phải GPT-4.1). Paper phải nói rõ: Qwen3-Instruct-2507 là *mốc simulator*, không phải để tái lập con số. [Chắc chắn]
2. **Kiểm tra đường gọi (tùy chọn, exploratory, khoảng 1–3 USD):** chạy đúng cấu hình SEATauBench có Qwen trong vai cả agent lẫn user: `tau2 run --lang-id vi`, L2 Domain, **không overlay**, toàn bộ 114 retail + 50 airline × 1 trial, qua DeepInfra. So pass^1 với số công bố: retail 0,289, airline 0,487 (`experiments.csv`, 3 trial). Với n = 114 thì SE khoảng 0,04 (retail); với n = 50 thì khoảng 0,07 (airline). Chỉ phát hiện được lệch lớn hơn khoảng 0,1, nên đây là **kiểm tra thô**, không phải kiểm định tương đương. Lợi ích kèm theo: kiểm luôn tool calling của Qwen qua DeepInfra, và kiểm parity harness của ta. Token agent Qwen theo `cost_analysis.md` khoảng 19–27k input mỗi phiên.
3. **Không tất định ngay cả ở temperature 0:** MoE chạy batch trên server dùng chung vẫn cho output khác nhau giữa các lần gọi. Đó là lý do có 4 trial và báo pass^k. Ghi rõ điều này trong Limitations. [Chắc chắn về hiện tượng; mức độ chưa đo]
4. **Không trộn provider trong một điều kiện.** Nếu phải chuyển sang B, C hoặc D giữa chừng, chạy lại toàn bộ phần Qwen trên đường mới, hoặc báo cáo tách riêng.
5. **Ghi chép:** model ID chính xác (`Qwen3-235B-A22B-Instruct-2507`), provider, quantization `fp8`, tầng, ngày, tham số, seed, commit SEATauBench, phiên bản litellm, chi phí.

## 6. Thay đổi trên Bảng việc (đã áp dụng 2026-12-16)

- **Sửa tên mốc ở mọi nơi**: "Qwen3-235B-A22B" → "**Qwen3-235B-A22B-Instruct-2507** (FP8, DeepInfra)" trong pl0, sim2, nv1, `CONTEXT.md` và khối Bối cảnh đề tài. (PR này đã sửa `CLAUDE.md` §1.)
- **pl0**: thêm bước 0, tức là xác nhận gọi được `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507` có tool calling và chuyển được tham số qua `tau2`, rồi đăng ký giá thật bằng `litellm.register_model`. Thêm dòng chi phí user sim (khoảng 0,1 USD) vào trần 3 USD.
- **sim2q (việc mới, Hưng)**: phần Qwen của RQ1, chạy **ngay khi** qd2, web4, sim1 và pl0 xong, **không chờ cổng vốn nv5** (trần 2 USD), để giảm rủi ro model bị gỡ. **sim2** giờ chỉ còn các họ model user khác và phụ thuộc sim2q; vẫn theo cổng vốn. Đây là ngoại lệ thứ ba trước cổng vốn (Đức duyệt 16/12), đã ghi vào quy tắc 7 của Bối cảnh đề tài.
- **Việc mới (tùy chọn)**: "Kiểm tra đường gọi Qwen so với số SEATauBench" (§5.2), khoảng 1–3 USD, exploratory.
- **Theo dõi**: mỗi lần trước khi chạy, kiểm `https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints` xem DeepInfra còn không. Nếu DeepInfra báo gỡ, chạy hết phần Qwen còn lại ngay.
- **nv1**: dòng "API sim, Qwen" khoảng 0,5–2,5 USD. Dòng dự phòng tự host khoảng 100–150 USD, chỉ chi khi không còn API.

## 7. Điều tôi chưa kiểm

- Tài liệu tầng Flex/Priority của DeepInfra (cam kết hàng đợi, timeout). Lịch gỡ model của DeepInfra: tôi không tìm thấy trang deprecations công khai.
- Giá Bedrock hiện tại và độ chính xác Bedrock dùng.
- Đường `tau2` có chuyển `extra_body`/`provider`/`seed` xuống litellm không (kiểm ở pl0, không tốn tiền nếu dùng `mock_response`).
- Chênh lệch token agent: `app/pilot.py` đo khoảng 150k prompt/phiên, còn `cost_analysis.md` của SEATauBench cho agent Qwen chỉ khoảng 19–27k/phiên. Có thể do cách cộng usage khác nhau. Nên đối chiếu ở pl0, vì con số này quyết định ngân sách agent của qd1. [Suy đoán]

QUYẾT ĐỊNH (Đức duyệt 2026-12-16): User simulator mốc RQ1 là `Qwen3-235B-A22B-Instruct-2507` (không phải bản gốc), FP8, gọi qua DeepInfra tầng chuẩn với provider chốt cứng, temperature 0.0, top_p 1.0. Dự phòng theo thứ tự Parasail → Bedrock → tự host vLLM 4×H200 (chỉ khi không còn API, sau cổng vốn). Phần Qwen của sim2 chạy sớm ngay sau pl0, trần 2 USD.
