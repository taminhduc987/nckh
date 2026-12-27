# RQ1: chạy các họ model đóng vai user (SIM2Q, SIM2)

**Trạng thái (2026-12-27): chưa có kết quả thật nào.** Mới có script và test bằng mock. Thư mục kết quả chỉ xuất hiện sau khi Đức duyệt chi phí và chạy.

## Cách tôi tư duy

- **Cần giữ đúng:** cùng agent, judge và `TAU2_DATA_DIR` với web; một đợt chỉ dùng một provider. Runner khóa các mục này trong `run_manifest.json` (`locked`) và từ chối chạy tiếp nếu có mục nào khác.
- **Chi phí không chắc chắn nằm ở agent, không ở Qwen.** Token agent mỗi phiên có hai nguồn: qd1 và `app/pilot.py` giả định 150k; bảng của SEATauBench cho 74–120k (bảng dưới). Chỉ chạy thật mới biết, nên runner đo sau trial đầu rồi mới đi tiếp.
- **Đã loại:** ép số trial xuống trước để vừa trần. Lệch với brief (4 trial) và làm yếu pass^4, nên đây là quyết định của Đức.

## Ước tính SIM2Q: 20 task × 2 kiểu gõ × 4 trial = 160 phiên, trần 2 USD

| Kịch bản | Token agent (in/out) | Agent Haiku 5.5 | User Qwen | Judge | Tổng | So với trần 2 USD |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Thấp | 75k / 3k | 1,440 | 0,304 | 0,024 | **1,77** | Vừa đủ |
| Vừa | 120k / 3k | 2,160 | 0,304 | 0,024 | **2,49** | **Vượt** |
| Cao | 150k / 3k (user 36k / 1,5k) | 2,640 | 0,650 | 0,035 | **3,33** | **Vượt** |

USD, chưa tính prompt caching. GPT-6 Luna làm agent có cùng giá niêm yết nên cùng ước tính.

- Giá: Qwen DeepInfra FP8 0,09 / 0,55 USD/1M, kiểm lại 27/12 trên [danh sách endpoint OpenRouter](https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints): vẫn phục vụ, giá không đổi. Haiku 5.5 và Luna 0,10 / 0,50 theo qd1. [Chắc chắn]
- Token thấp và vừa: `src/seatau/analysis/cost_analysis.md` của SEATauBench, nhóm `4-translated`, chia cho 114 task retail / 50 task airline, trọng số 12:8. Đây là trung bình 5 ngôn ngữ và agent khác, không riêng tiếng Việt hay Haiku. [Khá chắc, nên kiểm bằng pl0]
- Judge: 6/20 task có NL assertion trong `reward_basis`, tức 48 lần gọi (bản ước tính trước giả định 85%). [Chắc chắn về số lần gọi]
- Bản trước ghi 3,01 USD. Giờ là 2,97 USD với cùng giả định token vì bớt judge; kết luận không đổi: có thể vượt trần.

**Runner xử lý thế nào:** chạy từng trial một (40 phiên/trial, khoảng 0,44–0,83 USD gồm cả user). Sau trial đầu nó ngoại suy; dự kiến vượt trần thì dừng và báo. Có `--allow-partial` thì chạy tiếp tới sát trần rồi dừng. Tiền judge tính riêng, `score_rq1.py` cộng vào và không chạy nếu vượt trần.

## Lệnh

```bash
# 0 USD: chỉ in ước tính
python sim/run_rq1.py --model qwen3-235b-a22b-instruct-2507

# Chạy thật: chỉ sau khi Đức duyệt; Đức tự đặt DEEPINFRA_API_KEY, ANTHROPIC_API_KEY trong terminal
TAU2_DATA_DIR=<overlay> NCKH_NAME_LOOKUP=fold python sim/run_rq1.py \
    --model qwen3-235b-a22b-instruct-2507 --agent <agent pl0 đã chốt> --yes

# Chấm: không có --yes thì chỉ in ước tính
TAU2_DATA_DIR=<overlay> python sim/score_rq1.py sim/results/rq1/qwen3-instruct-2507 --yes
```

Trước khi gọi API, runner kiểm: commit SEATauBench, overlay `vietnamize-1` seed 300 (đúng sha256), `name_lookup=fold`, provider còn sống và giá chưa đổi, litellm có thật sự gửi đủ tham số, biến môi trường key có được đặt (không đọc giá trị).

## File sinh ra

| File | Nội dung |
| --- | --- |
| `run_manifest.json` | model ID, provider, quantization, ngày, temperature, top_p, seed từng trial, commit SEATauBench, phiên bản litellm, tham số thật sự gửi, token và chi phí, trạng thái đủ/thiếu |
| `raw/<miền>__<kiểu gõ>/results.json` | kết quả gốc của tau2 |
| `cost_ledger.jsonl` | token và tiền của từng lời gọi, gồm cả phiên lỗi phải chạy lại |
| `sim_runs.jsonl`, `sim_turns.jsonl`, `manifest.json` | dữ liệu cho `analysis/` (`sim-interface-v1.1`) |
| `scores.csv` | điểm từ `app/score_runs.py`, cùng judge với người thật |

`reward` trong `sim_runs.jsonl` là null cho tới khi chấm. Reward trong `raw/` chỉ là điểm DB, **không dùng để phân tích**.

## Điều cần biết trước khi chạy

