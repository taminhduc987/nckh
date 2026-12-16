# QD1: Chọn agent model + judge cho SEATauBench tiếng Việt (retail + airline)

Trạng thái: **ĐÃ DUYỆT (Đức, 2026-12-16), trên giấy, chưa chi tiền.** Model cuối cùng phải qua cổng pilot ở §4. Nạp tiền theo cổng vốn nv5.
Kết quả chốt nằm ở §6. Tài liệu này chỉ phân tích: không sửa code, không gọi API thật, không dùng người tham gia.
Ngày tra cứu: 2026-12-15 (giá và giới hạn có thể đổi, phải kiểm lại trước khi nạp tiền).

## 1. Cách tôi tư duy

**Câu hỏi thật sự.** Agent là *dụng cụ đo* chung cho cả nhánh sim (RQ1) lẫn nhánh người thật. Vì vậy ta không cần
"agent tốt nhất". Ta cần một agent:
1. **Đứng yên** suốt nghiên cứu: cùng model ID, snapshot, tham số, prompt, phiên bản litellm, `TAU2_DATA_DIR`, cả ở sim lẫn real.
   Nếu model bị khai tử giữa chừng, toàn bộ so sánh sim–real gãy.
2. **Không chạm trần, không chạm sàn.** Task success nằm trong khoảng 20–80% thì chênh lệch sim–real mới đo được.
   Agent quá mạnh làm mọi điều kiện cùng đạt (ceiling), quá yếu thì cùng trượt.
3. **Gọi tool ổn định qua đúng đường `tau2` → litellm** mà SEATauBench đã pin.
4. **Đủ nhanh** để người thật không bỏ ngang (độ trễ mỗi lượt).
5. **Rẻ** là tiêu chí cuối, vì (xem §4) mọi ứng viên giá rẻ đều chỉ tốn vài chục USD.

**Giả định.**
- Token mỗi phiên lấy theo `app/pilot.py`: khoảng 150k prompt và 3k completion cho agent (đã gồm prompt tiếng Việt).
  Tôi kiểm chéo bằng chi phí mỗi task trên leaderboard τ²-airline của OpenRouter (tiếng Anh, nhân 1,44 cho tiếng Việt).
  Hai cách cho cùng bậc độ lớn. [Khá chắc, nên kiểm tra bằng pilot 2 phiên]
  Lưu ý: `analysis/configs/sim_models.yaml` (nhánh của Cường) giả định 18k input/episode. Con số đó **thấp khoảng 8 lần**,
  vì riêng system prompt + tool schema đã khoảng 6–7k token và bị gửi lại ở mỗi lần gọi agent (khoảng 15 lần/phiên).
- Người thật: 98 người × (4 task + 1 practice) = **490 phiên**. Sim RQ1: 5 user model × 20 task × 4 trial = **400 phiên**
  (nhân 2–3 nếu chạy riêng cho từng hướng dẫn có dấu/không dấu/mặc định).
- Chỉ tính phần **agent** (và judge). Chi phí user simulator phụ thuộc 5 model user, thuộc phần việc của Hưng.

