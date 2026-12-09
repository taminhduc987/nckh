"""Retry lỗi tạm thời của LLM (429 rate-limit, 5xx, mất kết nối, timeout) với exponential backoff + jitter.

Vì sao: free tier (vd. OpenRouter `:free`) hay trả 429 ở upstream. Trong SEATauBench, lỗi trong
`generate()` của agent làm orchestrator kết thúc hội thoại ngay (AGENT_ERROR) -> người tham gia mất phiên.
litellm có `num_retries` (tau2 đặt 3) nhưng không đủ để chờ qua một cửa sổ rate-limit.

Cách làm: bọc hàm `generate` mà module agent của tau2 dùng (`tau2.agent.llm_agent.generate`), KHÔNG bọc
`generate_next_message` của agent, vì hàm đó đã append tin nhắn vào state trước khi gọi LLM, retry ở mức đó sẽ
nhân đôi lịch sử. Bọc ở mức `generate` thì mỗi lần thử gửi CÙNG một prompt -> không đổi hành vi/kết quả của
benchmark, chỉ thêm thời gian chờ.

Số lần retry của mỗi lời gọi thành công được ghi vào `AssistantMessage.usage["nckh_llm_retries"]` (lưu trong
SimulationRun JSON), cộng dồn thành cột `llm_retries` (sessions/turns, xem docs/data_contract.md), và mỗi lần
retry log WARNING (Render Logs). Cấu hình: NCKH_LLM_RETRIES (mặc định 6), NCKH_LLM_BACKOFF_BASE_S (2),
NCKH_LLM_BACKOFF_MAX_S (60). Hết lượt retry thì ném lỗi như cũ (phiên kết thúc AGENT_ERROR).
"""
from __future__ import annotations

import importlib
import os
import random
import time
from typing import Callable

from loguru import logger

RETRY_KEY = "nckh_llm_retries"
TRANSIENT_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529}
DEFAULT_TARGETS = ("tau2.agent.llm_agent",)

_sleep: Callable[[float], None] = time.sleep  # test thay bằng hàm không ngủ


def _cfg() -> tuple[int, float, float]:
    return (int(os.environ.get("NCKH_LLM_RETRIES", "6")),
            float(os.environ.get("NCKH_LLM_BACKOFF_BASE_S", "2")),
            float(os.environ.get("NCKH_LLM_BACKOFF_MAX_S", "60")))


def is_transient(e: BaseException) -> bool:
    """429 / 5xx / mất kết nối / timeout -> thử lại. Lỗi do request (400, 401, 404, context quá dài) -> không."""
    try:
        import litellm
        transient_types = tuple(t for t in (
            getattr(litellm, "RateLimitError", None), getattr(litellm, "ServiceUnavailableError", None),
            getattr(litellm, "InternalServerError", None), getattr(litellm, "APIConnectionError", None),
            getattr(litellm, "Timeout", None), getattr(litellm, "BadGatewayError", None)) if t)
        permanent = tuple(t for t in (
            getattr(litellm, "AuthenticationError", None), getattr(litellm, "BadRequestError", None),
            getattr(litellm, "NotFoundError", None), getattr(litellm, "ContextWindowExceededError", None),
            getattr(litellm, "PermissionDeniedError", None)) if t)
        if permanent and isinstance(e, permanent) and not isinstance(e, transient_types):
            return False
        if transient_types and isinstance(e, transient_types):
            return True
    except Exception:  # noqa: BLE001
        pass
    code = getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)
    if isinstance(code, int):
        return code in TRANSIENT_STATUS
    msg = str(e).lower()
    return any(s in msg for s in ("rate limit", "rate-limit", "429", "temporarily", "overloaded", "timeout"))


def backoff_delay(attempt: int, base: float, cap: float) -> float:
    """Full jitter: uniform(0, min(cap, base * 2^attempt)), tối thiểu 0,5 s."""
    return max(0.5, random.uniform(0, min(cap, base * (2 ** attempt))))


def with_retry(fn: Callable) -> Callable:
    if getattr(fn, "_nckh_retry", False):
        return fn

    def wrapper(*args, **kwargs):
        retries, base, cap = _cfg()
        attempt = 0
        while True:
            try:
                msg = fn(*args, **kwargs)
            except Exception as e:  # noqa: BLE001
                if attempt >= retries or not is_transient(e):
                    if attempt:
                        logger.warning(f"[nckh-retry] bỏ cuộc sau {attempt} lần thử lại: {type(e).__name__}: {e}")
                    raise
                delay = backoff_delay(attempt, base, cap)
                attempt += 1
                logger.warning(f"[nckh-retry] {type(e).__name__} ({str(e)[:120]}); thử lại lần {attempt}/{retries} "
                               f"sau {delay:.1f}s")
                _sleep(delay)
                continue
            if attempt:
                try:
                    msg.usage = {**(msg.usage or {}), RETRY_KEY: attempt}
                except Exception:  # noqa: BLE001
                    pass
            return msg

    wrapper._nckh_retry = True  # type: ignore[attr-defined]
    wrapper.__wrapped__ = fn  # type: ignore[attr-defined]
    return wrapper


def install(targets=DEFAULT_TARGETS) -> None:
    """Bọc `generate` trong các module chỉ định (idempotent). Mặc định chỉ agent; pilot.py thêm user simulator."""
    for name in targets:
        mod = importlib.import_module(name)
        mod.generate = with_retry(mod.generate)


def count_retries(messages) -> int:
    return sum(int((getattr(m, "usage", None) or {}).get(RETRY_KEY) or 0) for m in messages or [])
