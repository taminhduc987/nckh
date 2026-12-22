"""Wrapper CLI mỏng cắm trực tiếp user simulator tiếng Việt (`sim/`) + `name_lookup` (QD4) vào `tau2 run --lang-id vi`.

Cách dùng (trong venv Python 3.12 đã cài SEATauBench commit 312f3e6):
    TAU2_DATA_DIR=/opt/nckh_vi_data NCKH_NAME_LOOKUP=fold \\
    python sim/run_tau2_vi.py run --domain retail --lang-id vi \\
        --user vi_user_khong_dau \\
        --user-llm deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507 \\
        --user-llm-args '{"temperature": 0.0, "top_p": 1.0}' \\
        --agent-llm anthropic/claude-haiku-5-5 \\
        --agent-llm-args '{"thinking": {"type": "disabled"}}' \\
        --num-trials 1 --task-ids 7

Không sửa bất kỳ file nào trong repo SEATauBench hay `viet_gym/`.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.vi_user_simulator import register_vi_users  # noqa: E402


def install_qd4_name_lookup() -> dict[str, str] | None:
    """Nạp cùng module `viet_gym/name_lookup.py` (chế độ đọc/import, không sửa `viet_gym/`) theo QD4."""
    viet_gym_dir = REPO_ROOT / "viet_gym"
    if not (viet_gym_dir / "name_lookup.py").exists():
        print(
            "[sim][WARN] Không thấy viet_gym/name_lookup.py ở branch hiện tại "
            "(cần rebase/merge origin/main để đồng bộ QD4 trước khi chạy thật).",
            file=sys.stderr,
        )
        return None
    if str(viet_gym_dir) not in sys.path:
        sys.path.insert(0, str(viet_gym_dir))
    import name_lookup  # type: ignore[import-not-found]  # noqa: E402

    mode = name_lookup.install()
    info = name_lookup.info()
    print(f"[nckh][sim] name_lookup={mode} ({info['version']})", file=sys.stderr)
    return info


def main() -> None:
    install_qd4_name_lookup()
    registered = register_vi_users()
    print(f"[nckh][sim] registered_users={registered}", file=sys.stderr)
    from tau2.cli import main as tau2_cli_main

    tau2_cli_main()


if __name__ == "__main__":
    main()
