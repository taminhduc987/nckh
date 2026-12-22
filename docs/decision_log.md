# Nhật ký quyết định (decision log)

Nơi lưu chung mọi quyết định của nhóm NCKH. Mỗi dòng `QUYẾT ĐỊNH: ...` chốt trong chat với AI, trong ghi chú trên Bảng việc hay trong buổi họp đều được chép vào đây, kèm ngày và người quyết.

**Cách ghi**
- Thêm dòng mới **lên đầu** bảng "Đã chốt" (mới nhất ở trên).
- Mỗi dòng ghi: ngày (giờ Việt Nam), quyết định, người quyết, căn cứ hoặc link (PR, doc, ghi chú việc).
- Muốn đổi một quyết định cũ thì **không sửa dòng cũ**. Thêm dòng mới ghi "Thay quyết định ngày ...".
- Sửa qua branch + PR như mọi file khác. Không ghi API key, mật khẩu hay thông tin người tham gia.

Bảng "Đề xuất, chưa chốt" giữ những thứ đang dùng tạm, để không ai nhầm là đã quyết.

## Đã chốt

| Ngày | Quyết định | Người quyết | Căn cứ |
| --- | --- | --- | --- |
| 2026-12-16 | **QD3**: giữ gán kiểu gõ trong-chủ-thể (`NCKH_TYPING_MODE=assigned`, ABBA/BAAB) làm thiết kế chính; kiểu gõ tự nhiên chỉ exploratory; mục tiêu N ≥ 80 (tốt nhất 98), không phải "40 mỗi nhóm"; GLMM chéo, Holm cho họ confirmatory. | Claude chốt theo ủy quyền của Đức | `docs/decisions/qd3_typing_assignment.md`, `scripts/design/qd3_balance_power.py` |
| 2026-12-16 | **QD4 chốt phương án B**: tra cứu tên không phân biệt dấu (`NCKH_NAME_LOOKUP=fold`, mặc định) cho web, sim và chấm điểm, cài ở `viet_gym/name_lookup.py`; sim chạy qua `viet_gym/tau2_vi.py`. Gold vẫn 114/114 retail, 50/50 airline; không có cặp user nào trùng sau khi bỏ dấu. Đảo lại bằng `NCKH_NAME_LOOKUP=exact` (chỉ ablation). | Claude chốt theo ủy quyền của Đức ("tự quyết định tối ưu") | `docs/decisions/qd4_name_lookup.md`, `docs/vietnamize_notes.md` |
| 2026-12-16 | **WEB4**: bật `TAU2_DATA_DIR=/opt/nckh_vi_data` + `NCKH_NAME_LOOKUP=fold` cho service staging trong `render.yaml`; web, sim và chấm điểm phải dùng cùng hai giá trị này. | Claude theo ủy quyền của Đức | `render.yaml`, `docs/vietnamize_notes.md` |
| 2026-12-16 | **Paper viết trong repo `paper/`**, sửa qua branch + PR; Overleaf chỉ là bản sao chỉ đọc (xem PDF, gửi GVHD), không sửa song song. Lý do: thành viên giao việc cho AI sửa thẳng `.tex`, có lịch sử/review, số liệu từ `analysis/` cùng repo nên tái lập được. | Đức (giao Claude chọn phương án tối ưu) | `paper/README.md` |
| 2026-12-16 | **Sửa web theo DMP + consent v1.0**: G1 ô góp ý sau task qua bộ lọc PII (có PII thì không lưu, yêu cầu sửa); G2 rút lui giữ tombstone chỉ có `session_id` (không mã, không thời điểm) và xuất `withdrawn.csv` để xóa bản export cũ; G4 Docker `--no-access-log`, log lỗi không chứa thông điệp; G5 ô tùy chọn `c_share` → `participants.share_public`. Export schema 1.2 (báo Cường). Template consent = tóm tắt 5 dòng + `/consent/full`; version giữ `*-draft` tới khi GVHD duyệt. | Đức | PR này; `docs/data_contract.md` mục 7 |
| 2026-12-16 | **QD2 – Đức duyệt phương án giữ nguyên danh sách 20 task** (seed 300; 12 Retail/8 Airline) và practice Retail/73; chấp thuận giữ cả 5 task có `passive_db_pass=true`, không thay task ở thời điểm này. Khi báo cáo, tách riêng kết quả DB/ENV và dùng reward tổng (`eval_type=all`) làm kết quả chính; thực hiện no-op/empty-run evaluation bằng judge hợp lệ (không dùng stub) hoặc review thủ công độc lập trước pre-registration. Nếu task nào đạt full reward 1.0 khi agent không làm gì, xem xét thay riêng task đó bằng task cùng domain/cùng difficulty tier, đồng thời kiểm tra gold reward và no-op full reward của task thay thế. | Đức | [PR #13](https://github.com/taminhduc987/nckh/pull/13) đã merge; `docs/decisions/qd2_task_plan.md` |
| 2026-12-16 | User simulator mốc RQ1 = `Qwen3-235B-A22B-Instruct-2507` (checkpoint SEATauBench dùng, KHÔNG phải bản gốc Qwen3-235B-A22B), FP8, gọi qua DeepInfra tầng chuẩn, chốt cứng provider, temperature 0.0, top_p 1.0. Dự phòng theo thứ tự Parasail → Amazon Bedrock → tự host vLLM (chỉ khi không còn API, sau cổng vốn). Phần Qwen của RQ1 tách thành việc sim2q, chạy sớm ngay sau pl0, trần 2 USD: **ngoại lệ thứ ba trước cổng vốn nv5**. | Đức | [PR #12](https://github.com/taminhduc987/nckh/pull/12), `docs/decisions/user_sim_qwen_route.md` |
| 2026-12-16 | Cổng pilot pl0 giữ 2 nhánh (Haiku 5.5 vs GPT-6 Luna), không thêm GPT-5.4 mini, trong trần 3 USD. Lý do: `gpt-5.4-nano` tắt 01/04/2027 nên GPT-5.4 mini rủi ro bị tắt cao hơn (điểm 81 → 76). Bảng so sánh chi tiết và kiểm lại nguồn chính thức: `docs/decisions/qd1_agent_model.md` §7. | Đức | [PR #11](https://github.com/taminhduc987/nckh/pull/11) |
| 2026-12-16 | Agent = `claude-haiku-5-5` (không gửi temperature, tắt thinking); dự phòng `gpt-6-luna` (reasoning_effort=none), cuối cùng `gpt-5.4-mini`. Judge = `gpt-6-luna`, luôn khác họ với agent, chấm sim + real một lần cùng judge. Model cuối chốt sau cổng pilot sim tiếng Việt (không người thật, dưới 3 USD). Cấu hình đóng băng giống hệt giữa sim và real. | Đức | [PR #8](https://github.com/taminhduc987/nckh/pull/8), `docs/decisions/qd1_agent_model.md` |
| 2026-12-16 | Xin vốn sớm, chi tiền muộn: thêm hạng mục Nguồn vốn (nv1–nv5). Mọi khoản chi thật (host trả phí, API đầy đủ, thù lao) chỉ sau cổng vốn nv5 (hạn chót khoảng 22/02/2027, có bao nhiêu vốn chạy kịch bản tương ứng). Ngoại lệ trước cổng: cổng pilot pl0 (sim, trần 3 USD) và pilot nhỏ pl2 (Đức tự bỏ tối đa khoảng 5 USD). Nguồn vốn bên ngoài (credit API, tài trợ) do Đức phụ trách. | Đức | Bảng việc, tab Lộ trình; [docs/tasks/nv5.md](tasks/nv5.md) |
| 2026-12-15 | Đề cương nghiên cứu được viết thành Claude Doc để nhóm bình luận, nộp GVHD và làm nền cho pre-registration. Decision log chuyển vào repo (file này). | Đức | Bảng việc, tab Tài liệu |
| 2026-12-15 | Brief giao việc cho thành viên khác Đức viết theo kiểu "AI nào cũng dùng được". Khối Bối cảnh đề tài được ghép tự động vào brief, không giả định Claude Project, skill hay memory. | Đức | Bảng việc, tab Hướng dẫn |
| 2026-12-13 | Bảng việc: chỉ Đức sửa nội dung việc và thông tin thành viên. Người chỉnh sửa (Editor) chỉ cập nhật tiến độ: trạng thái, tiêu chí, ghi chú. | Đức | Nền tảng không cho Người bình luận ghi dữ liệu |
| 2026-12-09 | Pilot chạy bằng model miễn phí trước, không tốn tiền, không người thật. | Đức | Pilot 09/12: đường ống chạy end-to-end nhưng model free quá chậm (8–120 giây mỗi lượt) |
| 2026-12-09 | Merge PR #3: chấm offline bằng evaluator gốc, judge cấu hình được, Việt hóa dạng overlay, data contract, sửa confound gán task × kiểu gõ. | Đức | [PR #3](https://github.com/taminhduc987/nckh/pull/3) |
| 2026-12-09 | Merge PR #5 (thử lại khi LLM trả 429/5xx, export schema 1.1) và PR #6 (agent staging dùng model free Nemotron). | Đức | [PR #5](https://github.com/taminhduc987/nckh/pull/5), [PR #6](https://github.com/taminhduc987/nckh/pull/6) |
| 2026-12-08 | Merge PR #1: web thu dữ liệu dùng Postgres, admin, consent qua cấu hình, trần chi phí. | Đức | [PR #1](https://github.com/taminhduc987/nckh/pull/1) |
| 2026-12-08 | Chấm điểm offline bằng `score_runs.py`, web để `SCORE_ONLINE=0`. Simulator và người thật phải chấm cùng judge và cùng dữ liệu task (`TAU2_DATA_DIR`). | Đức | CLAUDE.md mục 6 |
| 2026-12-08 | Nền tảng: SEATauBench commit `312f3e6`, Python 3.12, `tau2 run --lang-id vi`, retail + airline. Mốc simulator bắt buộc: Qwen3-235B-A22B (chính xác là bản Instruct-2507, xem dòng 2026-12-16). | Nhóm | Hướng dẫn đề tài |
| 2026-12-08 | Phân công thư mục repo: `app/`, `viet_gym/`, `scripts/vietnamize/` Đức; `analysis/` Cường; `sim/` Hưng; `docs/ethics/` Quỳnh. Làm qua branch + PR, không push thẳng `main`. | Đức | CLAUDE.md mục 2b |

## Đề xuất, chưa chốt

| Từ ngày | Đề xuất | Chờ ai | Ghi chú |
| --- | --- | --- | --- |
| 2026-12-16 | **PP1 rà soát lần 2**: không có bài mức trùng cao mới; vẫn chưa có bài tiếng Việt + người dùng thật + tool agent. Thêm 2 bài mức vừa (arXiv 2611.24892: real users 23 ngôn ngữ nhưng agent không dùng tool API; arXiv 2605.12894: live study τ²-bench tiếng Anh, gần RQ6). Dữ liệu τ-USI đã công khai (gated, CC BY-NC 4.0) có thể làm baseline tiếng Anh. Cited-by trên Semantic Scholar chưa duyệt hết (bị chặn từ công cụ AI). | Trang đọc lướt 2 bài mức vừa, mở tay cited-by | Doc related work (mục Rà soát lần 2), `paper/custom.bib` |
| 2026-12-16 | **DD3**: DMP hai tầng: DB có mã tham gia xóa chậm nhất 6 tháng sau đợt thu; bản ẩn danh giữ 5 năm sau công bố; mặc định chia sẻ có kiểm soát, công bố công khai (CC BY-NC 4.0, cấm huấn luyện LLM) chỉ với người đồng ý riêng; sổ thù lao tách khỏi hệ thống. 7 khoảng trống code G1–G7 giao Đức (ưu tiên G1 bình luận chưa lọc PII, G2 không còn dấu vết session đã rút, G4 access log có IP) trước pl2. | Quỳnh, Đức duyệt; GVHD (hồ sơ DD2) | `docs/ethics/data_management_plan.md` |
| 2026-12-16 | **DD1**: consent v1.0 (1 trang + tóm tắt 5 dòng trên web), `NCKH_CONSENT_VERSION=v1.0-draft` tới khi GVHD duyệt; nêu cả dịch vụ AI trả lời lẫn dịch vụ chấm điểm ở nước ngoài; bỏ lời hứa tuyệt đối "không thu IP" (log của nhà cung cấp máy chủ); thêm ô tùy chọn chia sẻ dữ liệu công khai (cần sửa `app/`). | GVHD duyệt, Quỳnh chịu trách nhiệm, Đức sửa web | `docs/ethics/consent_v1.0.md` |
| 2026-12-16 | **PP2**: hạn EMNLP 2027 **chưa công bố** (aclrollingreview.org/dates chỉ có kỳ 04/01/2027 cho ACL 2027); giữ mốc ước tính cuối 5/2027 theo tiền lệ EMNLP 2026 (kỳ ARR 25/05/2026). Không nhắm ACL 2027 vì chưa có dữ liệu người thật. Khung paper ACL ở `paper/`; nơi viết chính (repo hay Overleaf) chờ Đức chốt. | Đức (nơi viết), Trang (tra lại hạn khi công bố) | `paper/README.md` |
| 2026-12-15 | RQ2–RQ5 và giả thuyết confirmatory H1–H3 như trong đề cương | Nhóm, GVHD | RQ1 và RQ6 đã chốt |
| 2026-12-08 | Danh sách 20 task (12 retail, 8 airline) + task luyện tập retail/73, gồm 5 task kiểu "agent phải từ chối" | Đức | `app/task_plan.json` |
| 2026-12-08 | Gán kiểu gõ trong-chủ-thể (`NCKH_TYPING_MODE=assigned`), kiểu gõ gắn với task | Đức | `app/assignment.py` |
| 2026-12-08 | Cách tra cứu tên khi người dùng gõ không dấu (giữ nguyên / tra bỏ dấu / tên DB không dấu) | Đức | Công cụ tra cứu hiện so khớp có dấu |
| 2026-12-08 | Bật Việt hóa tên và địa chỉ (overlay `TAU2_DATA_DIR`) trên web | Đức | Script đã có, chưa bật |
| 2026-12-08 | Host thu thật: Render gói starter + Neon (Singapore) | Đức | Render free ngủ sau 15 phút, không dùng thu thật |
