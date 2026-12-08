"""Wrapper CLI mỏng để cắm trực tiếp user simulator tiếng Việt vào `tau2 run --lang-id vi`.

Cách dùng (trong venv Python 3.12 đã cài SEATauBench commit 312f3e6):
    python sim/run_tau2_vi.py run --domain retail --lang-id vi \
        --user vi_user_no_diacritics \
        --user-llm openrouter/qwen/qwen3-235b-a22b \
        --agent-llm gpt-4.1-mini --num-trials 1 --task-ids 67 80

Không sửa bất kỳ file nào trong repo SEATauBench.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Đảm bảo import được package `sim` kể cả khi chạy từ thư mục SEATauBench
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.vi_user_simulator import register_vi_users  # noqa: E402


def main() -> None:
    register_vi_users()
    from tau2.cli import main as tau2_cli_main

    tau2_cli_main()


if __name__ == "__main__":
    main()
