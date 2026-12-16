<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# Danh sách nhiệm vụ

Giao việc cho AI bất kỳ đọc được repo này bằng một câu:

> Đọc `docs/CONTEXT.md` và `docs/tasks/<MÃ>.md` trong repo github.com/taminhduc987/nckh, rồi làm đúng nhiệm vụ trong đó.

AI không đọc được repo (AI chat thường) thì dùng nút "Chép brief đầy đủ" trên Bảng việc.

| Mã | Việc | Phụ trách | Hạng mục |
| --- | --- | --- | --- |
| [QD1](qd1.md) | Chọn agent model + judge (trên giấy, chưa chi tiền) | Đức | Quyết định nền |
| [QD2](qd2.md) | Duyệt danh sách 20 task (task_plan.json) | Đức | Quyết định nền |
| [QD3](qd3.md) | Chốt thiết kế gán kiểu gõ trong-chủ-thể (ABBA/BAAB) | Đức | Quyết định nền |
| [QD4](qd4.md) | Quyết cách tra cứu tên khi người dùng gõ không dấu | Đức | Quyết định nền |
| [QD5](qd5.md) | Thống nhất ranh giới sim/ (Hưng) và analysis/run_sim.py (Cường) | Đức | Quyết định nền |
| [NV1](nv1.md) | Bảng chi phí 3 kịch bản + điểm cắt | Đức | Nguồn vốn |
| [NV2](nv2.md) | Hồ sơ xin kinh phí NCKH sinh viên cấp trường/khoa | Trang | Nguồn vốn |
| [NV3](nv3.md) | Xin tín dụng API nghiên cứu (GVHD đứng tên) | Đức | Nguồn vốn |
| [NV4](nv4.md) | Nguồn khác: quỹ, doanh nghiệp, thù lao thay thế | Đức | Nguồn vốn |
| [NV5](nv5.md) | Cổng vốn: chốt ngân sách theo vốn thực có | Đức | Nguồn vốn |
| [DD1](dd1.md) | Soạn consent chính thức v1.0 | Quỳnh | Đạo đức & tuyển người |
| [DD2](dd2.md) | Hồ sơ chấp thuận đạo đức (IRB) với trường | Quỳnh | Đạo đức & tuyển người |
| [DD3](dd3.md) | Kế hoạch quản lý dữ liệu (lưu trữ, ẩn danh, chia sẻ) | Quỳnh | Đạo đức & tuyển người |
| [DD4](dd4.md) | Kế hoạch tuyển khoảng 98 người tham gia | Quỳnh | Đạo đức & tuyển người |
| [WEB1](web1.md) | Web thu dữ liệu + Postgres + admin (PR #1) | Đức | Web & chấm điểm |
| [WEB2](web2.md) | Chấm offline bằng evaluator gốc, Việt hóa overlay, data contract (PR #3) | Đức | Web & chấm điểm |
| [WEB3](web3.md) | Retry LLM khi 429/5xx + model free cho staging (PR #4, #5, #6) | Đức | Web & chấm điểm |
| [WEB4](web4.md) | Bật Việt hóa (TAU2_DATA_DIR) trên staging | Đức | Web & chấm điểm |
| [WEB5](web5.md) | Host thu thật: chọn gói Render + Neon | Đức | Web & chấm điểm |
| [WEB6](web6.md) | Đóng băng UI + config trước thu thật | Đức | Web & chấm điểm |
| [SIM1](sim1.md) | Hướng dẫn user simulator tiếng Việt (b) | Hưng | Simulated users |
| [SIM2Q](sim2q.md) | RQ1 phần Qwen: chạy sớm mốc Qwen3-235B-A22B-Instruct-2507 (trần 2 USD) | Hưng | Simulated users |
| [SIM2](sim2.md) | Chạy RQ1: 4–5 họ model đóng vai user | Hưng | Simulated users |
| [SIM3](sim3.md) | Improved simulator cho RQ6 | Hưng | Simulated users |
| [SIM4](sim4.md) | Hoàn thiện và merge PR #2 pipeline analysis | Cường | Simulated users |
| [PL0](pl0.md) | Cổng pilot agent: Haiku 5.5 vs GPT-6 Luna (sim, không người thật) | Đức | Pilot |
| [PL1](pl1.md) | Pilot đường ống qua staging bằng model free | Đức | Pilot |
| [PL2](pl2.md) | Pilot người thật nhỏ (3–5 người) | Quỳnh | Pilot |
| [PL3](pl3.md) | Chạy pipeline phân tích trên dữ liệu pilot | Cường | Pilot |
| [PL4](pl4.md) | Tính power / cỡ mẫu từ pilot | Cường | Pilot |
| [TD1](td1.md) | Tuyển và thu dữ liệu đợt chính | Quỳnh | Thu dữ liệu thật |
| [TD2](td2.md) | Giám sát đợt thu: chi phí, lỗi, trả thù lao | Đức | Thu dữ liệu thật |
| [TD3](td3.md) | Chấm offline toàn bộ (sim + real cùng judge) | Đức | Thu dữ liệu thật |
| [PT1](pt1.md) | Đăng ký trước kế hoạch phân tích (pre-registration) | Cường | Phân tích |
| [PT2](pt2.md) | Phân tích confirmatory + exploratory | Cường | Phân tích |
| [PT3](pt3.md) | Hình và bảng cho paper | Cường | Phân tích |
| [PP1](pp1.md) | Theo dõi novelty và related work | Trang | Paper & novelty |
| [PP2](pp2.md) | Khung paper theo khuôn ACL + kiểm hạn ARR | Trang | Paper & novelty |
| [PP3](pp3.md) | Viết bản thảo và nộp ARR | Đức | Paper & novelty |
