<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# SIM2Q: RQ1 phần Qwen: chạy sớm mốc Qwen3-235B-A22B-Instruct-2507 (trần 2 USD)
- **Người phụ trách:** Hưng
- **Hạng mục:** Simulated users
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** SIM1 (Hướng dẫn user simulator tiếng Việt (b)); QD2 (Duyệt danh sách 20 task (task_plan.json)); WEB4 (Bật Việt hóa (TAU2_DATA_DIR) trên staging); PL0 (Cổng pilot agent: Haiku 5.5 vs GPT-6 Luna (sim, không người thật))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chạy trước phần người dùng mô phỏng bằng Qwen3 (mốc so sánh bắt buộc), vì model này đang bị các nhà cung cấp lần lượt gỡ.

3/4 đường gọi Qwen3-Instruct-2507 mà SEATauBench từng dùng đã bị gỡ trong năm 2026 (Together, Alibaba, Vertex). Còn DeepInfra, giá rất rẻ (khoảng 0,5 USD cho cả phần này). Chạy sớm giữ được mốc so sánh; chờ cổng vốn thì có thể mất model và phải tự host (khoảng 100–150 USD).

## Mục tiêu

Có kết quả user sim mốc Qwen3-235B-A22B-Instruct-2507 trên 20 task trước khi nhà cung cấp gỡ model, dùng đúng cấu hình đã đóng băng.

## Đầu vào

Agent model cuối từ pl0, judge theo qd1, task_plan đã duyệt (qd2), overlay (web4), hướng dẫn simulator (sim1). Đường gọi: Qwen3-235B-A22B-Instruct-2507 (FP8, gọi qua DeepInfra `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507`, chốt cứng provider, temperature 0.0, top_p 1.0; xem docs/decisions/user_sim_qwen_route.md). Dự phòng theo thứ tự Parasail (OpenRouter, chốt parasail/fp8) → Amazon Bedrock → tự host vLLM (chỉ sau cổng vốn).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: sim/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy tau2 run --lang-id vi với user simulator Qwen3-235B-A22B-Instruct-2507 (FP8, gọi qua DeepInfra `deepinfra/Qwen/Qwen3-235B-A22B-Instruct-2507`, chốt cứng provider, temperature 0.0, top_p 1.0; xem docs/decisions/user_sim_qwen_route.md) × 2 kiểu gõ × 20 task × 4 trial (160 phiên), cùng agent model, judge và TAU2_DATA_DIR với web. Trước khi chạy: kiểm https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints xem DeepInfra còn phục vụ; in ước tính chi phí (dự kiến khoảng 0,5 USD cho user sim, cộng phần agent) và chờ Đức duyệt; trần 2 USD. Toàn bộ 160 phiên chạy trên MỘT provider, không trộn; nếu phải đổi provider thì chạy lại hết. Ghi model ID, provider, quantization fp8, ngày, temperature, top_p, seed, commit SEATauBench, phiên bản litellm, chi phí token vào run_manifest.json. Chấm lại bằng score_runs.py --tau2-results cùng judge với dữ liệu thật.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kết quả chạy RQ1 phần Qwen + run_manifest.json | `sim/results/rq1/qwen3-instruct-2507/` |
| Điểm chấm lại cùng judge | `sim/results/rq1/qwen3-instruct-2507/scores.csv` |

## Tiêu chí nghiệm thu

- [ ] Ước tính chi phí được duyệt, tổng dưới 2 USD
- [ ] 160 phiên trên cùng một provider, run_manifest.json đầy đủ (provider, quantization, litellm)
- [ ] Kết quả chấm cùng judge với real

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt chi phí (trần 2 USD, ngoại lệ trước cổng vốn) và tự nhập API key, không đưa key cho AI

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR. Chạy tau2 cần máy có Python 3.12 và API key do Đức nhập, không đưa key cho AI chat.
