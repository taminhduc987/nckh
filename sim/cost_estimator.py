"""Bộ ước tính chi phí API bắt buộc trước mọi đợt chạy gọi LLM thật (CLAUDE.md §2.3 & §2.4).

Đồng bộ đơn giá và giả định token theo:
- `docs/decisions/qd1_agent_model.md` (agent ~150k input / 3k output mỗi phiên; Claude Haiku 5.5, GPT-6 Luna)
- `docs/decisions/user_sim_qwen_route.md` (user ~15k input / 1k output mỗi phiên; DeepInfra Qwen3-235B-A22B-Instruct-2507)
- `sim/configs/sim_models.yaml`
"""
from __future__ import annotations

from dataclasses import dataclass

VND_PER_USD = 25_500

# (input_usd_per_1m, output_usd_per_1m) — giá tham chiếu từ tài liệu quyết định ngày 2026-12-15/16
DEFAULT_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "anthropic/claude-haiku-5-5": (0.10, 0.50),
    "gpt-6-luna": (0.10, 0.50),
    "gpt-5.4-mini": (0.75, 4.50),
    "deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507": (0.09, 0.55),
    "openrouter/qwen/qwen3-235b-a22b-2507": (0.09, 0.55),
    "gemini/gemini-3.5-flash-lite": (0.30, 2.50),
    "deepinfra/deepseek-ai/DeepSeek-V4-Flash-0731": (0.06, 0.18),
    # Legacy (bị OpenAI tắt 14/01/2027 — giữ để tra cứu lịch sử, không dùng làm mặc định)
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1": (2.00, 8.00),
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
            f"- Agent LLM                    : {self.agent_model} -> ${self.agent_cost_usd:.4f}",
            f"- User Simulator LLM(s)        : {', '.join(self.user_models)} -> ${self.user_cost_usd:.4f}",
            f"- Offline NL-Assertion Judge   : {self.judge_model} -> ${self.judge_cost_usd:.4f}",
            f"- TỔNG ƯỚC TÍNH                : ${self.total_usd:.4f} USD (~ {self.total_vnd:,} VND)",
            f"- Giả định token               : {self.assumptions}",
            "- CẢNH BÁO: Giá tham chiếu theo QD1/Qwen route (15–16/12/2026); kiểm tra giá provider và chờ Đức duyệt trước khi gọi API thật.",
        ]
        return "\n".join(lines)


def _price_of(model: str) -> tuple[float, float]:
    if model in DEFAULT_PRICING_USD_PER_1M:
        return DEFAULT_PRICING_USD_PER_1M[model]
    low = model.lower()
    for k, v in DEFAULT_PRICING_USD_PER_1M.items():
        if k.split("/")[-1].lower() in low:
            return v
    return (1.00, 4.00)


def estimate_batch_cost(
    *,
    n_tasks: int,
    n_trials: int,
    n_typing_conditions: int,
    agent_model: str,
    user_models: list[str],
    judge_model: str = "gpt-6-luna",
    agent_in_tokens_per_episode: int = 150_000,
    agent_out_tokens_per_episode: int = 3_000,
    user_in_tokens_per_episode: int = 15_000,
    user_out_tokens_per_episode: int = 1_000,
    judge_in_tokens_per_episode: int = 3_500,
    judge_out_tokens_per_episode: int = 300,
    nl_assertion_ratio: float = 0.30,  # 6/20 task trong app/task_plan.json gọi judge
) -> CostEstimate:
    """Ước tính chi phí một đợt chạy (mức thận trọng, chưa tính prompt caching)."""
    episodes_per_user_model = n_tasks * n_trials * n_typing_conditions
    total_episodes = episodes_per_user_model * len(user_models)

    a_in, a_out = _price_of(agent_model)
    agent_cost = total_episodes * (
        agent_in_tokens_per_episode * a_in + agent_out_tokens_per_episode * a_out
    ) / 1_000_000

    user_cost = 0.0
    for um in user_models:
        u_in, u_out = _price_of(um)
        user_cost += episodes_per_user_model * (
            user_in_tokens_per_episode * u_in + user_out_tokens_per_episode * u_out
        ) / 1_000_000

    j_in, j_out = _price_of(judge_model)
    judged_episodes = total_episodes * nl_assertion_ratio
    judge_cost = judged_episodes * (
        judge_in_tokens_per_episode * j_in + judge_out_tokens_per_episode * j_out
    ) / 1_000_000

    total = agent_cost + user_cost + judge_cost
    assumptions = (
        f"không cache; agent {agent_in_tokens_per_episode:,}/{agent_out_tokens_per_episode:,} tok/phiên (QD1), "
        f"user {user_in_tokens_per_episode:,}/{user_out_tokens_per_episode:,} tok/phiên (Qwen route), "
        f"judge {judge_in_tokens_per_episode:,}/{judge_out_tokens_per_episode:,} tok ({int(nl_assertion_ratio * 100)}% task)"
    )
    return CostEstimate(
        n_episodes=total_episodes,
        agent_model=agent_model,
        user_models=tuple(user_models),
        judge_model=judge_model,
        agent_cost_usd=round(agent_cost, 4),
        user_cost_usd=round(user_cost, 4),
        judge_cost_usd=round(judge_cost, 4),
        total_usd=round(total, 4),
        total_vnd=int(round(total * VND_PER_USD)),
        assumptions=assumptions,
    )


def estimate_sim1_pilot_cost() -> CostEstimate:
    """Dự toán cho phép chạy thử SIM1: 2 task (retail/7 + airline/17) × 2 kiểu gõ (co_dau/khong_dau) × 1 trial = 4 phiên."""
    return estimate_batch_cost(
        n_tasks=2,
        n_trials=1,
        n_typing_conditions=2,
        agent_model="anthropic/claude-haiku-5-5",
        user_models=["deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507"],
        judge_model="gpt-6-luna",
        nl_assertion_ratio=0.0,  # retail/7 không có NL assertion, airline không chấm NL
    )


def require_cost_approval(estimate: CostEstimate, confirm_cost: bool) -> None:
    print(estimate.format_report())
    if not confirm_cost:
        raise RuntimeError(
            "Đã dừng an toàn trước khi gọi API thật. "
            "Cần Đức duyệt dự toán chi phí ở trên và truyền cờ `--confirm-cost`."
        )
