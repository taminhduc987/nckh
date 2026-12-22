#!/usr/bin/env python3
"""Đồng bộ tab Tài liệu của Bảng việc NCKH từ repo GitHub taminhduc987/nckh.

Trang (artifact) không gọi thẳng được repo private, vì cần token mà token không được để trên trang.
Script này chạy trong một phiên Claude có quyền repo (dùng `gh api`), sinh danh sách thao tác
db_write để phiên đó ghi vào DB của artifact.

Cách dùng (trong phiên Claude):
  1. db_list collection "docs" với as_file=true -> file JSON lines (mỗi dòng 1 doc: id, data, version).
  2. db_get meta/ghsync lấy version (chưa có thì 0), rồi: python3 gh_sync.py <file_docs.jsonl> <version> > ops.json
  3. Gửi ops.json bằng db_write (tối đa 50 op mỗi lần, chờ 2 giây giữa các lần).

Chỉ ghi tên file, link, ngày commit. Không đọc nội dung file, không ghi email hay tên tác giả commit.
"""
import json, subprocess, sys
from datetime import datetime, timezone

REPO = "taminhduc987/nckh"
WEB = "https://github.com/" + REPO
MAX_FILES = 80

# (tiền tố đường dẫn, nhóm, người giữ) — khớp tiền tố dài nhất trước
RULES = [
    ("docs/ethics/", "Đạo đức & người tham gia", "quynh"),
    ("docs/decision_log.md", "Đề cương & quyết định", "duc"),
    ("docs/", "Code & hệ thống", "duc"),
    ("analysis/results/", "Kết quả & dữ liệu", "cuong"),
    ("analysis/reports/", "Kết quả & dữ liệu", "cuong"),
    ("sim/results/", "Kết quả & dữ liệu", "hung"),
    ("results/", "Kết quả & dữ liệu", ""),
    ("paper/", "Tài liệu nghiên cứu", "tv5"),
    ("analysis/", "Code & hệ thống", "cuong"),
    ("sim/", "Code & hệ thống", "hung"),
]
# loại file đáng liệt kê (tài liệu, kết quả); bỏ code và file tạm
TITLES = {"docs/CONTEXT.md": "Bối cảnh đề tài cho AI (docs/CONTEXT.md)",
          "docs/tasks/README.md": "Brief 32 nhiệm vụ cho AI (docs/tasks/)"}
CATS = {"docs/CONTEXT.md": "Đề cương & quyết định", "docs/tasks/README.md": "Đề cương & quyết định"}
KEEP_EXT = (".md", ".pdf", ".tex", ".csv", ".json", ".png", ".svg", ".html", ".ipynb", ".txt", ".xlsx")
SKIP_PARTS = ("/tests/", "/__pycache__/", "/node_modules/", "/.")
CODE_DIRS_ONLY_MD = ("analysis/", "sim/")  # trong thư mục code: chỉ lấy README/.md, trừ thư mục kết quả


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def rule_for(p):
    for pre, cat, owner in RULES:
        if p == pre or p.startswith(pre):
            return cat, owner
    return None


def wanted(p):
    # brief nhiệm vụ sinh tự động: chỉ liệt kê README (danh sách), không liệt kê 32 file con
    if p.startswith("docs/tasks/") and p != "docs/tasks/README.md":
        return False
    if any(s in "/" + p for s in SKIP_PARTS) or not p.lower().endswith(KEEP_EXT):
        return False
    r = rule_for(p)
    if not r:
        return False
    if r[0] == "Code & hệ thống" and p.startswith(CODE_DIRS_ONLY_MD) and not p.lower().endswith(".md"):
        return False
    return True


def last_commit(path):
    try:
        c = gh(f"repos/{REPO}/commits?sha=main&per_page=1&path={path}")
        if c:
            return c[0]["sha"][:7], c[0]["commit"]["committer"]["date"][:10]
    except Exception:
        pass
    return "", ""


def slug(s):
    out = "".join(ch if ch.isalnum() else "-" for ch in s.lower())
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")[:90]


