"""Ba cải tiến và bản gộp, chỉ học từ người train; đăng ký vào tau2 dưới tên `vi_user_rq6_<arm>_<kiểu gõ>`."""
from __future__ import annotations

import contextvars
import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from sim.improved.data import CONDITIONS, LeakageError, load_train, read_json, sha, write_new
from sim.improved_simulator import (
    ImprovedViUserConfig,
    LeakageSafeFewShotPool,
    LengthCalibrationConfig,
    ViPersonaProfile,
    scrub_task_entities,
)
from sim.interface import _WORD

# (persona, few-shot, độ dài)
ARMS = {"len": (False, False, True), "style": (False, True, False), "persona": (True, False, False), "all": (True, True, True)}
_CURRENT_TASK: contextvars.ContextVar = contextvars.ContextVar("rq6_task", default=None)


def variant(arm: str, condition: str) -> str:
    return f"vi_user_rq6_{arm}_{condition}"


def fit(export: Path, split_path: Path, out: Path) -> dict[str, Any]:
    """Học từ TRAIN: phân bố độ dài theo kiểu gõ + kho ví dụ đã tẩy mã. Persona đặt trước, không học từ dữ liệu."""
    split, train = read_json(split_path), load_train(export, split_path)
    length = {}
    for c in CONDITIONS:
        counts = [len(_WORD.findall(u)) for s in train if s.typing_condition == c for u in s.utterances]
        # bỏ trần max_tokens: cắt giữa câu có thể cắt mất ###STOP###
        length[c] = asdict(replace(LengthCalibrationConfig.fit_from_human_turns(counts), soft_max_tokens=None))
    pool = [{"participant_id": s.pid, "domain": s.domain, "task_id": s.task_id, "typing_condition": s.typing_condition,
             "user_utterances": [scrub_task_entities(u) for u in s.utterances[:4]]} for s in train if s.utterances]
    out = Path(out)
    fitted = {"schema": "rq6-fit-1", "is_synthetic": split["is_synthetic"], "split_sha256": sha(split),
              "train_sessions_sha256": sha(sorted(s.session_id for s in train)), "n_train_sessions": len(train),
              "length": length, "pool_file": "fewshot_pool.jsonl", "pool_sha256": sha(pool)}
    write_new(out / "fit.json", fitted)
    (out / "fewshot_pool.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in pool), encoding="utf-8")
    return fitted


def read_pool(fit_dir: Path) -> LeakageSafeFewShotPool:
    fitted, path = read_json(Path(fit_dir) / "fit.json"), Path(fit_dir) / "fewshot_pool.jsonl"
    if sha([json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]) != fitted["pool_sha256"]:
        raise LeakageError("fewshot_pool.jsonl đã bị sửa sau khi fit.")
    return LeakageSafeFewShotPool.from_exported_jsonl(path)


def confirm_pii_review(fit_dir: Path) -> None:
    """Người (không phải AI) đã đọc hết kho ví dụ và xác nhận sạch PII."""
    read_pool(fit_dir)
    write_new(Path(fit_dir) / "pii_review.json", {"pool_sha256": read_json(Path(fit_dir) / "fit.json")["pool_sha256"]})


def check_real_run(arm: str, fit_dir: Path) -> None:
    """Chốt trước khi gửi prompt ra ngoài."""
    fitted = read_json(Path(fit_dir) / "fit.json")
    if fitted["is_synthetic"]:
        raise LeakageError("Cấu hình này học từ dữ liệu giả: không chạy thật.")
    review = Path(fit_dir) / "pii_review.json"
    if ARMS[arm][1] and (not review.exists() or read_json(review)["pool_sha256"] != fitted["pool_sha256"]):
        raise LeakageError("Kho ví dụ chưa được người kiểm PII (python -m sim.improved confirm-pii).")


def freeze(fit_dir: Path, arm: str, selection: dict[str, Any]) -> dict[str, Any]:
    """Chốt một arm (chọn trên TRAIN). Sau bước này mới mở được test."""
    if arm not in ARMS:
        raise ValueError(f"arm phải thuộc {sorted(ARMS)}")
    fitted = read_json(Path(fit_dir) / "fit.json")
    if selection.get("side") != "train":
        raise LeakageError("Phải chọn arm bằng kết quả trên train.")
    body = {**fitted, "schema": "rq6-frozen-1", "fit_sha256": sha(fitted), "arm": arm, "selection": selection}
    body["sha256"] = sha(body)
    write_new(Path(fit_dir) / "frozen.json", body)
    return body


def build_config(arm: str, condition: str, fitted: dict[str, Any]) -> ImprovedViUserConfig:
    persona, shots, length = ARMS[arm]
    return ImprovedViUserConfig(typing_style=condition, enable_persona=persona, enable_few_shot=shots,
                                enable_length_calibration=length, persona=ViPersonaProfile(typing_style=condition),
                                length_config=LengthCalibrationConfig(**fitted["length"][condition]))


def register(arm: str, fit_dir: Path) -> dict[str, str]:
    """Đăng ký arm cho cả hai kiểu gõ; trả về {kiểu gõ: tên user trong tau2}."""
    from tau2.registry import registry
    from tau2.runner import build

    from sim.vi_user_simulator import ImprovedVietnameseUserSimulator

    fitted, pool = read_json(Path(fit_dir) / "fit.json"), read_pool(fit_dir)
    if not hasattr(build.build_user, "__wrapped__"):  # tau2 không đưa task cho user; cần để loại ví dụ cùng task
        original = build.build_user

        def build_user(user_name, environment, task, **kw):
            token = _CURRENT_TASK.set((environment.domain_name, str(task.id)))
            try:
                return original(user_name, environment, task, **kw)
            finally:
                _CURRENT_TASK.reset(token)

        build_user.__wrapped__ = original
        build.build_user = build_user

    def make(condition: str) -> type:
        config = build_config(arm, condition, fitted)

        class ArmUser(ImprovedVietnameseUserSimulator):
            def __init__(self, llm, instructions=None, tools=None, llm_args=None, persona_config=None):
                current = _CURRENT_TASK.get()
                if current is None:
                    raise LeakageError("Không biết task hiện tại nên không loại được ví dụ cùng task.")
                super().__init__(llm, instructions, tools, llm_args, persona_config, rq6_config=config,
                                 few_shot_pool=pool, domain=current[0], task_id=current[1])
        return ArmUser

    names = {c: variant(arm, c) for c in CONDITIONS}
    for c, name in names.items():
        registry._users.pop(name, None)  # cho phép nạp lại với fit khác trong cùng tiến trình
        registry.register_user(make(c), name=name)
    return names
