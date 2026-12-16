#!/usr/bin/env python3
"""Sinh docs/STATUS.md (ảnh chụp tiến độ) từ Bảng việc.
Dùng: python3 gen_status.py <tasks.jsonl> <progress.jsonl> <docs.jsonl> <out.md> <YYYY-MM-DD>
File này SINH TỰ ĐỘNG mỗi tuần, đừng sửa tay (sửa trên Bảng việc)."""
import json, sys, collections

def jl(p):
    o = {}
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if l: r = json.loads(l); o[r["id"]] = r["data"]
    return o

T, P, D = jl(sys.argv[1]), jl(sys.argv[2]), jl(sys.argv[3])
out, day = sys.argv[4], sys.argv[5]
NAME = {"chua": "Chưa bắt đầu", "dang": "Đang làm", "duyet": "Chờ người duyệt", "chan": "Bị chặn", "xong": "Xong"}
st = {i: (P.get(i, {}).get("status") or t.get("status") or "chua") for i, t in T.items()}
cnt = collections.Counter(st.values())
ready = [i for i, t in T.items() if st[i] in ("chua", "dang") and all(st.get(d) == "xong" for d in t.get("deps", []))]
res = [d for d in D.values() if d.get("skeleton") or d.get("cat") == "Kết quả & dữ liệu"]
rc = collections.Counter(d.get("status", "chua") for d in res)
L = [f"# Tiến độ (ảnh chụp {day})", "", "_File sinh tự động từ Bảng việc mỗi tuần. Đừng sửa tay._", "",
     f"**{cnt['xong']}/{len(T)} việc xong.** " + ", ".join(f"{NAME[k]} {cnt[k]}" for k in NAME if k != 'xong' and cnt[k]), "",
     f"Kết quả đầu ra: {rc['co']} đã có, {rc['nhap']} bản nháp, {rc['chua']} chưa có (tổng {len(res)}).", "",
     "## Việc sẵn sàng làm (mọi việc cần trước đã xong)", ""]
L += [f"- **{i.upper()}** ({T[i].get('owner')}): {T[i].get('title')}" for i in sorted(ready, key=lambda x: T[x].get('order', 99))] or ["- (không có)"]
L += ["", "## Chờ người duyệt", ""]
L += [f"- **{i.upper()}**: {T[i].get('title')}" for i in sorted(T, key=lambda x: T[x].get('order', 99)) if st[i] == "duyet"] or ["- (không có)"]
L += ["", "## Bị chặn", ""]
L += [f"- **{i.upper()}**: {T[i].get('title')}" for i in sorted(T, key=lambda x: T[x].get('order', 99)) if st[i] == "chan"] or ["- (không có)"]
open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
