"""`tau2` CLI với cùng cơ chế tra cứu tên như web và chấm điểm (QD4). Dùng THAY cho lệnh `tau2` khi chạy sim:

    cd <SEATauBench> && TAU2_DATA_DIR=/opt/nckh_vi_data python <repo>/viet_gym/tau2_vi.py run --domain retail --lang-id vi ...

Mọi tham số giữ nguyên như `tau2`. Chế độ tra cứu tên theo NCKH_NAME_LOOKUP (mặc định "fold"), in ra stderr để ghi vào
run manifest. Không dùng `tau2` trần cho run sẽ so với người thật: tool tra tên khi đó so khớp có dấu (chế độ "exact").
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import name_lookup  # noqa: E402

if __name__ == "__main__":
    mode = name_lookup.install()
    print(f"[nckh] name_lookup={mode} ({name_lookup.VERSION})", file=sys.stderr)
    from tau2.cli import main
    sys.exit(main())
