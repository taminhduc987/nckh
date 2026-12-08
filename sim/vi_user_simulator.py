"""User simulator tiếng Việt kế thừa trực tiếp `tau2.user.user_simulator.UserSimulator` của SEATauBench.

KHÔNG viết lại những gì SEATauBench đã có (generate_next_message, is_stop, get_init_state,
tool-calling, logging cost/usage). Chỉ ghi đè `global_simulation_guidelines` và cách nạp
`<PERSONA_GUIDELINES>` để cắm trực tiếp vào `tau2 run --lang-id vi`.
"""
from __future__ import annotations

from typing import Any, Optional

from .guidelines_loader import PERSONA_PLACEHOLDER, TypingStyle, load_vi_guidelines
from .improved_simulator import ImprovedViUserConfig, LeakageSafeFewShotPool

try:
    from tau2.data_model.persona import PersonaConfig
    from tau2.registry import registry as tau2_registry
    from tau2.user.user_simulator import SYSTEM_PROMPT, UserSimulator

    HAS_TAU2 = True
except ImportError:  # Cho phép import/test khung prompt khi chưa cài venv SEATauBench 3.12
    HAS_TAU2 = False
    PersonaConfig = Any  # type: ignore[misc, assignment]
    tau2_registry = None
    SYSTEM_PROMPT = "{global_user_sim_guidelines_with_persona}\n\n<scenario>\n{instructions}\n</scenario>"

    class UserSimulator:  # type: ignore[no-redef]
        def __init__(self, llm: str, instructions: Optional[str] = None, tools=None, llm_args=None, persona_config=None):
            self.llm = llm
            self.instructions = instructions
            self.tools = tools
            self.llm_args = dict(llm_args or {})
            self.persona_config = persona_config


def compose_vi_system_prompt(
    *,
    typing_style: TypingStyle,
    instructions: str,
    use_tools: bool = False,
    extra_persona_text: str = "",
) -> str:
    """Dựng system prompt giống hệt `UserSimulator.system_prompt` của SEATauBench."""
    guidelines = load_vi_guidelines(typing_style=typing_style, use_tools=use_tools)
    block = f"\n\n{extra_persona_text.strip()}\n" if extra_persona_text.strip() else ""
    guidelines_with_persona = guidelines.replace(PERSONA_PLACEHOLDER, block)
    return SYSTEM_PROMPT.format(
        global_user_sim_guidelines_with_persona=guidelines_with_persona,
        instructions=instructions,
    )


class VietnameseUserSimulator(UserSimulator):
    """Subclass mỏng quanh `UserSimulator` dùng guideline tiếng Việt (có dấu hoặc không dấu)."""

    typing_style: TypingStyle = "diacritics"

    def __init__(
        self,
        llm: str,
        instructions: Optional[str] = None,
        tools: Optional[list[Any]] = None,
        llm_args: Optional[dict[str, Any]] = None,
        persona_config: Optional[Any] = None,
        typing_style: Optional[TypingStyle] = None,
    ):
        if typing_style is not None:
            self.typing_style = typing_style
        super().__init__(
            llm=llm,
            instructions=instructions,
            tools=tools,
            llm_args=llm_args,
            persona_config=persona_config,
        )

    @property
    def global_simulation_guidelines(self) -> str:
        use_tools = self.tools is not None
        return load_vi_guidelines(typing_style=self.typing_style, use_tools=use_tools)


class VietnameseDiacriticsUserSimulator(VietnameseUserSimulator):
    """Tên đăng ký trong tau2 registry: `vi_user_diacritics`."""

    typing_style: TypingStyle = "diacritics"


class VietnameseNoDiacriticsUserSimulator(VietnameseUserSimulator):
    """Tên đăng ký trong tau2 registry: `vi_user_no_diacritics`."""

    typing_style: TypingStyle = "no_diacritics"


class ImprovedVietnameseUserSimulator(VietnameseUserSimulator):
    """Subclass khung cho RQ6 — kết hợp guideline tiếng Việt + A1/A2/A3 ablation config.

    Tên đăng ký trong tau2 registry: `vi_user_rq6_improved`.
    """

    def __init__(
        self,
        llm: str,
        instructions: Optional[str] = None,
        tools: Optional[list[Any]] = None,
        llm_args: Optional[dict[str, Any]] = None,
        persona_config: Optional[Any] = None,
        rq6_config: Optional[ImprovedViUserConfig] = None,
        few_shot_pool: Optional[LeakageSafeFewShotPool] = None,
        domain: str = "",
        task_id: str = "",
        eval_participant_ids: tuple[str, ...] = (),
    ):
        self.rq6_config = rq6_config or ImprovedViUserConfig()
        self.few_shot_pool = few_shot_pool
        self.domain = domain
        self.task_id = task_id
        self.eval_participant_ids = eval_participant_ids

        merged_llm_args = dict(llm_args or {})
        if (
            self.rq6_config.enable_length_calibration
            and self.rq6_config.length_config.soft_max_tokens is not None
            and "max_tokens" not in merged_llm_args
        ):
            merged_llm_args["max_tokens"] = self.rq6_config.length_config.soft_max_tokens

        super().__init__(
            llm=llm,
            instructions=instructions,
            tools=tools,
            llm_args=merged_llm_args,
            persona_config=persona_config,
            typing_style=self.rq6_config.typing_style,
        )

    @property
    def system_prompt(self) -> str:
        rq6_block = self.rq6_config.build_persona_guidelines_block(
            domain=self.domain,
            task_id=self.task_id,
            few_shot_pool=self.few_shot_pool,
            eval_participant_ids=self.eval_participant_ids,
        )
        base_persona = ""
        if self.persona_config is not None and hasattr(self.persona_config, "to_guidelines_text"):
            base_persona = self.persona_config.to_guidelines_text() or ""
        combined = "\n\n".join(p for p in (base_persona, rq6_block) if p)
        return compose_vi_system_prompt(
            typing_style=self.rq6_config.typing_style,
            instructions=self.instructions or "",
            use_tools=self.tools is not None,
            extra_persona_text=combined,
        )


REGISTERED_USER_CLASSES = {
    "vi_user_diacritics": VietnameseDiacriticsUserSimulator,
    "vi_user_no_diacritics": VietnameseNoDiacriticsUserSimulator,
    "vi_user_rq6_improved": ImprovedVietnameseUserSimulator,
}


def register_vi_users() -> list[str]:
    """Đăng ký các user simulator tiếng Việt vào `tau2.registry.registry` (idempotent).

    Sau khi gọi hàm này, `tau2 run --lang-id vi --user vi_user_diacritics` hoặc
    `--user vi_user_no_diacritics` chạy trực tiếp mà không sửa repo SEATauBench.
    """
    if not HAS_TAU2 or tau2_registry is None:
        raise RuntimeError(
            "Chưa tìm thấy package `tau2` (SEATauBench). Hãy chạy trong venv Python 3.12 của SEATauBench."
        )
    existing = set(tau2_registry.get_users())
    registered = []
    for name, cls in REGISTERED_USER_CLASSES.items():
        if name not in existing:
            tau2_registry.register_user(cls, name=name)
        registered.append(name)
    return registered