def main():
    docs = {}
    for line in open(sys.argv[1], encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        if "id" in d and "data" in d:
            docs[d["id"]] = d
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tree = gh(f"repos/{REPO}/git/trees/main?recursive=1")
    files = sorted(t["path"] for t in tree["tree"] if t["type"] == "blob")
    fileset = set(files)
    dirset = {t["path"] for t in tree["tree"] if t["type"] == "tree"}
    prs = gh(f"repos/{REPO}/pulls?state=open&per_page=100")
    head = gh(f"repos/{REPO}/commits/main")

    ops, seen = [], set()

    def put(doc_id, data):
        cur = docs.get(doc_id)
        if cur:
            old = cur["data"]
            keep = {k: v for k, v in data.items() if old.get(k) != v and k not in ("updatedAt", "updatedBy")}
            if not keep:
                return
            ops.append({"op": "update", "path": f"docs/{doc_id}", "ifVersion": cur["version"], "data": keep})
        else:
            ops.append({"op": "set", "path": f"docs/{doc_id}", "data": data})

    # 1) Mục nhập tay có ghPath: cập nhật trạng thái theo repo.
    #    Bỏ qua mục máy tạo (source == "github"): chúng cũng có ghPath nhưng do bước 2 quản lý;
    #    nếu tính ở đây thì bước 2 loại chúng, không đánh dấu seen, và bước 4 xóa nhầm.
    linked = set()
    for did, d in docs.items():
        if d["data"].get("source") == "github":
            continue
        p = (d["data"].get("ghPath") or "").strip().rstrip("/")
        if not p:
            continue
        linked.add(p)
        if p in fileset:
            sha, day = last_commit(p)
            upd = {"url": f"{WEB}/blob/main/{p}",
                   "ghSync": f"Có trên main, commit {sha} ngày {day}" if sha else "Có trên main"}
            if d["data"].get("status") == "chua":  # có file chưa chắc là đã duyệt: chỉ nâng "chưa có" -> "có"
                upd["status"] = "co"
            put(did, upd)
        elif p in dirset:
            # thư mục tồn tại chưa nói lên kết quả đã xong (có thể chỉ là khung): ghi link, KHÔNG đổi status
            sha, day = last_commit(p)
            put(did, {"url": f"{WEB}/tree/main/{p}",
                      "ghSync": f"Thư mục có trên main, commit cuối {sha} ngày {day}" if sha else "Thư mục có trên main"})
        else:
            put(did, {"ghSync": "Chưa có trên nhánh main"})

    # 2) File tài liệu / kết quả trong repo -> mục tự động gh-file-*
    auto_files = [p for p in files if wanted(p) and p not in linked][:MAX_FILES]
    for i, p in enumerate(auto_files):
        cat, owner = rule_for(p)
        sha, day = last_commit(p)
        did = "gh-file-" + slug(p)
        seen.add(did)
        title = TITLES.get(p, p.rsplit("/", 1)[-1])
        put(did, {"cat": CATS.get(p, cat), "title": title, "status": "co", "owner": owner,
                  "url": f"{WEB}/blob/main/{p}", "where": f"Repo nckh, {p}",
                  "note": f"Tự động từ GitHub. Commit cuối {sha} ngày {day}." if sha else "Tự động từ GitHub.",
                  "tasks": docs.get(did, {}).get("data", {}).get("tasks", []), "order": 1000 + i,
                  "source": "github", "ghPath": p, "updatedAt": now, "updatedBy": "github-sync"})

    # 3) PR đang mở -> mục gh-pr-* (hoặc cập nhật mục nhập tay có ghPR trùng số)
    manual_pr = {d["data"].get("ghPR"): did for did, d in docs.items() if d["data"].get("ghPR")}
    for pr in prs:
        n = pr["number"]
        title = f"PR #{n}: {pr['title']}"[:160]
        if n in manual_pr:
            put(manual_pr[n], {"url": pr["html_url"], "ghSync": f"PR đang mở, cập nhật {pr['updated_at'][:10]}"})
            continue
        did = f"gh-pr-{n}"
        seen.add(did)
        put(did, {"cat": "Code & hệ thống", "title": title, "status": "nhap", "owner": "",
                  "url": pr["html_url"], "where": f"Pull request trên repo nckh (nhánh {pr['head']['ref']})",
                  "note": f"Tự động từ GitHub. PR đang mở, cập nhật {pr['updated_at'][:10]}.",
                  "tasks": docs.get(did, {}).get("data", {}).get("tasks", []), "order": 900 + n,
                  "source": "github", "updatedAt": now, "updatedBy": "github-sync"})
    open_nums = {pr["number"] for pr in prs}
    for n, did in manual_pr.items():
        if n not in open_nums and docs[did]["data"].get("ghSync", "").startswith("PR đang mở"):
            put(did, {"ghSync": "PR đã đóng hoặc đã merge"})

    # 4) Mục tự động không còn trên repo -> xóa
    for did, d in docs.items():
        if d["data"].get("source") == "github" and did not in seen:
            ops.append({"op": "delete", "path": f"docs/{did}", "ifVersion": d["version"]})

    # 5) Ghi nhật ký (activity) khi có thay đổi thật, để tab Nhật ký thấy mọi lần ghi của máy
    nset = sum(1 for o in ops if o["op"] == "set"); nupd = sum(1 for o in ops if o["op"] == "update"); ndel = sum(1 for o in ops if o["op"] == "delete")
    if ops:
        ops.append({"op": "set", "path": "activity/ghsync-" + now.replace(":", "").replace("-", ""), "data": {
            "at": now, "member": "", "actor": "Đồng bộ GitHub (tự động)", "task": "",
            "text": f"cập nhật tab Tài liệu từ GitHub: {nset} mục mới, {nupd} mục sửa, {ndel} mục xóa (commit {head['sha'][:7]})"}})

    # 6) Dấu thời gian đồng bộ (meta/ghsync, trang hiển thị ở đầu tab Tài liệu)
    mv = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() and sys.argv[2] != "0" else None
    ops.append({"op": "merge", "path": "meta/ghsync", **({"ifVersion": mv} if mv else {}), "data": {
        "at": now, "commit": head["sha"][:7], "commitDate": head["commit"]["committer"]["date"][:10],
        "files": len(auto_files), "openPRs": len(prs), "repo": WEB}})
    json.dump(ops, sys.stdout, ensure_ascii=False, indent=1)
    print(f"\n# {len(ops)} ops", file=sys.stderr)


if __name__ == "__main__":
    main()
