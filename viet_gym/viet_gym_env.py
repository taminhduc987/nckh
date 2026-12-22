"""VietUserGymEnv: UserGymEnv chạy với gói ngôn ngữ của SEATauBench (mặc định 'vi').

Vì sao cần: UserGymEnv gốc của SEATauBench (commit 312f3e6) không nhận lang_id, nên
  - agent nhận policy / tool docstring / DB tiếng Anh,
  - task (user_scenario) là bản tiếng Anh,
  - lời chào đầu là tiếng Anh,
  - evaluator replay trên DB tiếng Anh -> reward có thể sai.
Lớp này dựng orchestrator ĐÚNG như tau2.runner.build.build_text_orchestrator
(đường mà `tau2 run --lang-id vi` dùng), chỉ thay user simulator bằng GymUser.
"""

from __future__ import annotations

from typing import Optional

from tau2.config import DEFAULT_MAX_STEPS
from tau2.data_model.simulation import TextRunConfig
from tau2.data_model.tasks import Task
from tau2.data_model.message import AssistantMessage, UserMessage
from tau2.environment.environment import Environment
from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation
from tau2.gym.gym_agent import GymUser, UserGymEnv
from tau2.orchestrator.orchestrator import Orchestrator
from tau2.registry import registry
from tau2.runner.build import build_agent, build_environment
from tau2.runner.language import apply_language_config
from tau2.utils.io_utils import load_file

import llm_retry
import name_lookup


