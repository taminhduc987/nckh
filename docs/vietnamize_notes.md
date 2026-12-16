# Ghi chú đồng bộ Việt hóa + tra cứu tên (WEB4 / QD4) cho Hưng và Cường

Ngày: 2026-12-16. Áp dụng cho mọi đường chạy so sánh sim với người thật.

## Ba thứ phải GIỐNG HỆT giữa web (người thật), sim và chấm điểm
| Thứ | Giá trị | Cách đặt |
| --- | --- | --- |
| Dữ liệu Việt hóa | overlay `vietnamize-1`, seed 300 | `TAU2_DATA_DIR=/opt/nckh_vi_data` (Docker build sẵn). Local: `python scripts/vietnamize/vietnamize.py --src <SEATauBench>/data --out <dir> --seed 300` |
| Tra cứu tên | `fold` (bỏ dấu, không phân biệt hoa thường, chỉ trả user khi khớp duy nhất) | `NCKH_NAME_LOOKUP=fold` (mặc định) |
| Judge | cùng một judge cho sim + real | `--judge-llm` / `NCKH_JUDGE_LLM` |

## Việc của `sim/` (Hưng)
Chạy sim bằng `python <repo>/viet_gym/tau2_vi.py run --domain retail --lang-id vi ...` (cùng tham số như `tau2`) thay cho lệnh `tau2` trần. Wrapper cài `viet_gym/name_lookup.py` rồi gọi `tau2.cli.main`; nó in `[nckh] name_lookup=fold` ra stderr, hãy chép dòng này vào `manifest.json`. Nếu `sim/run_tau2_vi.py` tự gọi tau2 trong cùng process thì chỉ cần thêm `import name_lookup; name_lookup.install()` (thêm `viet_gym/` vào `sys.path`) trước khi chạy. Không sửa file trong `viet_gym/`; cần đổi thì báo Đức.

## Việc của `analysis/` (Cường)
- `run_config.name_lookup` ({mode, version}) có trong cấu hình mỗi phiên web (đổi chế độ thì `config_hash` đổi). Khi ghép sim với real, kiểm cùng `mode`, cùng `vietnamize.version`/`seed`.
- `score_runs.py` in `name_lookup=<mode>` khi chạy. Chấm lại sim và real với cùng `NCKH_NAME_LOOKUP` và cùng `TAU2_DATA_DIR`.
- Phân tích exploratory nên đếm số lần tool `find_user_id_by_name_zip` trả "User not found" theo điều kiện (rủi ro thuộc về agent hiểu sai họ/tên, không phải dấu).

## Đã kiểm chứng (2026-12-16, không gọi API)
- Gold replay trên overlay với `fold`: retail 114/114, airline 50/50 (`test_gold_still_passes_on_overlay`).
- Tên không dấu, chữ hoa, thừa khoảng trắng tìm thấy đúng user; chỉ lấy tên cuối thì vẫn không thấy; schema tool agent thấy không đổi; không có cặp user nào trùng sau khi bỏ dấu (test trong `scripts/vietnamize/test_vietnamize.py`).
- App khởi động với overlay: `/healthz` 200; `run_config` ghi `name_lookup` và `vietnamize`.
- `exact` (hành vi gốc SEATauBench) chỉ để ablation, không dùng cho thu dữ liệu.

## Giới hạn
Chỉ áp dụng cho retail (airline không có tool tra tên). `fold` che một khó khăn thật của hệ thống tiếng Việt khớp chặt; ghi vào Limitations của paper.
