"""Trần chi phí cứng cho đợt chạy sim: đếm tiền theo TỪNG lời gọi LLM và chặn trước khi vượt trần.

Bọc `generate` của agent và user simulator (cùng chỗ `viet_gym/llm_retry.py` bọc). Trước mỗi lời gọi, giữ chỗ một khoản
ước tính dư; nếu đã chi + đang giữ chỗ + lời gọi này > trần thì ném `BudgetExceeded` mà KHÔNG gọi API. Sổ chi nằm ở
`cost_ledger.jsonl`, nên chạy tiếp (resume) vẫn cộng dồn khoản đã chi, kể cả của phiên bị lỗi phải chạy lại.
Giới hạn: lời gọi lỗi giữa chừng mà nhà cung cấp vẫn tính tiền thì không thấy được ở đây; hãy đặt thêm hạn mức chi trên
trang của nhà cung cấp.
"""
from __future__ import annotations

import importlib
import json
import threading
from pathlib import Path
from typing import Any, Callable

ROLE_MODULES = {"agent": "tau2.agent.llm_agent", "user": "tau2.user.user_simulator"}
_CHARS_PER_TOKEN = 1.5  # thận trọng: tiếng Việt đo được ~3,2 ký tự/token
_RESERVED_OUTPUT_TOKENS = 4_000


class BudgetExceeded(RuntimeError):
    """Chạm trần chi phí đã duyệt."""


class BudgetGuard:
    def __init__(self, cap_usd: float, ledger: Path, prices: dict[str, tuple[float, float]]):
        """prices: {model litellm: (USD/1M input, USD/1M output)} — giá đã kiểm, không dựa vào bảng của litellm."""
        self.cap_usd = cap_usd
        self.ledger = Path(ledger)
        self.prices = prices
        self.tripped = False
        self._lock = threading.Lock()
        self._reserved = 0.0
        self.spent = 0.0
        self.by_role = {r: {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "usd": 0.0} for r in ROLE_MODULES}
        if self.ledger.exists():
            for line in self.ledger.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._add(json.loads(line))

    def _add(self, row: dict[str, Any]) -> None:
        self.spent += row["usd"]
        agg = self.by_role[row["role"]]
        agg["calls"] += 1
        for k in ("prompt_tokens", "completion_tokens", "usd"):
            agg[k] += row[k]

    def _estimate(self, model: str, messages: list[Any], tools: Any) -> float:
        p_in, p_out = self.prices[model]
        chars = sum(len(str(m.content or "")) + len(str(getattr(m, "tool_calls", None) or "")) for m in messages)
        chars += sum(len(json.dumps(t.openai_schema, ensure_ascii=False)) for t in tools or [])
        return (chars / _CHARS_PER_TOKEN * p_in + _RESERVED_OUTPUT_TOKENS * p_out) / 1e6

    def wrap(self, fn: Callable, role: str) -> Callable:
        def guarded(*args, **kwargs):
            model = kwargs.get("model") or args[0]
            messages = kwargs.get("messages") or args[1]
            if model not in self.prices:
                raise BudgetExceeded(f"Không có giá đã kiểm cho {model}: không gọi vì không đếm được tiền.")
            hold = self._estimate(model, messages, kwargs.get("tools"))
            with self._lock:
                if self.spent + self._reserved + hold > self.cap_usd:
                    self.tripped = True
                    raise BudgetExceeded(f"Đã chi ${self.spent:.4f}, lời gọi tiếp theo có thể vượt trần ${self.cap_usd:.2f}.")
                self._reserved += hold
            try:
                msg = fn(*args, **kwargs)
                usage = msg.usage or {}
                pt, ct = int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
                p_in, p_out = self.prices[model]
                usd = max((pt * p_in + ct * p_out) / 1e6, float(msg.cost or 0.0))
                row = {"role": role, "model": model, "prompt_tokens": pt, "completion_tokens": ct, "usd": usd}
                with self._lock:
                    self._add(row)
                    with self.ledger.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(row) + "\n")
                return msg
            finally:
                with self._lock:
                    self._reserved -= hold

        return guarded

    def install(self) -> Callable[[], None]:
        """Bọc generate của agent và user. Trả hàm gỡ ra (dùng trong test)."""
        originals = {}
        for role, name in ROLE_MODULES.items():
            mod = importlib.import_module(name)
            originals[mod] = mod.generate
            mod.generate = self.wrap(mod.generate, role)

        def uninstall() -> None:
            for mod, fn in originals.items():
                mod.generate = fn

        return uninstall
