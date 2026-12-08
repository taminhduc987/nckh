"""Tải và kiểm tra tính toàn vẹn các file guideline user simulator tiếng Việt."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

TypingStyle = Literal["diacritics", "no_diacritics"]

GUIDELINES_DIR = Path(__file__).resolve().parent / "guidelines"

REQUIRED_STOP_TOKENS = ("###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###")
PERSONA_PLACEHOLDER = "<PERSONA_GUIDELINES>"

STYLE_TO_FILE: dict[TypingStyle, str] = {
    "diacritics": "vi_diacritics.md",
    "no_diacritics": "vi_no_diacritics.md",
}


def get_guideline_path(typing_style: TypingStyle = "diacritics") -> Path:
    if typing_style not in STYLE_TO_FILE:
        raise ValueError(
            f"typing_style không hợp lệ: {typing_style!r}. Chỉ chấp nhận {list(STYLE_TO_FILE)}."
        )
    return GUIDELINES_DIR / STYLE_TO_FILE[typing_style]


def load_vi_guidelines(
    typing_style: TypingStyle = "diacritics",
    use_tools: bool = False,
) -> str:
    """Đọc file hướng dẫn tiếng Việt (và ghép thêm phần user tools nếu use_tools=True)."""
    path = get_guideline_path(typing_style)
    text = path.read_text(encoding="utf-8").strip()
    if use_tools:
        addon = (GUIDELINES_DIR / "vi_tools_addon.md").read_text(encoding="utf-8").strip()
        text = f"{text}\n\n{addon}"

    # Kiểm tra an toàn: đảm bảo không bị mất token dừng hay placeholder persona
    for token in REQUIRED_STOP_TOKENS:
        if token not in text:
            raise ValueError(f"File guideline {path.name} thiếu token bắt buộc: {token}")
    if PERSONA_PLACEHOLDER not in text:
        raise ValueError(f"File guideline {path.name} thiếu placeholder {PERSONA_PLACEHOLDER}")
    return text


def guideline_sha256(
    typing_style: TypingStyle = "diacritics",
    use_tools: bool = False,
) -> str:
    """Hash ngắn (12 ký tự) để ghi log reproducibility theo CLAUDE.md §2.4."""
    content = load_vi_guidelines(typing_style=typing_style, use_tools=use_tools)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
