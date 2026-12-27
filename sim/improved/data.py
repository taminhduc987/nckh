"""Đọc web export, chia người thành train/test, và chặn đọc hội thoại test trước khi cấu hình đã đóng băng.

`pid` đổi sau mỗi lần export (docs/data_contract.md), nên file chia lưu `sessions.id` (ổn định), còn việc chia làm theo người.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sim.interface import strip_control_tokens

CONDITIONS = ("co_dau", "khong_dau")
SYNTHETIC_MARKER = "SYNTHETIC_DATA"  # file đánh dấu export giả


class LeakageError(RuntimeError):
    """Thao tác này sẽ làm rò dữ liệu test."""


@dataclass(frozen=True)
class HumanSession:
    session_id: str
    pid: str
    domain: str
    task_id: str
    typing_condition: str
    utterances: tuple[str, ...]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_new(path: Path, obj: Any) -> None:
    """Ghi file mới; không ghi đè (chia lại hay đóng băng lại sau khi xem kết quả là rò dữ liệu)."""
    path = Path(path)
    if path.exists():
        raise LeakageError(f"{path} đã có, không ghi đè.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _table(export: Path, name: str) -> list[dict[str, str]]:
    path = Path(export) / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Export thiếu {path.name} (cần schema >= 1.2).")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def is_synthetic(export: Path) -> bool:
    return (Path(export) / SYNTHETIC_MARKER).exists()


def eligible_sessions(export: Path) -> list[dict[str, str]]:
    """Phiên chính, kiểu gõ được gán, không lỗi kỹ thuật, chưa rút lui. Không đọc nội dung tin nhắn."""
    gone = {r["session_id"] for r in _table(export, "withdrawn")}
    rows = [r for r in _table(export, "sessions")
            if r["is_practice"] == "0" and r["typing_condition"] in CONDITIONS and r["id"] not in gone
            and r["end_reason"] and r["end_reason"] != "lost_session" and not r["end_reason"].startswith("error")
            and int(r["n_user_turns"] or 0) > 0]
    hashes = {r["config_hash"] for r in rows}
    if len(hashes) > 1:
        raise ValueError(f"Export có nhiều config_hash {sorted(hashes)}: lọc về một cấu hình trước.")
    return rows


def make_split(export: Path, out: Path, *, seed: int, test_frac: float = 0.5) -> dict[str, Any]:
    """Chia theo NGƯỜI, phân tầng theo vùng. Chỉ nhìn bảng, không nhìn hội thoại hay điểm."""
    if not 0 < test_frac < 1:
        raise ValueError("test_frac phải nằm giữa 0 và 1.")
    rows = eligible_sessions(export)
    region = {p["pid"]: p["region"] for p in _table(export, "participants")}
    first = {}
    for r in rows:  # thứ tự theo session id vì pid đổi giữa các lần export
        first[r["participant"]] = min(first.get(r["participant"], r["id"]), r["id"])
    strata: dict[str, list[str]] = {}
    for pid in sorted(first, key=first.__getitem__):
        strata.setdefault(region.get(pid, ""), []).append(pid)
    rng, order = random.Random(seed), []
    for name in sorted(strata):
        rng.shuffle(strata[name])
        order += [((i + rng.random()) / len(strata[name]), pid) for i, pid in enumerate(strata[name])]
    ranked = [pid for _, pid in sorted(order)]
    test = set(ranked[:round(len(ranked) * test_frac)])
    if not test or len(test) == len(ranked):
        raise ValueError("Quá ít người để chia train/test.")
    split = {"schema": "rq6-split-1", "created_utc": now(), "seed": seed, "test_frac": test_frac,
             "is_synthetic": is_synthetic(export),
             "n_people": {"train": len(ranked) - len(test), "test": len(test)},
             "train": sorted(r["id"] for r in rows if r["participant"] not in test),
             "test": sorted(r["id"] for r in rows if r["participant"] in test)}
    write_new(out, split)
    return split


def _load(export: Path, split: dict[str, Any], side: str) -> list[HumanSession]:
    rows = eligible_sessions(export)
    where = {s: k for k in ("train", "test") for s in split[k]}
    new = [r["id"] for r in rows if r["id"] not in where]
    if new:
        raise LeakageError(f"{len(new)} phiên chưa có trong file chia: chỉ chia sau khi đã khóa dữ liệu.")
    sides: dict[str, set[str]] = {}
    for r in rows:
        sides.setdefault(r["participant"], set()).add(where[r["id"]])
    if any(len(v) > 1 for v in sides.values()):
        raise LeakageError("Có người nằm ở cả train lẫn test.")
    out = []
    for r in rows:
        if where[r["id"]] != side:
            continue
        path = Path(export) / "runs" / f"{r['id']}.json"
        if not path.exists():
            path = Path(export) / "runs_partial" / f"{r['id']}.json"
        texts = [strip_control_tokens(m.get("content") or "") for m in read_json(path)["messages"] if m["role"] == "user"]
        out.append(HumanSession(r["id"], r["participant"], r["domain"], str(r["task_id"]), r["typing_condition"],
                                tuple(t for t in texts if t)))
    return out


def load_train(export: Path, split_path: Path) -> list[HumanSession]:
    return _load(export, read_json(split_path), "train")


def open_test(export: Path, split_path: Path, frozen_path: Path) -> list[HumanSession]:
    """Mở tập test. Chỉ được khi cấu hình đã đóng băng từ đúng train này, và chỉ cho MỘT cấu hình duy nhất."""
    split, frozen = read_json(split_path), read_json(frozen_path)
    if frozen.get("schema") != "rq6-frozen-1" or frozen["sha256"] != sha({k: v for k, v in frozen.items() if k != "sha256"}):
        raise LeakageError("Cấu hình chưa đóng băng hoặc đã bị sửa sau khi đóng băng.")
    if frozen["split_sha256"] != sha(split):
        raise LeakageError("Cấu hình được tinh chỉnh từ một cách chia khác.")
    if frozen["train_sessions_sha256"] != sha(sorted(s.session_id for s in _load(export, split, "train"))):
        raise LeakageError("Tập train đã đổi từ lúc tinh chỉnh (có người rút lui?): phải fit lại.")
    log = Path(split_path).with_name("test_access.jsonl")
    used = {json.loads(x)["frozen_sha256"] for x in log.read_text(encoding="utf-8").splitlines()} if log.exists() else set()
    if used - {frozen["sha256"]}:
        raise LeakageError("Tập test đã dùng cho một cấu hình khác: không được đổi cấu hình rồi đo lại.")
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at_utc": now(), "frozen_sha256": frozen["sha256"]}) + "\n")
    return _load(export, split, "test")


def scores_of(export: Path, ids: set[str]) -> tuple[dict[str, float], Optional[tuple]]:
    """(reward theo phiên, dấu vết cách chấm). Chỉ trả về phiên trong `ids`."""
    return read_scores(Path(export) / "scores.csv", ids)


SCORING = ("judge_llm", "judge_args", "seatau_commit", "tau2_data_dir", "scorer_version")


def read_scores(path: Path, ids: set[str]) -> tuple[dict[str, float], Optional[tuple]]:
    if not Path(path).exists():
        return {}, None
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["session_id"] in ids and r["reward"] != ""]
    how = {tuple(r.get(k, "") for k in SCORING) for r in rows}
    if len(how) > 1:
        raise ValueError(f"{path}: các phiên được chấm theo nhiều cách khác nhau.")
    return {r["session_id"]: float(r["reward"]) for r in rows}, next(iter(how), None)
