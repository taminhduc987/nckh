"""Simulated-user runner and API cost estimator for NCKH (SEATauBench `tau2 run --lang-id vi`).

Runs 4-5 user-simulator model families (with mandatory anchor `Qwen3-235B-A22B`) on the exact
same `app/task_plan.json`, agent LLM, and SEATauBench commit (`312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`)
as the human web app, with Vietnamese typing instruction variants (`co_dau`, `khong_dau`, `default`).

Safety & reproducibility guarantees:
  - Always estimate API cost (`--estimate-cost` or `--dry-run`) before spending budget.
  - Use `--pilot` to run ONLY 2 tasks (1 retail + 1 airline) before scaling up.
  - Verifies SEATauBench git commit matches `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`.
  - Injects `co_dau` / `khong_dau` user instructions at runtime without modifying SEATauBench files.
  - Saves a complete `run_manifest.json` (model IDs, args, prompt SHA-256, commit, seed, costs).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterator, Sequence

import yaml

ANALYSIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = ANALYSIS_DIR.parent
DEFAULT_CONFIG_PATH = ANALYSIS_DIR / "configs" / "sim_models.yaml"
DEFAULT_TASK_PLAN_PATH = REPO_ROOT / "app" / "task_plan.json"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git_head(repo_dir: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return out
    except Exception:
        return "unknown"


def _pkg_version(name: str) -> str:
    try:
        from importlib.metadata import version

        return version(name)
    except Exception:
        return "unknown"


def load_sim_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    return yaml.safe_load(config_path.read_text(encoding="utf-8"))


def load_tasks_from_plan(
    task_plan_path: Path = DEFAULT_TASK_PLAN_PATH,
    *,
    pilot: bool = False,
    pilot_tasks_cfg: list[dict[str, Any]] | None = None,
    max_tasks: int | None = None,
) -> list[dict[str, Any]]:
    plan = json.loads(task_plan_path.read_text(encoding="utf-8"))
    tasks = list(plan["tasks"])
    if pilot:
        if pilot_tasks_cfg:
            wanted = {(t["domain"], str(t["task_id"])) for t in pilot_tasks_cfg}
            selected = [t for t in tasks if (t["domain"], str(t["task_id"])) in wanted]
            if selected:
                return selected
        # Default pilot: 1 retail + 1 airline from task_plan.json
        retail = next((t for t in tasks if t["domain"] == "retail"), None)
        airline = next((t for t in tasks if t["domain"] == "airline"), None)
        return [t for t in (retail, airline) if t is not None]
    if max_tasks is not None:
        return tasks[:max_tasks]
    return tasks


def select_models(
    cfg: dict[str, Any],
    model_ids: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    all_models = cfg["user_models"]
    if not model_ids:
        return list(all_models)
    by_id = {m["id"]: m for m in all_models}
    missing = [mid for mid in model_ids if mid not in by_id]
    if missing:
        raise ValueError(f"Unknown model id(s): {missing}. Available: {list(by_id)}")
    return [by_id[mid] for mid in model_ids]


def load_condition_prompt(cfg: dict[str, Any], condition: str) -> tuple[str | None, Path | None]:
    conds = cfg.get("conditions") or {}
    if condition not in conds:
        raise ValueError(f"Unknown condition '{condition}'. Available: {list(conds)}")
    pf = conds[condition].get("prompt_file")
    if not pf:
        return None, None
    path = (ANALYSIS_DIR / pf).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip(), path


# ---------------------------------------------------------------------------
# API Cost Estimation
# ---------------------------------------------------------------------------
def estimate_run_cost(
    cfg: dict[str, Any],
    *,
    models: Sequence[dict[str, Any]],
    conditions: Sequence[str],
    n_tasks: int,
    num_trials: int,
    include_judge: bool = True,
) -> dict[str, Any]:
    """Estimate USD and VND API costs across agent + user + NL-assertion judge LLMs."""
    tok = cfg["token_estimates_per_episode"]
    ag_p = cfg["agent"]["pricing_usd_per_1m"]
    jg_p = cfg["judge"]["pricing_usd_per_1m"]
    usd_to_vnd = float(tok.get("usd_to_vnd", 25500))

    agent_per_ep = (
        tok["agent_input_tokens"] * ag_p["input"] + tok["agent_output_tokens"] * ag_p["output"]
    ) / 1e6
    judge_per_ep = (
        (tok["judge_input_tokens"] * jg_p["input"] + tok["judge_output_tokens"] * jg_p["output"]) / 1e6
        if include_judge
        else 0.0
    )

    episodes_per_model_cond = n_tasks * num_trials
    breakdown: list[dict[str, Any]] = []
    total_usd = 0.0
    total_episodes = 0

    for m in models:
        up = m["pricing_usd_per_1m"]
        user_per_ep = (
            tok["user_input_tokens"] * up["input"] + tok["user_output_tokens"] * up["output"]
        ) / 1e6
        ep_total = agent_per_ep + user_per_ep + judge_per_ep
        n_ep = episodes_per_model_cond * len(conditions)
        cost_m = ep_total * n_ep
        total_usd += cost_m
        total_episodes += n_ep
        breakdown.append(
            {
                "model_id": m["id"],
                "family": m["family"],
                "litellm_model": m["litellm_model"],
                "n_conditions": len(conditions),
                "episodes": n_ep,
                "cost_per_episode_usd": round(ep_total, 5),
                "agent_cost_usd": round(agent_per_ep * n_ep, 4),
                "user_cost_usd": round(user_per_ep * n_ep, 4),
                "judge_cost_usd": round(judge_per_ep * n_ep, 4),
                "total_usd": round(cost_m, 4),
                "total_vnd": int(round(cost_m * usd_to_vnd)),
            }
        )

    return {
        "n_tasks": n_tasks,
        "num_trials": num_trials,
        "conditions": list(conditions),
        "total_episodes": total_episodes,
        "agent_llm": cfg["agent"]["llm"],
        "judge_llm": cfg["judge"]["llm"] if include_judge else None,
        "token_assumptions": tok,
        "per_model": breakdown,
        "total_usd": round(total_usd, 4),
        "total_vnd": int(round(total_usd * usd_to_vnd)),
    }


def format_cost_table(est: dict[str, Any], title: str = "API Cost Estimate") -> str:
    lines = [
        f"=== {title} ===",
        f"Tasks: {est['n_tasks']} | Trials: {est['num_trials']} | Conditions: {', '.join(est['conditions'])} | "
        f"Total episodes: {est['total_episodes']}",
        f"Agent: {est['agent_llm']} | Judge: {est['judge_llm']}",
        "",
        f"{'Model ID':<20} {'Family':<10} {'Eps':>5} {'$/ep':>8} {'Agent$':>8} {'User$':>8} {'Judge$':>8} {'Total$':>9} {'Total VND':>12}",
        "-" * 96,
    ]
    for r in est["per_model"]:
        lines.append(
            f"{r['model_id']:<20} {r['family']:<10} {r['episodes']:>5} "
            f"{r['cost_per_episode_usd']:>8.4f} {r['agent_cost_usd']:>8.3f} "
            f"{r['user_cost_usd']:>8.3f} {r['judge_cost_usd']:>8.3f} "
            f"{r['total_usd']:>9.3f} {r['total_vnd']:>12,}"
        )
    lines.append("-" * 96)
    lines.append(f"{'TOTAL':<36} {est['total_episodes']:>5} {'':>35} {est['total_usd']:>9.3f} {est['total_vnd']:>12,}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# SEATauBench Runtime Integration (zero modification to SEATauBench repo)
# ---------------------------------------------------------------------------
def build_tau2_cli_command(
    *,
    domain: str,
    task_ids: Sequence[str],
    lang_id: str,
    agent_llm: str,
    agent_llm_args: dict[str, Any],
    user_llm: str,
    user_llm_args: dict[str, Any],
    num_trials: int,
    max_steps: int,
    max_errors: int,
    seed: int,
    save_to: Path,
    max_concurrency: int = 1,
) -> list[str]:
    """Construct the exact `tau2 run --lang-id vi ...` command for documentation & default runs."""
    return [
        "tau2",
        "run",
        "--domain",
        domain,
        "--lang-id",
        lang_id,
        "--task-ids",
        *[str(tid) for tid in task_ids],
        "--num-trials",
        str(num_trials),
        "--agent-llm",
        agent_llm,
        "--agent-llm-args",
        json.dumps(agent_llm_args, ensure_ascii=False),
        "--user-llm",
        user_llm,
        "--user-llm-args",
        json.dumps(user_llm_args, ensure_ascii=False),
        "--max-steps",
        str(max_steps),
        "--max-errors",
        str(max_errors),
        "--seed",
        str(seed),
        "--max-concurrency",
        str(max_concurrency),
        "--save-to",
        str(save_to),
    ]


@contextlib.contextmanager
def patch_seatau_user_instruction(extra_instruction: str | None) -> Iterator[None]:
    """Temporarily append Vietnamese typing instructions to SEATauBench's user_system_instruction.

    Hooks `tau2.runner.language._prepend_user_system_instruction` (and its import in
    `tau2.runner.build`) so SEATauBench commit 312f3e6 remains completely unmodified on disk.
    """
    if not extra_instruction:
        yield
        return

    import tau2.runner.build as tau2_build
    import tau2.runner.language as tau2_lang

    orig_fn = tau2_lang._prepend_user_system_instruction

    def _wrapped(instructions: str, *, runtime_lang_id=None, lang_components=None) -> str:
        base = orig_fn(
            instructions,
            runtime_lang_id=runtime_lang_id,
            lang_components=lang_components,
        )
        return f"{extra_instruction}\n\n{base}"

    tau2_lang._prepend_user_system_instruction = _wrapped
    tau2_build._prepend_user_system_instruction = _wrapped
    try:
        yield
    finally:
        tau2_lang._prepend_user_system_instruction = orig_fn
        tau2_build._prepend_user_system_instruction = orig_fn


def _run_domain_in_process(
    *,
    domain: str,
    task_ids: list[str],
    lang_id: str,
    agent_llm: str,
    agent_llm_args: dict[str, Any],
    user_llm: str,
    user_llm_args: dict[str, Any],
    num_trials: int,
    max_steps: int,
    max_errors: int,
    seed: int,
    save_to: Path,
    max_concurrency: int,
    extra_user_instruction: str | None,
) -> dict[str, Any]:
    """Execute `tau2.run.run_domain` with TextRunConfig matching `tau2 run --lang-id vi`."""
    from tau2.data_model.simulation import TextRunConfig
    from tau2.run import run_domain

    run_cfg = TextRunConfig(
        domain=domain,
        lang_id=lang_id,
        task_ids=task_ids,
        num_trials=num_trials,
        llm_agent=agent_llm,
        llm_args_agent=dict(agent_llm_args),
        llm_user=user_llm,
        llm_args_user=dict(user_llm_args),
        max_steps=max_steps,
        max_errors=max_errors,
        seed=seed,
        max_concurrency=max_concurrency,
        save_to=str(save_to),
    )
    with patch_seatau_user_instruction(extra_user_instruction):
        results = run_domain(run_cfg)

    # Ensure results are written to save_to (tau2 may also save under DATA_DIR/simulations)
    if not save_to.exists() and hasattr(results, "model_dump_json"):
        save_to.parent.mkdir(parents=True, exist_ok=True)
        save_to.write_text(results.model_dump_json(indent=2), encoding="utf-8")

    sims = getattr(results, "simulations", []) or []
    agent_cost = sum(float(getattr(s, "agent_cost", 0.0) or 0.0) for s in sims)
    user_cost = sum(float(getattr(s, "user_cost", 0.0) or 0.0) for s in sims)
    return {"n_simulations": len(sims), "agent_cost_usd": agent_cost, "user_cost_usd": user_cost}


def run_simulations(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    task_plan_path: Path = DEFAULT_TASK_PLAN_PATH,
    out_dir: Path,
    seatau_dir: Path | None = None,
    model_ids: Sequence[str] | None = None,
    conditions: Sequence[str] = ("co_dau", "khong_dau"),
    pilot: bool = False,
    max_tasks: int | None = None,
    num_trials: int | None = None,
    agent_llm_override: str | None = None,
    max_concurrency: int = 1,
    dry_run: bool = False,
    allow_commit_mismatch: bool = False,
) -> list[dict[str, Any]]:
    """Run (or dry-run) simulated user benchmarks and save full reproducibility manifests."""
    cfg = load_sim_config(config_path)
    seatau_cfg = cfg["seatau"]
    expected_commit = seatau_cfg["commit"]
    actual_commit = _git_head(seatau_dir) if seatau_dir else "not_provided"

    if not dry_run and not allow_commit_mismatch:
        if seatau_dir is None or actual_commit != expected_commit:
            raise RuntimeError(
                f"SEATauBench commit mismatch: expected {expected_commit}, got {actual_commit} "
                f"(seatau_dir={seatau_dir}). Pass --seatau-dir pointing to commit 312f3e6 or "
                "--allow-commit-mismatch to override."
            )

    models = select_models(cfg, model_ids)
    tasks = load_tasks_from_plan(
        task_plan_path,
        pilot=pilot,
        pilot_tasks_cfg=cfg.get("pilot_tasks"),
        max_tasks=max_tasks,
    )
    trials = int(num_trials if num_trials is not None else seatau_cfg["num_trials"])
    agent_llm = agent_llm_override or cfg["agent"]["llm"]
    agent_llm_args = dict(cfg["agent"].get("llm_args") or {"temperature": 0.0})
    lang_id = seatau_cfg["lang_id"]
    max_steps = int(seatau_cfg["max_steps"])
    max_errors = int(seatau_cfg["max_errors"])
    seed = int(seatau_cfg["seed"])

    tasks_by_domain: dict[str, list[str]] = defaultdict(list)
    for t in tasks:
        tasks_by_domain[t["domain"]].append(str(t["task_id"]))

    task_plan_sha = _sha256_file(task_plan_path)
    nckh_commit = _git_head(REPO_ROOT)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifests: list[dict[str, Any]] = []
    for m in models:
        for cond in conditions:
            prompt_text, prompt_path = load_condition_prompt(cfg, cond)
            run_dir = out_dir / f"{m['id']}_{cond}"
            run_dir.mkdir(parents=True, exist_ok=True)

            est = estimate_run_cost(
                cfg, models=[m], conditions=[cond], n_tasks=len(tasks), num_trials=trials
            )
            canonical_cfg = {
                "seatau_commit": expected_commit,
                "lang_id": lang_id,
                "agent_llm": agent_llm,
                "agent_llm_args": agent_llm_args,
                "user_model_id": m["id"],
                "user_llm": m["litellm_model"],
                "user_llm_args": m.get("llm_args") or {"temperature": 0.0},
                "condition": cond,
                "prompt_sha256": _sha256_text(prompt_text) if prompt_text else None,
                "task_plan_sha256": task_plan_sha,
                "tasks": tasks,
                "num_trials": trials,
                "max_steps": max_steps,
                "max_errors": max_errors,
                "seed": seed,
            }
            cfg_hash = _sha256_text(json.dumps(canonical_cfg, sort_keys=True, ensure_ascii=False))[:12]

            domain_runs = []
            actual_agent_cost = 0.0
            actual_user_cost = 0.0

            for dom, tids in sorted(tasks_by_domain.items()):
                res_file = run_dir / f"{dom}_results.json"
                cli_cmd = build_tau2_cli_command(
                    domain=dom,
                    task_ids=tids,
                    lang_id=lang_id,
                    agent_llm=agent_llm,
                    agent_llm_args=agent_llm_args,
                    user_llm=m["litellm_model"],
                    user_llm_args=m.get("llm_args") or {"temperature": 0.0},
                    num_trials=trials,
                    max_steps=max_steps,
                    max_errors=max_errors,
                    seed=seed,
                    save_to=res_file,
                    max_concurrency=max_concurrency,
                )
                entry: dict[str, Any] = {
                    "domain": dom,
                    "task_ids": tids,
                    "results_file": res_file.name,
                    "cli_equivalent": " ".join(shlex.quote(x) for x in cli_cmd),
                    "status": "dry_run" if dry_run else "completed",
                }
                if not dry_run:
                    stats_run = _run_domain_in_process(
                        domain=dom,
                        task_ids=tids,
                        lang_id=lang_id,
                        agent_llm=agent_llm,
                        agent_llm_args=agent_llm_args,
                        user_llm=m["litellm_model"],
                        user_llm_args=m.get("llm_args") or {"temperature": 0.0},
                        num_trials=trials,
                        max_steps=max_steps,
                        max_errors=max_errors,
                        seed=seed,
                        save_to=res_file,
                        max_concurrency=max_concurrency,
                        extra_user_instruction=prompt_text,
                    )
                    entry.update(stats_run)
                    actual_agent_cost += stats_run["agent_cost_usd"]
                    actual_user_cost += stats_run["user_cost_usd"]
                domain_runs.append(entry)

            manifest = {
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "mode": "dry_run" if dry_run else ("pilot" if pilot else "full"),
                "config_hash": cfg_hash,
                "seatau_commit_expected": expected_commit,
                "seatau_commit": actual_commit if actual_commit != "not_provided" else expected_commit,
                "nckh_commit": nckh_commit,
                "python_version": sys.version.split()[0],
                "litellm_version": _pkg_version("litellm"),
                "user_model_id": m["id"],
                "model_family": m["family"],
                "user_llm": m["litellm_model"],
                "user_llm_args": m.get("llm_args") or {"temperature": 0.0},
                "is_anchor": bool(m.get("is_anchor", False)),
                "agent_llm": agent_llm,
                "agent_llm_args": agent_llm_args,
                "judge_llm": cfg["judge"]["llm"],
                "condition": cond,
                "prompt_file": str(prompt_path.relative_to(REPO_ROOT)) if prompt_path else None,
                "prompt_sha256": canonical_cfg["prompt_sha256"],
                "task_plan_sha256": task_plan_sha,
                "lang_id": lang_id,
                "max_steps": max_steps,
                "max_errors": max_errors,
                "seed": seed,
                "num_trials": trials,
                "estimated_cost_usd": est["total_usd"],
                "actual_agent_cost_usd": round(actual_agent_cost, 6) if not dry_run else None,
                "actual_user_cost_usd": round(actual_user_cost, 6) if not dry_run else None,
                "runs": domain_runs,
            }
            (run_dir / "run_manifest.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            manifests.append(manifest)

    return manifests


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Run SEATauBench simulated users (tau2 run --lang-id vi)")
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    ap.add_argument("--task-plan", type=Path, default=DEFAULT_TASK_PLAN_PATH)
    ap.add_argument("--seatau-dir", type=Path, default=None, help="Path to SEATauBench repo (commit 312f3e6)")
    ap.add_argument("--out-dir", type=Path, default=ANALYSIS_DIR / "out_sim")
    ap.add_argument("--models", nargs="+", default=None, help="Subset of model IDs from sim_models.yaml")
    ap.add_argument("--conditions", nargs="+", default=["co_dau", "khong_dau"])
    ap.add_argument("--pilot", action="store_true", help="Run ONLY 2 pilot tasks (retail/67 + airline/17)")
    ap.add_argument("--max-tasks", type=int, default=None)
    ap.add_argument("--num-trials", type=int, default=None)
    ap.add_argument("--agent-llm", default=None)
    ap.add_argument("--max-concurrency", type=int, default=1)
    ap.add_argument("--estimate-cost", action="store_true", help="Print pilot & full API cost estimate and exit")
    ap.add_argument("--dry-run", action="store_true", help="Write manifests & CLI commands without calling APIs")
    ap.add_argument("--allow-commit-mismatch", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_sim_config(args.config)
    models = select_models(cfg, args.models)
    trials = int(args.num_trials if args.num_trials is not None else cfg["seatau"]["num_trials"])

    if args.estimate_cost:
        pilot_tasks = load_tasks_from_plan(args.task_plan, pilot=True, pilot_tasks_cfg=cfg.get("pilot_tasks"))
        full_tasks = load_tasks_from_plan(args.task_plan, pilot=False)
        est_pilot = estimate_run_cost(
            cfg, models=models, conditions=args.conditions, n_tasks=len(pilot_tasks), num_trials=trials
        )
        est_full = estimate_run_cost(
            cfg, models=models, conditions=args.conditions, n_tasks=len(full_tasks), num_trials=trials
        )
        print(format_cost_table(est_pilot, title="PILOT (2 tasks) API Cost Estimate"))
        print()
        print(format_cost_table(est_full, title=f"FULL ({len(full_tasks)} tasks) API Cost Estimate"))
        return

    manifests = run_simulations(
        config_path=args.config,
        task_plan_path=args.task_plan,
        out_dir=args.out_dir,
        seatau_dir=args.seatau_dir,
        model_ids=args.models,
        conditions=args.conditions,
        pilot=args.pilot,
        max_tasks=args.max_tasks,
        num_trials=args.num_trials,
        agent_llm_override=args.agent_llm,
        max_concurrency=args.max_concurrency,
        dry_run=args.dry_run,
        allow_commit_mismatch=args.allow_commit_mismatch,
    )
    total_est = sum(m["estimated_cost_usd"] for m in manifests)
    print(f"Finished {len(manifests)} run(s) (mode={manifests[0]['mode'] if manifests else 'none'}). "
          f"Total estimated cost: ${total_est:.4f}")


if __name__ == "__main__":
    main()
