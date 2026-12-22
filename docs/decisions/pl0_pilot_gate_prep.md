# PL0: Chuẩn bị cổng pilot agent (chưa chạy, chưa gọi API)

Ngày: 2026-12-16. Soạn: Claude (theo yêu cầu của Đức). Trạng thái: đã kiểm phần không tốn tiền; **bước chạy thật cần API key và Đức duyệt khoản chi**.

## Đã kiểm hôm nay (không tốn tiền)
Tải wheel `litellm==1.82.6` (bản cao nhất SEATauBench cho phép) và đọc bảng giá đóng gói [Chắc chắn, đã đọc file]:
| Model | Có trong bảng giá litellm 1.82.6? | Hệ quả |
|---|---|---|
| `claude-haiku-5-5` | **Không** | `cost_per_token` trả None → phải `litellm.register_model` (giá 0,10 / 0,50 USD/1M) |
| `gpt-6-luna` | **Không** | Như trên (giá 0,10 / 0,50, cache 0,01) |
| `gpt-5.4-mini` | Có (0,75 / 4,50 USD/1M, cache 0,075) | Dự phòng cuối chạy không cần vá |
| `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507` | Có, nhưng giá ghi 0,09 / 0,60; giá thật tra ngày 15/12 là 0,09 / 0,55 | Lệch nhỏ (khoảng 9% ở output); nên `register_model` giá thật để log tái lập đúng |

Việc **gọi được hay không** (tham số Haiku 5.5 không nhận `temperature`, thinking tắt, tool calling của từng model qua litellm cũ) chỉ biết được khi gọi thật. [Chưa kiểm]

**Bổ sung 16/12 (kiểm lại bằng chạy thật, `scripts/pilot/pl0_prepare.py`):** bảng giá *đóng gói* đúng là thiếu hai model đó, nhưng litellm mặc định *tải* bảng giá mới từ GitHub khi import, và bản tải về đã có `claude-haiku-5-5` và `gpt-6-luna` với đúng 0,10 / 0,50 USD/1M, hỗ trợ function calling. `register_model` vì vậy chỉ là lớp bảo hiểm khi mất mạng (đặt `LITELLM_LOCAL_MODEL_COST_MAP=True` để thấy cảnh đó); script đã thử cả hai trường hợp, chi phí tính ra khớp. Lưu ý: vượt 272k token mỗi lời gọi thì GPT-6 Luna tính giá bậc cao hơn (không xảy ra với phiên của ta). Việc gọi được thật vẫn [Chưa kiểm].

## Ước tính chi phí cổng pilot (công thức của qd1, mức "cao", không cache)
- 20 task × 1 trial × 2 model agent (Haiku 5.5, GPT-6 Luna): mỗi phiên agent khoảng 0,0255 USD → khoảng 0,51 USD/model.
- User sim Qwen (DeepInfra): khoảng 0,0019 USD/phiên → khoảng 0,04 USD/model.
- Judge GPT-6 Luna cho phần NL_ASSERTION: khoảng 0,1 USD.
- **Tổng khoảng 1,2 USD**, dưới trần 3 USD của pl0.
- Nếu thêm nhánh thứ ba GPT-5.4 mini (20 × 0,126 ≈ 2,5 USD) thì tổng khoảng 3,8 USD, **vượt trần 3 USD**; chỉ thêm nếu Đức nâng trần.
Đây là ước tính, không phải số đo. [Khá chắc]

## Việc làm khi Đức cung cấp key (không gửi key vào chat/repo)
1. `register_model` cho Haiku 5.5, GPT-6 Luna, Qwen (giá thật, ghi nguồn + ngày).
2. Gọi thử 1 phiên mỗi model (vài cent) để xem lỗi tham số.
3. Chạy 20 task × 1 trial theo tiêu chí đặt trước ở `qd1_agent_model.md` §4, user = Qwen qua DeepInfra, provider chốt cứng.
4. Ghi log tái lập (model ID, ngày, temperature, seed, commit SEATauBench, chi phí).
5. Chỉ sau đó mới đổi `NCKH_AGENT_LLM`/`NCKH_JUDGE_LLM` trong `render.yaml` và config `sim/`, `analysis/`.

QUYẾT ĐỊNH đề xuất: Giữ trần pl0 3 USD với 2 nhánh (Haiku 5.5, GPT-6 Luna), ước tính khoảng 1,2 USD; thêm nhánh GPT-5.4 mini chỉ khi Đức nâng trần lên khoảng 4 USD.
