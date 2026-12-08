"""Gán task và điều kiện kiểu gõ cho từng người (cân bằng, tất định theo idx)."""

COND_DAU, COND_KHONG_DAU, COND_TU_NHIEN = "co_dau", "khong_dau", "tu_nhien"


def assign(idx: int, tasks: list[dict], k: int, typing_mode: str) -> list[dict]:
    """idx: số thứ tự người tham gia (0,1,2...). Trả về k task theo thứ tự làm.

    - Task: xoay vòng (rotation) để mỗi task nhận số người gần bằng nhau và mỗi
      task xuất hiện ở mọi vị trí -> cân bằng hiệu ứng thứ tự/mệt mỏi.
    - Kiểu gõ (assigned): nửa có dấu, nửa không dấu, mẫu ABBA / BAAB xen kẽ theo idx
      để cân bằng thứ tự; người kế tiếp được cặp task-điều kiện đảo lại.
    """
    n = len(tasks)
    k = min(k, n)
    start = (idx * k) % n
    chosen = [tasks[(start + j) % n] for j in range(k)]
    shift = idx % k
    chosen = chosen[shift:] + chosen[:shift]
    if typing_mode == "natural":
        conds = [COND_TU_NHIEN] * k
    else:
        a, b = (COND_DAU, COND_KHONG_DAU) if (idx // 2) % 2 == 0 else (COND_KHONG_DAU, COND_DAU)
        pattern = [a, b, b, a] if idx % 2 == 0 else [b, a, a, b]
        conds = [pattern[j % 4] for j in range(k)]
    return [dict(t, typing_condition=c) for t, c in zip(chosen, conds)]
