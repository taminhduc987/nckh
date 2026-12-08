"""Bộ ước tính chi phí API bắt buộc trước mọi đợt chạy gọi LLM thật (CLAUDE.md §2.3 & §2.4).

LƯU Ý GIÁ: Đơn giá bên dưới là mức tham chiếu công khai (USD / 1 triệu token) để lập dự toán;
luôn kiểm tra lại bảng giá hiện hành của nhà cung cấp (OpenAI / OpenRouter / Google / Anthropic)
trước khi Đức duyệt chạy thật.
"""
from __future__ import annotations

from dataclasses import dataclass

VND_PER_USD = 25_500

# (input_usd_per_1m, output_usd_per_1m) — giá tham chiếu [Khá chắc, nên kiểm tra lại trên trang provider]
DEFAULT_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1": (2.00, 8.00),
    "openrouter/qwen/qwen3-235b-a22b": (0.20, 0.60),
    "gemini/gemini-2.5-flash": (0.15, 0.60),
    "anthropic/claude-3-7-sonnet-20250219": (3.00, 15.00),
    "deepseek/deepseek-chat": (0.27, 1.10),
    "llama-3.3-70b-instruct": (0.25, 0.40),
}


@dataclass(frozen=True)
class CostEstimate:
    n_episodes: int
    agent_model: str
    user_models: tuple[str, ...]
    judge_model: str
    agent_cost_usd: float
    user_cost_usd: float
    judge_cost_usd: float
    total_usd: float
    total_vnd: int
    assumptions: str

    def format_report(self) -> str:
        lines = [
            "=== ƯỚC TÍNH CHI PHÍ API (BẮT BUỘC TRƯỚC KHI GỌI API THẬT) ===",
            f"- Tổng số hội thoại (episodes) : {self.n_episodes}",
            f"- Agent LLM                    : {self.agent_model} -> ${self.agent_cost_usd:.3f}",
            f"- User Simulator LLM(s)        : {', '.join(self.user_models)} -> ${self.user_cost_usd:.3f}",
            f"- Offline NL-Assertion Judge   : {self.judge_model} -> ${self.judge_cost_usd:.3f}",
            f"- TỔNG ƯỚC TÍNH                : ${self.total_usd:.2f} USD (~ {self.total_vnd:,} VND)",
            f"- Giả định token               : {self.assumptions}",
            "- CẢNH BÁO: Giá tham chiếu có thể thay đổi theo provider; cần Đức duyệt trước khi bật API thật.",
        ]
        return "\n".join(lines)


def _price_of(model: str) -> tuple[float, float]:
    if model in DEFAULT_PRICING_USD_PER_1M:
        return DEFAULT_PRICING_USD_PER_1M[model]
    # Khớp gần theo hậu tố phổ biến; nếu không biết -> dùng mức bảo thủ ($1.0 / $4.0)
    low = model.lower()
    for k, v in DEFAULT_PRICING_USD_PER_1M.items():
        if k.split("/")[-1] in low:
            return v
    return (1.00, 4.00)


def estimate_batch_cost(
    *,
    n_tasks: int,
    n_trials: int,
    n_typing_conditions: int,
    agent_model: str,
    user_models: list[str],
    judge_model: str = "gpt-4.1-mini",
    avg_turns_per_episode: int = 10,
    avg_agent_in_tokens_per_turn: int = 3_200,
    avg_agent_out_tokens_per_turn: int = 180,
    avg_user_in_tokens_per_turn: int = 1_600,
    avg_user_out_tokens_per_turn: int = 75,
    avg_judge_in_tokens_per_episode: int = 2_800,
    avg_judge_out_tokens_per_episode: int = 250,
    nl_assertion_ratio: float = 0.85,
) -> CostEstimate:
    """Ước tính chi phí đợt chạy mô phỏng (Agent + User Simulator + NL Judge).

    Ghi chú: Trong SEATauBench tiếng Việt (tiếng Việt tốn ~1.7x token hơn tiếng Anh theo BabelArena),
    agent prompt gồm policy (~2k token) + tool schemas + lịch sử tích lũy nên trung bình ~3.2k input tokens/lượt.
    """
    episodes_per_user_model = n_tasks * n_trials * n_typing_conditions
    total_episodes = episodes_per_user_model * len(user_models)

    a_in, a_out = _price_of(agent_model)
    # Mỗi lượt user thường kéo theo ~1.6 lời gọi agent (gọi tool + trả lời chữ)
    agent_calls = total_episodes * avg_turns_per_episode * 1.6
    agent_cost = (
        agent_calls * avg_agent_in_tokens_per_turn * a_in
        + agent_calls * avg_agent_out_tokens_per_turn * a_out
    ) / 1_000_000

    user_cost = 0.0
    for um in user_models:
        u_in, u_out = _price_of(um)
        u_calls = episodes_per_user_model * avg_turns_per_episode
        user_cost += (
            u_calls * avg_user_in_tokens_per_turn * u_in
            + u_calls * avg_user_out_tokens_per_turn * u_out
        ) / 1_000_000

    j_in, j_out = _price_of(judge_model)
    judged_episodes = total_episodes * nl_assertion_ratio
    judge_cost = (
        judged_episodes * avg_judge_in_tokens_per_episode * j_in
        + judged_episodes * avg_judge_out_tokens_per_episode * j_out
    ) / 1_000_000

    total = agent_cost + user_cost + judge_cost
    assumptions = (
        f"{avg_turns_per_episode} lượt/phiên, 1.6 agent-calls/lượt, "
        f"agent {avg_agent_in_tokens_per_turn}/{avg_agent_out_tokens_per_turn} tok, "
        f"user {avg_user_in_tokens_per_turn}/{avg_user_out_tokens_per_turn} tok, "
        f"judge {int(nl_assertion_ratio * 100)}% task"
    )
    return CostEstimate(
        n_episodes=total_episodes,
        agent_model=agent_model,
        user_models=tuple(user_models),
        judge_model=judge_model,
        agent_cost_usd=round(agent_cost, 4),
        user_cost_usd=round(user_cost, 4),
        judge_cost_usd=round(judge_cost, 4),
        total_usd=round(total, 2),
        total_vnd=int(round(total * VND_PER_USD)),
        assumptions=assumptions,
    )


def require_cost_approval(estimate: CostEstimate, confirm_cost: bool) -> None:
    """Chặn mọi lời gọi API thật nếu chưa in ước tính chi phí và xác nhận tường minh."""
    print(estimate.format_report())
    if not confirm_cost:
        raise RuntimeError(
            "Đã dừng an toàn trước khi gọi API thật. "
            "Cần Đức duyệt dự toán chi phí ở trên và truyền cờ `--confirm-cost`."
        )
