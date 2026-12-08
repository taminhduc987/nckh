"""Chọn task cho đợt thu dữ liệu người thật -> task_plan.json (ĐỀ XUẤT, Đức duyệt trước khi dùng).

Tiêu chí (minh bạch, tất định theo seed):
  1. Nguồn: task tiếng Việt của SEATauBench (data/tau2/domains/<d>/vi/tasks.json), id trùng bản gốc τ².
  2. Độ khó tham chiếu p_en = tỉ lệ thành công trung bình của agent trong kết quả τ²-bench gốc có sẵn
     trong repo (data/tau2/results/final, 4 agent x 4 trial, user simulator gpt-4.1, TIẾNG ANH).
     Đây chỉ là proxy: chưa có kết quả per-task tiếng Việt trong repo.
  3. Loại task sàn/trần: giữ P_MIN <= p_en <= P_MAX, để kết quả người thật có thể lệch cả hai phía
     so với simulator (task luôn 0 hoặc luôn 1 ít thông tin hơn).
  4. Kịch bản đọc được trong thời gian ngắn: độ dài kịch bản (vi) <= phân vị 75 của miền.
  5. Phân tầng theo tertile p_en trong tập đủ điều kiện, lấy đều mỗi tầng, ngẫu nhiên với seed.
  6. Task luyện tập: task retail dễ nhất (p_en cao), kịch bản ngắn nhất, không nằm trong tập chính.

Chạy (từ repo SEATauBench):  python <web/app>/select_tasks.py --out <web/app>/task_plan.json
"""
import argparse
import glob
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

from tau2.utils.utils import DATA_DIR

P_MIN, P_MAX = 0.10, 0.95


def load_tasks(domain: str, lang: str = "vi") -> list[dict]:
    raw = json.loads((DATA_DIR / "tau2" / "domains" / domain / lang / "tasks.json").read_text(encoding="utf-8"))
    return raw["tasks"] if isinstance(raw, dict) else raw


def scenario_text(task: dict) -> str:
    ins = task["user_scenario"]["instructions"]
    if isinstance(ins, str):
        return ins
    return " ".join((ins.get(k) or "") for k in ("reason_for_call", "known_info", "unknown_info", "task_instructions"))


def pass_rates(domain: str) -> tuple[dict[str, float], list[str]]:
    rewards, files = defaultdict(list), sorted(glob.glob(str(DATA_DIR / "tau2" / "results" / "final" / f"*_{domain}_*.json")))
    for f in files:
        for s in json.loads(Path(f).read_text())["simulations"]:
            if s.get("reward_info"):
                rewards[str(s["task_id"])].append(s["reward_info"]["reward"])
    return {k: st.mean(v) for k, v in rewards.items()}, [Path(f).name for f in files]


def select(domain: str, k: int, rng: random.Random, exclude: set[str] = frozenset()):
    tasks = load_tasks(domain)
    p, files = pass_rates(domain)
    lens = {str(t["id"]): len(scenario_text(t)) for t in tasks}
    max_len = st.quantiles(lens.values(), n=4)[2]
    pool = [t for t in tasks if str(t["id"]) not in exclude and str(t["id"]) in p
            and P_MIN <= p[str(t["id"])] <= P_MAX and lens[str(t["id"])] <= max_len]
    pool.sort(key=lambda t: (p[str(t["id"])], int(t["id"])))
    n = len(pool)
    strata = [pool[: n // 3], pool[n // 3: 2 * n // 3], pool[2 * n // 3:]]  # khó -> dễ
    quota = [k // 3 + (1 if i < k % 3 else 0) for i in range(3)]
    chosen = []
    for s, q in zip(strata, quota):
        chosen += rng.sample(s, q)
    out = [{"domain": domain, "task_id": str(t["id"]), "p_en": round(p[str(t["id"])], 3),
            "scenario_chars": lens[str(t["id"])], "n_gold_actions": len(t["evaluation_criteria"].get("actions") or [])}
           for t in chosen]
    meta = {"pool_size": n, "max_scenario_chars": max_len, "result_files": files}
    return out, meta, p, lens, tasks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retail", type=int, default=12)
    ap.add_argument("--airline", type=int, default=8)
    ap.add_argument("--seed", type=int, default=300)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rng = random.Random(a.seed)

    # task luyện tập chọn trước để không trùng tập chính
    rt = load_tasks("retail")
    p_r, _ = pass_rates("retail")
    lens_r = {str(t["id"]): len(scenario_text(t)) for t in rt}
    practice_id = sorted((t for t in rt if p_r.get(str(t["id"]), 0) >= 0.9),
                         key=lambda t: (lens_r[str(t["id"])], int(t["id"])))[0]["id"]

    retail, m_r, *_ = select("retail", a.retail, rng, exclude={str(practice_id)})
    airline, m_a, *_ = select("airline", a.airline, rng)
    tasks = retail + airline
    rng.shuffle(tasks)  # trộn miền; assignment.py xoay vòng trên thứ tự này
    plan = {
        "_note": "ĐỀ XUẤT sinh bởi select_tasks.py, chờ Đức duyệt. practice không tính vào phân tích. "
                 "Tên/địa chỉ trong task vẫn là bản gốc (chưa Việt hóa, việc (c)).",
        "_selection": {"seed": a.seed, "p_min": P_MIN, "p_max": P_MAX,
                       "difficulty_source": "data/tau2/results/final (τ² gốc, tiếng Anh, 4 agent x 4 trial)",
                       "retail": m_r, "airline": m_a},
        "practice": {"domain": "retail", "task_id": str(practice_id), "p_en": round(p_r[str(practice_id)], 3),
                     "scenario_chars": lens_r[str(practice_id)]},
        "tasks": tasks,
    }
    a.out.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(tasks)} task chính ({len(retail)} retail, {len(airline)} airline), practice retail/{practice_id}")
    for t in sorted(tasks, key=lambda t: t["p_en"]):
        print(f"  {t['domain']:7} {t['task_id']:>4}  p_en={t['p_en']:.2f}  chars={t['scenario_chars']}")


if __name__ == "__main__":
    main()
