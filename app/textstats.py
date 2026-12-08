"""Đo kiểu gõ trên text và lọc PII. Hàm thuần, dễ test."""
import re
import unicodedata

# Ký tự chỉ xuất hiện khi gõ có dấu (đ + nguyên âm mang dấu/thanh)
_VI_MARKED = set("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def diacritic_ratio(text: str) -> float | None:
    """Tỉ lệ từ chữ cái có ít nhất một ký tự mang dấu. None nếu không có từ nào.
    Lưu ý: từ vốn không có dấu (vd 'em', 'cho') luôn tính là không dấu, nên ngưỡng
    phân nhóm phải hiệu chỉnh trên dữ liệu pilot rồi pre-register."""
    words = _WORD.findall(unicodedata.normalize("NFC", text.lower()))
    if not words:
        return None
    marked = sum(1 for w in words if any(c in _VI_MARKED for c in w))
    return marked / len(words)


_PII_PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone": re.compile(r"(?:\+?84|0)(?:[\s.-]?\d){9,10}\b"),
    "id_number": re.compile(r"\b\d{12}\b"),  # CCCD
}


def find_pii(text: str, allowed_text: str = "") -> list[str]:
    """Trả về loại PII nghi ngờ, bỏ qua chuỗi có sẵn trong kịch bản (allowed_text)."""
    hits = []
    for kind, pat in _PII_PATTERNS.items():
        for m in pat.finditer(text):
            if m.group(0) not in allowed_text:
                hits.append(kind)
                break
    return hits


def sanitize_user_text(text: str) -> str:
    """Không cho người gõ token điều khiển của tau2 (###STOP###, ###TRANSFER###...)."""
    return text.replace("###", "").strip()
