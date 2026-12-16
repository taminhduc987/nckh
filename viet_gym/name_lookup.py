"""Tra cứu tên không phân biệt dấu cho tool `find_user_id_by_name_zip` (retail) — quyết định QD4.

Vấn đề: sau Việt hóa (scripts/vietnamize), DB có tên CÓ DẤU ("Văn Hùng" / "Trần"). Tool gốc của SEATauBench
so khớp `first_name.lower() == ...` nên khách gõ không dấu ("Van Hung", "Tran") KHÔNG tìm thấy user. Điều kiện
gõ không dấu sẽ bị bất lợi cơ học ở bước xác thực: đó là lỗi cài đặt, không phải hiện tượng ngôn ngữ cần đo.

Cách sửa (không sửa repo SEATauBench): thay method `RetailTools.find_user_id_by_name_zip` bằng bản bọc
(functools.wraps giữ nguyên tên, docstring, chữ ký, cờ @is_tool -> schema tool agent thấy KHÔNG đổi; docstring
tiếng Việt vẫn được `apply_language_config` vá lên như cũ).
  1. So khớp đúng như bản gốc trước (giữ nguyên hành vi với tên có dấu và với data tiếng Anh).
  2. Nếu không thấy: so khớp sau khi "gấp" (fold) — bỏ dấu, đ->d, chữ thường, gộp khoảng trắng.
     Chỉ trả user khi khớp DUY NHẤT; nhiều user khớp (không xảy ra trên overlay seed 300, có test) -> "User not found".
Không đổi thứ tự họ/tên: tách "Họ Đệm Tên" thành first/last vẫn là việc của agent (ảnh hưởng hai điều kiện như nhau).

Chế độ qua biến môi trường NCKH_NAME_LOOKUP: "fold" (mặc định, đã chốt) | "exact" (hành vi gốc, chỉ để ablation).
PHẢI dùng cùng chế độ cho web (người thật), sim (`viet_gym/tau2_vi.py`) và chấm điểm (score_runs.py): chế độ được
ghi vào run_config (`name_lookup`) nên đổi chế độ -> config_hash mới.
"""
from __future__ import annotations

import functools
import os
import re
import unicodedata

VERSION = "name-lookup-1"
MODES = ("fold", "exact")
_installed: str | None = None


def fold(s: str) -> str:
    """'  Trần  Văn Hùng ' -> 'tran van hung'. Bỏ mọi dấu tiếng Việt (kể cả đ/Đ), chữ thường, gộp khoảng trắng."""
    s = unicodedata.normalize("NFD", (s or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def mode_from_env() -> str:
    m = os.environ.get("NCKH_NAME_LOOKUP", "fold").strip().lower()
    if m not in MODES:
        raise ValueError(f"NCKH_NAME_LOOKUP={m!r} không hợp lệ, chọn một trong {MODES}")
    return m


def install(mode: str | None = None) -> str:
    """Cài chế độ tra cứu tên (idempotent). Trả về chế độ đang dùng."""
    global _installed
    from tau2.domains.retail.tools import RetailTools

    mode = mode or mode_from_env()
    current = RetailTools.find_user_id_by_name_zip
    orig = getattr(current, "__nckh_original__", current)
    if mode == "exact":
        RetailTools.find_user_id_by_name_zip = orig
    else:
        @functools.wraps(orig)
        def find_user_id_by_name_zip(self, first_name: str, last_name: str, zip: str) -> str:
            try:
                return orig(self, first_name, last_name, zip)
            except ValueError:
                pass
            f, l = fold(first_name), fold(last_name)
            hits = [uid for uid, u in self.db.users.items()
                    if u.address.zip == zip and fold(u.name.first_name) == f and fold(u.name.last_name) == l]
            if len(hits) == 1:
                return hits[0]
            raise ValueError("User not found")

        find_user_id_by_name_zip.__nckh_original__ = orig
        RetailTools.find_user_id_by_name_zip = find_user_id_by_name_zip
    _installed = mode
    return mode


def info() -> dict:
    """Ghi vào run_config / manifest để tái lập."""
    return {"mode": _installed or mode_from_env(), "version": VERSION}


def collisions(db_users: dict) -> list[tuple[str, str, str]]:
    """Các bộ (first, last, zip) sau khi fold bị trùng giữa >1 user. Dùng trong test: phải rỗng."""
    seen: dict[tuple[str, str, str], list[str]] = {}
    for uid, u in db_users.items():
        k = (fold(u["name"]["first_name"]), fold(u["name"]["last_name"]), u["address"]["zip"])
        seen.setdefault(k, []).append(uid)
    return [k for k, v in seen.items() if len(v) > 1]
