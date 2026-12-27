"""Script kiểm tra nhanh 2 task không passive DB (`retail/7` + `airline/17`) bằng MOCK LLM — 0 USD.

Đồng bộ theo:
- QD2 (`app/task_plan.json`): dùng `retail/7` + `airline/17` (không dùng `retail/67` vì `passive_db_pass=true`).
- QD4 (`viet_gym/name_lookup.py`): đường tau2 nạp thật rồi ghi mode/version; standalone mock không nạp nên ghi null.
- QD5 (`docs/decisions/qd5_sim_analysis_boundary.md`): chuẩn hóa `typing_condition` thành `co_dau` / `khong_dau`
  (+ `khong_dau_abbrev` tách riêng exploratory), schema `sim-interface-v1.1`.
- `app/textstats.py`: đo `diacritic_ratio` bằng đúng cùng công thức với web.

Cách chạy:
    python sim/smoke_test.py --seatau-dir ../tailieu/SEATauBench
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.cost_estimator import estimate_batch_cost, estimate_sim1_pilot_cost  # noqa: E402
from sim.guidelines_loader import (  # noqa: E402
    guideline_sha256,
    load_vi_guidelines,
    normalize_typing_condition,
)
from sim.improved_simulator import (  # noqa: E402
    HumanDataNotReadyError,
    ImprovedViUserConfig,
    LeakageSafeFewShotPool,
    StyleExemplar,
    ViPersonaProfile,
    scrub_task_entities,
)
from sim.interface import (  # noqa: E402
    SimRunRecord,
    build_turn_records,
    load_sim_runs,
    load_sim_turns,
    summarize_user_turns,
    write_sim_outputs,
)
from sim.run_tau2_vi import install_qd4_name_lookup  # noqa: E402
from sim.vi_user_simulator import (  # noqa: E402
    HAS_TAU2,
    ImprovedVietnameseUserSimulator,
    compose_vi_system_prompt,
    register_vi_users,
)

# 2 task pilot SIM1 KHÔNG passive_db_pass (đồng bộ với sim/configs/sim_models.yaml & qd2_task_plan.md)
DEFAULT_SMOKE_TASKS = [("retail", "7"), ("airline", "17")]


def _find_seatau_dir(cli_dir: str | None) -> Path | None:
    candidates = []
    if cli_dir:
        candidates.append(Path(cli_dir))
    if os.environ.get("SEATAU_DIR"):
        candidates.append(Path(os.environ["SEATAU_DIR"]))
    candidates.extend([
        REPO_ROOT.parent / "tailieu" / "SEATauBench",
        REPO_ROOT.parent / "SEATauBench",
        REPO_ROOT / "SEATauBench",
    ])
    for c in candidates:
        if (c / "data" / "tau2" / "domains" / "retail" / "vi" / "tasks.json").exists():
            return c.resolve()
    return None


def _load_vi_task_dict(seatau_dir: Path, domain: str, task_id: str) -> dict[str, Any]:
    path = seatau_dir / "data" / "tau2" / "domains" / domain / "vi" / "tasks.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    tasks = raw["tasks"] if isinstance(raw, dict) and "tasks" in raw else raw
    for t in tasks:
        if str(t.get("id")) == str(task_id):
            return t
    raise KeyError(f"Không có task {domain}/{task_id} trong {path}")


def _verify_confound_removal() -> None:
    """Xác nhận biến thể chính `khong_dau` KHÔNG ép viết tắt chat (QD5 §3.1)."""
    khong_dau = load_vi_guidelines("khong_dau", use_tools=False)
    # Các câu mẫu hợp lệ không dấu trong file chính không được dùng `dc ko` hay `ktra`
    for banned_example in ("dc ko?", "ktra giup", "tks shop"):
        assert banned_example not in khong_dau, f"vi_no_diacritics.md còn chứa viết tắt: {banned_example}"
    print("[OK] QD5 kiểm tra confound: `khong_dau` chính sạch viết tắt; viết tắt đã tách sang `khong_dau_abbrev`.")


def _verify_rq6_leakage_guard() -> None:
    empty_pool = LeakageSafeFewShotPool()
    try:
        empty_pool.select_examples(
            current_domain="retail", current_task_id="7", typing_style="khong_dau"
        )
        raise AssertionError("Kho rỗng phải báo HumanDataNotReadyError!")
    except HumanDataNotReadyError:
        pass

    fake_pool = LeakageSafeFewShotPool([
        StyleExemplar("P_TRAIN_1", "retail", "7", "khong_dau", ("don #W1111111 cua minh",)),
        StyleExemplar("P_EVAL_99", "retail", "80", "khong_dau", ("shop ktra giup nha",)),
        StyleExemplar(
            "P_TRAIN_2",
            "retail",
            "93",
            "khong_dau",
            (scrub_task_entities("ktra don #W9999999 mail a@b.com dum minh"),),
        ),
    ])
    selected = fake_pool.select_examples(
        current_domain="retail",
        current_task_id="7",
        typing_style="khong_dau",
        eval_participant_ids=("P_EVAL_99",),
        k=2,
        seed=42,
    )
    assert len(selected) == 1 and selected[0].participant_id == "P_TRAIN_2"
    assert "[ORDER_ID]" in selected[0].utterances[0] and "[EMAIL]" in selected[0].utterances[0]
    print("[OK] RQ6 LeakageSafeFewShotPool: chặn đúng same-task + held-out participant + tẩy PII/ID.")


def _run_with_tau2_mock() -> tuple[list[SimRunRecord], list[Any], dict[str, Any]]:
    from tau2.data_model.simulation import TextRunConfig
    from tau2.data_model.tasks import Task
    from tau2.domains.retail.tools import RetailTools
    from tau2.runner.build import build_text_orchestrator
    from tau2.runner.simulation import run_simulation
    from tau2.utils.utils import DATA_DIR

    registered = register_vi_users()
    print(f"[OK] Đã đăng ký vào tau2.registry: {registered}")

    lookup = install_qd4_name_lookup()
    assert lookup is not None, "Không nạp được viet_gym/name_lookup.py (QD4)"
    # info() trả mode theo biến môi trường cả khi chưa install, nên kiểm tra tool retail đã được vá thật.
    is_patched = hasattr(RetailTools.find_user_id_by_name_zip, "__nckh_original__")
    assert is_patched == (lookup["mode"] == "fold"), f"Tool retail không khớp name_lookup={lookup}"
    print(f"[OK] QD4 name_lookup đã nạp: mode={lookup['mode']}, version={lookup['version']}")

    runs: list[SimRunRecord] = []
    all_turns = []
    raw_runs: dict[str, Any] = {}

    variants = [
        ("vi_user_co_dau", "co_dau", "Mình muốn đổi đèn bàn và bình nước giúp mình được không ạ? ###STOP###"),
        ("vi_user_khong_dau", "khong_dau", "minh muon doi den ban va binh nuoc giup minh duoc khong a ###STOP###"),
    ]
    for domain, task_id in DEFAULT_SMOKE_TASKS:
        raw_tasks = json.loads((DATA_DIR / "tau2" / "domains" / domain / "vi" / "tasks.json").read_text(encoding="utf-8"))
        tlist = raw_tasks["tasks"] if isinstance(raw_tasks, dict) else raw_tasks
        task_dict = next(t for t in tlist if str(t["id"]) == task_id)
        task = Task.model_validate(task_dict)

        for user_impl, typing_cond, mock_user_reply in variants:
            cfg = TextRunConfig(
                domain=domain,
                lang_id="vi",
                user=user_impl,
                llm_agent="anthropic/claude-haiku-5-5",
                llm_args_agent={"mock_response": "Dạ em đã tiếp nhận, anh/chị cho em xin thông tin xác minh ạ."},
                llm_user="deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507",
                llm_args_user={"temperature": 0.0, "top_p": 1.0, "mock_response": mock_user_reply},
                max_steps=6,
                seed=42,
            )
            orch = build_text_orchestrator(cfg, task, seed=42)
            assert "<PERSONA_GUIDELINES>" not in orch.user.system_prompt
            assert "###STOP###" in orch.user.system_prompt
            sim_run = run_simulation(orch)

            run_id = f"mock_{domain}_{task.id}_{user_impl}"
            msgs = [{"role": m.role, "content": m.content, "cost": getattr(m, "cost", None)} for m in sim_run.messages]
            turn_recs = build_turn_records(run_id, msgs)
            n_u, mean_d, v_cv = summarize_user_turns(turn_recs)
            raw_runs[run_id] = sim_run.model_dump(mode="json")
            runs.append(
                SimRunRecord(
                    run_id=run_id,
                    sim_variant=user_impl,
                    typing_condition=typing_cond,
                    domain=domain,
                    task_id=str(task.id),
                    trial=0,
                    seed=42,
                    agent_llm=cfg.llm_agent,
                    user_llm=cfg.llm_user,
                    provider="mock",
                    temperature=0.0,
                    top_p=1.0,
                    name_lookup_mode=lookup["mode"],
                    name_lookup_version=lookup["version"],
                    guideline_sha256=guideline_sha256(typing_cond),
                    termination_reason=str(sim_run.termination_reason),
                    n_user_turns=n_u,
                    mean_diacritic_ratio=mean_d,
                    verb_cv=v_cv,
                    simulation_run_path=f"raw_runs/{run_id}.json",
                    is_mock=True,
                )
            )
            all_turns.extend(turn_recs)
    assert all((r.name_lookup_mode, r.name_lookup_version) == (lookup["mode"], lookup["version"]) for r in runs)
    return runs, all_turns, raw_runs


def _run_standalone_mock(seatau_dir: Path) -> tuple[list[SimRunRecord], list[Any], dict[str, Any]]:
    runs: list[SimRunRecord] = []
    all_turns = []
    raw_runs: dict[str, Any] = {}

    # Các câu mẫu sát thực tế cho retail/7 & airline/17 (không nhồi dấu giả tạo để đo thật theo app/textstats.py)
    mock_dialogues = {
        "co_dau": [
            ("assistant", "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?"),
            ("user", "Mình muốn đổi hai món trong đơn hàng vừa nhận được không ạ?"),
            ("assistant", "Dạ anh/chị cho em xin họ tên và mã bưu điện hoặc email để em tra cứu ạ."),
            ("user", "Mình gửi thông tin xác minh rồi nhé, nhờ bạn kiểm tra giúp mình phương án đổi."),
            ("assistant", "Dạ em đã kiểm tra và hoàn tất cập nhật theo đúng xác nhận của anh/chị ạ."),
            ("user", "Cảm ơn bạn nhiều nhé. ###STOP###"),
        ],
        "khong_dau": [
            ("assistant", "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?"),
            ("user", "minh muon doi hai mon trong don hang vua nhan duoc khong a"),
            ("assistant", "Dạ anh/chị cho em xin họ tên và mã bưu điện hoặc email để em tra cứu ạ."),
            ("user", "minh gui thong tin xac minh roi nhe, nho ban kiem tra giup minh phuong an doi"),
            ("assistant", "Dạ em đã kiểm tra và hoàn tất cập nhật theo đúng xác nhận của anh/chị ạ."),
            ("user", "cam on ban nhieu nhe ###STOP###"),
        ],
        "khong_dau_abbrev": [
            ("assistant", "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?"),
            ("user", "chao shop, ktra giup minh dh nay dc ko a"),
            ("assistant", "Dạ anh/chị cho em xin họ tên và mã bưu điện hoặc email để em tra cứu ạ."),
            ("user", "ok nha, minh gui roi do, mail thi minh ko nho"),
            ("assistant", "Dạ em đã kiểm tra và hoàn tất cập nhật theo đúng xác nhận của anh/chị ạ."),
            ("user", "tks shop nha ###STOP###"),
        ],
    }

    variants = [
        ("vi_user_co_dau", "co_dau", None),
        ("vi_user_khong_dau", "khong_dau", None),
        ("vi_user_khong_dau_abbrev", "khong_dau_abbrev", None),
        (
            "vi_user_rq6_improved",
            "khong_dau",
            ImprovedViUserConfig(
                typing_style="khong_dau",
                enable_persona=True,
                enable_few_shot=False,
                enable_length_calibration=True,
                persona=ViPersonaProfile(
                    typing_style="khong_dau",
                    cooperativeness="guarded",
                    register_dialect="casual_south",
                    disclosure_pace="strict_minimal",
                ),
            ),
        ),
    ]

    for domain, task_id in DEFAULT_SMOKE_TASKS:
        task_dict = _load_vi_task_dict(seatau_dir, domain, task_id)
        scenario_text = json.dumps(task_dict.get("user_scenario", {}), ensure_ascii=False)

        for sim_variant, typing_cond, rq6_cfg in variants:
            if rq6_cfg is not None:
                sim = ImprovedVietnameseUserSimulator(
                    llm="mock-llm",
                    instructions=scenario_text,
                    rq6_config=rq6_cfg,
                    domain=domain,
                    task_id=str(task_dict["id"]),
                )
                sys_prompt = sim.system_prompt
                persona_dict = rq6_cfg.persona.to_dict()
                assert "RQ6 Persona Conditioning" in sys_prompt
                assert "RQ6 Burstiness Calibration" in sys_prompt
            else:
                sys_prompt = compose_vi_system_prompt(
                    typing_style=typing_cond, instructions=scenario_text, use_tools=False
                )
                persona_dict = {}

            assert "<PERSONA_GUIDELINES>" not in sys_prompt
            assert "<scenario>" in sys_prompt and "###STOP###" in sys_prompt

            run_id = f"standalone_mock_{domain}_{task_dict['id']}_{sim_variant}"
            msgs = [{"role": r, "content": c, "cost": 0.0} for r, c in mock_dialogues[typing_cond]]
            turn_recs = build_turn_records(run_id, msgs)
            n_u, mean_d, v_cv = summarize_user_turns(turn_recs)

            if typing_cond == "co_dau":
                assert mean_d is not None and mean_d >= 0.70, f"co_dau quá thấp: {mean_d}"
            else:
                assert mean_d is not None and mean_d < 0.05, f"{typing_cond} vẫn còn dấu: {mean_d}"

            raw_runs[run_id] = {
                "id": run_id,
                "task_id": str(task_dict["id"]),
                "domain": domain,
                "lang_id": "vi",
                "typing_condition": typing_cond,
                "is_mock": True,
                "user_system_prompt_chars": len(sys_prompt),
                "messages": msgs,
            }
            runs.append(
                SimRunRecord(
                    run_id=run_id,
                    sim_variant=sim_variant,
                    typing_condition=typing_cond,
                    domain=domain,
                    task_id=str(task_dict["id"]),
                    trial=0,
                    seed=42,
                    agent_llm="mock-agent-llm",
                    user_llm="mock-user-llm",
                    provider="mock",
                    temperature=0.0,
                    top_p=1.0,
                    guideline_sha256=guideline_sha256(typing_cond),
                    persona_config=persona_dict,
                    termination_reason="user_stop",
                    n_user_turns=n_u,
                    mean_diacritic_ratio=mean_d,
                    verb_cv=v_cv,
                    agent_cost_usd=0.0,
                    user_cost_usd=0.0,
                    estimated_cost_usd=0.0,
                    simulation_run_path=f"raw_runs/{run_id}.json",
                    is_mock=True,
                )
            )
            all_turns.extend(turn_recs)
    # Standalone không nạp name_lookup: bản ghi phải là null, không được ghi "fold".
    assert all(r.name_lookup_mode is None and r.name_lookup_version is None for r in runs)
    return runs, all_turns, raw_runs


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Kiểm tra nhanh 2 task với mock LLM (0 USD).")
    ap.add_argument("--seatau-dir", default=None, help="Đường dẫn repo SEATauBench (commit 312f3e6).")
    ap.add_argument("--out-dir", default=str(REPO_ROOT / "sim" / "outputs" / "smoke_mock"))
    ap.add_argument("--standalone-mock", action="store_true", help="Ép chạy chế độ standalone mock.")
    args = ap.parse_args()

    # 1. Kiểm tra guideline & alias tương thích ngược
    assert normalize_typing_condition("diacritics") == "co_dau"
    assert normalize_typing_condition("no_diacritics") == "khong_dau"
    for cond in ("co_dau", "khong_dau", "khong_dau_abbrev"):
        g = load_vi_guidelines(cond, use_tools=False)
        g_tools = load_vi_guidelines(cond, use_tools=True)
        assert len(g_tools) > len(g)
        print(f"[OK] Guideline {cond:17s}: {len(g)} ký tự, sha256={guideline_sha256(cond)}")

    _verify_confound_removal()
    _verify_rq6_leakage_guard()

    # 2. Chạy 2 task (retail/7 + airline/17) với mock LLM
    if HAS_TAU2 and not args.standalone_mock:
        print("[MODE] SEATauBench tau2 đầy đủ (litellm mock_response — KHÔNG gọi API thật)")
        runs, turns, raw_runs = _run_with_tau2_mock()
    else:
        seatau_dir = _find_seatau_dir(args.seatau_dir)
        if seatau_dir is None:
            raise SystemExit(
                "Không tìm thấy thư mục SEATauBench. Truyền --seatau-dir hoặc đặt SEATAU_DIR."
            )
        reason = "ép bằng --standalone-mock" if args.standalone_mock else "Python hiện tại chưa cài tau2"
        print(f"[MODE] Standalone Mock ({reason}) — đọc task thật từ: {seatau_dir}")
        runs, turns, raw_runs = _run_standalone_mock(seatau_dir)

    out_path = write_sim_outputs(args.out_dir, runs, turns, raw_simulation_runs=raw_runs)
    loaded_runs = load_sim_runs(out_path)
    loaded_turns = load_sim_turns(out_path)
    assert len(loaded_runs) == len(runs) and len(loaded_turns) == len(turns)
    lookup_values = {(r["name_lookup_mode"], r["name_lookup_version"]) for r in loaded_runs}
    assert lookup_values == {(r.name_lookup_mode, r.name_lookup_version) for r in runs}
    print(f"[OK] name_lookup (mode, version) trong sim_runs.jsonl: {sorted(lookup_values, key=str)}")
    print(f"[OK] Đã chạy {len(loaded_runs)} phiên mock trên 2 task ({DEFAULT_SMOKE_TASKS}), xuất tại: {out_path}")
    for r in loaded_runs:
        print(
            f"     - {r['domain']}/{r['task_id']} | {r['sim_variant']:24s} | cond={r['typing_condition']:16s} | "
            f"turns={r['n_user_turns']} | diacritic_ratio={r['mean_diacritic_ratio']} | verb_cv={r['verb_cv']}"
        )

    # 3. In dự toán chi phí chạy thật SIM1 (4 phiên) & SIM2Q (160 phiên)
    print("\n--- Dự toán chạy thật SIM1 (2 task × 2 kiểu gõ × 1 trial = 4 phiên) ---")
    print(estimate_sim1_pilot_cost().format_report())

    print("\n--- Dự toán chạy thật SIM2Q (20 task × 2 kiểu gõ × 4 trial = 160 phiên, mốc Qwen3-235B-A22B-Instruct-2507) ---")
    est_sim2q = estimate_batch_cost(
        n_tasks=20,
        n_trials=4,
        n_typing_conditions=2,
        agent_model="anthropic/claude-haiku-5-5",
        user_models=["deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507"],
        judge_model="gpt-6-luna",
    )
    print(est_sim2q.format_report())


if __name__ == "__main__":
    main()