**Phương án đã cân nhắc rồi loại.**
- *Giữ `gpt-4.1-mini` (mặc định hiện tại trong `render.yaml`, `settings.py`, `sim_models.yaml`)*: **loại.**
  OpenAI tắt `gpt-4.1`, `gpt-4.1-mini`, `gpt-4o-mini` trên API ngày **14/01/2027**
  ([Deprecations](https://developers.openai.com/api/docs/deprecations)). Mốc này rơi đúng giữa đợt thu dữ liệu.
- *Model free trên OpenRouter (nemotron, gemma)*: chỉ dùng để staging. Free tier bị 429, provider có thể đổi, model bị gỡ
  (qwen3-235b:free đã bị gỡ ngày 2026-12-09, xem `render.yaml`). Không đủ "đứng yên".
- *Model mạnh hạng trên (Claude Sonnet 5.5, Gemini 3.1 Pro, GPT-6 Sol)*: đắt hơn khoảng 20 lần. Mạnh hơn cũng tăng rủi ro ceiling.
  Giữ Sonnet 5.5 làm cột tham chiếu.

## 2. Bảng so sánh 4 ứng viên

| | **Claude Haiku 5.5** | **GPT-6 Luna** | **Gemini 3.6 Flash** | **DeepSeek V3.2** |
|---|---|---|---|---|
| Model ID (litellm) | `anthropic/claude-haiku-5-5` | `gpt-6-luna` | `gemini/gemini-3.6-flash` | `openrouter/deepseek/deepseek-v3.2` |
| Giá input / cache / output (USD/1M) | 0,10 / 0,01 / 0,50 (prompt ≤100k; >100k đắt gấp 5) | 0,10 / 0,01 / 0,50 | **0,75 / 0,075 / 3,75 tới 31/12/2026; từ 01/01/2027: 1,50 / 0,15 / 7,50** | 0,26–0,28 / 0,13 / 0,38–0,42 (tùy provider) |
| Nguồn giá (tra 2026-12-15) | [Anthropic pricing](https://platform.claude.com/docs/about-claude/pricing) | [OpenAI pricing](https://developers.openai.com/api/docs/pricing), [model page](https://developers.openai.com/api/docs/models/gpt-6-luna) | [Vertex AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing) | [OpenRouter](https://openrouter.ai/deepseek/deepseek-v3.2/pricing) |
| τ²-Bench airline (tiếng Anh, OpenRouter, chạy tới 20/11/2026) | 72,8% | 67,3% | 78,0% | 73,5% |
| Thời gian/task trên leaderboard đó | 86 giây | 2,0 phút | 2,4 phút | **11,2 phút** |
| Tool calling | Có. Không cho ép `tool_choice` any/tool (tau2 dùng auto). Đặt `temperature` khác mặc định thì **lỗi 400**. | Có. Nhưng qua **Chat Completions** (đường litellm dùng) chỉ gọi tool được khi `reasoning_effort="none"`. | Có | Có |
| Rate limit (bậc thấp nhất) | Start tier: 4.000 RPM, 2M ITPM, 400k OTPM; token đọc từ cache không bị tính ([nguồn](https://platform.claude.com/docs/en/api/rate-limits)) | Build: 5.000 RPM, 2M TPM | Tier 1: trang chính thức không ghi số RPM/TPM; trần chi tiêu $10 mỗi 10 phút ([nguồn](https://ai.google.dev/gemini-api/docs/rate-limits)) | Tùy provider mà OpenRouter định tuyến tới |
| litellm mà SEATauBench pin (`>=1.80.15,<1.82.7`, bản 1.82.6 ra 22/03/2026) có biết model này không? | **Không** | **Không** | **Không** (chỉ biết `gemini-3-flash-preview`) | Có |
| Rủi ro "đứng yên" | Thấp–vừa | Thấp–vừa | **Cao**: 3.5/3.6/3.7/3.8 Flash ra liên tiếp, giá tăng gấp đôi từ 01/01/2027 | **Cao**: OpenRouter đổi provider (khác quantization) → agent không còn giống hệt giữa các phiên |
| Dữ liệu người tham gia đi đâu | Anthropic (Mỹ) | OpenAI (Mỹ) | Google (Mỹ) | Provider bên thứ ba qua OpenRouter (Baidu Qianfan, DeepInfra, SiliconFlow…) |

Ghi chú về độ tin cậy:
- Giá, rate limit, ngày khai tử: [Chắc chắn] theo trang chính thức đọc ngày 2026-12-13/15.
- Điểm τ²-airline: [Khá chắc] theo OpenRouter, **tiếng Anh**, harness của OpenRouter. Tiếng Việt có thể xếp hạng khác.
- Ràng buộc tool calling của GPT-6 Luna trên Chat Completions: [Chắc chắn] theo model page. Còn việc litellm 1.82.x có tự chuyển sang Responses API hay không thì [Suy đoán], pilot phải kiểm.
- Bản litellm pin không biết 3/4 model: [Chắc chắn] (tôi đã kiểm file giá trong wheel 1.82.6). Hệ quả là `litellm.cost_per_token` trả None, nên **trần `NCKH_BUDGET_USD` và cột `agent_cost` có thể không hoạt động**, trừ khi litellm tải bảng giá mới từ mạng lúc import hoặc ta đăng ký giá bằng `litellm.register_model`. [Khá chắc, nên kiểm tra]

## 3. Chi phí ước tính (chỉ phần agent, USD)

Mỗi phiên: 150k prompt + 3k completion. "Cao" = max(prompt ×1,5 và output ×2; chi phí/task trên leaderboard ×1,44).
Cột "không cache" là cận trên. Với prompt caching (OpenAI, Gemini, DeepSeek tự bật; Anthropic phải gắn `cache_control`), chi phí giảm khoảng 55–60%.

| Model | $/phiên (không cache) | Pilot 2 phiên | Người thật 490 phiên | Sim RQ1 400 phiên | Tổng real + sim (cao) |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 0,017 | 0,03 | 8,1 (cao 12,5) | 6,6 (cao 10,2) | **≈ 23** |
| GPT-6 Luna | 0,017 | 0,03 | 8,1 (cao 12,5) | 6,6 (cao 10,2) | **≈ 23** |
| DeepSeek V3.2 | 0,040 | 0,08 | 19,7 (cao 34,6) | 16,1 (cao 28,2) | ≈ 63 |
| Gemini 3.6 Flash (giá 2027) | 0,25 | 0,49 | 121 (cao 240) | 99 (cao 196) | ≈ 436 |
| *Claude Sonnet 5.5 (tham chiếu)* | 0,33 | 0,66 | 162 (cao 250) | 132 (cao 204) | ≈ 454 |
| *GPT-5.4 mini (dự phòng tương thích litellm cũ)* | 0,126 | 0,25 | 62 | 50 | ≈ 170 |

Đặt cạnh ngân sách tổng khoảng 15,7 triệu đồng (≈ 600 USD), Haiku 5.5 / GPT-6 Luna chỉ chiếm khoảng 4%,
Gemini Flash chiếm khoảng 70%. **Judge** NL_ASSERTION: khoảng 475 lần chấm (12/20 task là retail) × khoảng 5k token,
dưới 1 USD với model rẻ và khoảng 5 USD với Sonnet 5.5. Không đáng kể.

## 4. Đề xuất

**Chính: Claude Haiku 5.5. Dự phòng: GPT-6 Luna.** Lớp dự phòng cuối, nếu cả hai không chạy được trên litellm đã pin:
GPT-5.4 mini (litellm 1.82.6 đã biết; đắt hơn 7 lần nhưng vẫn khoảng 170 USD).

Công khai xung đột lợi ích: tôi là Claude, model của Anthropic. Lý do chọn là số liệu bên ngoài:
cùng giá với GPT-6 Luna, điểm τ²-airline cao hơn 5,5 điểm phần trăm (72,8% so với 67,3%), nhanh hơn khoảng 30%
(86 giây so với 2,0 phút mỗi task). Tốc độ quan trọng với người thật đang chờ phản hồi.
Hai model này gần như hòa nhau. Vì vậy **cổng pilot dưới đây mới là bên quyết định**, không phải tôi.

**Cổng pilot (đặt tiêu chí TRƯỚC khi chạy, không có người thật, cần Đức duyệt API key + chi phí < 3 USD):**
chạy cả Haiku 5.5 và GPT-6 Luna, mỗi model 20 task × 1 trial, user sim = Qwen3-235B-A22B, `--lang-id vi`.
1. 0 lỗi tool-call hoặc schema, 0 phiên vỡ do litellm.
2. Agent chào và trả lời bằng tiếng Việt ở 20/20 phiên.
3. Tỉ lệ thành công trong khoảng 20–80% (tránh ceiling/floor). Nếu cả hai đều đạt thì chọn model có p sát 50% hơn.
4. `agent_cost` được ghi đúng (không None). Độ trễ trung vị mỗi lượt agent dưới 15 giây.

**Cấu hình phải đóng băng, ghi vào log mỗi lần chạy, giống hệt giữa sim và real:**
model ID; tham số (Haiku: không gửi `temperature`, `thinking` tắt hoặc effort cố định; Luna: `reasoning_effort="none"`);
phiên bản litellm; commit SEATauBench `312f3e6`; `TAU2_DATA_DIR`; system prompt/policy. Nên chạy sim và real trong cùng một khoảng thời gian,
để tránh model phía nhà cung cấp âm thầm thay đổi.

## 5. Rủi ro phương pháp cần lưu ý (Reviewer 2)

1. **Trùng họ model giữa agent và user simulator.** Danh sách 5 user model (Qwen, OpenAI, Anthropic, Google, DeepSeek) phủ gần hết các họ.
   Agent thuộc họ nào thì user sim cùng họ có thể "hiểu ý" agent hơn (self-preference). Đề xuất: báo cáo RQ1 cả khi có và khi bỏ user sim cùng họ với agent.
2. **Danh sách task được chọn theo độ khó của agent cũ.** `task_plan.json` lọc p_en trong khoảng 0,1–0,95 dựa trên gpt-4.1, gpt-4.1-mini, o4-mini và claude-3.7.
   Agent mới có thể làm nhiều task chạm trần. Cần tính lại độ khó bằng agent đã chọn (pilot sim) trước khi Đức duyệt task_plan.
3. **Judge `azure/gpt-4.1-mini` sắp bị tắt** (OpenAI ngày 14/01/2027; Azure ngày 14/04/2027 theo bản tin dự án). Đề xuất:
   đổi judge sang một model còn sống lâu và **khác họ với agent** (nếu agent là Haiku 5.5 thì judge là GPT-6 Luna, và ngược lại);
   chấm lại sim và real **một lần, cùng judge**; lưu nguyên văn output của judge; kiểm tra judge bằng 2 người chấm trên khoảng 50 run tiếng Việt (Cohen's κ).
4. **Config của các nhánh khác đang trỏ tới model sắp bị tắt.** `sim_models.yaml` dùng agent `gpt-4.1-mini`, user `gpt-4.1`, `claude-sonnet-4`, `gemini-2.5-flash`.
   Cần chủ thư mục (Cường/Hưng) cập nhật sau khi Đức chốt. Tôi không sửa thư mục của người khác.
5. **Đạo đức/dữ liệu (báo Quỳnh):** lời nhắn của người tham gia được gửi tới nhà cung cấp API ở Mỹ. Consent phải nêu điều này
   và chính sách lưu giữ dữ liệu của nhà cung cấp. Loại phương án định tuyến qua provider không xác định (DeepSeek qua OpenRouter).

## 6. Quyết định đã chốt (Đức duyệt 2026-12-16)

| Hạng mục | Chốt | Ghi chú |
|---|---|---|
| Agent chính | `anthropic/claude-haiku-5-5` | Không gửi `temperature` (gửi giá trị khác mặc định thì lỗi 400). Tắt thinking (`thinking: {type: "disabled"}`, chỉ hợp lệ ở effort `high` trở xuống). Cấu hình này đóng băng cho cả sim lẫn real. |
| Agent dự phòng | `gpt-6-luna` | `reasoning_effort="none"` (bắt buộc để gọi tool qua Chat Completions), không gửi `temperature`. |
| Dự phòng cuối | `gpt-5.4-mini` | Chỉ dùng nếu cả hai model trên không chạy được với litellm mà SEATauBench pin. |
| Judge NL_ASSERTION | `gpt-6-luna` (khác họ với agent Haiku) | Nếu cổng pilot đổi agent sang GPT-6 Luna thì judge đổi sang `claude-haiku-5-5`, để judge luôn khác họ với agent. Chấm sim và real **một lần, cùng judge**, lưu nguyên văn output. Kiểm judge bằng 2 người chấm trên khoảng 50 run tiếng Việt (Cohen's κ) trước khi dùng kết quả. |
| Cổng pilot | Haiku 5.5 vs GPT-6 Luna, 20 task × 1 trial, user sim Qwen3-235B-A22B, `--lang-id vi`, không người thật | Tiêu chí ở §4. Cần Đức duyệt API key và khoản chi (dưới 3 USD). Cổng này cũng kiểm judge GPT-6 Luna chạy được qua `score_runs.py` (tham số, JSON output, có ghi `cost`). |

**Kiểm litellm cho judge.** litellm 1.82.6 (bản cao nhất SEATauBench cho phép) cũng **không có** `gpt-6-luna` trong bảng giá đóng gói [Chắc chắn]. Hướng xử lý (làm ở việc cổng pilot): thử gọi được không; nếu được thì đăng ký giá bằng `litellm.register_model` để `cost` không bị None; nếu không thì nâng litellm trong môi trường của nhóm và ghi phiên bản vào log tái lập. Việc này **phải giống hệt** giữa sim và real.

**Ngân sách (agent + judge), có dòng dự phòng 20%** (tỉ giá 25.500 đồng/USD, như `sim/cost_estimator.py`):

| Kịch bản | USD | + 20% dự phòng | Triệu đồng |
|---|---|---|---|
| Haiku 5.5, sim chạy 1 điều kiện hướng dẫn (400 phiên), mức "cao" | 12,5 + 10,2 + 1 judge ≈ 24 | ≈ 29 | ≈ 0,74 |
| Haiku 5.5, sim chạy 3 điều kiện (có dấu / không dấu / mặc định, 1.200 phiên) | 12,5 + 30,6 + 2 ≈ 45 | ≈ 54 | ≈ 1,38 |
| Rơi xuống dự phòng cuối GPT-5.4 mini, 3 điều kiện | 62 + 150 + 2 ≈ 214 | ≈ 257 | ≈ 6,6 |

Mọi kịch bản đều nằm trong ngân sách khoảng 15,7 triệu đồng. Riêng kịch bản GPT-5.4 mini chiếm khoảng 40%, nên sẽ ép phần thù lao. Chưa tính user simulator (phần của Hưng).

**Credit nghiên cứu (cho nv3).** OpenAI Researcher Access Program: tới 10.000 USD credit API, hạn 12 tháng, xét vào tháng 4, 8 và 12; cần người có affiliation học thuật, nên GVHD đứng tên ([FAQ](https://help.openai.com/en/articles/10139500-researcher-access-program-faq)). Anthropic AI for Science: tới 20.000 USD credit trong 6 tháng, nhưng nghiêng về khoa học sự sống, và trang không nói rõ đề tài đánh giá NLP có hợp lệ không ([trang chương trình](https://support.claude.com/en/articles/11199177-anthropic-s-ai-for-science-program)). [Khá chắc, nên kiểm tra trước khi nộp]. Vì tổng chi API chỉ vài chục USD, credit không phải yếu tố chọn model.

QUYẾT ĐỊNH: agent = `claude-haiku-5-5` (không gửi temperature, tắt thinking; dự phòng `gpt-6-luna` với reasoning_effort=none, cuối cùng `gpt-5.4-mini`), judge = `gpt-6-luna` (luôn khác họ với agent), chốt model cuối sau cổng pilot sim tiếng Việt; cấu hình đóng băng giống hệt giữa sim và real.

## Nguồn (tra 2026-12-13 đến 2026-12-15)
- OpenAI pricing: https://developers.openai.com/api/docs/pricing
- OpenAI GPT-6 Luna: https://developers.openai.com/api/docs/models/gpt-6-luna
- OpenAI deprecations: https://developers.openai.com/api/docs/deprecations
- Anthropic pricing: https://platform.claude.com/docs/about-claude/pricing
- Anthropic rate limits: https://platform.claude.com/docs/en/api/rate-limits
- Google Vertex AI pricing: https://cloud.google.com/vertex-ai/generative-ai/pricing
- Gemini API rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- OpenRouter DeepSeek V3.2: https://openrouter.ai/deepseek/deepseek-v3.2/pricing
- OpenRouter τ²-Bench airline leaderboard: https://openrouter.ai/benchmarks/tau2-bench-airline
- OpenAI Researcher Access Program FAQ: https://help.openai.com/en/articles/10139500-researcher-access-program-faq
- Anthropic AI for Science: https://support.claude.com/en/articles/11199177-anthropic-s-ai-for-science-program
- SEATauBench pyproject (pin litellm): https://github.com/SEACrowd/SEATauBench/blob/312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9/pyproject.toml
