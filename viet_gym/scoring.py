"""Chấm điểm bằng ĐÚNG evaluator gốc của SEATauBench (commit 312f3e6), đường `tau2 run --lang-id vi`.

Không viết lại evaluator: chỉ gọi `tau2.evaluator.evaluator.evaluate_simulation` với lang_id +
lang_components giống CLI (để evaluator replay trên DB tiếng Việt). Hai thứ module này thêm vào:

1. Judge NL_ASSERTION cấu hình được. Upstream cứng `DEFAULT_LLM_NL_ASSERTIONS = "azure/gpt-4.1-mini"`
   (temperature 0) và import thẳng vào `evaluator_nl_assertions`, CLI không có cờ đổi. `judge(...)` thay
   tạm hai hằng đó trong module evaluator (context manager), đồng thời ghi lại chi phí/token của judge.
   LƯU Ý PHƯƠNG PHÁP: run mô phỏng và run người thật PHẢI chấm cùng một judge (xem `score_runs.py
   --tau2-results`), nếu không chênh lệch sim–real lẫn với chênh lệch giữa hai judge.
2. `gold_run(...)`: dựng "gold trajectory" (agent gọi đúng các action vàng, nói đủ communicate_info)
   để kiểm chứng đường chấm: mọi task phải đạt reward 1.
"""
from __future__ import annotations

import contextlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterator, Optional

from tau2.config import DEFAULT_LLM_NL_ASSERTIONS, DEFAULT_LLM_NL_ASSERTIONS_ARGS
from tau2.data_model.message import AssistantMessage, ToolCall, UserMessage
from tau2.data_model.simulation import RewardInfo, SimulationRun, TerminationReason, TextRunConfig
from tau2.data_model.tasks import RewardType, Task
from tau2.evaluator import evaluator_nl_assertions as _nl_mod
from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation
from tau2.runner.build import build_environment
from tau2.runner.language import apply_language_config
from tau2.user.base import STOP

import name_lookup

# QD4: replay/chấm dùng cùng chế độ tra cứu tên với lúc thu (NCKH_NAME_LOOKUP, mặc định fold)
name_lookup.install()

SCORER_VERSION = "nckh-scoring-1"
UPSTREAM_JUDGE_LLM = DEFAULT_LLM_NL_ASSERTIONS
UPSTREAM_JUDGE_ARGS = dict(DEFAULT_LLM_NL_ASSERTIONS_ARGS)

EVAL_TYPES = {
    "all": EvaluationType.ALL,  # = tau2 run: DB/ENV + ACTION + COMMUNICATE + NL (nếu có trong reward_basis)
    "env": EvaluationType.ENV,  # chỉ DB + env assertions, không gọi LLM
}


@dataclass
class JudgeUsage:
    llm: str
    args: dict
    calls: int = 0
    cost: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    log: list = field(default_factory=list)


@contextlib.contextmanager
def judge(llm: Optional[str] = None, args: Optional[dict] = None) -> Iterator[JudgeUsage]:
    """Đặt model judge cho NL_ASSERTION trong phạm vi `with`. None = mặc định upstream."""
    llm = llm or UPSTREAM_JUDGE_LLM
    args = dict(UPSTREAM_JUDGE_ARGS if args is None else args)
    usage = JudgeUsage(llm=llm, args={k: v for k, v in args.items() if k != "mock_response"})
    orig = (_nl_mod.DEFAULT_LLM_NL_ASSERTIONS, _nl_mod.DEFAULT_LLM_NL_ASSERTIONS_ARGS, _nl_mod.generate)
    real_generate = orig[2]

    def _generate(*a, **kw):
        msg = real_generate(*a, **kw)
        u = msg.usage or {}
        usage.calls += 1
        usage.cost += msg.cost or 0.0
        usage.prompt_tokens += u.get("prompt_tokens") or 0
        usage.completion_tokens += u.get("completion_tokens") or 0
        return msg

    _nl_mod.DEFAULT_LLM_NL_ASSERTIONS = llm
    _nl_mod.DEFAULT_LLM_NL_ASSERTIONS_ARGS = args
    _nl_mod.generate = _generate
    try:
        yield usage
    finally:
        (_nl_mod.DEFAULT_LLM_NL_ASSERTIONS, _nl_mod.DEFAULT_LLM_NL_ASSERTIONS_ARGS, _nl_mod.generate) = orig


def stub_judge_args(met: bool = True) -> dict:
    """Args litellm `mock_response` để judge trả kết quả cố định: KHÔNG tốn API, chỉ dùng để kiểm đường ống.
    Với met=True, NL_ASSERTION luôn đạt -> không nói gì về chất lượng judge."""
    body = {"results": [{"expectedOutcome": "stub", "reasoning": "stub judge (no API call)", "metExpectation": met}]}
    return {"temperature": 0.0, "mock_response": json.dumps(body)}


def lang_run_config(domain: str, lang_id: Optional[str] = "vi",
                    lang_components: Optional[list[str]] = None) -> TextRunConfig:
    return TextRunConfig(domain=domain, lang_id=lang_id, lang_components=lang_components)


