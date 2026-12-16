<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# SIM2: Chạy RQ1: 4–5 họ model đóng vai user
- **Người phụ trách:** Hưng
- **Hạng mục:** Simulated users
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** SIM1 (Hướng dẫn user simulator tiếng Việt (b)); QD1 (Chọn agent model + judge (trên giấy, chưa chi tiền)); QD2 (Duyệt danh sách 20 task (task_plan.json)); WEB4 (Bật Việt hóa (TAU2_DATA_DIR) trên staging); NV5 (Cổng vốn: chốt ngân sách theo vốn thực có); PL0 (Cổng pilot agent: Haiku 5.5 vs GPT-6 Luna (sim, không người thật)); SIM2Q (RQ1 phần Qwen: chạy sớm mốc Qwen3-235B-A22B-Instruct-2507 (trần 2 USD))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Cho 4–5 loại AI khác nhau đóng vai khách hàng, chạy trên 20 task để so với người thật (RQ1).

RQ1 hỏi: loại AI nào đóng vai người dùng giống người thật nhất? Phải thử nhiều họ model, trong đó bắt buộc có Qwen3-235B-A22B-Instruct-2507 vì SEATauBench dùng nó làm chuẩn (phần Qwen chạy sớm ở sim2q).

## Mục tiêu

Có kết quả sim trên đúng 20 task để so với người thật, cho các họ model user còn lại (mốc Qwen3-235B-A22B-Instruct-2507 đã có từ sim2q).

## Đầu vào

task_plan đã duyệt (qd2), agent model cuối sau cổng pl0 (qd1: claude-haiku-5-5, dự phòng gpt-6-luna), hướng dẫn simulator (sim1), overlay (web4). Agent phải giống hệt web: cùng model ID, tham số, phiên bản litellm.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: sim/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy tau2 run --lang-id vi với các họ model user CÒN LẠI (ngoài mốc Qwen3-235B-A22B-Instruct-2507 đã chạy ở sim2q, tổng 4–5 họ) × 2 kiểu gõ × 20 task × 4 trial, cùng agent model và cùng TAU2_DATA_DIR với web. TRƯỚC khi chạy: in ước tính chi phí và chờ Đức duyệt. Mỗi lần chạy ghi model ID, ngày, temperature, seed, commit SEATauBench, chi phí token vào run_manifest.json. Chấm lại bằng score_runs.py --tau2-results cùng judge với dữ liệu thật.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Kết quả chạy RQ1 + run_manifest.json | `sim/results/rq1/` |
| Điểm chấm lại cùng judge | `sim/results/rq1/scores.csv` |

## Tiêu chí nghiệm thu

- [ ] Ước tính chi phí được duyệt trước khi chạy
- [ ] run_manifest.json đầy đủ cho mọi lần chạy
- [ ] Kết quả chấm cùng judge với real

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt chi phí và nhập API key (không qua AI)

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR. Chạy tau2 cần máy có Python 3.12 và API key do Đức nhập, không đưa key cho AI chat.
