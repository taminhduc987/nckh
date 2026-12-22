"""Tải và kiểm tra tính toàn vẹn các file guideline user simulator tiếng Việt.

Theo quyết định QD5 (`docs/decisions/qd5_sim_analysis_boundary.md`):
- Nguồn duy nhất: `sim/guidelines/*.md`.
- Giá trị chuẩn của `typing_condition`: `co_dau` | `khong_dau` | `khong_dau_abbrev` (exploratory).
- Vẫn giữ ánh xạ tương thích ngược: `diacritics -> co_dau`, `no_diacritics -> khong_dau`.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

TypingCondition = Literal["co_dau", "khong_dau", "khong_dau_abbrev"]
TypingStyle = str  # Chấp nhận cả tên chuẩn (co_dau/khong_dau) và alias cũ (diacritics/no_diacritics)

GUIDELINES_DIR = Path(__file__).resolve().parent / "guidelines"

REQUIRED_STOP_TOKENS = ("###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###")
PERSONA_PLACEHOLDER = "<PERSONA_GUIDELINES>"

_ALIASES: dict[str, TypingCondition] = {
    "co_dau": "co_dau",
    "diacritics": "co_dau",
    "khong_dau": "khong_dau",
    "no_diacritics": "khong_dau",
    "khong_dau_abbrev": "khong_dau_abbrev",
    "no_diacritics_abbrev": "khong_dau_abbrev",
}

CONDITION_TO_FILE: dict[TypingCondition, str] = {
    "co_dau": "vi_diacritics.md",
    "khong_dau": "vi_no_diacritics.md",
    "khong_dau_abbrev": "vi_no_diacritics_chat_abbrev.md",
}


def normalize_typing_condition(typing_style: str) -> TypingCondition:
    key = (typing_style or "").strip().lower()
    if key not in _ALIASES:
        raise ValueError(
            f"typing_style/typing_condition không hợp lệ: {typing_style!r}. "
            f"Chấp nhận: {sorted(_ALIASES)}."
        )
    return _ALIASES[key]


def get_guideline_path(typing_style: str = "co_dau") -> Path:
    cond = normalize_typing_condition(typing_style)
    return GUIDELINES_DIR / CONDITION_TO_FILE[cond]


def load_vi_guidelines(
    typing_style: str = "co_dau",
    use_tools: bool = False,
) -> str:
    """Đọc file hướng dẫn tiếng Việt (ghép thêm `vi_tools_addon.md` nếu `use_tools=True`)."""
    path = get_guideline_path(typing_style)
    text = path.read_text(encoding="utf-8").strip()
    if use_tools:
        addon = (GUIDELINES_DIR / "vi_tools_addon.md").read_text(encoding="utf-8").strip()
        text = f"{text}\n\n{addon}"

    for token in REQUIRED_STOP_TOKENS:
        if token not in text:
            raise ValueError(f"File guideline {path.name} thiếu token bắt buộc: {token}")
    if PERSONA_PLACEHOLDER not in text:
        raise ValueError(f"File guideline {path.name} thiếu placeholder {PERSONA_PLACEHOLDER}")
    return text


def guideline_sha256(
    typing_style: str = "co_dau",
    use_tools: bool = False,
) -> str:
    """Hash ngắn (12 ký tự) để ghi log reproducibility (QD5 & CLAUDE.md §2.4)."""
    content = load_vi_guidelines(typing_style=typing_style, use_tools=use_tools)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