1. **litellm 1.82.6 bỏ âm thầm hai tham số** (kiểm bằng HTTP giả, 27/12): `seed` khi gọi DeepInfra và `reasoning_effort="none"` khi gọi GPT-6 Luna. qd1 yêu cầu `none` để Luna gọi được tool. Cấu hình `sim/` đã thêm `allowed_openai_params`. **Web và pl0 cũng cần sửa y như vậy nếu dùng Luna**, nếu không agent của sim và web khác nhau. [Chắc chắn về việc bị bỏ]
2. **Judge:** `score_runs.py` mặc định gửi `temperature=0.0`, còn OpenRouter không liệt kê `temperature` là tham số của GPT-6 Luna. Nhiều khả năng lỗi 400. `sim_models.yaml` đang để args rỗng; người thật phải được chấm với đúng args này. [Khá chắc, pl0 phải kiểm]
3. **Overlay trên Windows** cần quyền tạo symlink (Developer Mode) hoặc chạy trên Linux/WSL.
4. **Sổ chi không thấy hết:** lời gọi lỗi mà nhà cung cấp vẫn tính tiền thì không đếm được. Nên đặt hạn mức chi trên trang nhà cung cấp.
5. Ở temperature 0, bốn trial khác nhau chủ yếu do server không tất định, nên pass^k của sim có thể ít phân tán hơn người thật.

QUYẾT ĐỊNH đề xuất: chạy SIM2Q trial 1 trong trần 2 USD hiện có, rồi dùng số đo thật để chọn: giữ trần và chấp nhận ít trial hơn, hoặc nâng trần lên 3,5 USD để đủ 4 trial.

---

## SIM2: bốn họ model còn lại (đề xuất, chưa được duyệt chi)

**Cách tôi tư duy.** Mỗi họ phải còn phục vụ tới lúc chạy, giá thấp, tắt được hoặc giảm được thinking, và gọi thẳng nhà cung cấp gốc hoặc chốt cứng một provider. Kèm mốc Qwen là đủ 5 họ. Đã loại model mà nhà cung cấp tự chuyển sang bản khác, vì manifest sẽ ghi sai model.

Tra ngày 2026-12-27, USD/1M token:

| Họ | Model | Provider | Input / output | Tình trạng | Tham số |
| --- | --- | --- | --- | --- | --- |
| OpenAI | `gpt-6-luna` | OpenAI | 0,10 / 0,50 | Còn; không thấy lịch tắt | Không nhận temperature |
| Anthropic | `claude-haiku-5-5` | Anthropic | 0,10 / 0,50 | Còn; không ngừng trước 07/10/2027 | Không nhận temperature, seed |
| Google | `gemini-3.5-flash-lite` | Google | 0,30 / 2,50 | Còn; chưa công bố ngày tắt | Không tắt hẳn được thinking |
| DeepSeek | `DeepSeek-V4-Flash-0731` | DeepInfra FP8 | 0,06 / 0,18 | Còn | Cần `reasoning_effort: none` |

**Hai model cũ trong config đã thay:**
- `gemini-2.5-flash`: từ 01/12/2026 Google tự chuyển lời gọi sang `gemini-3.5-flash-lite`. [Chắc chắn, theo trang deprecations]
- `deepseek-v3.2`: DeepInfra chỉ còn bản FP4. Dùng bản V4 có ngày trong tên để tránh bị đổi ngầm. DeepInfra cũng có V4.1 mới hơn; chưa so sánh hai bản.

Nguồn: [Google deprecations](https://ai.google.dev/gemini-api/docs/deprecations), [Google pricing](https://ai.google.dev/gemini-api/docs/pricing), [Anthropic deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations), [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations), endpoint OpenRouter ghi ở `provider_check` của từng model, [danh sách model DeepInfra](https://api.deepinfra.com/v1/openai/models).

### Ước tính: 4 họ × 160 phiên = 640 phiên, agent Haiku 5.5

| User model | Thấp | Vừa | Cao |
| --- | ---: | ---: | ---: |
| gpt-6-luna | 1,78 | 2,50 | 3,37 |
| claude-haiku-5-5 (cùng họ với agent) | 1,78 | 2,50 | 3,37 |
| gemini-3.5-flash-lite | 2,58 | 3,30 | 5,00 |
| deepseek-v4-flash-0731 | 1,64 | 2,36 | 3,06 |
| **Tổng** | **7,79** | **10,67** | **14,81** |
| Tổng nếu bỏ họ của agent | 6,00 | 8,16 | 11,44 |

USD, gồm user + agent + judge, chưa gồm Qwen (SIM2Q). Phần lớn là tiền agent. Gemini và DeepSeek có thể cao hơn nếu sinh token thinking. In lại bằng `python sim/run_rq1.py --model sim2`.

### Sau khi chạy và chấm

`python sim/index_rq1.py` gom các đợt thành `index.json` và `scores.csv`. Nó dừng nếu các đợt khác agent, judge, overlay, litellm, seed hay tập task. `report_sets` trong `index.json` ghi sẵn hai danh sách: mọi họ, và bỏ họ của agent. RQ1 phải báo cáo cả hai, vì user sim cùng họ với agent có thể cho kết quả đẹp hơn thật. Phần thống kê do `analysis/` làm.

### Hạn chế

1. **Temperature không đồng nhất:** Luna và Haiku không nhận tham số này, nên khác biệt giữa các họ có lẫn khác biệt về lấy mẫu. Phải ghi trong paper.
2. **Luna cũng là judge**, nên user sim Luna cùng họ với judge. Judge chỉ chấm 6/20 task, và chấm lời của agent. Nếu pl0 chọn agent Luna thì judge phải đổi (qd1).
3. **Chưa gọi thử model nào.** Cần một lần gọi thử nhỏ để biết DeepInfra có tôn trọng `reasoning_effort: none` với DeepSeek không.
4. Số họ nhỏ (5), nên so sánh giữa các họ chỉ mang tính mô tả.

QUYẾT ĐỊNH đề xuất: duyệt 4 họ trên cho SIM2; chỉ đặt `approved_cap_usd` sau khi có số đo thật từ trial 1 của SIM2Q.
