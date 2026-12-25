"""Unified data loader for real human exports (web /admin/export) and simulated user runs.

Real-user export contract (`docs/data_contract.md`, schema 1.2):
  Zip archive (`nckh_export_<config_hash>_<stamp>.zip`) or extracted directory containing:
    - `SCHEMA_VERSION`: e.g. `1.2`
    - `run_config.jsonl`: {"config_hash", "config_json" (JSON str), "created_at"}
    - `participants.csv/.jsonl`: pid, consent_version, consent_iso, finished,
        age_band, region, device, ime, habit, shop_freq, share_public (1.2)
    - `sessions.csv/.jsonl`: id, participant (=pid), config_hash, domain, task_id,
        position, is_practice, typing_condition, started_at, ended_at,
        end_reason, n_user_turns, reward, agent_cost, prompt_tokens, completion_tokens,
        agent_llm, error, started_iso, ended_iso, llm_retries (1.1)
    - `turns.csv/.jsonl`: session_id, turn, sent_at, n_chars, diacritic_ratio,
        compose_ms, n_deletes, n_paste_blocked, agent_latency_ms, agent_cost,
        sent_iso, llm_retries (1.1)
    - `post_task.csv/.jsonl`: session_id, solved, satisfaction, scenario_clear,
        followed_typing, comment, created_iso
    - `scores.csv/.jsonl`: offline SEATauBench evaluation results (`app/score_runs.py`)
    - `withdrawn.csv/.jsonl` (1.2): withdrawn `session_id`s (MUST be excluded from analysis)
    - `runs/<session_id>.json`: full tau2 SimulationRun JSON
    - `runs_partial/<session_id>.json`: partial transcript JSON

Simulated-user contract (per `docs/decisions/qd5_sim_analysis_boundary.md`, no `sim` import):
  Primary: `sim-interface-v1` directory produced by `sim/` containing:
    - `manifest.json` (`schema_version: "sim-interface-v1"`, `seatau_commit`, ...)
    - `sim_runs.jsonl` (one `SimRunRecord` per line)
    - `sim_turns.jsonl` (optional, one `SimTurnRecord` per line)
  Fallback: raw tau2 Results JSON files (with optional `run_manifest.json`).
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from .metrics import compute_task_pass_k, diacritic_ratio, is_successful, summarize_pass_k

NORMAL_END_REASONS = frozenset({"user_end", "agent_end", "max_steps", "user_stop", "agent_stop"})

# Tasks where a passive agent still passes DB check (docs/data_contract.md §5)
KNOWN_PASSIVE_DB_PASS = frozenset(
    {"retail:67", "airline:41", "airline:36", "airline:1", "airline:45"}
)

CONDITION_ALIASES = {
    "co_dau": "co_dau",
    "khong_dau": "khong_dau",
    "tu_nhien": "tu_nhien",
    "default": "default",
    # Aliases from sim/interface.py (feat/sim-vi-guidelines-rq6)
    "diacritics": "co_dau",
    "no_diacritics": "khong_dau",
    "natural": "tu_nhien",
}


def normalize_condition(cond: Any) -> str:
    s = str(cond or "default").strip().lower()
    return CONDITION_ALIASES.get(s, s)


UNIFIED_COLUMNS = [
    "episode_id",
    "source",               # "sim" | "real"
    "model",                # user model id (sim) or "human" (real)
    "model_family",         # qwen | openai | anthropic | google | deepseek | human | ...
    "agent_llm",
    "participant_id",       # salted pid (real) or synthetic sim cluster id (sim)
    "domain",               # retail | airline
    "task_id",              # string id within domain, e.g. "67"
    "task_key",             # "{domain}:{task_id}", e.g. "retail:67"
    "passive_db_pass",      # 1 if passive agent passes DB check (data_contract §5), 0 else
    "condition",            # co_dau | khong_dau | tu_nhien | default
    "trial_id",             # trial index (sim) or position (real)
    "position",             # 1..k for real, NaN for sim
    "is_practice",          # 0 | 1
    "completed",            # 1 if normal termination, 0 otherwise
    "end_reason",
    "reward",               # float in [0, 1] or NaN if unscored
    "success",              # 1.0 if is_successful(reward), 0.0 else, NaN if unscored
    "eval_type",            # all | env (from scores.csv)
    "judge_llm",            # NL_ASSERTION judge model (from scores.csv)
    "reward_basis",         # e.g. DB,NL_ASSERTION
    "db_reward",
    "nl_reward",
    "communicate_reward",
    "language_correctness",
    "n_user_turns",
    "mean_diacritic_ratio", # manipulation check metric (0..1)
    "mean_chars_per_turn",
    "mean_compose_ms",
    "total_deletes",
    "total_paste_blocked",
    "mean_agent_latency_ms",
    "agent_cost",
    "user_cost",
    "prompt_tokens",
    "completion_tokens",
    "duration_s",
    "llm_retries",          # schema 1.1: total LLM retries in session (NaN if pre-1.1 or sim)
    # Real-user covariates (NaN for sim)
    "region",
    "age_band",
    "device",
    "ime",
    "habit",
    "shop_freq",
    "share_public",         # schema 1.2: 1 = consented to public anonymized release, 0/NaN = controlled only
    "solved_self_report",
    "satisfaction",
    "scenario_clear",
    "followed_typing",
    # Reproducibility metadata (data_contract §3-4)
    "seatau_commit",
    "tau2_data_dir",
    "schema_version",
    "config_hash",
]


def _safe_float(val: Any) -> float:
    if val is None or val == "":
        return float("nan")
    try:
        return float(val)
    except (TypeError, ValueError):
        return float("nan")


def _safe_int(val: Any) -> float:
    if val is None or val == "":
        return float("nan")
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return float("nan")


def _read_jsonl_text(text: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _read_csv_text(text: str) -> list[dict[str, Any]]:
    return list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))


class _ExportReader:
    """Uniform reader over either a zip export or an unpacked export directory."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._zf: zipfile.ZipFile | None = None
        if self.path.is_file() and self.path.suffix.lower() == ".zip":
            self._zf = zipfile.ZipFile(self.path, "r")
            self._names = set(self._zf.namelist())
        elif self.path.is_dir():
            self._names = {
                p.relative_to(self.path).as_posix()
                for p in self.path.rglob("*")
                if p.is_file()
            }
        else:
            raise FileNotFoundError(f"Real export path not found: {self.path}")

    def __enter__(self) -> "_ExportReader":
        return self

    def __exit__(self, *exc) -> None:
        if self._zf is not None:
            self._zf.close()

    def exists(self, rel: str) -> bool:
        return rel in self._names

    def read_text(self, rel: str) -> str:
        if self._zf is not None:
            return self._zf.read(rel).decode("utf-8-sig")
        return (self.path / rel).read_text(encoding="utf-8-sig")

    def read_table(self, name: str) -> list[dict[str, Any]]:
        if self.exists(f"{name}.jsonl"):
            return _read_jsonl_text(self.read_text(f"{name}.jsonl"))
        if self.exists(f"{name}.csv"):
            return _read_csv_text(self.read_text(f"{name}.csv"))
        return []


