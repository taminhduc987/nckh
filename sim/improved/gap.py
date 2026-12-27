"""Đo khoảng cách sim–người thật và mức thu hẹp, kèm khoảng tin cậy bootstrap theo NGƯỜI.

Mỗi phiên người thật được so với trung bình các trial sim cùng (miền, task, kiểu gõ):  d = người − sim.
gap = |trung bình d|;  thu hẹp = gap(gốc) − gap(cải tiến), dương là tốt hơn. Hai bản sim so với cùng những người đó.
Mỗi vòng bootstrap rút lại người (cả cụm phiên của họ) và rút lại trial trong từng ô. Task coi là cố định.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable, Optional

import numpy as np

from sim.improved.data import CONDITIONS, HumanSession, is_synthetic, read_scores, scores_of
from sim.interface import _WORD, compute_diacritic_ratio, compute_verb_cv, load_sim_runs, load_sim_turns, strip_control_tokens

_POLITE = re.compile(r"\b(cam on|vui long|lam on|xin loi|giup)\b|\ba[\s.!?]*$")
Row = tuple[str, tuple[str, str, str], dict[str, Optional[float]]]  # (người/run, ô, metric)


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    return "".join(c for c in text if not unicodedata.combining(c))


def session_metrics(utterances: Iterable[str]) -> dict[str, Optional[float]]:
    """Một hàm duy nhất cho cả người lẫn sim."""
    texts = [u for u in utterances if u]
    words = [len(_WORD.findall(unicodedata.normalize("NFC", u))) for u in texts]
    ratios = [r for r in map(compute_diacritic_ratio, texts) if r is not None]
    return {"words_per_turn": float(np.mean(words)) if words else None, "verb_cv": compute_verb_cv(words),
            "n_user_turns": float(len(texts)), "diacritic_ratio": float(np.mean(ratios)) if ratios else None,
            "polite_turn_rate": float(np.mean([bool(_POLITE.search(_fold(u))) for u in texts])) if texts else None}


def human_rows(sessions: list[HumanSession], rewards: dict[str, float]) -> list[Row]:
    return [(s.pid, (s.domain, s.task_id, s.typing_condition),
             {**session_metrics(s.utterances), "reward": rewards.get(s.session_id)}) for s in sessions]


def sim_rows(run_dir: Path, rewards: dict[str, float]) -> list[Row]:
    texts: dict[str, list[str]] = {}
    for t in load_sim_turns(run_dir):
        if t["role"] == "user":
            texts.setdefault(t["run_id"], []).append(strip_control_tokens(t["content"]))
    return [(r["run_id"], (r["domain"], str(r["task_id"]), r["typing_condition"]),
             {**session_metrics(texts.get(r["run_id"], [])), "reward": rewards.get(r["run_id"])}) for r in load_sim_runs(run_dir)]


def _cells(rows: list[Row], metric: str) -> dict[tuple, np.ndarray]:
    out: dict[tuple, list[float]] = {}
    for _, cell, m in rows:
        if m[metric] is not None:
            out.setdefault(cell, []).append(m[metric])
    return {c: np.array(v) for c, v in out.items()}


def narrowing(human: list[Row], base: list[Row], improved: list[Row], metric: str, *, n_boot: int = 2000,
              seed: int = 0) -> Optional[dict[str, Any]]:
    sims = [_cells(base, metric), _cells(improved, metric)]
    rows = [(p, c, m[metric]) for p, c, m in human if m[metric] is not None and all(c in s for s in sims)]
    if not rows:
        return None
    people, cells = sorted({p for p, _, _ in rows}), sorted({c for _, c, _ in rows})
    pi = np.array([people.index(p) for p, _, _ in rows])
    ci = np.array([cells.index(c) for _, c, _ in rows])
    y = np.array([v for _, _, v in rows], float)
    rng = np.random.default_rng(seed)
    d = [float(np.mean(y - np.array([s[c].mean() for c in cells])[ci])) for s in sims]
    w = rng.multinomial(len(people), np.full(len(people), 1 / len(people)), size=n_boot)[:, pi]
    boot = []
    for s in sims:
        means = np.stack([rng.choice(s[c], (n_boot, len(s[c]))).mean(1) for c in cells], axis=1)
        boot.append((w * (y - means[:, ci])).sum(1) / w.sum(1))
    diff = np.abs(boot[0]) - np.abs(boot[1])
    lo, hi = (float(x) for x in np.percentile(diff, [2.5, 97.5]))
    return {"n_people": len(people), "n_sessions": len(rows), "n_dropped_no_sim": len(human) - len(rows),
            "human_mean": float(y.mean()), "signed_gap_base": d[0], "signed_gap_improved": d[1],
            "gap_base": abs(d[0]), "gap_improved": abs(d[1]), "narrowing": abs(d[0]) - abs(d[1]), "narrowing_ci95": [lo, hi],
            "verdict": "chưa đủ người (<10)" if len(people) < 10 else
                       "thu hẹp" if lo > 0 else "nới rộng" if hi < 0 else "chưa kết luận được"}


def compare(export: Path, sessions: list[HumanSession], base_dir: Path, improved_dir: Path, *, side: str,
            n_boot: int = 2000, seed: int = 0) -> dict[str, Any]:
    runs = {k: load_sim_runs(d) for k, d in (("base", base_dir), ("improved", improved_dir))}
    mock = {r["is_mock"] for v in runs.values() for r in v}
    synthetic = is_synthetic(export)
    if mock != {synthetic}:
        raise ValueError("Không so dữ liệu giả với dữ liệu thật (export và cả hai bản sim phải cùng loại).")
    for key in ("user_llm", "agent_llm", "provider", "quantization", "temperature", "top_p", "litellm_version",
                "seatau_commit", "name_lookup_mode"):
        if len({r[key] for v in runs.values() for r in v}) > 1:
            raise ValueError(f"Bản gốc và bản cải tiến khác nhau ở `{key}`: chênh lệch không còn do cải tiến.")
    human_reward, how = scores_of(export, {s.session_id for s in sessions})
    sims, hows = {}, []
    for k, d in (("base", base_dir), ("improved", improved_dir)):
        rewards, h = read_scores(Path(d) / "scores.csv", {r["run_id"] for r in runs[k]})
        hows.append(h)
        sims[k] = (d, rewards)
    same_judge = how is not None and hows == [how, how]
    human = human_rows(sessions, human_reward if same_judge else {})
    base, improved = (sim_rows(*sims[k]) for k in ("base", "improved"))
    want = {c for _, c, _ in human}
    for k, rows in (("gốc", base), ("cải tiến", improved)):
        missing = want - {c for _, c, _ in rows}
        if missing:
            raise ValueError(f"Bản {k} thiếu {len(missing)} ô (task x kiểu gõ) mà người thật có.")
    metrics = [m for m in human[0][2] if m != "reward" or same_judge]
    out = {m: {c: narrowing([r for r in human if c == "all" or r[1][2] == c], base, improved, m, n_boot=n_boot, seed=seed)
               for c in ("all", *CONDITIONS)} for m in metrics}
    return {"schema": "rq6-gap-1", "side": side, "is_synthetic": synthetic, "n_boot": n_boot, "seed": seed,
            "improved_variants": sorted({r["sim_variant"] for r in runs["improved"]}),
            "reward_compared": same_judge, "metrics": out}


def to_markdown(report: dict[str, Any]) -> str:
    lines = ["**DỮ LIỆU GIẢ, chỉ để kiểm code. Không phải kết quả nghiên cứu.**", ""] if report["is_synthetic"] else []
    lines += [f"Tập: {report['side']}. Dương ở cột thu hẹp là tốt hơn bản gốc.", "",
              "| Chỉ số | Kiểu gõ | Người | TB người thật | Gap gốc | Gap cải tiến | Thu hẹp [CI 95%] | Đọc |",
              "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |"]
    for m, by in report["metrics"].items():
        for c, r in by.items():
            if r:
                lines.append(f"| {m} | {c} | {r['n_people']} | {r['human_mean']:.3f} | {r['gap_base']:.3f} | {r['gap_improved']:.3f} | "
                             f"{r['narrowing']:.3f} [{r['narrowing_ci95'][0]:.3f}, {r['narrowing_ci95'][1]:.3f}] | {r['verdict']} |")
    if not report["reward_compared"]:
        lines += ["", "Chưa so tỉ lệ hoàn thành task: thiếu điểm, hoặc sim và người thật chưa chấm cùng judge."]
    return "\n".join(lines) + "\n"
