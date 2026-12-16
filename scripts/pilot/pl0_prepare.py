#!/usr/bin/env python3
"""PL0: chuẩn bị cổng pilot agent. KHÔNG gọi API, KHÔNG cần key. Chạy từ venv SEATauBench:

    python scripts/pilot/pl0_prepare.py

LƯU Ý (kiểm 16/12): bảng giá ĐÓNG GÓI trong litellm 1.82.6 chưa có Haiku 5.5 / GPT-6 Luna, nhưng litellm mặc định TẢI bảng giá mới
từ GitHub lúc import, và bản tải về đã có hai model này với đúng giá 0,10 / 0,50. Nên `register()` chỉ là lớp bảo hiểm khi mất mạng
hoặc đặt LITELLM_LOCAL_MODEL_COST_MAP=True; hãy gọi nó luôn để log chi phí tái lập được, độc lập với bảng tải về.

In: phiên bản litellm, model nào đã có giá trong bảng litellm, và giá sẽ `register_model` (nguồn: docs/decisions/qd1_agent_model.md,
docs/decisions/user_sim_qwen_route.md, tra 13-16/12/2026; PHẢI kiểm lại trước khi nạp tiền). Dùng `register()` ở đầu script chạy thật.
Kiểm gọi được hay không (tham số Haiku 5.5, tool calling) chỉ biết khi gọi thật, cần key của Đức và Đức duyệt khoản chi (trần 3 USD).
"""
import litellm

# USD / token. Haiku 5.5 và GPT-6 Luna: 0,10 / 0,50 USD mỗi 1M; Qwen DeepInfra: 0,09 / 0,55 (giá thật, bảng 1.82.6 ghi 0,09 / 0,60).
PRICES = {
    "claude-haiku-5-5": (0.10e-6, 0.50e-6),
    "gpt-6-luna": (0.10e-6, 0.50e-6),
    "deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507": (0.09e-6, 0.55e-6),
}
PROVIDER = {"claude-haiku-5-5": "anthropic", "gpt-6-luna": "openai"}


def register() -> None:
    for m, (i, o) in PRICES.items():
        litellm.register_model({m: {"input_cost_per_token": i, "output_cost_per_token": o, "mode": "chat",
                                    "litellm_provider": PROVIDER.get(m, "deepinfra"), "supports_function_calling": True}})


if __name__ == "__main__":
    print("litellm", __import__("importlib.metadata").metadata.version("litellm"))
    for m in PRICES:
        print(f"trước register: {m:48s} có trong bảng giá (kể cả bản tải về) = {m in litellm.model_cost}")
    register()
    for m, (i, o) in PRICES.items():
        c = litellm.cost_per_token(model=m, prompt_tokens=100_000, completion_tokens=100_000)
        print(f"sau register:   {m:48s} 100k in + 100k out = {sum(c):.3f} USD (kỳ vọng {(i + o) * 1e5:.3f})")