def _user_message_stats(messages: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Compute n_user_turns, mean_diacritic_ratio, mean_chars_per_turn from tau2 messages."""
    ratios: list[float] = []
    lengths: list[int] = []
    n_turns = 0
    for m in messages or []:
        if m.get("role") != "user":
            continue
        content = (m.get("content") or "").strip()
        if not content:
            continue
        # Strip control tokens before measuring diacritics
        cleaned = (
            content.replace("###STOP###", "")
            .replace("###OUT-OF-SCOPE###", "")
            .replace("###TRANSFER###", "")
            .strip()
        )
        n_turns += 1
        if cleaned:
            lengths.append(len(cleaned))
            r = diacritic_ratio(cleaned)
            if r is not None:
                ratios.append(r)
    return {
        "n_user_turns": float(n_turns),
        "mean_diacritic_ratio": float(np.mean(ratios)) if ratios else float("nan"),
        "mean_chars_per_turn": float(np.mean(lengths)) if lengths else float("nan"),
    }


def _agent_token_stats(messages: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Sum prompt/completion tokens & costs from assistant messages in a tau2 SimulationRun."""
    pt, ct = 0, 0
    has_usage = False
    for m in messages or []:
        if m.get("role") != "assistant":
            continue
        u = m.get("usage") or {}
        if u:
            has_usage = True
            pt += int(u.get("prompt_tokens") or 0)
            ct += int(u.get("completion_tokens") or 0)
    return {
        "prompt_tokens": float(pt) if has_usage else float("nan"),
        "completion_tokens": float(ct) if has_usage else float("nan"),
    }


def load_real_export(
    path: str | Path,
    *,
    include_practice: bool = False,
    only_completed: bool = False,
    allow_stub_judge: bool = False,
) -> pd.DataFrame:
    """Load real-user sessions from a web `/admin/export` zip or directory (data_contract 1.0–1.2)."""
    with _ExportReader(path) as reader:
        schema_version = (
            reader.read_text("SCHEMA_VERSION").strip() if reader.exists("SCHEMA_VERSION") else "0.9"
        )
        sessions = reader.read_table("sessions")
        participants = reader.read_table("participants")
        turns = reader.read_table("turns")
        post_task = reader.read_table("post_task")
        scores = reader.read_table("scores")  # data_contract v1.0+
        withdrawn = reader.read_table("withdrawn")  # data_contract v1.2+
        run_configs = reader.read_table("run_config")

        withdrawn_sids = {str(w.get("session_id")) for w in withdrawn if w.get("session_id")}

        cfg_by_hash: dict[str, dict[str, Any]] = {}
        passive_keys = set(KNOWN_PASSIVE_DB_PASS)
        for rc in run_configs:
            raw_cfg = rc.get("config_json")
            if isinstance(raw_cfg, str):
                try:
                    raw_cfg = json.loads(raw_cfg)
                except json.JSONDecodeError:
                    raw_cfg = {}
            cfg_by_hash[str(rc.get("config_hash", ""))] = raw_cfg or {}
            tp = (raw_cfg or {}).get("task_plan") or {}
            for t in tp.get("tasks") or []:
                if t.get("passive_db_pass"):
                    passive_keys.add(f"{t['domain']}:{t['task_id']}")

        part_by_pid = {str(p.get("pid")): p for p in participants if p.get("pid")}
        post_by_sid = {str(p.get("session_id")): p for p in post_task if p.get("session_id")}
        score_by_sid = {str(sc.get("session_id")): sc for sc in scores if sc.get("session_id")}

        turns_by_sid: dict[str, list[dict[str, Any]]] = {}
        for t in turns:
            sid = str(t.get("session_id", ""))
            turns_by_sid.setdefault(sid, []).append(t)

        rows: list[dict[str, Any]] = []
        for s in sessions:
            is_prac = int(float(s.get("is_practice") or 0))
            if is_prac == 1 and not include_practice:
                continue

            sid = str(s["id"])
            if sid in withdrawn_sids:
                # Per docs/data_contract.md §1 (schema 1.2): MUST exclude withdrawn sessions
                continue
            pid = str(s["participant"])
            domain = str(s["domain"])
            task_id = str(s["task_id"])
            task_key = f"{domain}:{task_id}"
            end_reason = s.get("end_reason") or ""
            completed = int(end_reason in NORMAL_END_REASONS)
            if only_completed and not completed:
                continue

            sc = score_by_sid.get(sid, {})
            judge_llm = str(sc.get("judge_llm") or "")
            if judge_llm == "stub" and not allow_stub_judge:
                # Per docs/data_contract.md §3: stub judge is invalid for analysis
                reward = float("nan")
            else:
                reward = _safe_float(sc.get("reward")) if sc.get("reward") not in (None, "") else _safe_float(s.get("reward"))

            # Fallback: if session & scores reward are missing, check runs/<sid>.json reward_info
            run_json_rel = f"runs/{sid}.json"
            if np.isnan(reward) and judge_llm != "stub" and reader.exists(run_json_rel):
                try:
                    run_obj = json.loads(reader.read_text(run_json_rel))
                    ri = run_obj.get("reward_info") or {}
                    if "reward" in ri and ri["reward"] is not None:
                        reward = _safe_float(ri["reward"])
                except Exception:
                    pass

            s_turns = turns_by_sid.get(sid, [])
            dr_vals = [_safe_float(t.get("diacritic_ratio")) for t in s_turns]
            dr_vals = [v for v in dr_vals if not np.isnan(v)]
            char_vals = [_safe_float(t.get("n_chars")) for t in s_turns]
            char_vals = [v for v in char_vals if not np.isnan(v)]
            comp_vals = [_safe_float(t.get("compose_ms")) for t in s_turns]
            comp_vals = [v for v in comp_vals if not np.isnan(v)]
            lat_vals = [_safe_float(t.get("agent_latency_ms")) for t in s_turns]
            lat_vals = [v for v in lat_vals if not np.isnan(v)]
            del_vals = [_safe_float(t.get("n_deletes")) for t in s_turns]
            del_vals = [v for v in del_vals if not np.isnan(v)]
            paste_vals = [_safe_float(t.get("n_paste_blocked")) for t in s_turns]
            paste_vals = [v for v in paste_vals if not np.isnan(v)]
            turn_retry_vals = [_safe_float(t.get("llm_retries")) for t in s_turns]
            turn_retry_vals = [v for v in turn_retry_vals if not np.isnan(v)]
            session_retries = _safe_float(s.get("llm_retries"))
            if np.isnan(session_retries) and turn_retry_vals:
                session_retries = float(np.sum(turn_retry_vals))

            started_at = _safe_float(s.get("started_at"))
            ended_at = _safe_float(s.get("ended_at"))
            duration_s = (
                ended_at - started_at
                if (not np.isnan(started_at) and not np.isnan(ended_at))
                else float("nan")
            )

            pinfo = part_by_pid.get(pid, {})
            post = post_by_sid.get(sid, {})
            cfg_hash = str(s.get("config_hash") or "")
            cfg = cfg_by_hash.get(cfg_hash, {})

            rows.append(
                {
                    "episode_id": sid,
                    "source": "real",
                    "model": "human",
                    "model_family": "human",
                    "agent_llm": s.get("agent_llm") or cfg.get("agent_llm") or "",
                    "participant_id": pid,
                    "domain": domain,
                    "task_id": task_id,
                    "task_key": task_key,
                    "passive_db_pass": int(task_key in passive_keys),
                    "condition": normalize_condition(s.get("typing_condition") or "tu_nhien"),
                    "trial_id": _safe_int(s.get("position")),
                    "position": _safe_int(s.get("position")),
                    "is_practice": is_prac,
                    "completed": completed,
                    "end_reason": end_reason,
                    "reward": reward,
                    "success": is_successful(reward),
                    "eval_type": sc.get("eval_type") or "",
                    "judge_llm": judge_llm,
                    "reward_basis": sc.get("reward_basis") or "",
                    "db_reward": _safe_float(sc.get("db_reward")),
                    "nl_reward": _safe_float(sc.get("nl_reward")),
                    "communicate_reward": _safe_float(sc.get("communicate_reward")),
                    "language_correctness": _safe_float(sc.get("language_correctness")),
                    "n_user_turns": _safe_float(s.get("n_user_turns"))
                    if s.get("n_user_turns") not in (None, "")
                    else float(len(s_turns)),
                    "mean_diacritic_ratio": float(np.mean(dr_vals)) if dr_vals else float("nan"),
                    "mean_chars_per_turn": float(np.mean(char_vals)) if char_vals else float("nan"),
                    "mean_compose_ms": float(np.mean(comp_vals)) if comp_vals else float("nan"),
                    "total_deletes": float(np.sum(del_vals)) if del_vals else float("nan"),
                    "total_paste_blocked": float(np.sum(paste_vals)) if paste_vals else float("nan"),
                    "mean_agent_latency_ms": float(np.mean(lat_vals)) if lat_vals else float("nan"),
                    "agent_cost": _safe_float(s.get("agent_cost")),
                    "user_cost": 0.0,
                    "prompt_tokens": _safe_float(s.get("prompt_tokens")),
                    "completion_tokens": _safe_float(s.get("completion_tokens")),
                    "duration_s": duration_s,
                    "llm_retries": session_retries,
                    "region": pinfo.get("region"),
                    "age_band": pinfo.get("age_band"),
                    "device": pinfo.get("device"),
                    "ime": pinfo.get("ime"),
                    "habit": pinfo.get("habit"),
                    "shop_freq": pinfo.get("shop_freq"),
                    "share_public": _safe_int(pinfo.get("share_public")),
                    "solved_self_report": post.get("solved"),
                    "satisfaction": _safe_float(post.get("satisfaction")),
                    "scenario_clear": post.get("scenario_clear"),
                    "followed_typing": post.get("followed_typing"),
                    "seatau_commit": sc.get("seatau_commit") or cfg.get("seatau_commit", ""),
                    "tau2_data_dir": sc.get("tau2_data_dir") or "",
                    "schema_version": schema_version,
                    "config_hash": cfg_hash,
                }
            )

    df = pd.DataFrame(rows, columns=UNIFIED_COLUMNS)
    return df


def _infer_model_family(model_name: str) -> str:
    low = (model_name or "").lower()
    for key, fam in (
        ("qwen", "qwen"),
        ("gpt", "openai"),
        ("o1", "openai"),
        ("o3", "openai"),
        ("o4", "openai"),
        ("claude", "anthropic"),
        ("gemini", "google"),
        ("deepseek", "deepseek"),
        ("llama", "meta"),
    ):
        if key in low:
            return fam
    return "other"


def _load_tau2_results_file(
    results_path: Path,
    manifest: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    raw = json.loads(results_path.read_text(encoding="utf-8"))
    info = raw.get("info") or {}
    env_info = info.get("environment_info") or {}
    agent_info = info.get("agent_info") or {}
    user_info = info.get("user_info") or {}

    m = manifest or {}
    domain = str(m.get("domain") or env_info.get("domain_name") or raw.get("domain") or "unknown")
    user_llm = str(m.get("user_model_id") or m.get("user_llm") or user_info.get("llm") or "unknown_sim")
    model_family = str(m.get("model_family") or _infer_model_family(user_llm))
    agent_llm = str(m.get("agent_llm") or agent_info.get("llm") or "")
    condition = normalize_condition(m.get("condition") or m.get("typing_condition") or "default")
    seatau_commit = str(m.get("seatau_commit") or info.get("git_commit") or "")
    config_hash = str(m.get("config_hash") or "")
    judge_llm = str(m.get("judge_llm") or "")
    tau2_data_dir = str(m.get("tau2_data_dir") or "")

    rows: list[dict[str, Any]] = []
    for idx, sim in enumerate(raw.get("simulations") or []):
        task_id = str(sim.get("task_id"))
        task_key = f"{domain}:{task_id}"
        trial = sim.get("trial")
        if trial is None:
            trial = idx
        sim_id = str(sim.get("id") or f"{user_llm}_{condition}_{domain}_{task_id}_t{trial}")
        ri = sim.get("reward_info") or {}
        reward = _safe_float(ri.get("reward"))
        term = str(sim.get("termination_reason") or "")
        completed = int(term in NORMAL_END_REASONS)
        msgs = sim.get("messages") or []
        ustats = _user_message_stats(msgs)
        tstats = _agent_token_stats(msgs)

        rows.append(
            {
                "episode_id": sim_id,
                "source": "sim",
                "model": user_llm,
                "model_family": model_family,
                "agent_llm": agent_llm,
                # Synthetic cluster ID per (model, condition, trial) for joint mixed-effects models
                "participant_id": f"sim:{user_llm}:{condition}:t{trial}",
                "domain": domain,
                "task_id": task_id,
                "task_key": task_key,
                "passive_db_pass": int(task_key in KNOWN_PASSIVE_DB_PASS),
                "condition": condition,
                "trial_id": int(trial),
                "position": float("nan"),
                "is_practice": 0,
                "completed": completed,
                "end_reason": term,
                "reward": reward,
                "success": is_successful(reward),
                "eval_type": str(m.get("eval_type") or "all"),
                "judge_llm": judge_llm,
                "reward_basis": ",".join(ri.get("reward_basis") or []) if isinstance(ri.get("reward_basis"), list) else str(ri.get("reward_basis") or ""),
                "db_reward": _safe_float((ri.get("db_check") or {}).get("db_reward") if isinstance(ri.get("db_check"), dict) else None),
                "nl_reward": float("nan"),
                "communicate_reward": float("nan"),
                "language_correctness": float("nan"),
                "n_user_turns": ustats["n_user_turns"],
                "mean_diacritic_ratio": ustats["mean_diacritic_ratio"],
                "mean_chars_per_turn": ustats["mean_chars_per_turn"],
                "mean_compose_ms": float("nan"),
                "total_deletes": float("nan"),
                "total_paste_blocked": float("nan"),
                "mean_agent_latency_ms": float("nan"),
                "agent_cost": _safe_float(sim.get("agent_cost")),
                "user_cost": _safe_float(sim.get("user_cost")),
                "prompt_tokens": tstats["prompt_tokens"],
                "completion_tokens": tstats["completion_tokens"],
                "duration_s": _safe_float(sim.get("duration")),
                "llm_retries": float("nan"),
                "region": None,
                "age_band": None,
                "device": None,
                "ime": None,
                "habit": None,
                "shop_freq": None,
                "share_public": float("nan"),
                "solved_self_report": None,
                "satisfaction": float("nan"),
                "scenario_clear": None,
                "followed_typing": None,
                "seatau_commit": seatau_commit,
                "tau2_data_dir": tau2_data_dir,
                "schema_version": "tau2-results",
                "config_hash": config_hash,
            }
        )
    return rows


def check_sim_real_parity(df: pd.DataFrame) -> dict[str, Any]:
    """Verify scoring parity between sim and real per `docs/data_contract.md` §3."""
    real = df[df["source"] == "real"]
    sim = df[df["source"] == "sim"]
    warnings_list: list[str] = []

    for col in ("seatau_commit", "judge_llm", "tau2_data_dir", "agent_llm"):
        r_vals = sorted({str(v) for v in real[col].dropna().unique() if str(v)})
        s_vals = sorted({str(v) for v in sim[col].dropna().unique() if str(v)})
        if r_vals and s_vals and set(r_vals) != set(s_vals):
            warnings_list.append(f"Parity mismatch on `{col}`: real={r_vals} vs sim={s_vals}")

    return {"ok": len(warnings_list) == 0, "warnings": warnings_list}


def _load_sim_interface_v1(
    runs_path: Path,
    manifest: dict[str, Any] | None = None,
    turns_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Read `sim_runs.jsonl` (+ optional `sim_turns.jsonl` & `manifest.json`) without importing `sim`."""
    m = manifest or {}
    runs = _read_jsonl_text(runs_path.read_text(encoding="utf-8-sig"))

    turns_by_rid: dict[str, list[dict[str, Any]]] = {}
    if turns_path is not None and turns_path.exists():
        for t in _read_jsonl_text(turns_path.read_text(encoding="utf-8-sig")):
            rid = str(t.get("run_id") or "")
            if rid:
                turns_by_rid.setdefault(rid, []).append(t)

    rows: list[dict[str, Any]] = []
    for idx, r in enumerate(runs):
        run_id = str(r.get("run_id") or f"sim_v1_{idx}")
        domain = str(r.get("domain") or "unknown")
        task_id = str(r.get("task_id") or "")
        task_key = f"{domain}:{task_id}"
        user_llm = str(r.get("user_llm") or "unknown_sim")
        model_family = _infer_model_family(user_llm)
        agent_llm = str(r.get("agent_llm") or "")
        condition = normalize_condition(r.get("typing_condition") or "default")
        trial = _safe_int(r.get("trial"))
        if np.isnan(trial):
            trial = idx
        term = str(r.get("termination_reason") or "")
        completed = int(term in NORMAL_END_REASONS)
        reward = _safe_float(r.get("reward"))

        r_turns = [t for t in turns_by_rid.get(run_id, []) if t.get("role") == "user"]
        char_vals = [_safe_float(t.get("n_chars")) for t in r_turns]
        char_vals = [v for v in char_vals if not np.isnan(v)]
        mean_dr = _safe_float(r.get("mean_diacritic_ratio"))
        if np.isnan(mean_dr) and r_turns:
            dr_vals = [_safe_float(t.get("diacritic_ratio")) for t in r_turns]
            dr_vals = [v for v in dr_vals if not np.isnan(v)]
            mean_dr = float(np.mean(dr_vals)) if dr_vals else float("nan")

        rows.append(
            {
                "episode_id": run_id,
                "source": "sim",
                "model": user_llm,
                "model_family": model_family,
                "agent_llm": agent_llm,
                "participant_id": f"sim:{user_llm}:{condition}:t{int(trial)}",
                "domain": domain,
                "task_id": task_id,
                "task_key": task_key,
                "passive_db_pass": int(task_key in KNOWN_PASSIVE_DB_PASS),
                "condition": condition,
                "trial_id": int(trial),
                "position": float("nan"),
                "is_practice": 0,
                "completed": completed,
                "end_reason": term,
                "reward": reward,
                "success": is_successful(reward),
                "eval_type": str(r.get("eval_type") or m.get("eval_type") or "all"),
                "judge_llm": str(r.get("judge_llm") or m.get("judge_llm") or ""),
                "reward_basis": str(r.get("reward_basis") or ""),
                "db_reward": _safe_float(r.get("db_reward")),
                "nl_reward": _safe_float(r.get("nl_reward")),
                "communicate_reward": _safe_float(r.get("communicate_reward")),
                "language_correctness": _safe_float(r.get("language_correctness")),
                "n_user_turns": _safe_float(r.get("n_user_turns")),
                "mean_diacritic_ratio": mean_dr,
                "mean_chars_per_turn": float(np.mean(char_vals)) if char_vals else float("nan"),
                "mean_compose_ms": float("nan"),
                "total_deletes": float("nan"),
                "total_paste_blocked": float("nan"),
                "mean_agent_latency_ms": float("nan"),
                "agent_cost": _safe_float(r.get("agent_cost_usd")),
                "user_cost": _safe_float(r.get("user_cost_usd")),
                "prompt_tokens": _safe_float(r.get("prompt_tokens")),
                "completion_tokens": _safe_float(r.get("completion_tokens")),
                "duration_s": _safe_float(r.get("duration_s")),
                "llm_retries": float("nan"),
                "region": None,
                "age_band": None,
                "device": None,
                "ime": None,
                "habit": None,
                "shop_freq": None,
                "share_public": float("nan"),
                "solved_self_report": None,
                "satisfaction": float("nan"),
                "scenario_clear": None,
                "followed_typing": None,
                "seatau_commit": str(r.get("seatau_commit") or m.get("seatau_commit") or ""),
                "tau2_data_dir": str(r.get("tau2_data_dir") or m.get("tau2_data_dir") or ""),
                "schema_version": str(r.get("schema_version") or m.get("schema_version") or "sim-interface-v1"),
                "config_hash": str(r.get("guideline_sha256") or ""),
            }
        )
    return rows


def load_sim_results(paths: str | Path | Sequence[str | Path]) -> pd.DataFrame:
    """Load simulated user runs from `sim-interface-v1` dirs (`sim_runs.jsonl`) or tau2 Results JSON."""
    if isinstance(paths, (str, Path)):
        paths = [paths]

    all_rows: list[dict[str, Any]] = []
    seen_files: set[Path] = set()

    for raw_p in paths:
        p = Path(raw_p)
        if not p.exists():
            raise FileNotFoundError(f"Sim results path not found: {p}")

        if p.is_file():
            if p.name == "sim_runs.jsonl" or p.suffix.lower() == ".jsonl":
                mf_v1 = p.parent / "manifest.json"
                manifest = json.loads(mf_v1.read_text(encoding="utf-8")) if mf_v1.exists() else None
                turns_p = p.parent / "sim_turns.jsonl"
                all_rows.extend(_load_sim_interface_v1(p, manifest, turns_p if turns_p.exists() else None))
                continue
            manifest = None
            mf = p.parent / "run_manifest.json"
            if mf.exists():
                manifest = json.loads(mf.read_text(encoding="utf-8"))
            all_rows.extend(_load_tau2_results_file(p, manifest))
            continue

        # 1. Primary: `sim-interface-v1` directories (`sim_runs.jsonl` + optional `manifest.json`)
        for srf in sorted(p.rglob("sim_runs.jsonl")):
            resolved = srf.resolve()
            if resolved in seen_files:
                continue
            seen_files.add(resolved)
            mf_v1 = srf.parent / "manifest.json"
            manifest = json.loads(mf_v1.read_text(encoding="utf-8")) if mf_v1.exists() else None
            turns_p = srf.parent / "sim_turns.jsonl"
            all_rows.extend(_load_sim_interface_v1(srf, manifest, turns_p if turns_p.exists() else None))

        # 2. Fallback: legacy `run_manifest.json` + tau2 Results JSON
        manifests = sorted(p.rglob("run_manifest.json"))
        for mf in manifests:
            m = json.loads(mf.read_text(encoding="utf-8"))
            rf = m.get("results_file")
            if rf:
                cand = (mf.parent / rf).resolve() if not Path(rf).is_absolute() else Path(rf)
                if cand.exists() and cand not in seen_files:
                    seen_files.add(cand)
                    all_rows.extend(_load_tau2_results_file(cand, m))
            # Also support multi-file manifests (`runs: [{domain, results_file, ...}]`)
            for sub in m.get("runs") or []:
                srf = sub.get("results_file")
                if not srf:
                    continue
                cand = (mf.parent / srf).resolve() if not Path(srf).is_absolute() else Path(srf)
                if cand.exists() and cand not in seen_files:
                    seen_files.add(cand)
                    merged = {**m, **sub}
                    all_rows.extend(_load_tau2_results_file(cand, merged))

        # Fallback: any standalone tau2 Results JSON without a manifest
        for jf in sorted(p.rglob("*.json")):
            if jf.name == "run_manifest.json" or jf.resolve() in seen_files:
                continue
            try:
                head = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue
            if isinstance(head, dict) and isinstance(head.get("simulations"), list):
                seen_files.add(jf.resolve())
                all_rows.extend(_load_tau2_results_file(jf, None))

    return pd.DataFrame(all_rows, columns=UNIFIED_COLUMNS)


def load_unified(
    *,
    real_path: str | Path | None = None,
    sim_paths: str | Path | Sequence[str | Path] | None = None,
    include_practice: bool = False,
    only_completed: bool = False,
    task_plan_path: str | Path | None = None,
) -> pd.DataFrame:
    """Load real and/or simulated results into a single standardized DataFrame.

    If `task_plan_path` is provided, filters to tasks listed in `task_plan.json["tasks"]`
    (unless `include_practice=True`, in which case practice is also allowed).
    """
    frames: list[pd.DataFrame] = []
    if real_path is not None:
        frames.append(
            load_real_export(
                real_path,
                include_practice=include_practice,
                only_completed=only_completed,
            )
        )
    if sim_paths is not None:
        frames.append(load_sim_results(sim_paths))

    if not frames:
        return pd.DataFrame(columns=UNIFIED_COLUMNS)

    non_empty = [f for f in frames if not f.empty]
    if not non_empty:
        return pd.DataFrame(columns=UNIFIED_COLUMNS)
    df = pd.concat(non_empty, ignore_index=True)

    if task_plan_path is not None:
        plan = json.loads(Path(task_plan_path).read_text(encoding="utf-8"))
        allowed = {f"{t['domain']}:{t['task_id']}" for t in plan.get("tasks", [])}
        if include_practice and plan.get("practice"):
            pr = plan["practice"]
            allowed.add(f"{pr['domain']}:{pr['task_id']}")
        df = df[df["task_key"].isin(allowed)].reset_index(drop=True)

    return df


def build_unified_tables(
    df: pd.DataFrame,
    ks: Iterable[int] = (1, 2, 3, 4),
    n_boot: int = 2000,
    seed: int = 300,
) -> dict[str, pd.DataFrame]:
    """Return trial-level, task-level pass^k, and aggregated pass^k tables."""
    task_pass_k = compute_task_pass_k(df, group_cols=("source", "model", "condition"), ks=ks)
    summary_by_model_cond = summarize_pass_k(
        df, group_cols=("source", "model", "condition"), ks=ks, n_boot=n_boot, seed=seed
    )
    summary_by_source_cond = summarize_pass_k(
        df, group_cols=("source", "condition"), ks=ks, n_boot=n_boot, seed=seed
    )
    return {
        "trials": df,
        "task_pass_k": task_pass_k,
        "summary_by_model_condition": summary_by_model_cond,
        "summary_by_source_condition": summary_by_source_cond,
    }
