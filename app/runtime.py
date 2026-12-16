"""Quản lý env đang chạy (mỗi session 1 VietUserGymEnv trong RAM) + run_config."""
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import settings

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "viet_gym"))
from viet_gym_env import VietUserGymEnv  # noqa: E402
import name_lookup  # noqa: E402

from tau2.user.base import STOP  # noqa: E402
from tau2.utils.utils import DATA_DIR  # noqa: E402


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else None


def _pkg_version(name: str) -> str:
    try:
        from importlib.metadata import version
        return version(name)
    except Exception:
        return "unknown"


def usage_totals(messages) -> dict:
    """Tổng chi phí + token + số lần retry LLM của agent trên danh sách message (AssistantMessage có cost/usage)."""
    cost, pt, ct, rt = 0.0, 0, 0, 0
    for m in messages:
        if getattr(m, "role", None) != "assistant":
            continue
        cost += m.cost or 0.0
        u = m.usage or {}
        pt += u.get("prompt_tokens") or 0
        ct += u.get("completion_tokens") or 0
        rt += int(u.get("nckh_llm_retries") or 0)
    return {"agent_cost": cost, "prompt_tokens": pt, "completion_tokens": ct, "llm_retries": rt}


def build_run_config(task_plan: dict) -> tuple[str, dict]:
    """Mọi thứ ảnh hưởng tới kết quả. Đổi bất kỳ trường nào -> config_hash mới."""
    try:
        commit = subprocess.run(["git", "-C", str(settings.SEATAU_DIR), "rev-parse", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = settings.SEATAU_COMMIT or "unknown"
    probe = VietUserGymEnv(domain="retail", task_id="0", lang_id=settings.LANG_ID,
                           agent_llm=settings.AGENT_LLM, agent_llm_args=settings.AGENT_LLM_ARGS,
                           seed=settings.SEED)
    rc = probe.run_config
    domains = sorted({t["domain"] for t in task_plan["tasks"]} | {task_plan["practice"]["domain"]})
    assets = {}
    for d in domains:
        root = DATA_DIR / "tau2" / "domains" / d / settings.LANG_ID
        assets[d] = {f: _sha(root / f) for f in ("policy.md", "tools.json", "db.json", "tasks.json")}
    cfg = {
        "seatau_commit": commit,
        "app_commit": os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("NCKH_APP_COMMIT") or "unknown",
        "python": sys.version.split()[0],
        "litellm": _pkg_version("litellm"),
        "demo": settings.DEMO,
        "agent_llm": rc.llm_agent,
        "agent_llm_args": rc.llm_args_agent,
        "seed": rc.seed,
        "lang_id": rc.lang_id,
        "lang_components": sorted(rc.effective_lang_components),
        "max_steps": rc.effective_max_steps,
        "max_errors": rc.max_errors,
        "typing_mode": settings.TYPING_MODE,
        "tasks_per_participant": settings.TASKS_PER_PARTICIPANT,
        "task_plan": task_plan,
        "asset_sha256_16": assets,
        "vietnamize": _vietnamize_info(),
        "name_lookup": name_lookup.info(),
    }
    h = hashlib.sha256(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    return h, cfg


def _vietnamize_info() -> dict | None:
    """Nếu TAU2_DATA_DIR là overlay Việt hóa (scripts/vietnamize), ghi phiên bản + seed + hash vào run_config."""
    p = DATA_DIR / "nckh_vietnamize_manifest.json"
    if not p.exists():
        return None
    m = json.loads(p.read_text(encoding="utf-8"))
    return {k: m.get(k) for k in ("version", "seed", "domains", "lang", "out", "vi_names_sha256")}


class Live:
    def __init__(self, env: VietUserGymEnv):
        self.env = env
        self.busy = threading.Lock()
        self.last_active = time.time()
        self.n_turns = 0
        self.cost = 0.0  # chi phí agent tích lũy (USD) của phiên
        self.retries = 0  # số lần retry LLM (429/5xx) tích lũy của phiên
        self.transcript: list[tuple[str, str]] = []  # (role, text) để hiển thị lại khi F5


class EnvManager:
    def __init__(self):
        self._live: dict[str, Live] = {}
        self._lock = threading.Lock()

    def count(self) -> int:
        with self._lock:
            return len(self._live)

    def get(self, sid: str) -> Live | None:
        with self._lock:
            return self._live.get(sid)

    def start(self, sid: str, domain: str, task_id: str) -> tuple[Live, list[str]]:
        with self._lock:
            if sid in self._live:
                return self._live[sid], []
            if len(self._live) >= settings.MAX_ACTIVE_SESSIONS:
                raise RuntimeError("busy")
        env = VietUserGymEnv(domain=domain, task_id=task_id, lang_id=settings.LANG_ID,
                             agent_llm=settings.AGENT_LLM, agent_llm_args=dict(settings.AGENT_LLM_ARGS),
                             seed=settings.SEED, score_online=settings.SCORE_ONLINE)
        env.reset(seed=settings.SEED)
        live = Live(env)
        greet = env.initial_agent_messages()
        live.transcript += [("agent", t) for t in greet]
        with self._lock:
            self._live[sid] = live
        return live, greet

    def drop(self, sid: str):
        with self._lock:
            self._live.pop(sid, None)

    def idle(self, timeout_s: int) -> list[str]:
        now = time.time()
        with self._lock:
            return [s for s, l in self._live.items() if now - l.last_active > timeout_s]


STOP_TOKEN = STOP
