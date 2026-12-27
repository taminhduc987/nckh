"""Chuyển kết quả `tau2 run` (results.json) thành `sim_runs.jsonl` / `sim_turns.jsonl` / `manifest.json` cho `analysis/`.

    python sim/tau2_to_interface.py --raw <dir>/raw/*/results.json --out <dir> [--scores <dir>/scores.csv]

`reward` và `nl_reward` CHỈ lấy từ `scores.csv` của `app/score_runs.py --tau2-results` (cùng judge với người thật). Chưa có
scores.csv thì để null. Phiên `infrastructure_error` không có hội thoại nên không ghi thành bản ghi, chỉ đếm trong manifest.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.guidelines_loader import guideline_sha256  # noqa: E402
from sim.interface import (  # noqa: E402
    SimRunRecord,
    SimTurnRecord,
    build_turn_records,
    summarize_user_turns,
    write_sim_outputs,
)

VARIANT_CONDITION = {
    "vi_user_co_dau": "co_dau",
    "vi_user_khong_dau": "khong_dau",
    "vi_user_khong_dau_abbrev": "khong_dau_abbrev",
}


def condition_of(variant: str) -> str:
    """Kiểu gõ của biến thể, gồm cả các arm RQ6 `vi_user_rq6_<arm>_<kiểu gõ>`."""
    if variant in VARIANT_CONDITION:
        return VARIANT_CONDITION[variant]
    if variant.startswith("vi_user_rq6_"):
        for c in ("khong_dau", "co_dau"):
            if variant.endswith("_" + c):
                return c
    raise ValueError(f"User `{variant}` không phải biến thể tiếng Việt của sim/: {sorted(VARIANT_CONDITION)}")


def load_scores(path: Optional[Path]) -> dict[str, dict[str, str]]:
    if path is None:
        return {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return {r["session_id"]: r for r in csv.DictReader(f)}


def _num(x: Any) -> Optional[float]:
    return None if x in (None, "") else float(x)


def _tokens(messages: list[dict[str, Any]], key: str) -> int:
    return sum(int((m.get("usage") or {}).get(key) or 0) for m in messages if m.get("role") in ("user", "assistant"))


def _served_by(messages: list[dict[str, Any]]) -> set[str]:
    """Model (và provider, nếu gọi qua OpenRouter) mà server báo về cho các lượt user."""
    out = set()
    for m in messages:
        raw = m.get("raw_data") or {}
        if m.get("role") == "user" and raw:
            out.add("/".join(str(raw[k]) for k in ("provider", "model") if raw.get(k)))
    return out


def convert_results(
    results: dict[str, Any], *, meta: dict[str, Any], scores: dict[str, dict[str, str]]
) -> tuple[list[SimRunRecord], list[SimTurnRecord], dict[str, Any], dict[str, Any]]:
    """meta: provider, quantization, litellm_version, name_lookup_mode/version, seatau_commit (từ run_manifest.json)."""
    info = results["info"]
    variant = info["user_info"]["implementation"]
    condition = condition_of(variant)
    domain = info["environment_info"]["domain_name"]
    user_args = info["user_info"].get("llm_args") or {}
    agent_args = info["agent_info"].get("llm_args") or {}
    is_mock = "mock_response" in user_args or "mock_response" in agent_args

    runs: list[SimRunRecord] = []
    turns: list[SimTurnRecord] = []
    raw: dict[str, Any] = {}
    served: Counter[str] = Counter()
    n_infra = 0
    for sim in results["simulations"]:
        if sim["termination_reason"] == "infrastructure_error":
            n_infra += 1
            continue
        messages = sim.get("messages") or []
        served.update(_served_by(messages))
        recs = build_turn_records(sim["id"], messages)
        n_user, ratio, cv = summarize_user_turns(recs)
        score = scores.get(sim["id"], {})
        prompt, completion = _tokens(messages, "prompt_tokens"), _tokens(messages, "completion_tokens")
        costs = [sim.get("agent_cost"), sim.get("user_cost")]
        runs.append(SimRunRecord(
            run_id=sim["id"], sim_variant=variant, typing_condition=condition, domain=domain,
            task_id=str(sim["task_id"]), trial=sim["trial"], seed=sim["seed"], lang_id=info["lang_id"],
            seatau_commit=meta["seatau_commit"], agent_llm=info["agent_info"]["llm"], user_llm=info["user_info"]["llm"],
            provider="mock" if is_mock else meta.get("provider"), quantization=meta.get("quantization"),
            temperature=user_args.get("temperature"), top_p=user_args.get("top_p"),
            litellm_version=meta.get("litellm_version"), name_lookup_mode=meta.get("name_lookup_mode"),
            name_lookup_version=meta.get("name_lookup_version"), guideline_sha256=guideline_sha256(condition),
            run_date_utc=sim["timestamp"], termination_reason=sim["termination_reason"],
            reward=_num(score.get("reward")), db_reward=_num(score.get("db_reward")),
            nl_reward=_num(score.get("nl_reward")), n_user_turns=n_user, mean_diacritic_ratio=ratio, verb_cv=cv,
            input_tokens=prompt, output_tokens=completion, prompt_tokens=prompt, completion_tokens=completion,
            estimated_cost_usd=None if None in costs else sum(costs), agent_cost_usd=costs[0], user_cost_usd=costs[1],
            simulation_run_path=f"raw_runs/{sim['id']}.json", is_mock=is_mock,
        ))
        turns.extend(recs)
        raw[sim["id"]] = sim
    return runs, turns, raw, {"n_infrastructure_error": n_infra, "served_by": dict(served)}


def convert_files(paths: Iterable[Path], out_dir: Path, *, meta: dict[str, Any], scores_csv: Optional[Path] = None,
                  write_raw: bool = False) -> dict[str, Any]:
    scores = load_scores(scores_csv)
    runs, turns, raw = [], [], {}
    n_infra, served = 0, Counter()
    for p in sorted(Path(x) for x in paths):
        r, t, w, extra = convert_results(json.loads(p.read_text(encoding="utf-8")), meta=meta, scores=scores)
        runs += r
        turns += t
        raw.update(w)
        n_infra += extra["n_infrastructure_error"]
        served.update(extra["served_by"])
    if len({r.is_mock for r in runs}) > 1:
        raise ValueError("Không được trộn phiên mock với phiên thật.")
    if len({r.run_id for r in runs}) != len(runs):
        raise ValueError("Trùng run_id giữa các file kết quả.")
    if not write_raw:
        for r in runs:
            r.simulation_run_path = None
    write_sim_outputs(out_dir, runs, turns, raw_simulation_runs=raw if write_raw else None)
    return {"n_runs": len(runs), "n_infrastructure_error": n_infra, "served_by": dict(served),
            "n_scored": sum(r.reward is not None for r in runs), "is_mock": all(r.is_mock for r in runs)}


def meta_from_manifest(path: Path) -> dict[str, Any]:
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    c = m["locked"]
    return {"provider": c["user"]["provider"], "quantization": c["user"]["quantization"],
            "litellm_version": c["litellm_version"], "seatau_commit": c["seatau_commit"],
            "name_lookup_mode": c["name_lookup"]["mode"], "name_lookup_version": c["name_lookup"]["version"]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True, help="thư mục có run_manifest.json")
    ap.add_argument("--scores", type=Path)
    ap.add_argument("--write-raw", action="store_true", help="ghi thêm raw_runs/<run_id>.json")
    a = ap.parse_args()
    print(json.dumps(convert_files(a.raw, a.out, meta=meta_from_manifest(a.out / "run_manifest.json"),
                                   scores_csv=a.scores, write_raw=a.write_raw), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
