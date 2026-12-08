"""Khung thiết kế Improved User Simulator cho RQ6 (A1: Persona, A2: Leakage-Safe Few-Shot, A3: Burstiness/Length).

LƯU Ý CHỐNG RÒ RỈ DỮ LIỆU (CLAUDE.md §2.6):
- Trục A2 (few-shot từ hội thoại thật) CHỈ là khung code + cơ chế bảo vệ split.
  Không nạp dữ liệu mẫu bịa đặt làm few-shot chính thức; chỉ cấp file hội thoại thật
  (đã tách fold đánh giá) sau khi hoàn tất thu dữ liệu người thật.
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal, Optional

from .guidelines_loader import TypingStyle

Cooperativeness = Literal["cooperative", "guarded", "frustrated_on_friction"]
RegisterDialect = Literal["neutral_north", "casual_south", "formal_older", "code_mix_office"]
DisclosurePace = Literal["strict_minimal", "progressive"]


class HumanDataNotReadyError(RuntimeError):
    """Báo lỗi tường minh nếu bật few-shot thật trước khi có dữ liệu người thật."""


# ---------------------------------------------------------------------------
# Trục A1: Factored Vietnamese Persona (tương thích PersonaConfig của SEATauBench)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ViPersonaProfile:
    """Hồ sơ hành vi trực giao nhằm khắc phục 'Easy Mode' (Zhou et al., 2026)
    và thiên lệch ngôn ngữ/nhân khẩu (Seshadri et al., 2026)."""

    typing_style: TypingStyle = "diacritics"
    cooperativeness: Cooperativeness = "guarded"
    register_dialect: RegisterDialect = "neutral_north"
    disclosure_pace: DisclosurePace = "strict_minimal"

    def to_dict(self) -> dict[str, Any]:
        return {
            "typing_style": self.typing_style,
            "cooperativeness": self.cooperativeness,
            "register_dialect": self.register_dialect,
            "disclosure_pace": self.disclosure_pace,
        }

    def to_guidelines_text(self) -> str:
        """Tương thích trực tiếp với chữ ký PersonaConfig.to_guidelines_text() của SEATauBench."""
        lines = ["## Hồ sơ Hành vi Người dùng (RQ6 Persona Conditioning)"]

        if self.cooperativeness == "guarded":
            lines.append(
                "- **Mức độ hợp tác (Thận trọng — chống 'Easy Mode'):** "
                "Không tự gợi ý bước xử lý thay nhân viên, không khen ngợi hay cảm ơn thừa sau mỗi lượt. "
                "Chỉ xác nhận ngắn gọn khi đúng yêu cầu; nếu nhân viên trả lời mơ hồ thì hỏi vặn lại."
            )
        elif self.cooperativeness == "frustrated_on_friction":
            lines.append(
                "- **Mức độ hợp tác (Thiếu kiên nhẫn khi gặp trở ngại):** "
                "Nếu nhân viên hỏi lặp thông tin đã đưa, xử lý chậm hoặc từ chối yêu cầu, hãy bộc lộ sự sốt ruột "
                "hoặc thắc mắc tự nhiên như khách hàng thật (nhưng không dùng lời lẽ xúc phạm)."
            )
        else:
            lines.append(
                "- **Mức độ hợp tác (Bình thường):** Trao đổi lịch sự vừa phải, đi thẳng vào mục tiêu."
            )

        dialect_map = {
            "neutral_north": "Dùng giọng miền Bắc trung tính (vd: 'mình', 'bạn', 'nhé', 'hộ mình', 'thế à').",
            "casual_south": "Dùng giọng miền Nam thân mật khi nhắn chat (vd: 'mình', 'shop', 'nha', 'dùm mình', 'vậy').",
            "formal_older": "Đóng vai khách trung niên/lớn tuổi, câu chữ từ tốn, thỉnh thoảng hỏi lại khi gặp thuật ngữ công nghệ/tiếng Anh.",
            "code_mix_office": "Đóng vai nhân viên văn phòng trẻ hay trộn nhẹ từ tiếng Anh thông dụng trong chat CSKH (vd: 'check order', 'refund', 'cancel', 'confirm').",
        }
        lines.append(f"- **Ngữ vực & phương ngữ:** {dialect_map[self.register_dialect]}")

        if self.disclosure_pace == "strict_minimal":
            lines.append(
                "- **Nhịp tiết lộ thông tin (Tối thiểu nghiêm ngặt):** "
                "Mỗi lượt chỉ cung cấp ĐÚNG 1 nhóm thông tin mà nhân viên vừa hỏi; không khai trước mã đơn, zip hay điều kiện dự phòng khi chưa bị hỏi."
            )
        else:
            lines.append(
                "- **Nhịp tiết lộ thông tin (Tuần tự):** Trả lời đủ các ý nhân viên hỏi trong lượt đó, không khai thừa thông tin chưa hỏi."
            )

        return "\n".join(lines)

    @classmethod
    def sample_weighted(cls, weights: dict[str, dict[str, float]], seed: int = 42) -> "ViPersonaProfile":
        """Lấy mẫu persona có trọng số tái lập theo seed (tương tự PersonaConfig.from_dict)."""
        rng = random.Random(seed)
        chosen: dict[str, Any] = {}
        for attr, dist in weights.items():
            items = list(dist.items())
            total = sum(w for _, w in items)
            r = rng.random() * total
            acc = 0.0
            for val, w in items:
                acc += w
                if r <= acc:
                    chosen[attr] = val
                    break
        return cls(**chosen)


# ---------------------------------------------------------------------------
# Trục A2: Leakage-Safe Style-Only Few-Shot Retrieval (Khung chờ dữ liệu thật)
# ---------------------------------------------------------------------------
_SCRUB_PATTERNS = [
    (re.compile(r"#W\d+", re.IGNORECASE), "[ORDER_ID]"),
    (re.compile(r"\b[A-Z0-9]{6}\b"), "[CODE]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"\b\d{5}\b"), "[ZIP]"),
    (re.compile(r"(?:\+?84|0)(?:[\s.-]?\d){9,10}\b"), "[PHONE]"),
]


def scrub_task_entities(text: str) -> str:
    """Tẩy mã đơn, email, SĐT, zip khỏi câu thoại người thật để chỉ giữ phong cách viết."""
    out = text.strip()
    for pat, repl in _SCRUB_PATTERNS:
        out = pat.sub(repl, out)
    return out


@dataclass(frozen=True)
class StyleExemplar:
    participant_id: str
    domain: str
    task_id: str
    typing_condition: TypingStyle
    utterances: tuple[str, ...]


class LeakageSafeFewShotPool:
    """Kho ví dụ phong cách từ hội thoại người thật với cơ chế chặn rò rỉ tập đánh giá.

    Quy tắc chống leak:
    1. Luôn loại bỏ mọi hội thoại có `task_id == current_task_id` (Leave-One-Task-Out).
    2. Luôn loại bỏ mọi hội thoại có `participant_id` nằm trong `eval_participant_ids`
       (Participant-Disjoint Cross-Validation).
    3. Chỉ nạp câu chữ đã tẩy thực thể (`scrub_task_entities`), KHÔNG nạp lời agent hay đáp án.
    """

    def __init__(self, exemplars: Optional[list[StyleExemplar]] = None):
        self._exemplars: list[StyleExemplar] = list(exemplars or [])

    @property
    def is_ready(self) -> bool:
        return len(self._exemplars) > 0

    @classmethod
    def from_exported_jsonl(cls, jsonl_path: str | Path) -> "LeakageSafeFewShotPool":
        """Nạp từ file JSONL export của web (`app/main.py` -> admin export zip).
        Mỗi dòng JSON tối thiểu gồm: participant_id, domain, task_id, typing_condition, user_utterances."""
        path = Path(jsonl_path)
        if not path.exists():
            raise HumanDataNotReadyError(
                f"Chưa có dữ liệu hội thoại thật tại {path}. "
                "Chỉ bật RQ6 few-shot sau khi thu xong dữ liệu người thật và tách fold đánh giá."
            )
        items: list[StyleExemplar] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            utts = tuple(
                scrub_task_entities(u)
                for u in row.get("user_utterances", [])
                if isinstance(u, str) and u.strip()
            )
            if not utts:
                continue
            items.append(
                StyleExemplar(
                    participant_id=str(row["participant_id"]),
                    domain=str(row["domain"]),
                    task_id=str(row["task_id"]),
                    typing_condition=row["typing_condition"],
                    utterances=utts[:4],
                )
            )
        return cls(items)

    def select_examples(
        self,
        *,
        current_domain: str,
        current_task_id: str,
        typing_style: TypingStyle,
        eval_participant_ids: Iterable[str] = (),
        k: int = 3,
        seed: int = 42,
    ) -> list[StyleExemplar]:
        if not self.is_ready:
            raise HumanDataNotReadyError(
                "Kho few-shot người thật đang rỗng. Giữ `enable_few_shot=False` cho tới khi có dữ liệu thật."
            )
        blocked_pids = {str(x) for x in eval_participant_ids}
        candidates = [
            ex
            for ex in self._exemplars
            if ex.typing_condition == typing_style
            and not (ex.domain == current_domain and ex.task_id == str(current_task_id))
            and ex.participant_id not in blocked_pids
        ]
        # Ưu tiên cùng domain nhưng KHÁC task_id; nếu thiếu mới lấy domain khác
        same_domain = [ex for ex in candidates if ex.domain == current_domain]
        pool = same_domain if len(same_domain) >= k else candidates
        rng = random.Random(f"{seed}:{current_domain}:{current_task_id}:{typing_style}")
        return rng.sample(pool, k=min(k, len(pool)))

    @staticmethod
    def format_prompt_block(examples: list[StyleExemplar]) -> str:
        if not examples:
            return ""
        lines = [
            "## Ví dụ Phong cách Nhắn tin của Người dùng Việt Thật (CHỈ học nhịp viết, KHÔNG chép nội dung)",
        ]
        for idx, ex in enumerate(examples, 1):
            joined = " | ".join(f'"{u}"' for u in ex.utterances[:3])
            lines.append(f"- Mẫu {idx} ({ex.typing_condition}): {joined}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Trục A3: Burstiness & Turn-Length Calibration (nhắm tới VerbCV của Zhou et al.)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class LengthCalibrationConfig:
    """Điều khiển độ biến thiên độ dài lượt nói (VerbCV) để tránh kiểu viết đều tay của LLM.

    Mặc định là prior tạm thời trước pilot; sau khi có dữ liệu người thật ở tập train,
    gọi `fit_from_human_turns()` để hiệu chỉnh phân vị độ dài.
    """

    # Xác suất các mức độ dài lượt: micro (1-4 từ), short (5-14 từ), medium (15-28 từ)
    p_micro: float = 0.30
    p_short: float = 0.50
    p_medium: float = 0.20
    soft_max_tokens: Optional[int] = 96
    calibrated_on_human_train: bool = False

    def to_guidelines_text(self) -> str:
        return (
            "## Kiểm soát Độ dài & Nhịp Nhắn tin (RQ6 Burstiness Calibration)\n"
            "- Thay đổi độ dài câu trả lời một cách tự nhiên như người chat thật (không viết đều đều 2–3 câu trang trọng ở mọi lượt):\n"
            "  - Khi chỉ cần xác nhận, đồng ý, từ chối hoặc đưa 1 mã ngắn: trả lời rất gọn 1–4 từ "
            "(vd: 'ok shop', 'được ạ', 'ko nhớ', '19122').\n"
            "  - Khi nêu yêu cầu hoặc hỏi lại chính sách: giữ gọn trong 1–2 câu (khoảng 8–22 từ).\n"
            "  - Tránh lặp lại toàn bộ câu hỏi của nhân viên hoặc viết đoạn dài kiểu email."
        )

    def sample_turn_budget_words(self, seed: int, turn_index: int) -> tuple[int, int]:
        """Lấy mẫu khoảng số từ mục tiêu cho lượt `turn_index` (dùng cho hook runtime hoặc phân tích)."""
        rng = random.Random(f"{seed}:len:{turn_index}")
        r = rng.random()
        if turn_index == 0:
            # Lượt mở đầu thường nêu yêu cầu chính -> ít khi là micro 1 từ
            return (6, 22)
        if r < self.p_micro:
            return (1, 4)
        if r < self.p_micro + self.p_short:
            return (5, 14)
        return (15, 28)

    @classmethod
    def fit_from_human_turns(cls, word_counts: list[int]) -> "LengthCalibrationConfig":
        """Hiệu chỉnh tỉ lệ micro/short/medium CHỈ trên tập huấn luyện người thật."""
        valid = [w for w in word_counts if w > 0]
        if not valid:
            raise HumanDataNotReadyError("Cần danh sách độ dài lượt nói từ tập train người thật.")
        n = len(valid)
        p_micro = sum(1 for w in valid if w <= 4) / n
        p_short = sum(1 for w in valid if 5 <= w <= 14) / n
        p_medium = max(0.0, 1.0 - p_micro - p_short)
        return cls(
            p_micro=round(p_micro, 4),
            p_short=round(p_short, 4),
            p_medium=round(p_medium, 4),
            calibrated_on_human_train=True,
        )


# ---------------------------------------------------------------------------
# Cấu hình gộp cho RQ6 Ablation
# ---------------------------------------------------------------------------
@dataclass
class ImprovedViUserConfig:
    """Cấu hình ablation cho RQ6 — bật/tắt độc lập từng trục A1/A2/A3."""

    typing_style: TypingStyle = "diacritics"
    enable_persona: bool = True
    enable_few_shot: bool = False  # Mặc định False đến khi có dữ liệu người thật
    enable_length_calibration: bool = True

    persona: ViPersonaProfile = field(default_factory=ViPersonaProfile)
    length_config: LengthCalibrationConfig = field(default_factory=LengthCalibrationConfig)
    few_shot_k: int = 3
    seed: int = 42

    def ablation_tag(self) -> str:
        parts = [f"vi_{self.typing_style}"]
        if self.enable_persona:
            parts.append(f"p-{self.persona.cooperativeness}")
        if self.enable_few_shot:
            parts.append(f"fs{self.few_shot_k}")
        if self.enable_length_calibration:
            parts.append("len")
        return "__".join(parts)

    def build_persona_guidelines_block(
        self,
        *,
        domain: str = "",
        task_id: str = "",
        few_shot_pool: Optional[LeakageSafeFewShotPool] = None,
        eval_participant_ids: Iterable[str] = (),
    ) -> str:
        """Lắp ghép khối thay vào `<PERSONA_GUIDELINES>` trong file guideline tiếng Việt."""
        blocks: list[str] = []
        if self.enable_persona:
            if self.persona.typing_style != self.typing_style:
                raise ValueError(
                    "Xung đột cấu hình: persona.typing_style phải trùng với config.typing_style."
                )
            blocks.append(self.persona.to_guidelines_text())
        if self.enable_length_calibration:
            blocks.append(self.length_config.to_guidelines_text())
        if self.enable_few_shot:
            if few_shot_pool is None:
                raise HumanDataNotReadyError(
                    "enable_few_shot=True nhưng chưa truyền few_shot_pool từ dữ liệu người thật."
                )
            examples = few_shot_pool.select_examples(
                current_domain=domain,
                current_task_id=task_id,
                typing_style=self.typing_style,
                eval_participant_ids=eval_participant_ids,
                k=self.few_shot_k,
                seed=self.seed,
            )
            blocks.append(LeakageSafeFewShotPool.format_prompt_block(examples))
        return "\n\n".join(b for b in blocks if b)