def evaluate(run: SimulationRun, task: Task, domain: str, lang_id: Optional[str] = "vi",
             lang_components: Optional[list[str]] = None, eval_type: str = "all") -> RewardInfo:
    """Gọi evaluator gốc với đúng tham số ngôn ngữ của `tau2 run --lang-id`."""
    cfg = lang_run_config(domain, lang_id, lang_components)
    return evaluate_simulation(
        simulation=run, task=task, evaluation_type=EVAL_TYPES[eval_type], solo_mode=False, domain=domain,
        lang_id=cfg.lang_id, lang_components=sorted(cfg.effective_lang_components) if lang_id else None,
    )


def breakdown(res: RewardInfo) -> dict[str, Any]:
    """Tách RewardInfo thành các cột phẳng (bảng `scores`, xem docs/data_contract.md)."""
    rb = {k.value if isinstance(k, RewardType) else str(k): v for k, v in (res.reward_breakdown or {}).items()}
    nl = res.nl_assertions or []
    lc = ((res.info or {}).get("language_correctness") or {}).get("score")
    return {
        "reward": res.reward,
        "reward_basis": ",".join(b.value for b in res.reward_basis or []),
        "db_reward": rb.get("DB"),
        "env_assertion_reward": rb.get("ENV_ASSERTION"),
        "action_reward": rb.get("ACTION"),
        "communicate_reward": rb.get("COMMUNICATE"),
        "nl_reward": rb.get("NL_ASSERTION"),
        "n_nl_assertions": len(nl) if res.nl_assertions is not None else None,
        "n_nl_met": sum(1 for c in nl if c.met) if res.nl_assertions is not None else None,
        "language_correctness": lc if isinstance(lc, (int, float)) else None,
    }


# ---------------- gold trajectory ----------------
def _vi_environment(domain: str, lang_id: Optional[str], lang_components=None):
    env = build_environment(domain, solo_mode=False, env_kwargs={})
    if lang_id:
        apply_language_config(env, lang_run_config(domain, lang_id, lang_components))
    return env


def gold_run(domain: str, task: Task, lang_id: Optional[str] = "vi", lang_components=None) -> SimulationRun:
    """Hội thoại "vàng": agent gọi lần lượt các action trong evaluation_criteria.actions (kết quả tool lấy
    từ env đã áp gói ngôn ngữ), rồi nói đủ communicate_info, user kết thúc bằng ###STOP###."""
    env = _vi_environment(domain, lang_id, lang_components)
    init = task.initial_state
    history = list(init.message_history or []) if init else []
    env.set_state(initialization_data=init.initialization_data if init else None,
                  initialization_actions=init.initialization_actions if init else None,
                  message_history=history)
    msgs: list = list(history)
    msgs.append(UserMessage(role="user", content="Xin chào, tôi cần hỗ trợ."))
    for i, a in enumerate((task.evaluation_criteria.actions or []) if task.evaluation_criteria else []):
        tc = ToolCall(id=f"gold_{i}", name=a.name, arguments=a.arguments, requestor=a.requestor)
        if a.requestor == "user":
            msgs.append(UserMessage(role="user", content=None, tool_calls=[tc]))
        else:
            msgs.append(AssistantMessage(role="assistant", content=None, tool_calls=[tc]))
        msgs.append(env.get_response(tc))
    info = (task.evaluation_criteria.communicate_info or []) if task.evaluation_criteria else []
    msgs.append(AssistantMessage(role="assistant", content="Dạ, em đã xử lý xong. " + " ".join(info)))
    msgs.append(UserMessage(role="user", content=STOP))
    now = datetime.now(timezone.utc).isoformat()
    return SimulationRun(id=str(uuid.uuid4()), task_id=str(task.id), start_time=now, end_time=now,
                         duration=0.0, termination_reason=TerminationReason.USER_STOP, messages=msgs)


def empty_run(task: Task) -> SimulationRun:
    """Đối chứng âm: agent không làm gì (chỉ chào). Task cần ghi DB phải trượt."""
    now = datetime.now(timezone.utc).isoformat()
    msgs = [UserMessage(role="user", content="Xin chào."),
            AssistantMessage(role="assistant", content="Dạ, em chưa hỗ trợ được ạ."),
            UserMessage(role="user", content=STOP)]
    return SimulationRun(id=str(uuid.uuid4()), task_id=str(task.id), start_time=now, end_time=now,
                         duration=0.0, termination_reason=TerminationReason.USER_STOP, messages=msgs)


def load_tasks(domain: str, lang_id: Optional[str] = "vi") -> list[Task]:
    """Task giống `tau2 run --lang-id`: file tasks.json bản dịch (theo TAU2_DATA_DIR)."""
    from seatau.translation.language import get_translated_asset_path
    from tau2.utils.io_utils import load_file

    if lang_id:
        path = get_translated_asset_path(domain, lang_id, "tasks.json")
        raw = load_file(path)
        raw = raw["tasks"] if isinstance(raw, dict) and "tasks" in raw else raw
        return [Task.model_validate(t) for t in raw]
    from tau2.registry import registry
    return registry.get_tasks_loader(domain)()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
