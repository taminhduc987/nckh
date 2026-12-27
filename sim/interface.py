"""Interface chuẩn hóa giữa `sim/` và `analysis/` (cho Cường) — schema `sim-interface-v1.1`.

Khớp 1-1 với:
- `docs/data_contract.md` (giá trị `typing_condition`: `co_dau` | `khong_dau` | `khong_dau_abbrev`).
- `docs/decisions/qd5_sim_analysis_boundary.md` (giao tiếp qua file JSONL/JSON, `analysis/` KHÔNG import `sim/`).
- `docs/decisions/user_sim_qwen_route.md` (bổ sung `provider`, `quantization`, `top_p`, `litellm_version`).
- `docs/decisions/qd4_name_lookup.md` (bổ sung `name_lookup_mode`, `name_lookup_version`).
- `app/textstats.py` (cùng định nghĩa `diacritic_ratio`).

Cách Cường (`analysis/`) đọc file (KHÔNG cần import `sim/`):
    df_runs = pd.read_json("sim/outputs/<dot>/sim_runs.jsonl", lines=True)
    df_turns = pd.read_json("sim/outputs/<dot>/sim_turns.jsonl", lines=True)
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
SCHEMA_VERSION = "sim-interface-v1.1"

# Khớp chính xác `app/textstats.py` (đã xác minh trên origin/main ngày 2026-12-21)
_VI_MARKED = set("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


# Token điều khiển của tau2 không phải chữ người dùng gõ: bỏ trước khi đếm từ, nếu không "STOP" bị tính là một từ
# không dấu và kéo `diacritic_ratio` của sim xuống so với người thật (web cũng không cho gõ token này).
CONTROL_TOKENS = ("###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###")


def strip_control_tokens(text: str) -> str:
    for token in CONTROL_TOKENS:
        text = text.replace(token, " ")
    return text.strip()


def compute_diacritic_ratio(text: str) -> Optional[float]:
    """Tỉ lệ từ chữ cái có ít nhất 1 ký tự mang dấu tiếng Việt (khớp `app/textstats.py`)."""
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
    """Một lượt hội thoại chuẩn hóa (tương đương bảng `turns` của nhánh người thật).

    `content` giữ nguyên văn; `n_chars`, `n_words`, `diacritic_ratio` của lượt user KHÔNG tính token điều khiển.
    """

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
    """Một phiên mô phỏng hoàn chỉnh (khớp `sessions` + metadata tái lập QD1/QD4/QD5/Qwen route)."""

    run_id: str
    source: str = "simulated"
    sim_variant: str = "vi_user_co_dau"  # vi_user_co_dau | vi_user_khong_dau | vi_user_khong_dau_abbrev | vi_user_rq6_improved
    typing_condition: str = "co_dau"  # Chuẩn web export: co_dau | khong_dau | khong_dau_abbrev
    domain: str = ""
    task_id: str = ""
    trial: int = 0
    seed: int = 42
    lang_id: str = "vi"
    seatau_commit: str = SEATAU_PINNED_COMMIT
    agent_llm: str = ""
    user_llm: str = ""
    provider: Optional[str] = None
    quantization: Optional[str] = None
    temperature: Optional[float] = 0.0
    top_p: Optional[float] = 1.0
    litellm_version: Optional[str] = None
    # null = CHƯA nạp name_lookup trong tiến trình này. Chỉ điền giá trị trả về từ `install_qd4_name_lookup()`.
    name_lookup_mode: Optional[str] = None  # None | "fold" | "exact"
    name_lookup_version: Optional[str] = None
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
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    estimated_cost_usd: Optional[float] = None
    agent_cost_usd: Optional[float] = None
    user_cost_usd: Optional[float] = None
    simulation_run_path: Optional[str] = None
    is_mock: bool = False
    schema_version: str = SCHEMA_VERSION


def build_turn_records(run_id: str, messages: list[dict[str, Any]]) -> list[SimTurnRecord]:
    records: list[SimTurnRecord] = []
    for idx, msg in enumerate(messages):
        content = str(msg.get("content") or "")
        role = str(msg.get("role") or "unknown")
        typed = strip_control_tokens(content) if role == "user" else content
        words = _WORD.findall(unicodedata.normalize("NFC", typed))
        records.append(
            SimTurnRecord(
                run_id=run_id,
                turn=idx,
                role=role,
                content=content,
                n_chars=len(typed),
                n_words=len(words),
                diacritic_ratio=compute_diacritic_ratio(typed) if role == "user" else None,
                cost_usd=msg.get("cost"),
            )
        )
    return records


def summarize_user_turns(turns: list[SimTurnRecord]) -> tuple[int, Optional[float], Optional[float]]:
    """Trả về (n_user_turns, mean_diacritic_ratio, verb_cv) bỏ qua token dừng thuần."""
    user_turns = [
        t
        for t in turns
        if t.role == "user" and strip_control_tokens(t.content)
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
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    if raw_simulation_runs:
        raw_dir = root / "raw_runs"
        raw_dir.mkdir(exist_ok=True)
        for run_id, payload in raw_simulation_runs.items():
            (raw_dir / f"{run_id}.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )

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
        "typing_conditions": sorted({r.typing_condition for r in runs}),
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
    p = Path(path_or_dir)
    return _read_jsonl(p / "sim_runs.jsonl" if p.is_dir() else p)


def load_sim_turns(path_or_dir: str | Path) -> list[dict[str, Any]]:
    p = Path(path_or_dir)
    return _read_jsonl(p / "sim_turns.jsonl" if p.is_dir() else p)
