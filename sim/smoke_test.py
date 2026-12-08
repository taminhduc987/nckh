"""Script kiểm tra nhanh 2 task (1 retail + 1 airline) bằng MOCK LLM — KHÔNG tốn tiền API.

Hỗ trợ hai chế độ:
1. Chế độ SEATauBench đầy đủ (khi chạy trong venv Python 3.12 đã cài `tau2`):
   Đăng ký `vi_user_diacritics`, `vi_user_no_diacritics`, `vi_user_rq6_improved` vào
   `tau2.registry.registry` rồi gọi trực tiếp `build_text_orchestrator` + `run_simulation`
   với `litellm` `mock_response` (giống `viet_gym/test_viet_gym_env.py`).
2. Chế độ Standalone Mock (`--standalone-mock` hoặc tự động fallback khi chưa cài `tau2`):
   Đọc trực tiếp 2 task tiếng Việt thật từ thư mục `SEATauBench/data/tau2/domains/*/vi/tasks.json`,
   kiểm tra lắp ghép system prompt, placeholder `<PERSONA_GUIDELINES>`, tỉ lệ dấu của 2 biến thể,
   cơ chế chặn data leakage của RQ6, xuất file chuẩn cho `analysis/` và in ước tính chi phí API.

Cách chạy:
    python sim/smoke_test.py
    python sim/smoke_test.py --seatau-dir ../tailieu/SEATauBench --out-dir sim/outputs/smoke_mock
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

from sim.cost_estimator import estimate_batch_cost  # noqa: E402
from sim.guidelines_loader import (  # noqa: E402
    guideline_sha256,
    load_vi_guidelines,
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
from sim.vi_user_simulator import (  # noqa: E402
    HAS_TAU2,
    ImprovedVietnameseUserSimulator,
    compose_vi_system_prompt,
    register_vi_users,
)

# 2 task mặc định lấy từ app/task_plan.json (1 retail + 1 airline)
DEFAULT_SMOKE_TASKS = [("retail", "67"), ("airline", "17")]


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
    return tasks[0]


def _verify_rq6_leakage_guard() -> None:
    """Xác nhận bộ lọc chống rò rỉ dữ liệu hoạt động đúng trước khi có dữ liệu thật."""
    empty_pool = LeakageSafeFewShotPool()
    try:
        empty_pool.select_examples(
            current_domain="retail", current_task_id="67", typing_style="no_diacritics"
        )
        raise AssertionError("Kho rỗng phải báo HumanDataNotReadyError!")
    except HumanDataNotReadyError:
        pass

    # Giả lập 3 mẫu để kiểm tra lọc bỏ đúng task_id đang test và participant trong tập eval
    fake_pool = LeakageSafeFewShotPool([
        StyleExemplar("P_TRAIN_1", "retail", "67", "no_diacritics", ("don #W1111111 cua minh",)),  # trùng task -> PHẢI LOẠI
        StyleExemplar("P_EVAL_99", "retail", "80", "no_diacritics", ("shop ktra giup nha",)),       # trùng eval pid -> PHẢI LOẠI
        StyleExemplar("P_TRAIN_2", "retail", "93", "no_diacritics", (scrub_task_entities("ktra don #W9999999 mail a@b.com dum minh"),)),
    ])
    selected = fake_pool.select_examples(
        current_domain="retail",
        current_task_id="67",
        typing_style="no_diacritics",
        eval_participant_ids=("P_EVAL_99",),
        k=2,
        seed=42,
    )
    assert len(selected) == 1 and selected[0].participant_id == "P_TRAIN_2"
    assert "[ORDER_ID]" in selected[0].utterances[0] and "[EMAIL]" in selected[0].utterances[0]
    print("[OK] RQ6 LeakageSafeFewShotPool: chặn đúng same-task + held-out participant + tẩy PII/ID.")


def _run_with_tau2_mock(out_dir: Path) -> tuple[list[SimRunRecord], list[Any], dict[str, Any]]:
    """Chạy đường `build_text_orchestrator` + `run_simulation` THẬT của SEATauBench với litellm mock_response."""
    from tau2.data_model.simulation import TextRunConfig
    from tau2.data_model.tasks import Task
    from tau2.runner.build import build_text_orchestrator
    from tau2.runner.simulation import run_simulation
    from tau2.utils.utils import DATA_DIR

    registered = register_vi_users()
    print(f"[OK] Đã đăng ký vào tau2.registry: {registered}")

    runs: list[SimRunRecord] = []
    all_turns = []
    raw_runs: dict[str, Any] = {}

    variants = [
        ("vi_user_diacritics", "diacritics", "Chào bạn, mình muốn kiểm tra và xử lý đơn hàng giúp mình với ạ. ###STOP###"),
        ("vi_user_no_diacritics", "no_diacritics", "chao shop, ktra giup minh don nay dc ko, ok nha ###STOP###"),
    ]
    for domain, task_id in DEFAULT_SMOKE_TASKS:
        raw_tasks = json.loads((DATA_DIR / "tau2" / "domains" / domain / "vi" / "tasks.json").read_text(encoding="utf-8"))
        tlist = raw_tasks["tasks"] if isinstance(raw_tasks, dict) else raw_tasks
        task_dict = next((t for t in tlist if str(t["id"]) == task_id), tlist[0])
        task = Task.model_validate(task_dict)

        for user_impl, typing_style, mock_user_reply in variants:
            cfg = TextRunConfig(
                domain=domain,
                lang_id="vi",
                user=user_impl,
                llm_agent="gpt-4.1-mini",
                llm_args_agent={"temperature": 0.0, "mock_response": "Dạ em đã tiếp nhận, anh/chị cho em xin thông tin xác minh ạ."},
                llm_user="gpt-4.1-mini",
                llm_args_user={"temperature": 0.0, "mock_response": mock_user_reply},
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
                    typing_condition=typing_style,
                    domain=domain,
                    task_id=str(task.id),
                    trial=0,
                    seed=42,
                    agent_llm=cfg.llm_agent,
                    user_llm=cfg.llm_user,
                    temperature=0.0,
                    guideline_sha256=guideline_sha256(typing_style),
                    termination_reason=str(sim_run.termination_reason),
                    n_user_turns=n_u,
                    mean_diacritic_ratio=mean_d,
                    verb_cv=v_cv,
                    simulation_run_path=f"raw_runs/{run_id}.json",
                    is_mock=True,
                )
            )
            all_turns.extend(turn_recs)
    return runs, all_turns, raw_runs


def _run_standalone_mock(seatau_dir: Path) -> tuple[list[SimRunRecord], list[Any], dict[str, Any]]:
    """Chế độ kiểm tra không cần cài `tau2` (dùng trực tiếp tasks.json của SEATauBench)."""
    runs: list[SimRunRecord] = []
    all_turns = []
    raw_runs: dict[str, Any] = {}

    mock_dialogues = {
        "diacritics": [
            ("assistant", "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?"),
            ("user", "Chào bạn, mình muốn nhờ kiểm tra lại đơn hàng vừa nhận giúp mình nhé."),
            ("assistant", "Dạ anh/chị cho em xin họ tên và mã bưu điện hoặc email để em tra cứu ạ."),
            ("user", "Mình gửi thông tin xác minh rồi nhé, nhờ bạn kiểm tra phương án xử lý phù hợp giúp mình."),
            ("assistant", "Dạ em đã kiểm tra và hoàn tất cập nhật theo đúng yêu cầu của anh/chị ạ."),
            ("user", "Cảm ơn bạn nhiều nhé. ###STOP###"),
        ],
        "no_diacritics": [
            ("assistant", "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?"),
            ("user", "chao shop, ktra giup minh don hang nay vs dc ko?"),
            ("assistant", "Dạ anh/chị cho em xin họ tên và mã bưu điện hoặc email để em tra cứu ạ."),
            ("user", "ok nha, minh gui thong tin r do, mail thi minh ko nho dau"),
            ("assistant", "Dạ em đã kiểm tra và hoàn tất cập nhật theo đúng yêu cầu của anh/chị ạ."),
            ("user", "tks shop nha ###STOP###"),
        ],
    }

    variants = [
        ("vi_user_diacritics", "diacritics", None),
        ("vi_user_no_diacritics", "no_diacritics", None),
        (
            "vi_user_rq6_improved",
            "no_diacritics",
            ImprovedViUserConfig(
                typing_style="no_diacritics",
                enable_persona=True,
                enable_few_shot=False,  # chưa có dữ liệu thật
                enable_length_calibration=True,
                persona=ViPersonaProfile(
                    typing_style="no_diacritics",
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

        for sim_variant, typing_style, rq6_cfg in variants:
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
                    typing_style=typing_style, instructions=scenario_text, use_tools=False
                )
                persona_dict = {}

            # Kiểm tra cấu trúc prompt
            assert "<PERSONA_GUIDELINES>" not in sys_prompt
            assert "<scenario>" in sys_prompt and "###STOP###" in sys_prompt

            run_id = f"standalone_mock_{domain}_{task_dict['id']}_{sim_variant}"
            msgs = [{"role": r, "content": c, "cost": 0.0} for r, c in mock_dialogues[typing_style]]
            turn_recs = build_turn_records(run_id, msgs)
            n_u, mean_d, v_cv = summarize_user_turns(turn_recs)

            if typing_style == "diacritics":
                assert mean_d is not None and mean_d >= 0.55, f"Có dấu nhưng ratio thấp: {mean_d}"
            else:
                assert mean_d is not None and mean_d <= 0.05, f"Không dấu nhưng vẫn còn dấu: {mean_d}"

            raw_runs[run_id] = {
                "id": run_id,
                "task_id": str(task_dict["id"]),
                "domain": domain,
                "lang_id": "vi",
                "is_mock": True,
                "user_system_prompt_chars": len(sys_prompt),
                "messages": msgs,
            }
            runs.append(
                SimRunRecord(
                    run_id=run_id,
                    sim_variant=sim_variant,
                    typing_condition=typing_style,
                    domain=domain,
                    task_id=str(task_dict["id"]),
                    trial=0,
                    seed=42,
                    agent_llm="mock-agent-llm",
                    user_llm="mock-user-llm",
                    temperature=0.0,
                    guideline_sha256=guideline_sha256(typing_style),
                    persona_config=persona_dict,
                    termination_reason="user_stop",
                    n_user_turns=n_u,
                    mean_diacritic_ratio=mean_d,
                    verb_cv=v_cv,
                    agent_cost_usd=0.0,
                    user_cost_usd=0.0,
                    simulation_run_path=f"raw_runs/{run_id}.json",
                    is_mock=True,
                )
            )
            all_turns.extend(turn_recs)
    return runs, all_turns, raw_runs


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Kiểm tra nhanh 2 task với mock LLM (0 USD).")
    ap.add_argument("--seatau-dir", default=None, help="Đường dẫn repo SEATauBench (commit 312f3e6).")
    ap.add_argument("--out-dir", default=str(REPO_ROOT / "sim" / "outputs" / "smoke_mock"))
    ap.add_argument("--standalone-mock", action="store_true", help="Ép chạy chế độ standalone mock.")
    args = ap.parse_args()

    # 1. Kiểm tra file guideline có dấu + không dấu + tools addon
    for style in ("diacritics", "no_diacritics"):
        g = load_vi_guidelines(style, use_tools=False)
        g_tools = load_vi_guidelines(style, use_tools=True)
        assert len(g_tools) > len(g)
        print(f"[OK] Guideline {style}: {len(g)} ký tự, sha256={guideline_sha256(style)}")

    # 2. Kiểm tra cơ chế chống leak RQ6
    _verify_rq6_leakage_guard()

    # 3. Chạy 2 task (retail/67 + airline/17) với mock LLM
    if HAS_TAU2 and not args.standalone_mock:
        print("[MODE] SEATauBench tau2 đầy đủ (dùng litellm mock_response — KHÔNG gọi API thật)")
        runs, turns, raw_runs = _run_with_tau2_mock(Path(args.out_dir))
    else:
        seatau_dir = _find_seatau_dir(args.seatau_dir)
        if seatau_dir is None:
            raise SystemExit(
                "Không tìm thấy thư mục SEATauBench. Truyền --seatau-dir hoặc đặt biến môi trường SEATAU_DIR."
            )
        print(f"[MODE] Standalone Mock (tau2 chưa cài trong Python hiện tại) — đọc task thật từ: {seatau_dir}")
        runs, turns, raw_runs = _run_standalone_mock(seatau_dir)

    out_path = write_sim_outputs(args.out_dir, runs, turns, raw_simulation_runs=raw_runs)

    # 4. Kiểm tra round-trip interface cho Cường (analysis/)
    loaded_runs = load_sim_runs(out_path)
    loaded_turns = load_sim_turns(out_path)
    assert len(loaded_runs) == len(runs) and len(loaded_turns) == len(turns)
    print(f"[OK] Đã chạy {len(loaded_runs)} phiên mock trên 2 task ({DEFAULT_SMOKE_TASKS}), xuất tại: {out_path}")
    for r in loaded_runs:
        print(
            f"     - {r['domain']}/{r['task_id']} | {r['sim_variant']} | "
            f"turns={r['n_user_turns']} | diacritic_ratio={r['mean_diacritic_ratio']} | verb_cv={r['verb_cv']}"
        )

    # 5. In ước tính chi phí API cho đợt chạy thật (RQ1: 20 task × 3 trial × 2 kiểu gõ × 5 user LLM)
    print()
    est = estimate_batch_cost(
        n_tasks=20,
        n_trials=3,
        n_typing_conditions=2,
        agent_model="gpt-4.1-mini",
        user_models=[
            "openrouter/qwen/qwen3-235b-a22b",
            "gpt-4.1-mini",
            "gemini/gemini-2.5-flash",
            "deepseek/deepseek-chat",
            "llama-3.3-70b-instruct",
        ],
        judge_model="gpt-4.1-mini",
    )
    print(est.format_report())


if __name__ == "__main__":
    main()