class VietUserGymEnv(UserGymEnv):
    def __init__(
        self,
        domain: str,
        task_id: str,
        lang_id: str = "vi",
        lang_components: Optional[list[str]] = None,  # None = tất cả, giống CLI
        seed: Optional[int] = None,
        score_online: bool = True,
        **kwargs,
    ):
        # UserGymEnv mặc định max_steps=100, `tau2 run` mặc định DEFAULT_MAX_STEPS (200):
        # phải đồng bộ, nếu không người thật bị cắt hội thoại sớm hơn simulated user.
        kwargs.setdefault("max_steps", DEFAULT_MAX_STEPS)
        # 429/5xx của LLM agent: thử lại có backoff thay vì kết thúc phiên ngay (xem llm_retry.py)
        llm_retry.install()
        # QD4: tra cứu tên không phân biệt dấu (NCKH_NAME_LOOKUP, mặc định fold); sim + chấm điểm dùng cùng chế độ
        name_lookup.install()
        super().__init__(domain=domain, task_id=task_id, **kwargs)
        # Một RunConfig duy nhất làm nguồn sự thật, cùng kiểu với `tau2 run`
        self.run_config = TextRunConfig(
            domain=domain,
            lang_id=lang_id,
            lang_components=lang_components,
            llm_agent=self.agent_llm,
            llm_args_agent=self.agent_llm_args,
            max_steps=self.max_steps,
            **({"seed": seed} if seed is not None else {}),
        )
        # False: không chấm khi kết thúc (web), chấm offline bằng score_runs.py.
        # Lý do: reward_basis của đa số task có NL_ASSERTION -> cần LLM judge
        # (DEFAULT_LLM_NL_ASSERTIONS), không nên để người tham gia chờ / phụ thuộc judge.
        self.score_online = score_online
        self.greeting: Optional[str] = None
        self._env: Optional[Environment] = None

    # ---- assets ----
    def _get_environment(self) -> Environment:
        """Env đã áp policy/tools/DB bản dịch. Cache theo episode để agent,
        user và orchestrator dùng CHUNG một env (giống build_text_orchestrator)."""
        if self._env is None:
            env = build_environment(self.domain, solo_mode=False, env_kwargs={})
            self.greeting = apply_language_config(env, self.run_config)
            self._env = env
        return self._env

    def _get_task(self) -> Task:
        cfg = self.run_config
        if "tasks" in cfg.effective_lang_components:
            from seatau.translation.language import get_translated_asset_path

            path = get_translated_asset_path(
                self.domain, cfg.language_asset_id, "tasks.json"
            )
            if cfg.language_asset_id in str(path) and path.exists():
                raw = load_file(path)
                if isinstance(raw, dict) and "tasks" in raw:
                    raw = raw["tasks"]
                for t in raw:
                    if str(t.get("id")) == str(self.task_id):
                        return Task.model_validate(t)
                raise ValueError(f"Task {self.task_id} không có trong {path}")
        return super()._get_task()

    # ---- orchestrator ----
    def _get_orchestrator(self) -> Orchestrator:
        self._env = None  # env mới cho mỗi episode (DB sạch)
        cfg = self.run_config
        env = self._get_environment()
        task = self._get_task()
        agent = build_agent(
            cfg.effective_agent,
            env,
            llm=cfg.llm_agent,
            llm_args=cfg.llm_args_agent,
            task=task,
            solo_mode=False,
        )
        try:
            user_tools = env.get_user_tools(include=task.user_tools) or None
        except Exception:
            user_tools = None
        # Người thật đọc kịch bản trên web; instructions ở đây chỉ để log.
        user = GymUser(tools=user_tools, instructions=task.user_scenario)
        return Orchestrator(
            domain=self.domain,
            agent=agent,
            user=user,
            environment=env,
            task=task,
            max_steps=cfg.effective_max_steps,
            max_errors=cfg.max_errors,
            seed=cfg.seed,
            solo_mode=False,
            validate_communication=cfg.enforce_communication_protocol,
            timeout=cfg.timeout,
            greeting=self.greeting,
        )

    # ---- reward ----
    def _get_reward(self) -> tuple[float, str]:
        if self._simulation_run is None or not self.score_online:
            return 0.0, "{}"
        cfg = self.run_config
        res = evaluate_simulation(
            simulation=self._simulation_run,
            task=self._get_task(),
            evaluation_type=EvaluationType.ALL,
            solo_mode=False,
            domain=self.domain,
            lang_id=cfg.lang_id,
            lang_components=sorted(cfg.effective_lang_components),
        )
        return res.reward, res.model_dump_json(indent=2)

    @property
    def simulation_run(self):
        """SimulationRun đầy đủ của episode vừa xong (để lưu JSON)."""
        return self._simulation_run

    # ---- step cho người thật ----
    def step(self, action: str):
        """Nhận TEXT THUẦN từ người thật.

        UserGymEnv.step gốc gọi parse_action_string, nên một câu người gõ như
        `doi_hang(abc)` hay một chuỗi JSON có thể bị hiểu thành tool call. Ở đây ta
        đưa thẳng UserMessage(content=text). Trả thêm info["agent_messages"]:
        chỉ các tin nhắn chữ của agent (không lộ tool call cho người tham gia).
        """
        if self._orchestrator is None:
            raise RuntimeError("Orchestrator not initialized. Call reset() first.")
        with self._lock:
            if self._simulation_done.is_set():
                info = self._get_info()
                info["agent_messages"] = []
                return "", 0.0, True, False, info
            self._user.set_action(UserMessage(role="user", content=action))
            while not self._simulation_done.is_set() and not self._user.is_user_turn:
                self._simulation_done.wait(timeout=0.01)
            terminated = self._simulation_done.is_set()
            obs_msgs = list(self._user.observation or [])
            reward, reward_info = self._get_reward() if terminated else (0.0, "{}")
            info = self._get_info()
            info["reward_info"] = reward_info
            # observation là TOÀN BỘ lịch sử -> chỉ lấy phần sau tin nhắn cuối của user
            last_user = max((i for i, m in enumerate(obs_msgs) if isinstance(m, UserMessage)), default=-1)
            info["agent_messages"] = self.agent_texts(obs_msgs[last_user + 1:])
            return self._format_observation(obs_msgs), reward, terminated, False, info

    @staticmethod
    def agent_texts(messages) -> list[str]:
        return [
            m.content
            for m in messages
            if isinstance(m, AssistantMessage) and m.content and not m.is_tool_call()
        ]

    def initial_agent_messages(self) -> list[str]:
        """Tin nhắn chữ của agent ngay sau reset() (lời chào)."""
        return self.agent_texts(list(self._user.observation or []))
