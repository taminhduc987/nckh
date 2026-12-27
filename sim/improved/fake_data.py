"""DỮ LIỆU GIẢ để kiểm đường ống RQ6. Không mô phỏng người Việt, không dùng làm kết quả.

Tạo export giả (có file `SYNTHETIC_DATA`) và kết quả sim giả (`is_mock=true`) với độ lệch biết trước, để kiểm phép đo có tìm
lại đúng độ lệch đó không.
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

from sim.improved.data import CONDITIONS, SYNTHETIC_MARKER
from sim.interface import SimRunRecord, build_turn_records, write_sim_outputs

TASKS = [("retail", str(i)) for i in range(6)] + [("airline", str(i)) for i in range(4)]
WORD = {"co_dau": "được", "khong_dau": "duoc"}
SCORING = {"judge_llm": "stub", "judge_args": "{}", "seatau_commit": "fake", "tau2_data_dir": "", "scorer_version": "fake"}


def _csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _texts(rng: random.Random, condition: str, mean_words: float) -> list[str]:
    return [" ".join([WORD[condition]] * max(1, round(rng.gauss(mean_words, 2)))) for _ in range(rng.randint(3, 6))]


def make_export(root: Path, *, n_people: int = 40, mean_words: float = 6.0, person_sd: float = 1.0, seed: int = 0) -> Path:
    rng, root = random.Random(seed), Path(root)
    (root / "runs").mkdir(parents=True)
    (root / SYNTHETIC_MARKER).write_text("DỮ LIỆU GIẢ, không phải người tham gia thật.\n", encoding="utf-8")
    people, sessions, scores = [], [], []
    for p in range(n_people):
        pid, level = f"fake{p:04d}", rng.gauss(mean_words, person_sd)
        people.append({"pid": pid, "region": ["Bắc", "Trung", "Nam"][p % 3]})
        for k in range(5):
            domain, task = ("retail", "73") if k == 0 else TASKS[(p * 4 + k) % len(TASKS)]
            condition = "tu_nhien" if k == 0 else CONDITIONS[(k + p // 5) % 2]
            sid = f"{rng.getrandbits(64):016x}"
            texts = _texts(rng, "co_dau" if k == 0 else condition, level)
            sessions.append({"id": sid, "participant": pid, "config_hash": "fake", "domain": domain, "task_id": task,
                             "is_practice": int(k == 0), "typing_condition": condition, "end_reason": "user_end",
                             "n_user_turns": len(texts)})
            scores.append({"session_id": sid, "reward": int(rng.random() < 0.6), **SCORING})
            (root / "runs" / f"{sid}.json").write_text(json.dumps(
                {"messages": [{"role": "user", "content": t} for t in texts]}, ensure_ascii=False), encoding="utf-8")
    _csv(root / "participants.csv", people)
    _csv(root / "sessions.csv", sessions)
    _csv(root / "scores.csv", scores)
    (root / "withdrawn.csv").write_text("session_id\n", encoding="utf-8-sig")
    return root


def make_sim(root: Path, *, mean_words: float, variants: dict[str, str], trials: int = 4, p_success: float = 0.6,
             seed: int = 1) -> Path:
    rng, runs, turns = random.Random(seed), [], []
    for c, name in variants.items():
        for domain, task in TASKS:
            for t in range(trials):
                rid = f"{name}-{domain}-{task}-{t}"
                turns += build_turn_records(rid, [{"role": "user", "content": x} for x in _texts(rng, c, mean_words)])
                runs.append(SimRunRecord(run_id=rid, sim_variant=name, typing_condition=c, domain=domain, task_id=task,
                                         trial=t, provider="mock", is_mock=True))
    write_sim_outputs(root, runs, turns)
    _csv(Path(root) / "scores.csv", [{"session_id": r.run_id, "reward": int(rng.random() < p_success), **SCORING} for r in runs])
    return Path(root)
