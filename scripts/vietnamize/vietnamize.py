"""Việt hóa tên + địa chỉ trong retail DB và retail tasks (bản `vi` của SEATauBench), giữ nhất quán ID.

Không sửa repo SEATauBench. Script tạo một "overlay" data dir: mọi thứ symlink về data gốc, chỉ thay
`tau2/domains/retail/vi/{db.json,tasks.json}`. Dùng bằng biến môi trường TAU2_DATA_DIR (SEATauBench đọc
biến này), nên CẢ `tau2 run --lang-id vi` (simulated users) LẪN web (người thật) LẪN evaluator đều thấy
cùng một bản Việt hóa -> so sim–real công bằng.

    python scripts/vietnamize/vietnamize.py --src <SEATauBench>/data --out <overlay_dir> [--seed 300]
    export TAU2_DATA_DIR=<overlay_dir>
    python viet_gym/verify_gold.py --domains retail      # phải 114/114

Quy tắc (chi tiết trong docs/data_contract.md):
- Tên: English first_name -> "đệm tên" (giữ giới tính), last_name -> họ; ánh xạ 1-1 theo token, nên bộ
  (first_name, last_name, zip) vẫn duy nhất y như bản gốc. Trong văn bản tên viết theo thứ tự Việt "Họ Đệm Tên";
  trong DB first_name="Đệm Tên", last_name="Họ" (tool find_user_id_by_name_zip so khớp CÓ DẤU, không phân biệt hoa thường).
- user_id / email: đổi phần chữ sang slug không dấu, GIỮ phần số (yusuf_rossi_9620 -> vanhung_tran_9620).
  Mọi chỗ tham chiếu (khóa users, orders.user_id, tham số action, văn bản task) đổi cùng một bảng.
- Địa chỉ: số nhà giữ nguyên, tên đường -> đường Việt, "Suite N" -> "Phòng N", (city, state) -> (quận/TP, tỉnh),
  country -> "Việt Nam", zip GIỮ NGUYÊN (task và tool dùng zip để xác thực).
- Không đổi: order_id, item_id, product_id, payment_method_id, giá, sản phẩm, zip.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "vietnamize-1"
DOMAIN, LANG = "retail", "vi"
ADDR_KEYS = {"address1", "address2", "city", "state", "country", "zip"}
SKIP_KEYS = {"id", "action_id", "name", "order_id", "item_id", "item_ids", "new_item_ids", "product_id",
             "payment_method_id", "zip", "tracking_id"}  # chuỗi là ID/tên tool -> không đụng


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn").lower())


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Mapper:
    def __init__(self, db: dict, tasks: list, seed: int, table: dict):
        rng = random.Random(seed)
        self.t = table
        users = db["users"].values()
        firsts = sorted({u["name"]["first_name"] for u in users})
        lasts = sorted({u["name"]["last_name"] for u in users})
        # ---- tên: 1-1 theo token, giữ giới tính ----
        fem, mal = list(table["given_female_vi"]), list(table["given_male_vi"])
        rng.shuffle(fem)
        rng.shuffle(mal)
        self.first = {}
        for f in firsts:
            if f in table["first_female_en"]:
                self.first[f] = fem.pop()
            elif f in table["first_male_en"]:
                self.first[f] = mal.pop()
            else:
                raise ValueError(f"first_name chưa phân loại giới tính trong vi_names.json: {f}")
        sur = list(table["surname_vi"])
        rng.shuffle(sur)
        self.last = {}
        for ln in lasts:
            self.last[ln] = table["surname_fixed"].get(ln) or sur.pop()
        # ---- đường ----
        streets_en = set()
        for u in users:
            streets_en.add(self._street_of(u["address"]["address1"]))
        for o in db["orders"].values():
            streets_en.add(self._street_of(o["address"]["address1"]))
        for _, a in self._task_addr_args(tasks):
            streets_en.add(self._street_of(a["address1"]))
        aliases = table["street_aliases"]
        vis = list(table["streets_vi"])
        rng.shuffle(vis)
        self.street = {}
        for s in sorted(streets_en - set(aliases)):
            self.street[s] = vis.pop()
        for s, target in aliases.items():
            self.street[s] = self.street.get(target, target)
        self.city_state = {tuple(k.split("|")): tuple(v) for k, v in table["city_state"].items()}
        # ---- user_id / email (giữ phần số) ----
        self.user_id, self.email = {}, {}
        for uid, u in db["users"].items():
            f, ln = u["name"]["first_name"], u["name"]["last_name"]
            m = re.fullmatch(r"([a-z]+)_([a-z]+)_(\d+)", uid)
            if not m:
                raise ValueError(f"user_id lạ: {uid}")
            self.user_id[uid] = f"{slug(self.first[f])}_{slug(self.last[ln])}_{m.group(3)}"
            em = re.fullmatch(r"([a-z]+)\.([a-z]+)(\d+)@(.+)", u["email"])
            if not em:
                raise ValueError(f"email lạ: {u['email']}")
            self.email[u["email"]] = f"{slug(self.first[f])}.{slug(self.last[ln])}{em.group(3)}@{em.group(4)}"
        self._build_text_rules(firsts, lasts)

    @staticmethod
    def _street_of(address1: str) -> str:
        return re.sub(r"^\d+\s+", "", address1)

    @staticmethod
    def _task_addr_args(tasks):
        for t in tasks:
            for a in (t.get("evaluation_criteria") or {}).get("actions") or []:
                if ADDR_KEYS <= set(a["arguments"]):
                    yield t, a["arguments"]

    # ---- cấu trúc ----
    def full_vi(self, first: str, last: str) -> str:
        return f"{self.last[last]} {self.first[first]}"

    def address(self, a: dict) -> dict:
        out = dict(a)
        m = re.match(r"^(\d+)\s+(.*)$", a["address1"])
        out["address1"] = f"{m.group(1)} {self.street[m.group(2)]}" if m else self.street[a["address1"]]
        out["address2"] = re.sub(r"^Suite\b", self.t["suite_vi"], a["address2"]) if a.get("address2") else a.get("address2", "")
        out["city"], out["state"] = self.city_state[(a["city"], a["state"])]
        out["country"] = self.t["country_vi"] if a.get("country") == "USA" else a.get("country")
        return out

    # ---- văn bản tự do ----
    def _build_text_rules(self, firsts, lasts):
        rules: list[tuple[re.Pattern, str]] = []

        def lit(src, dst, word=True):
            pat = (r"(?<![\w@.])" + re.escape(src) + r"(?![\w@])") if word else re.escape(src)
            rules.append((re.compile(pat), dst))
        for e, v in sorted(self.email.items(), key=lambda kv: -len(kv[0])):
            lit(e, v, word=False)
        for e, v in sorted(self.user_id.items(), key=lambda kv: -len(kv[0])):
            lit(e, v)
        for f in firsts:
            for ln in lasts:
                lit(f"{f} {ln}", self.full_vi(f, ln))
        for (c, s), (vc, vs) in sorted(self.city_state.items(), key=lambda kv: -len(kv[0][0])):
            for sep in (", ", " "):
                lit(f"{c}{sep}{s}", f"{vc}, {vs}")
        for s, v in sorted(self.street.items(), key=lambda kv: -len(kv[0])):
            lit(s, v)
        for c, _s in sorted(self.city_state, key=lambda k: -len(k[0])):
            lit(c, self.city_state[(c, _s)][0])
        rules.append((re.compile(r"\bSuite (\d+)"), self.t["suite_vi"] + r" \1"))
        # tên đứng một mình: chỉ tên >= 4 ký tự (tên ngắn như Li, Kim, Mia dễ trùng chữ thường)
        for f in firsts:
            if len(f) >= 4:
                lit(f, self.first[f])
        for ln in lasts:
            if len(ln) >= 4:
                lit(ln, self.last[ln])
        lit("USA", self.t["country_vi"])
        self.rules = rules

    def text(self, s: str) -> str:
        for pat, dst in self.rules:
            s = pat.sub(dst, s)
        return s

    # ---- áp vào DB / task ----
    def db(self, db: dict) -> dict:
        out = dict(db)
        users = {}
        for uid, u in db["users"].items():
            nu = json.loads(json.dumps(u))
            f, ln = u["name"]["first_name"], u["name"]["last_name"]
            nu["user_id"] = self.user_id[uid]
            nu["name"] = {"first_name": self.first[f], "last_name": self.last[ln]}
            nu["address"] = self.address(u["address"])
            nu["email"] = self.email[u["email"]]
            users[self.user_id[uid]] = nu
        orders = {}
        for oid, o in db["orders"].items():
            no = json.loads(json.dumps(o))
            no["user_id"] = self.user_id[o["user_id"]]
            no["address"] = self.address(o["address"])
            orders[oid] = no
        out["users"], out["orders"] = users, orders
        return out

    def node(self, x, key: str | None = None):
        if isinstance(x, dict):
            if ADDR_KEYS <= set(x) and all(isinstance(x[k], str) for k in ADDR_KEYS):
                x = {**x, **self.address(x)}
            out = {}
            for k, v in x.items():
                if k == "user_id" and isinstance(v, str):
                    out[k] = self.user_id.get(v, v)
                elif k == "email" and isinstance(v, str):
                    out[k] = self.email.get(v, v)
                elif k == "first_name" and isinstance(v, str):
                    out[k] = self.first.get(v, v)
                elif k == "last_name" and isinstance(v, str):
                    out[k] = self.last.get(v, v)
                elif k in ADDR_KEYS or k in SKIP_KEYS:
                    out[k] = v
                else:
                    out[k] = self.node(v, k)
            return out
        if isinstance(x, list):
            return [self.node(v, key) for v in x]
        if isinstance(x, str) and key not in SKIP_KEYS:
            return self.text(x)
        return x

    def tasks(self, tasks: list) -> list:
        return [self.node(t) for t in tasks]

    def leftovers(self, s: str) -> list[str]:
        """Token tiếng Anh (tên/thành phố/đường) còn sót trong một chuỗi đã Việt hóa."""
        words = set(self.first) | set(self.last) | {c for c, _ in self.city_state} | \
            {s for s in self.street if s not in self.t["street_aliases"]} | {"Suite", "USA"}
        return sorted(w for w in words if re.search(r"(?<![\w@.])" + re.escape(w) + r"(?![\w@])", s))

    def mapping(self) -> dict:
        return {"first_name": self.first, "last_name": self.last, "street": self.street,
                "city_state": {f"{c}|{s}": list(v) for (c, s), v in self.city_state.items()},
                "n_user_ids": len(self.user_id), "n_emails": len(self.email)}


def _link_tree(src: Path, dst: Path, keep: list[str]):
    """dst/<x> -> symlink src/<x>, trừ nhánh `keep[0]` thì đi sâu tiếp (tạo thư mục thật)."""
    dst.mkdir(parents=True, exist_ok=True)
    for entry in src.iterdir():
        target = dst / entry.name
        if keep and entry.name == keep[0]:
            _link_tree(entry, target, keep[1:])
        elif not target.exists() and not target.is_symlink():
            os.symlink(entry.resolve(), target)


def build_overlay(src: Path, out: Path, seed: int = 300) -> dict:
    src, out = src.resolve(), out.resolve()
    vi_src = src / "tau2" / "domains" / DOMAIN / LANG
    db = json.loads((vi_src / "db.json").read_text(encoding="utf-8"))
    raw = json.loads((vi_src / "tasks.json").read_text(encoding="utf-8"))
    tasks = raw["tasks"] if isinstance(raw, dict) else raw
    table = json.loads((HERE / "vi_names.json").read_text(encoding="utf-8"))
    m = Mapper(db, tasks, seed, table)
    vi_out = out / "tau2" / "domains" / DOMAIN / LANG
    for name in ("db.json", "tasks.json"):  # bỏ symlink cũ nếu có trước khi ghi file thật
        p = vi_out / name
        if p.is_symlink():
            p.unlink()
    _link_tree(src, out, ["tau2", "domains", DOMAIN, LANG])
    for name in ("db.json", "tasks.json"):
        p = vi_out / name
        if p.is_symlink():
            p.unlink()
    new_db = m.db(db)
    new_tasks = m.tasks(tasks)
    (vi_out / "db.json").write_text(json.dumps(new_db, ensure_ascii=False, indent=2), encoding="utf-8")
    new_raw = {**raw, "tasks": new_tasks} if isinstance(raw, dict) else new_tasks
    (vi_out / "tasks.json").write_text(json.dumps(new_raw, ensure_ascii=False, indent=2), encoding="utf-8")
    left = {}
    for t in new_tasks:
        lo = m.leftovers(json.dumps(t["user_scenario"], ensure_ascii=False))
        if lo:
            left[str(t["id"])] = lo
    manifest = {
        "version": VERSION, "seed": seed, "domain": DOMAIN, "lang": LANG,
        "src": {"db.json": sha(vi_src / "db.json"), "tasks.json": sha(vi_src / "tasks.json")},
        "out": {"db.json": sha(vi_out / "db.json"), "tasks.json": sha(vi_out / "tasks.json")},
        "vi_names_sha256": sha(HERE / "vi_names.json"),
        "scenario_leftovers": left, "mapping": m.mapping(),
    }
    (out / "nckh_vietnamize_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                                         encoding="utf-8")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True, help="<SEATauBench>/data")
    ap.add_argument("--out", type=Path, required=True, help="thư mục overlay (đặt TAU2_DATA_DIR vào đây)")
    ap.add_argument("--seed", type=int, default=300)
    a = ap.parse_args()
    man = build_overlay(a.src, a.out, a.seed)
    print(f"Overlay: {a.out}  (export TAU2_DATA_DIR={a.out.resolve()})")
    print(f"db.json sha256 {man['out']['db.json'][:16]}, tasks.json sha256 {man['out']['tasks.json'][:16]}")
    print(f"Task còn sót token tiếng Anh trong kịch bản: {len(man['scenario_leftovers'])} "
          f"{dict(list(man['scenario_leftovers'].items())[:8])}")
