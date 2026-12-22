"""Gán task và điều kiện kiểu gõ cho từng người (cân bằng, tất định theo idx)."""

COND_DAU, COND_KHONG_DAU, COND_TU_NHIEN = "co_dau", "khong_dau", "tu_nhien"


def assign(idx: int, tasks: list[dict], k: int, typing_mode: str) -> list[dict]:
    """idx: số thứ tự người tham gia (0,1,2...). Trả về k task theo thứ tự làm.

    - Task: xoay vòng (rotation) để mỗi task nhận số người gần bằng nhau và mỗi
      task xuất hiện ở mọi vị trí -> cân bằng hiệu ứng thứ tự/mệt mỏi.
    - Kiểu gõ (assigned): điều kiện gắn với TASK, không gắn với vị trí: task chỉ số i nhận có dấu nếu
      (i + lượt) chẵn, trong đó `lượt` = số lần danh sách task đã được quay hết một vòng (idx*k // n).
      Hệ quả: (1) mỗi người có k task liên tiếp -> điều kiện xen kẽ, nửa có dấu nửa không dấu;
      (2) mỗi task đổi điều kiện sau mỗi vòng -> mọi task được thấy ở CẢ HAI điều kiện, số lượng gần bằng
      nhau (tránh confound kiểu gõ với độ khó task). Bản cũ gán theo vị trí (ABBA/BAAB) làm 10/20 task
      chỉ xuất hiện ở một điều kiện. Thứ tự làm theo ABBA/BAAB để cân bằng kiểu gõ theo vị trí.
      Yêu cầu: n chẵn (task_plan 20 task) để tính xen kẽ không gãy khi quay vòng.
    """
    n = len(tasks)
    k = min(k, n)
    start = (idx * k) % n
    lap = (idx * k) // n
    chosen = [(start + j) % n for j in range(k)]
    if typing_mode == "natural":
        shift = idx % k
        chosen = chosen[shift:] + chosen[:shift]
        return [dict(tasks[i], typing_condition=COND_TU_NHIEN) for i in chosen]
    cond = {i: COND_DAU if (i + lap) % 2 == 0 else COND_KHONG_DAU for i in chosen}
    # Thứ tự làm: ABBA (idx chẵn) / BAAB (idx lẻ) -> mỗi vị trí cân bằng hai kiểu gõ theo từng cặp người;
    # trong cùng một kiểu gõ, task nào làm trước đảo theo (idx // 2) để cân bằng vị trí của task.
    groups = {c: [i for i in chosen if cond[i] == c] for c in (COND_DAU, COND_KHONG_DAU)}
    r = (idx // 2) % 2
    for c in groups:
        g = groups[c]
        groups[c] = g[r:] + g[:r] if g else g
    a, b = COND_DAU, COND_KHONG_DAU
    base = [a, b, b, a] if idx % 2 == 0 else [b, a, a, b]
    order = []
    for j in range(k):
        c = base[j % 4]
        if not groups[c]:  # k lẻ / không chia hết 4: lấy phần còn lại
            c = b if c == a else a
        order.append(groups[c].pop(0))
    return [dict(tasks[i], typing_condition=cond[i]) for i in order]
