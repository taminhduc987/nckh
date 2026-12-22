# Bảng việc (DB) là nguồn chính cho tasks từ 16/12/2026 (nhiều thread cùng sửa).
# Dùng: python3 seed_from_db.py db_tasks.jsonl  -> ghi tasks từ DB vào seed.json (giữ phases, docs, context...)
import json, sys
s = json.load(open('seed.json'))
T = []
for l in open(sys.argv[1]):
    r = json.loads(l); d = dict(r['data']); d['id'] = r['id']
    for k in ('updatedAt', 'updatedBy', 'updatedByMember'): d.pop(k, None)
    T.append(d)
T.sort(key=lambda t: (t.get('order', 999), t['id']))
s['tasks'] = T
json.dump(s, open('seed.json', 'w'), ensure_ascii=False, indent=1)
print(len(T), 'tasks from DB')
