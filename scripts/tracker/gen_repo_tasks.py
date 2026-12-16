#!/usr/bin/env python3
"""Sinh docs/CONTEXT.md + docs/tasks/<id>.md trong repo từ dữ liệu Bảng việc (seed.json hoặc bản xuất DB cùng cấu trúc).
Dùng: python3 gen_repo_tasks.py <seed.json> <thư mục gốc repo> <ngày YYYY-MM-DD>"""
import json, os, sys

src, root, day = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(src, encoding="utf-8"))
mem = {m["id"]: m["name"] for m in d["members"]}
ph = {p["id"]: p["name"] for p in d["phases"]}
tasks = sorted(d["tasks"], key=lambda t: t.get("order", 0))
tmap = {t["id"]: t for t in tasks}
ST = {"chua": "Chưa bắt đầu", "dang": "Đang làm", "duyet": "Chờ người duyệt", "chan": "Bị chặn", "xong": "Xong"}
BOARD = "https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz"
HEAD = (f"<!-- Sinh tự động từ Bảng việc NCKH ngày {day}. Đừng sửa tay file này: sửa trên Bảng việc ({BOARD}) "
        "rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->\n\n")

os.makedirs(os.path.join(root, "docs", "tasks"), exist_ok=True)
ctx = d["context"].replace("=== BỐI CẢNH ĐỀ TÀI (dán kèm mọi brief, AI nào cũng dùng được) ===", "").replace("=== HẾT BỐI CẢNH ===", "").strip()
open(os.path.join(root, "docs", "CONTEXT.md"), "w", encoding="utf-8").write(
    HEAD + "# Bối cảnh đề tài (đọc trước mọi nhiệm vụ)\n\nFile này dành cho bất kỳ AI hay người nào nhận việc của nhóm. "
    "Mỗi nhiệm vụ nằm ở `docs/tasks/<mã việc>.md`; danh sách ở `docs/tasks/README.md`.\n\n" + ctx + "\n")

def task_md(t):
    L = [HEAD + f"# {t['id'].upper()}: {t['title']}\n"]
    L.append(f"- **Người phụ trách:** {mem.get(t['owner'], t['owner'])}\n- **Hạng mục:** {ph.get(t['phase'], t['phase'])}\n"
             f"- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc]({BOARD})\n")
    deps = [f"{x.upper()} ({tmap[x]['title']})" for x in t.get("deps", []) if x in tmap]
    if deps:
        L.append("- **Cần xong trước:** " + "; ".join(deps) + "\n")
    L.append("\n> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục \"Kết quả đầu ra\" và \"Tiêu chí nghiệm thu\".\n")
    ex = t.get("explain") or {}
    if ex.get("short"):
        L.append(f"\n## Việc này là gì\n\n{ex['short']}\n\n{ex.get('why', '')}\n")
    L.append(f"\n## Mục tiêu\n\n{t['goal']}\n\n## Đầu vào\n\n{t['inputs']}\n\n## Nhiệm vụ (brief)\n\n{t['brief']}\n")
    L.append("\n## Kết quả đầu ra\n\n| Đầu ra cần có | Lưu ở đâu (đề xuất) |\n| --- | --- |\n" +
             "".join(f"| {o['what']} | `{o['where']}` |\n" for o in t.get("outputs", [])))
    L.append("\n## Tiêu chí nghiệm thu\n\n" + "".join(f"- [ ] {a}\n" for a in t.get("accept", [])))
    L.append("\n## Phần con người bắt buộc làm (AI không làm thay)\n\n" + "".join(f"- {h}\n" for h in t.get("human", [])) )
    L.append(f"\n## Công cụ gợi ý\n\n{t['tools']}\n")
    return "".join(L)

for t in tasks:
    open(os.path.join(root, "docs", "tasks", f"{t['id']}.md"), "w", encoding="utf-8").write(task_md(t))
rows = "".join(f"| [{t['id'].upper()}]({t['id']}.md) | {t['title']} | {mem.get(t['owner'], t['owner'])} | {ph.get(t['phase'], t['phase'])} |\n" for t in tasks)
open(os.path.join(root, "docs", "tasks", "README.md"), "w", encoding="utf-8").write(
    HEAD + "# Danh sách nhiệm vụ\n\nGiao việc cho AI bất kỳ đọc được repo này bằng một câu:\n\n"
    "> Đọc `docs/CONTEXT.md` và `docs/tasks/<MÃ>.md` trong repo github.com/taminhduc987/nckh, rồi làm đúng nhiệm vụ trong đó.\n\n"
    "AI không đọc được repo (AI chat thường) thì dùng nút \"Chép brief đầy đủ\" trên Bảng việc.\n\n"
    "| Mã | Việc | Phụ trách | Hạng mục |\n| --- | --- | --- | --- |\n" + rows)
print(len(tasks), "files")
