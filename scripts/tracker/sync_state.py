#!/usr/bin/env python3
"""Đồng bộ trạng thái Bảng việc theo repo (chạy hằng ngày, chỉ sinh ops, không tự ghi).

Dùng: python3 sync_state.py <docs.jsonl> <tasks.jsonl> <progress.jsonl> > ops.json
  docs.jsonl / tasks.jsonl / progress.jsonl: kết quả db_list as_file (mỗi dòng {id, data, version}).

Quy tắc (an toàn, hoàn tác được):
  1. Kết quả (docs có tasks[]) đang 'chua'/'nhap' mà đường dẫn repo của nó (ghPath hoặc where) là một FILE thật
     trên main -> status 'co', gắn url + ghPath. Không động tới mục đã có url do người gán.
     Đường dẫn chỉ khớp một THƯ MỤC (vd. paper/) thì KHÔNG đổi status: thư mục có thể chỉ là khung
     (18/12/2026: paper/ là khung PP2 làm PP3 "Bản thảo nộp ARR" bị đánh dấu nhầm). Người tự đổi.
  2. Việc chua/dang mà MỌI kết quả (trừ decision_log; chỉ tính khung hoặc nhóm "Kết quả & dữ liệu") đều co -> progress/{id}.status = 'duyet' (Chờ người duyệt).
     Mục 'co' do máy đặt chỉ vì thư mục tồn tại (updatedBy auto-sync, ghPath là thư mục) không được tính.
     KHÔNG BAO GIỜ đặt 'xong', không sửa tasks/*.
  3. Mỗi lần có thay đổi: 1 dòng activity (actor "Đồng bộ trạng thái (tự động)").
  4. meta/automation.paused == true thì không làm gì.
"""
import json, subprocess, sys, datetime as dt

REPO = "taminhduc987/nckh"
WEB = f"https://github.com/{REPO}"


def jl(p):
    out = {}
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if l:
            r = json.loads(l); out[r["id"]] = r
    return out


def tree():
    r = subprocess.run(["gh", "api", f"repos/{REPO}/git/trees/main?recursive=1", "--jq", ".tree[] | [.type, .path] | @tsv"],
                       capture_output=True, text=True, check=True).stdout
    files, dirs = set(), set()
    for line in r.splitlines():
        t, p = line.split("\t", 1)
        if t == "blob":
            files.add(p)
            parts = p.split("/")
            for i in range(1, len(parts)):
                dirs.add("/".join(parts[:i]))
    return files, dirs


def repo_path(w):
    w = (w or "").replace("`", "").strip().rstrip("/")
    ok = w.split("/")[0] in ("docs", "sim", "analysis", "app", "paper", "results", "scripts", "viet_gym") or w in ("CLAUDE.md", "render.yaml")
    return w if ok and " " not in w else None


def auto_dir_only(d, dirs):
    """Mục 'co' do máy đặt chỉ vì thư mục tồn tại: không phải bằng chứng kết quả đã xong."""
    return d.get("updatedBy") == "auto-sync" and (d.get("ghPath") or "").rstrip("/") in dirs


def is_declog(d):
    return d.get("ghPath", "").endswith("decision_log.md") or d.get("id") == "decision-log"


def main():
    docs, tasks, prog = jl(sys.argv[1]), jl(sys.argv[2]), jl(sys.argv[3])
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    files, dirs = tree()
    ops, notes = [], []
    # 1) kết quả có file thật
    for did, r in docs.items():
        d = r["data"]
        if not d.get("tasks") or d.get("source") == "github" or d.get("status") not in ("chua", "nhap"):
            continue
        if d.get("url"):  # người đã gán link thì để người đổi tình trạng
            continue
        p = repo_path(d.get("ghPath") or d.get("where"))
        if p and p in files:  # chỉ file thật; thư mục tồn tại không đủ làm bằng chứng (xem docstring)
            ops.append({"op": "update", "path": f"docs/{did}", "ifVersion": r["version"], "data": {
                "status": "co", "ghPath": p, "url": f"{WEB}/blob/main/{p}", "updatedAt": now, "updatedBy": "auto-sync"}})
            d["status"] = "co"
            notes.append(f"{d.get('title','')[:50]} -> Đã có ({p})")
    # 2) việc đủ kết quả -> Chờ người duyệt
    for tid, r in tasks.items():
        t = r["data"]; cur = (prog.get(tid, {}).get("data", {}) or {}).get("status") or t.get("status")
        if cur not in ("chua", "dang"):
            continue
        # chỉ tính mục là KẾT QUẢ (khung tạo sẵn hoặc nhóm "Kết quả & dữ liệu"), không tính tài liệu tham khảo chỉ nhắc tới việc
        rs = [x["data"] for x in docs.values() if tid in (x["data"].get("tasks") or []) and not is_declog(x["data"])
              and (x["data"].get("skeleton") or x["data"].get("cat") == "Kết quả & dữ liệu")]
        need = len([o for o in t.get("outputs", []) if "decision_log.md" not in (o.get("where") or "")])
        if rs and len(rs) >= need and all(x.get("status") == "co" and not auto_dir_only(x, dirs) for x in rs):
            if tid in prog:
                ops.append({"op": "update", "path": f"progress/{tid}", "ifVersion": prog[tid]["version"], "data": {"status": "duyet", "updatedAt": now, "updatedByMember": "", "updatedBy": "auto-sync"}})
            else:
                ops.append({"op": "set", "path": f"progress/{tid}", "data": {"status": "duyet", "acceptDone": t.get("acceptDone", []), "notes": t.get("notes", []), "updatedAt": now, "updatedByMember": "", "updatedBy": "auto-sync"}})
            notes.append(f"{tid.upper()} đủ kết quả -> Chờ người duyệt")
    if ops:
        ops.append({"op": "set", "path": "activity/sync-state-" + now.replace(":", "").replace("-", ""), "data": {
            "at": now, "member": "", "actor": "Đồng bộ trạng thái (tự động)", "task": "",
            "text": "; ".join(notes)[:900]}})
    json.dump(ops, sys.stdout, ensure_ascii=False, indent=1)
    print(f"\n# {len(ops)} ops", file=sys.stderr)


if __name__ == "__main__":
    main()
