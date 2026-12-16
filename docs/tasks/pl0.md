<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PL0: Cổng pilot agent: Haiku 5.5 vs GPT-6 Luna (sim, không người thật)
- **Người phụ trách:** Đức
- **Hạng mục:** Pilot
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** QD1 (Chọn agent model + judge (trên giấy, chưa chi tiền))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Cho 2 ứng viên agent chạy thử 20 task tiếng Việt với người dùng mô phỏng, rồi chọn 1 làm agent chính thức.

Hai model rẻ nhất (Haiku 5.5, GPT-6 Luna) gần như hòa trên benchmark tiếng Anh. Thư viện litellm mà SEATauBench ghim lại chưa biết cả hai model này. Chạy thử nhỏ, không người thật, chưa tới 3 USD, cho biết model nào gọi tool ổn, nói tiếng Việt đúng và không quá dễ hay quá khó.

## Mục tiêu

Chốt agent model cuối cùng bằng dữ liệu tiếng Việt và xác nhận agent + judge chạy được trên litellm mà SEATauBench ghim, trước khi có người thật.

## Đầu vào

Quyết định qd1 (docs/decisions/qd1_agent_model.md trong PR #8): agent chính claude-haiku-5-5, dự phòng gpt-6-luna, cuối cùng gpt-5.4-mini; judge gpt-6-luna. 20 task trong app/task_plan.json. User sim Qwen3-235B-A22B-Instruct-2507 (FP8, gọi qua DeepInfra `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507`, chốt cứng provider, temperature 0.0, top_p 1.0; xem docs/decisions/user_sim_qwen_route.md). Chi phí user sim khoảng 0,1 USD, nằm trong trần. Chi phí dự kiến dưới 3 USD.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/, viet_gym/ (chỉ phần cấu hình model và đăng ký giá litellm nếu cần). Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: (0) Kiểm gọi được user sim deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507 qua đường tau2 → litellm, xác nhận tham số (temperature 0.0, top_p 1.0, seed nếu có) được chuyển xuống, và đăng ký giá thật bằng litellm.register_model (litellm 1.82.6 ghi giá slug OpenRouter cũ, output thấp khoảng 5,5 lần); đối chiếu số token agent mỗi phiên (pilot.py ~150k) với số trong cost_analysis.md của SEATauBench (~19–27k). (1) Kiểm litellm mà SEATauBench 312f3e6 ghim (>=1.80.15,<1.82.7) gọi được claude-haiku-5-5 (không gửi temperature, tắt thinking) và gpt-6-luna (reasoning_effort=none) có tool calling hay không; nếu cost_per_token trả None thì đăng ký giá bằng litellm.register_model; nếu không gọi được thì đề xuất nâng litellm và ghi phiên bản. (2) In ước tính chi phí, chờ Đức duyệt. (3) Chạy tau2 run --lang-id vi, mỗi agent 20 task × 1 trial, user Qwen3-235B-A22B-Instruct-2507 (FP8, gọi qua DeepInfra `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507`, chốt cứng provider, temperature 0.0, top_p 1.0; xem docs/decisions/user_sim_qwen_route.md), cùng TAU2_DATA_DIR với web. (4) Chấm bằng score_runs.py --tau2-results với judge gpt-6-luna (judge Haiku 5.5 cho các run agent Luna). (5) Báo cáo theo 4 tiêu chí đặt trước, chọn model: nếu cả hai đạt, chọn model có tỉ lệ thành công gần 50% hơn. Ghi model ID, ngày, tham số, seed, commit, phiên bản litellm, chi phí.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Báo cáo cổng pilot agent + run manifest | `docs/pilot/pl0_agent_gate.md` |
| Dòng QUYẾT ĐỊNH: agent model cuối + cấu hình đóng băng | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] 0 lỗi tool-call/schema, 0 phiên vỡ do litellm
- [ ] Agent chào và trả lời tiếng Việt 20/20 phiên
- [ ] Tỉ lệ thành công trong khoảng 20–80% (tránh trần/sàn)
- [ ] agent_cost và chi phí judge được ghi (không None); độ trễ trung vị mỗi lượt agent dưới 15 giây

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt khoản chi (trần 3 USD, trước cổng vốn nv5) và tự nhập API key, không đưa key cho AI
- Đức chốt model cuối từ báo cáo, ghi vào decision_log

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Chạy tau2 cần máy có Python 3.12 và API key do Đức nhập.
