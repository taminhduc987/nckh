"""Interface chuẩn hóa giữa `sim/` và `analysis/` (cho Cường).

Khớp 1-1 với các trường đo trong `app/db.py`, `app/textstats.py` và `SimulationRun` JSON
của SEATauBench (commit `312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9`).

Cách Cường (`analysis/`) gọi:
    from sim.interface import load_sim_runs, load_sim_turns
    runs = load_sim_runs("sim/outputs/smoke_mock")   # list[dict] -> pd.DataFrame(runs)
    turns = load_sim_turns("sim/outputs/smoke_mock") # list[dict] -> pd.DataFrame(turns)
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

SEATAU_PINNED_COMMIT = "312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9"
SCHEMA_VERSION = "sim-interface-v1"

# Khớp chính xác định nghĩa của `app/textstats.py` để so sánh sim vs real không bị lệch thước đo
_VI_MARKED = set("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def compute_diacritic_ratio(text: str) -> Optional[float]:
    """Tỉ lệ từ chữ cái mang ít nhất 1 ký tự có dấu tiếng Việt (khớp `app/textstats.py`)."""
    words = _WORD.findall(unicodedata.normalize("NFC", text.lower()))
    if not words:
        return None
    marked = sum(1 for w in words if any(c in _VI_MARKED for c in w))
    return round(marked / len(words), 4)


def compute_verb_cv(word_counts: list[int]) -> Optional[float]:
    """Hệ số biến thiên độ dài lượt nói (VerbCV = std / mean, theo Zhou et al. arXiv:2603.11245)."""
    valid = [w for w in word_counts if w > 0]
    if len(valid) < 2:
        return None
    mean = sum(valid) / len(valid)
    if mean == 0:
        return None
    var = sum((w - mean) ** 2 for w in valid) / (len(valid) - 1)
    return round(math.sqrt(var) / mean, 4)


@dataclass
class SimTurnRecord:
    """Một lượt hội thoại chuẩn hóa (tương đương bảng `turns` của nhánh người thật)."""

    run_id: str
    turn: int
    role: str  # "user" | "assistant" | "tool"
    content: str
    n_chars: int
    n_words: int
    diacritic_ratio: Optional[float]
    cost_usd: Optional[float] = None


@dataclass
class SimRunRecord:
    """Một phiên mô phỏng hoàn chỉnh (khớp bảng `sessions` + metadata tái lập CLAUDE.md §2.4)."""

    run_id: str
    source: str = "simulated"
    sim_variant: str = "vi_user_diacritics"  # baseline_seatau | vi_user_diacritics | vi_user_no_diacritics | vi_user_rq6_improved
    typing_condition: str = "diacritics"  # diacritics | no_diacritics
    domain: str = ""
    task_id: str = ""
    trial: int = 0
    seed: int = 42
    lang_id: str = "vi"
    seatau_commit: str = SEATAU_PINNED_COMMIT
    agent_llm: str = ""
    user_llm: str = ""
    temperature: Optional[float] = 0.0
    guideline_sha256: str = ""
    persona_config: dict[str, Any] = field(default_factory=dict)
    run_date_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    termination_reason: str = ""
    reward: Optional[float] = None
    db_reward: Optional[float] = None
    nl_reward: Optional[float] = None
    n_user_turns: int = 0
    mean_diacritic_ratio: Optional[float] = None
    verb_cv: Optional[float] = None
    agent_cost_usd: Optional[float] = None
    user_cost_usd: Optional[float] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    simulation_run_path: Optional[str] = None  # Đường dẫn file SimulationRun JSON gốc của SEATauBench
    is_mock: bool = False
    schema_version: str = SCHEMA_VERSION


def build_turn_records(run_id: str, messages: list[dict[str, Any]]) -> list[SimTurnRecord]:
    records: list[SimTurnRecord] = []
    for idx, msg in enumerate(messages):
        content = str(msg.get("content") or "")
        words = _WORD.findall(content)
        role = str(msg.get("role") or "unknown")
        records.append(
            SimTurnRecord(
                run_id=run_id,
                turn=idx,
                role=role,
                content=content,
                n_chars=len(content),
                n_words=len(words),
                diacritic_ratio=compute_diacritic_ratio(content) if role == "user" else None,
                cost_usd=msg.get("cost"),
            )
        )
    return records


def summarize_user_turns(turns: list[SimTurnRecord]) -> tuple[int, Optional[float], Optional[float]]:
    """Trả về (n_user_turns, mean_diacritic_ratio, verb_cv) bỏ qua token dừng thuần."""
    user_turns = [
        t for t in turns if t.role == "user" and t.content.strip() not in ("###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###")
    ]
    n = len(user_turns)
    ratios = [t.diacritic_ratio for t in user_turns if t.diacritic_ratio is not None]
    mean_d = round(sum(ratios) / len(ratios), 4) if ratios else None
    verb_cv = compute_verb_cv([t.n_words for t in user_turns])
    return n, mean_d, verb_cv


def write_sim_outputs(
    out_dir: str | Path,
    runs: list[SimRunRecord],
    turns: list[SimTurnRecord],
    raw_simulation_runs: Optional[dict[str, Any]] = None,
) -> Path:
    """Ghi bộ file chuẩn để Cường (`analysis/`) đọc bằng `load_sim_runs` / `load_sim_turns`."""
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    if raw_simulation_runs:
        raw_dir = root / "raw_runs"
        raw_dir.mkdir(exist_ok=True)
        for run_id, payload in raw_simulation_runs.items():
            p = raw_dir / f"{run_id}.json"
            p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    (root / "sim_runs.jsonl").write_text(
        "\n".join(json.dumps(asdict(r), ensure_ascii=False) for r in runs) + ("\n" if runs else ""),
        encoding="utf-8",
    )
    (root / "sim_turns.jsonl").write_text(
        "\n".join(json.dumps(asdict(t), ensure_ascii=False) for t in turns) + ("\n" if turns else ""),
        encoding="utf-8",
    )
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "seatau_commit": SEATAU_PINNED_COMMIT,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_runs": len(runs),
        "n_turns": len(turns),
        "is_mock": all(r.is_mock for r in runs) if runs else True,
        "files": {
            "runs": "sim_runs.jsonl",
            "turns": "sim_turns.jsonl",
            "raw_runs_dir": "raw_runs" if raw_simulation_runs else None,
        },
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return root


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_sim_runs(path_or_dir: str | Path) -> list[dict[str, Any]]:
    """API chính cho `analysis/` đọc danh sách phiên mô phỏng (dễ chuyển sang pandas.DataFrame)."""
    p = Path(path_or_dir)
    target = p / "sim_runs.jsonl" if p.is_dir() else p
    return _read_jsonl(target)


def load_sim_turns(path_or_dir: str | Path) -> list[dict[str, Any]]:
    """API chính cho `analysis/` đọc danh sách từng lượt hội thoại của phiên mô phỏng."""
    p = Path(path_or_dir)
    target = p / "sim_turns.jsonl" if p.is_dir() else p
    return _read_jsonl(target)
