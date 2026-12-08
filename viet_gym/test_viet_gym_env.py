"""Test tuần 1: VietUserGymEnv khớp với đường `tau2 run --lang-id vi`.

Không gọi API thật: test e2e dùng litellm `mock_response`.
Chạy: cd <SEATauBench> && python -m pytest <đường dẫn>/test_viet_gym_env.py -q
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from viet_gym_env import VietUserGymEnv  # noqa: E402

from tau2.data_model.simulation import TextRunConfig
from tau2.data_model.tasks import Task
from tau2.runner.build import build_text_orchestrator
from tau2.utils.utils import DATA_DIR

DOMAINS = ["retail", "airline"]


def _vi_tasks(domain):
    raw = json.loads((DATA_DIR / "tau2/domains" / domain / "vi/tasks.json").read_text())
    return raw["tasks"] if isinstance(raw, dict) else raw


def _tools_sig(env):
    return hashlib.sha256(
        json.dumps([t.openai_schema for t in env.get_tools()], ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


@pytest.mark.parametrize("domain", DOMAINS)
def test_parity_with_tau2_run(domain):
    """Agent prompt, tools, DB, greeting, task của VietUserGymEnv == build_text_orchestrator(lang_id='vi')."""
    task_dict = _vi_tasks(domain)[0]
    task = Task.model_validate(task_dict)

    ref = build_text_orchestrator(TextRunConfig(domain=domain, lang_id="vi"), task)
    ours = VietUserGymEnv(domain=domain, task_id=str(task.id))._get_orchestrator()

    assert ours.agent.system_prompt == ref.agent.system_prompt
    assert _tools_sig(ours.environment) == _tools_sig(ref.environment)
    assert ours.environment.get_db_hash() == ref.environment.get_db_hash()
    assert ours.greeting == ref.greeting and ours.greeting  # có lời chào bản địa
    assert ours.task.model_dump() == task.model_dump()
    assert ours.max_steps == ref.max_steps and ours.max_errors == ref.max_errors


@pytest.mark.parametrize("domain", DOMAINS)
def test_vanilla_usergymenv_is_not_vietnamese(domain):
    """Bằng chứng cho lý do phải subclass: UserGymEnv gốc dùng policy/greeting tiếng Anh.
    Chạy trong process riêng vì apply_language_config vá docstring ở mức class."""
    task_id = str(_vi_tasks(domain)[0]["id"])
    code = (
        "from tau2.gym.gym_agent import UserGymEnv;"
        f"o=UserGymEnv(domain='{domain}',task_id='{task_id}')._get_orchestrator();"
        "import json;print(json.dumps({'policy':o.agent.domain_policy[:400],'greeting':getattr(o,'greeting',None)}))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
    info = json.loads(out.strip().splitlines()[-1])
    vi_policy = (DATA_DIR / "tau2/domains" / domain / "vi/policy.md").read_text()[:200]
    assert vi_policy not in info["policy"]
    assert info["greeting"] is None


def test_end_to_end_mock_llm():
    """reset -> lời chào tiếng Việt; người gõ 1 câu; kết thúc bằng ###STOP### -> có reward + language info."""
    task_id = str(_vi_tasks("retail")[0]["id"])
    env = VietUserGymEnv(
        domain="retail",
        task_id=task_id,
        agent_llm="gpt-4o-mini",
        agent_llm_args={"temperature": 0.0, "mock_response": "Dạ, anh/chị cho em xin email ạ."},
    )
    obs, info = env.reset()
    assert env.greeting and env.greeting in obs
    obs, reward, terminated, truncated, info = env.step("chao shop, minh muon doi hang")
    assert "Dạ" in obs and not terminated
    obs, reward, terminated, truncated, info = env.step("###STOP###")
    assert terminated
    run = env.simulation_run
    assert run is not None and len(run.messages) >= 3
    reward_info = json.loads(info["reward_info"])
    assert "language_correctness" in (reward_info.get("info") or {})
    assert reward == 0.0  # agent giả không làm gì -> task không đạt


# ---------------- chấm điểm bằng evaluator gốc (scoring.py / verify_gold.py) ----------------
def test_judge_is_configurable_and_restored():
    """judge(...) đổi model NL_ASSERTION trong evaluator gốc rồi trả lại mặc định upstream."""
    from scoring import UPSTREAM_JUDGE_LLM, judge, stub_judge_args
    from tau2.evaluator import evaluator_nl_assertions as nl

    with judge("gpt-4o-mini", stub_judge_args()) as ju:
        assert nl.DEFAULT_LLM_NL_ASSERTIONS == "gpt-4o-mini"
        checks = nl.NLAssertionsEvaluator.evaluate_nl_assertions([], ["x"])
        assert checks[0].met and ju.calls == 1
    assert nl.DEFAULT_LLM_NL_ASSERTIONS == UPSTREAM_JUDGE_LLM == "azure/gpt-4.1-mini"


def test_gold_trajectories_pass_all_tasks():
    """Gold trajectory tiếng Việt đạt reward 1 ở 114/114 retail và 50/50 airline với evaluator gốc, eval 'all'
    (judge stub, không gọi API). Đối chứng âm: agent thụ động phải trượt ở phần lớn task."""
    from verify_gold import verify

    rep = verify(("retail", "airline"), "stub", "vi")
    r, a = rep["domains"]["retail"], rep["domains"]["airline"]
    assert (r["gold_pass"], r["n_tasks"]) == (114, 114), r["gold_fail"]
    assert (a["gold_pass"], a["n_tasks"]) == (50, 50), a["gold_fail"]
    assert len(r["passive_db_pass"]) < 20 and len(a["passive_db_pass"]) < 30  # đối chứng âm có tác dụng
