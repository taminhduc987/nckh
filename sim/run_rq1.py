"""Chạy RQ1: một user model x kiểu gõ x task trong `app/task_plan.json` x trial, qua đúng đường `tau2 run --lang-id vi`.

    # Mặc định: CHỈ in kế hoạch + ước tính chi phí, không gọi API, không ghi file
    python sim/run_rq1.py --model qwen3-235b-a22b-instruct-2507
    # Ước tính cả các họ còn lại (SIM2)
    python sim/run_rq1.py --model sim2
    # Chạy với mock (0 USD, không ra mạng) để kiểm đường ống
    python sim/run_rq1.py --model qwen3-235b-a22b-instruct-2507 --mock --out <thư mục tạm>
    # Chạy thật, sau khi Đức duyệt chi phí và tự đặt API key trong terminal của mình
    python sim/run_rq1.py --model qwen3-235b-a22b-instruct-2507 --agent anthropic/claude-haiku-5-5 --yes

Chốt an toàn: không có --yes thì không gọi API; trần chi phí cứng theo từng lời gọi (`sim/budget.py`); chạy lần lượt từng
trial cho cả hai kiểu gõ và hai miền nên dừng giữa chừng vẫn cân bằng; sau trial đầu tự ngoại suy, dự kiến vượt trần thì dừng.
Chạy lại cùng lệnh để chạy tiếp; đổi model, provider, tham số, agent, overlay hay litellm thì bị từ chối (không trộn).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (REPO_ROOT, REPO_ROOT / "viet_gym"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from sim.budget import BudgetGuard  # noqa: E402
from sim.guidelines_loader import guideline_sha256  # noqa: E402
from sim.interface import SEATAU_PINNED_COMMIT  # noqa: E402
from sim.tau2_to_interface import convert_files  # noqa: E402

CONFIG_PATH = REPO_ROOT / "sim" / "configs" / "sim_models.yaml"
TASK_PLAN = REPO_ROOT / "app" / "task_plan.json"
CONDITIONS = {"co_dau": "vi_user_co_dau", "khong_dau": "vi_user_khong_dau"}
OVERLAY = {"version": "vietnamize-1", "seed": 300}  # docs/vietnamize_notes.md
KEY_ENV = {"deepinfra": "DEEPINFRA_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY",
           "google": "GEMINI_API_KEY", "openrouter": "OPENROUTER_API_KEY"}
MOCK_AGENT = "Dạ em đã tiếp nhận yêu cầu của anh/chị ạ."
MOCK_USER = {"co_dau": "Mình muốn đổi món hàng này được không ạ? ###STOP###",
             "khong_dau": "minh muon doi mon hang nay duoc khong a ###STOP###"}


class PreflightError(RuntimeError):
    """Điều kiện chạy thật chưa đủ."""


def load_config() -> dict[str, Any]:
    import yaml
    return yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))


def pick_model(cfg: dict[str, Any], model_id: str) -> dict[str, Any]:
    for m in cfg["user_models"]:
        if m["id"] == model_id:
            return m
    raise SystemExit(f"Không có user model `{model_id}`. Có: {[m['id'] for m in cfg['user_models']]}")


def pick_agent(cfg: dict[str, Any], llm: Optional[str]) -> dict[str, Any]:
    options = [cfg["agent"], *cfg["agent"]["fallbacks"]]
    for a in options:
        if llm in (None, a["llm"]):
            return a
    raise SystemExit(f"Agent `{llm}` không nằm trong danh sách QD1: {[a['llm'] for a in options]}")


def load_tasks(spec: Optional[str]) -> list[tuple[str, str]]:
    plan = [(t["domain"], str(t["task_id"])) for t in json.loads(TASK_PLAN.read_text(encoding="utf-8"))["tasks"]]
    if not spec:
        return plan
    chosen = [tuple(x.strip().split("/")) for x in spec.split(",")]
    unknown = [x for x in chosen if x not in plan]
    if unknown:
        raise SystemExit(f"Task không có trong app/task_plan.json: {unknown}")
    return chosen  # type: ignore[return-value]


def price(entry: dict[str, Any]) -> tuple[float, float]:
    p = entry["pricing_usd_per_1m"]
    return float(p["input"]), float(p["output"])


def estimate(cfg: dict[str, Any], model: dict[str, Any], agent: dict[str, Any], n_sessions: int) -> dict[str, dict]:
    """Ước tính theo từng kịch bản token trong sim_models.yaml (chưa tính prompt caching)."""
    out = {}
    j_in, j_out = price(cfg["judge"])
    for name, t in cfg["token_scenarios"].items():
        a_in, a_out = price(agent)
        u_in, u_out = price(model)
        row = {
            "agent": n_sessions * (t["agent_input"] * a_in + t["agent_output"] * a_out) / 1e6,
            "user": n_sessions * (t["user_input"] * u_in + t["user_output"] * u_out) / 1e6,
            "judge": n_sessions * cfg["judge_session_share"] * (t["judge_input"] * j_in + t["judge_output"] * j_out) / 1e6,
        }
        out[name] = {**row, "total": sum(row.values())}
    return out


def print_estimate(est: dict[str, dict], cap: Optional[float], n: int) -> None:
    print(f"=== ƯỚC TÍNH CHI PHÍ ({n} phiên, USD, chưa tính prompt caching) ===")
    for name, r in est.items():
        flag = "" if cap is None else ("  <= trần" if r["total"] <= cap else f"  > TRẦN {cap:.2f}")
        print(f"  {name:8s} agent {r['agent']:.3f} + user {r['user']:.3f} + judge {r['judge']:.3f} = {r['total']:.3f}{flag}")
    print(f"  trần đã duyệt: {'CHƯA CÓ' if cap is None else f'{cap:.2f} USD'}")


def print_sim2_plan(cfg: dict[str, Any], agent: dict[str, Any], n: int) -> None:
    """Ước tính cho mọi họ ngoài mốc Qwen, kèm tổng khi bỏ user sim cùng họ với agent."""
    models = [m for m in cfg["user_models"] if not m.get("is_anchor")]
    names = list(cfg["token_scenarios"])
    print(f"=== SIM2: {len(models)} họ x {n} phiên = {len(models) * n} phiên, agent={agent['llm']} (USD) ===")
    print(f"  {'user model':26s}" + "".join(f"{s:>9s}" for s in names) + "  ghi chú")
    totals = {True: dict.fromkeys(names, 0.0), False: dict.fromkeys(names, 0.0)}
    for m in models:
        est, same = estimate(cfg, m, agent, n), m["family"] == agent["family"]
        for s in names:
            totals[same][s] += est[s]["total"]
        print(f"  {m['id']:26s}" + "".join(f"{est[s]['total']:9.2f}" for s in names) + ("  cùng họ với agent" if same else ""))
    print(f"  {'TỔNG':26s}" + "".join(f"{totals[True][s] + totals[False][s]:9.2f}" for s in names))
    print(f"  {'tổng nếu bỏ họ của agent':26s}" + "".join(f"{totals[False][s]:9.2f}" for s in names))


def effective_params(llm: str, args: dict[str, Any], *, with_tools: bool) -> dict[str, Any]:
    """Tham số litellm THẬT SỰ gửi đi. tau2 đặt drop_params=True nên tham số lạ bị bỏ âm thầm; ở đây thì báo lỗi."""
    import litellm
    from litellm.utils import get_optional_params

    litellm.drop_params = True
    name, provider, _, _ = litellm.get_llm_provider(llm)
    sent = get_optional_params(
        model=name, custom_llm_provider=provider, seed=1, **args,
        **({"tools": [{"type": "function", "function": {"name": "f", "parameters": {"type": "object", "properties": {}}}}],
            "tool_choice": "auto"} if with_tools else {}),
    )
    allowed = set(args.get("allowed_openai_params") or [])
    wanted = (set(args) - {"allowed_openai_params", "extra_body"}) | (allowed & {"seed"})
    dropped = sorted(k for k in wanted if k not in sent)
    if dropped:
        raise PreflightError(f"litellm bỏ âm thầm tham số {dropped} của {llm}; cấu hình chạy sẽ khác cấu hình đã duyệt.")
    return {k: v for k, v in sent.items() if k not in ("tools", "tool_choice", "stream") and v != {}}


def register_prices(entries: list[dict[str, Any]]) -> None:
    """Ghi đè giá litellm bằng giá đã kiểm, giữ nguyên các thông tin khác của model."""
    import litellm
    for e in entries:
        llm = e.get("litellm_model") or e["llm"]
        name, provider, _, _ = litellm.get_llm_provider(llm)
        i, o = price(e)
        for key in {llm, name}:
            litellm.register_model({key: {**litellm.model_cost.get(key, {}), "input_cost_per_token": i / 1e6,
                                          "output_cost_per_token": o / 1e6, "litellm_provider": provider, "mode": "chat"}})


def _git(path: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True).stdout.strip()


def check_overlay() -> dict[str, Any]:
    root = os.environ.get("TAU2_DATA_DIR")
    path = Path(root or ".") / "nckh_vietnamize_manifest.json"
    if not root or not path.exists():
        raise PreflightError("TAU2_DATA_DIR chưa trỏ vào overlay Việt hóa (thiếu nckh_vietnamize_manifest.json).")
    m = json.loads(path.read_text(encoding="utf-8"))
    got = {k: m.get(k) for k in OVERLAY}
    if got != OVERLAY:
        raise PreflightError(f"Overlay {got} khác bản web dùng {OVERLAY}.")
    for domain, files in m["out"].items():
        for name, want in files.items():
            f = Path(root) / "tau2" / "domains" / domain / "vi" / name
            if hashlib.sha256(f.read_bytes()).hexdigest() != want:
                raise PreflightError(f"{f} đã bị sửa sau khi tạo overlay (sai sha256).")
    return {**got, "out_sha256": m["out"]}


def check_provider(model: dict[str, Any], fetch=None) -> dict[str, Any]:
    """Kiểm provider còn phục vụ và giá chưa đổi, qua danh sách công khai của OpenRouter (không cần key)."""
    chk = model.get("provider_check")
    if not chk:
        return {"checked": False}

    def _fetch(url: str) -> dict[str, Any]:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)

    data = (fetch or _fetch)(chk["url"])
    ep = next((e for e in (data.get("data") or {}).get("endpoints", []) if e.get("tag") == chk["tag"]), None)
    if ep is None:
        raise PreflightError(f"Provider {chk['tag']} không còn trong {chk['url']}. KHÔNG tự đổi provider: hỏi Đức.")
    live = tuple(round(float(ep["pricing"][k]) * 1e6, 6) for k in ("prompt", "completion"))
    if any(abs(a - b) > 1e-6 for a, b in zip(live, price(model))):
        raise PreflightError(f"Giá {chk['tag']} giờ là {live}, cấu hình ghi {price(model)}. Sửa giá và ước tính lại.")
    return {"checked": True, "tag": chk["tag"], "price_usd_per_1m": live,
            "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def check_keys(*providers: str) -> None:
    """Chỉ kiểm biến môi trường CÓ được đặt hay không; không đọc ra giá trị."""
    missing = [KEY_ENV[p] for p in providers if KEY_ENV[p] not in os.environ]
    if missing:
        raise PreflightError(f"Chưa đặt {missing} (Đức tự nhập trong terminal, không gửi qua chat).")


def build_locked(cfg, model, agent, tasks, *, mock: bool) -> dict[str, Any]:
    """Mọi thứ phải giữ nguyên trong một đợt chạy; khác một mục là không được chạy tiếp vào cùng thư mục."""
    import tau2
    import name_lookup
    seatau_dir = Path(tau2.__file__).resolve().parents[2]
    commit = _git(seatau_dir, "rev-parse", "HEAD")
    if commit != SEATAU_PINNED_COMMIT:
        raise PreflightError(f"SEATauBench đang ở {commit or 'không rõ'}, cần {SEATAU_PINNED_COMMIT}.")
    if not mock and _git(seatau_dir, "status", "--porcelain", "--untracked-files=no"):
        raise PreflightError("SEATauBench có file bị sửa so với commit đã ghim.")
    if name_lookup.info()["mode"] != cfg["seatau"]["name_lookup_mode"]:
        raise PreflightError("NCKH_NAME_LOOKUP khác `fold` (QD4).")
    return {
        "is_mock": mock,
        "user": {"id": model["id"], "family": model["family"], "llm": model["litellm_model"],
                 "provider": model["provider"], "quantization": model.get("quantization"),
                 "provider_tier": model.get("tier"), "llm_args": model["llm_args"],
                 "params_sent": effective_params(model["litellm_model"], model["llm_args"], with_tools=False)},
        "agent": {"family": agent["family"], "llm": agent["llm"], "llm_args": agent["llm_args"],
                  "params_sent": effective_params(agent["llm"], agent["llm_args"], with_tools=True)},
        "seatau_commit": commit, "litellm_version": version("litellm"), "python": platform.python_version(),
        "lang_id": "vi", "max_steps": cfg["seatau"]["max_steps"], "max_errors": cfg["seatau"]["max_errors"],
        "base_seed": cfg["seatau"]["seed"], "name_lookup": name_lookup.info(),
        "guideline_sha256": {c: guideline_sha256(c) for c in CONDITIONS},
        "vietnamize": None if mock else check_overlay(),
        "tasks": sorted(f"{d}/{t}" for d, t in tasks),
    }


def write_manifest(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def execute(cfg, model, agent, tasks, *, out: Path, trials: int, cap: float, mock: bool, concurrency: int,
            allow_partial: bool, provider_info: dict[str, Any], rq6: Optional[tuple[str, Path]] = None) -> dict[str, Any]:
    from tau2.data_model.simulation import Results, TextRunConfig
    from tau2.runner import batch
    import llm_retry

    from sim.run_tau2_vi import disable_inline_judge, install_qd4_name_lookup
    from sim.vi_user_simulator import register_vi_users

    install_qd4_name_lookup()
    register_vi_users()
    disable_inline_judge()
    register_prices([model, agent])
    locked = build_locked(cfg, model, agent, tasks, mock=mock)
    users = CONDITIONS
    if rq6:  # RQ6: đổi user sang một arm cải tiến, mọi thứ khác giữ nguyên
        from sim.improved import arms
        users = arms.register(*rq6)
        locked["rq6"] = {"arm": rq6[0], "fit_sha256": arms.sha(arms.read_json(rq6[1] / "fit.json"))}

    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "run_manifest.json"
    old: dict[str, Any] = {}
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        diff = [k for k in locked if json.dumps(locked[k], sort_keys=True) != json.dumps(old["locked"].get(k), sort_keys=True)]
        if diff:
            raise PreflightError(f"{out} đã có đợt chạy khác cấu hình ở {diff}. Không trộn: dùng thư mục mới và chạy lại hết.")

    guard = BudgetGuard(cap, out / "cost_ledger.jsonl",
                        {model["litellm_model"]: price(model), agent["llm"]: price(agent)})
    uninstall = guard.install()
    retry_targets = ("tau2.agent.llm_agent", "tau2.user.user_simulator")
    llm_retry.install(retry_targets)  # bọc ngoài guard: mỗi lần thử lại đều bị đếm tiền

    by_domain: dict[str, list[str]] = {}
    for d, t in tasks:
        by_domain.setdefault(d, []).append(t)
    cells = [(d, c) for d in by_domain for c in CONDITIONS]
    raw = {(d, c): out / "raw" / f"{d}__{c}" for d, c in cells}
    manifest: dict[str, Any] = {
        "schema_version": "rq1-run-manifest-1", "locked": locked,
        "model_id": model["model_id"], "temperature": model["llm_args"].get("temperature"),
        "top_p": model["llm_args"].get("top_p"), "same_family_as_agent": model["family"] == agent["family"],
        "judge_planned": cfg["judge"]["llm"],
        "pricing_usd_per_1m": {"user": model["pricing_usd_per_1m"], "agent": agent["pricing_usd_per_1m"]},
        "provider_checks": [*old.get("provider_checks", []), provider_info],
        "tau2_data_dir": os.environ.get("TAU2_DATA_DIR", ""),
        "repo_commits": sorted({*old.get("repo_commits", []), _git(REPO_ROOT, "rev-parse", "HEAD")}),
        "repo_dirty": bool(_git(REPO_ROOT, "status", "--porcelain", "--", "sim", "viet_gym", "app")),
        "started_utc": old.get("started_utc") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "trials_requested": trials, "cap_usd": cap, "status": "running",
    }
    planned = len(tasks) * len(CONDITIONS) * trials
    stop = None
    try:
        for k in range(1, trials + 1):
            for d, c in cells:
                user_args, agent_args = dict(model["llm_args"]), dict(agent["llm_args"])
                if mock:
                    user_args["mock_response"], agent_args["mock_response"] = MOCK_USER[c], MOCK_AGENT
                batch.run_domain(TextRunConfig(
                    domain=d, lang_id="vi", task_ids=by_domain[d], num_trials=k, user=users[c],
                    llm_user=model["litellm_model"], llm_args_user=user_args, llm_agent=agent["llm"],
                    llm_args_agent=agent_args, max_steps=locked["max_steps"], max_errors=locked["max_errors"],
                    seed=locked["base_seed"], save_to=str(raw[d, c].resolve()), max_concurrency=concurrency,
                    auto_resume=True, log_level="WARNING"))
                if guard.tripped:
                    break
            done = k * len(tasks) * len(CONDITIONS)
            if guard.tripped:
                stop = "budget_cap"
                break
            projected = guard.spent / done * planned
            print(f"[rq1] xong trial {k}/{trials}: đã chi ${guard.spent:.4f}, dự kiến cả đợt ${projected:.4f} (trần ${cap:.2f})")
            if projected > cap and k < trials and not allow_partial:
                stop = "projected_over_cap"
                break
    finally:
        for name in retry_targets:
            mod = sys.modules[name]
            mod.generate = getattr(mod.generate, "__wrapped__", mod.generate)
        uninstall()

        files = [p / "results.json" for p in raw.values() if (p / "results.json").exists()]
        sims = [s for f in files for s in Results.load(f).simulations]
        good = [s for s in sims if s.termination_reason.value != "infrastructure_error"]
        manifest.update({
            "seeds_by_trial": {str(s.trial): s.seed for s in sorted(sims, key=lambda s: s.trial)},
            "n_sessions_planned": planned, "n_sessions_ok": len(good), "n_sessions_failed": len(sims) - len(good),
            "stop_reason": stop, "spent_usd": round(guard.spent, 6), "usage": guard.by_role,
            "updated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": "complete" if len(good) == planned else "incomplete",
        })
        if good:
            manifest["interface"] = convert_files(files, out, meta={
                "provider": model["provider"], "quantization": model.get("quantization"),
                "litellm_version": locked["litellm_version"], "seatau_commit": locked["seatau_commit"],
                "name_lookup_mode": locked["name_lookup"]["mode"], "name_lookup_version": locked["name_lookup"]["version"]})
        write_manifest(manifest_path, manifest)
    return manifest


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="id trong user_models của sim_models.yaml, hoặc `sim2` (chỉ ước tính)")
    ap.add_argument("--agent", help="model litellm của agent (bắt buộc khi --yes: đúng model pl0 đã chốt)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--tasks", help="vd. retail/7,airline/17 (mặc định: cả 20 task trong app/task_plan.json)")
    ap.add_argument("--trials", type=int)
    ap.add_argument("--cap-usd", type=float, help="trần chi phí; chỉ được HẠ so với trần đã duyệt trong cấu hình")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--allow-partial", action="store_true", help="dự kiến vượt trần vẫn chạy tiếp tới khi chạm trần")
    ap.add_argument("--rq6-arm", help="chạy simulator cải tiến: len | style | persona | all (cần --rq6-fit)")
    ap.add_argument("--rq6-fit", type=Path, help="thư mục do `python -m sim.improved fit` tạo ra")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--yes", action="store_true", help="GỌI API THẬT, tốn tiền (chỉ sau khi Đức duyệt)")
    g.add_argument("--mock", action="store_true", help="mock LLM, không ra mạng")
    a = ap.parse_args()

    cfg = load_config()
    if a.model == "sim2":
        if a.yes or a.mock:
            raise SystemExit("`--model sim2` chỉ để ước tính. Chạy từng model một.")
        print_sim2_plan(cfg, pick_agent(cfg, a.agent),
                        len(load_tasks(a.tasks)) * len(CONDITIONS) * (a.trials or cfg["seatau"]["num_trials"]))
        return 0
    model, agent, tasks = pick_model(cfg, a.model), pick_agent(cfg, a.agent), load_tasks(a.tasks)
    trials = a.trials or cfg["seatau"]["num_trials"]
    if bool(a.rq6_arm) != bool(a.rq6_fit):
        raise SystemExit("--rq6-arm và --rq6-fit phải đi cùng nhau.")
    # trần của SIM2Q/SIM2 không dùng cho RQ6
    approved = cfg["rq6"]["approved_cap_usd"] if a.rq6_arm else model.get("approved_cap_usd")
    if a.cap_usd is not None and approved is not None and a.cap_usd > approved:
        raise SystemExit(f"--cap-usd {a.cap_usd} cao hơn trần đã duyệt {approved}.")
    cap = a.cap_usd if a.cap_usd is not None else approved
    n = len(tasks) * len(CONDITIONS) * trials
    print(f"user={model['litellm_model']} ({model['provider']}, {model.get('quantization')}) args={model['llm_args']}")
    print(f"agent={agent['llm']} args={agent['llm_args']}")
    print(f"{len(tasks)} task x {len(CONDITIONS)} kiểu gõ x {trials} trial = {n} phiên")
    est = estimate(cfg, model, agent, n)
    print_estimate(est, cap, n)
    if not (a.yes or a.mock):
        print("\nChỉ ước tính, chưa gọi API. Chạy thật cần --yes sau khi Đức duyệt.")
        return 0

    try:
        provider_info: dict[str, Any] = {"checked": False}
        if a.yes:
            if approved is None:
                raise PreflightError(f"`{model['id']}` {'(RQ6) ' if a.rq6_arm else ''}chưa có `approved_cap_usd` trong sim_models.yaml (Đức chưa duyệt chi).")
            if a.agent is None:
                raise PreflightError("Phải ghi rõ --agent: đúng model đã chốt ở pl0 và đang dùng trên web.")
            if min(r["total"] for r in est.values()) > cap:
                raise PreflightError("Kịch bản rẻ nhất cũng vượt trần: không chạy.")
            if a.rq6_arm:
                from sim.improved import arms
                try:
                    arms.check_real_run(a.rq6_arm, a.rq6_fit)
                except arms.LeakageError as e:
                    raise PreflightError(str(e)) from e
            check_keys(model["provider"], agent["provider"])
            provider_info = check_provider(model)
        elif a.out is None:
            raise PreflightError("--mock cần --out (thư mục tạm), để không lẫn với kết quả thật.")
        out = a.out or REPO_ROOT / "sim" / "results" / ("rq6" if a.rq6_arm else "rq1") / (a.rq6_arm or model["results_dir"])
        m = execute(cfg, model, agent, tasks, out=out, trials=trials, cap=cap if cap is not None else 1.0, mock=a.mock,
                    concurrency=a.concurrency, allow_partial=a.allow_partial, provider_info=provider_info,
                    rq6=(a.rq6_arm, a.rq6_fit) if a.rq6_arm else None)
    except PreflightError as e:
        print(f"\nDỪNG, chưa gọi API: {e}")
        return 2
    print(f"\n{m['status']}: {m['n_sessions_ok']}/{m['n_sessions_planned']} phiên, chi ${m['spent_usd']:.4f}, "
          f"lý do dừng: {m['stop_reason']}. Manifest: {out / 'run_manifest.json'}")
    return 0 if m["status"] == "complete" else 3


if __name__ == "__main__":
    sys.exit(main())
