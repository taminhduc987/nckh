#!/usr/bin/env python3
"""QD3: kiểm cân bằng của app/assignment.py và mô phỏng power cho hiệu ứng kiểu gõ trên người thật.

Chạy: python3 scripts/design/qd3_balance_power.py   (chỉ cần Python chuẩn, ~1 phút, seed 300, không gọi API)
Giả định mô phỏng (đều là SUY ĐOÁN, đổi được ở đầu file; thay bằng số thật từ pilot pl4):
  độ lệch chuẩn ngẫu nhiên theo người SD_PERSON, theo task SD_TASK (thang logit), xác suất thành công nền P_BASE.
Phép kiểm: t ghép cặp trên hiệu (không dấu - có dấu) của tỉ lệ thành công mỗi người. Bảo thủ hơn GLMM
(task_id, participant_id ngẫu nhiên chéo) vì phương sai giữa task chui vào nhiễu của mỗi người.
"""
import collections, math, os, random, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "app"))
from assignment import assign  # noqa: E402

SD_PERSON, SD_TASK, P_BASE, REPS, SEED = 0.8, 1.0, 0.6, 1500, 300
TASKS = [{"id": i} for i in range(20)]
sig = lambda x: 1 / (1 + math.exp(-x))


def balance(n):
    cnt = collections.defaultdict(collections.Counter)
    bad = 0
    for idx in range(n):
        a = assign(idx, TASKS, 4, "assigned")
        conds = [x["typing_condition"] for x in a]
        bad += conds.count("co_dau") != 2
        for x in a:
            cnt[x["id"]][x["typing_condition"]] += 1
    both = sum(1 for t in cnt.values() if len(t) == 2)
    imb = max(abs(t["co_dau"] - t["khong_dau"]) for t in cnt.values())
    return bad, both, imb


def power(n, odds_ratio, rng):
    plans = [assign(i, TASKS, 4, "assigned") for i in range(n)]
    delta, base, hit = math.log(odds_ratio), math.log(P_BASE / (1 - P_BASE)), 0
    for _ in range(REPS):
        v = [rng.gauss(0, SD_TASK) for _ in TASKS]
        d = []
        for p in plans:
            u = rng.gauss(0, SD_PERSON)
            ys = {0: [], 1: []}
            for t in p:
                c = t["typing_condition"] == "khong_dau"
                ys[c].append(rng.random() < sig(base + u + v[t["id"]] + delta * c))
            d.append(sum(ys[1]) / len(ys[1]) - sum(ys[0]) / len(ys[0]))
        m = sum(d) / n
        s = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
        crit = 2.0 if n > 60 else 2.02
        hit += s > 0 and abs(m / (s / math.sqrt(n))) > crit
    return hit / REPS


def power_between(n, odds_ratio, rng):
    """Giữa-chủ-thể: n người chia đôi, mỗi người 4 task cùng MỘT kiểu gõ; t hai mẫu độc lập trên tỉ lệ thành công mỗi người."""
    delta, base, hit, h = math.log(odds_ratio), math.log(P_BASE / (1 - P_BASE)), 0, n // 2
    for _ in range(REPS):
        v = [rng.gauss(0, SD_TASK) for _ in TASKS]
        g = ([], [])
        for i in range(n):
            c, u = i % 2, rng.gauss(0, SD_PERSON)
            ts = rng.sample(range(len(TASKS)), 4)
            g[c].append(sum(rng.random() < sig(base + u + v[t] + delta * c) for t in ts) / 4)
        m0, m1 = sum(g[0]) / h, sum(g[1]) / h
        v0 = sum((x - m0) ** 2 for x in g[0]) / (h - 1)
        v1 = sum((x - m1) ** 2 for x in g[1]) / (h - 1)
        se = math.sqrt((v0 + v1) / h)
        hit += se > 0 and abs((m1 - m0) / se) > (2.0 if h > 30 else 2.02)
    return hit / REPS


if __name__ == "__main__":
    rng = random.Random(SEED)
    print("n | người không 2/2 | task thấy cả 2 điều kiện | lệch tối đa của 1 task")
    for n in (40, 60, 80, 98, 100):
        print(n, *balance(n), sep=" | ")
    print("\nPower (alpha 0.05 hai phía, chưa hiệu chỉnh Holm) theo số người và odds ratio:")
    for n in (40, 60, 80, 98):
        print(n, {orr: round(power(n, orr, rng), 2) for orr in (1.5, 2.0, 2.5)})
    print("\nPower GIỮA-chủ-thể (cùng giả định, mỗi người một kiểu gõ):")
    for n in (40, 80, 98):
        print(n, {orr: round(power_between(n, orr, rng), 2) for orr in (1.5, 2.0, 2.5)})
