<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# Bối cảnh đề tài (đọc trước mọi nhiệm vụ)

File này dành cho bất kỳ AI hay người nào nhận việc của nhóm. Mỗi nhiệm vụ nằm ở `docs/tasks/<mã việc>.md`; danh sách ở `docs/tasks/README.md`.

Nhóm: 5 sinh viên ĐH Thủy lợi làm nghiên cứu khoa học, có giảng viên hướng dẫn (GVHD). Trưởng nhóm: Đức. Mục tiêu nộp EMNLP 2027 qua ACL Rolling Review (hạn dự kiến cuối 5/2027, phải kiểm trên trang chính thức).

Câu hỏi lõi: người dùng mô phỏng bằng LLM (LLM-simulated users) có dự đoán đúng hiệu năng của một trợ lý AI dùng công cụ (tool-using agent) khi agent gặp người dùng Việt Nam thật không? Sai lệch nằm ở đâu, lớn cỡ nào?
- Trục so sánh chính: kiểu gõ có dấu / không dấu. Trục phụ: phương ngữ. Cần khoảng 40 người mỗi nhóm.
- Nền tảng: SEATauBench (fork của tau2-bench, giấy phép MIT, github.com/SEACrowd/SEATauBench, commit 312f3e6, Python 3.12). Miền retail (114 task) và airline (50 task) tiếng Việt, chạy bằng `tau2 run --lang-id vi`.
- RQ1: so 4–5 họ model đóng vai user; mốc bắt buộc Qwen3-235B-A22B-Instruct-2507 (checkpoint SEATauBench dùng; KHÔNG phải bản gốc Qwen3-235B-A22B), FP8 qua DeepInfra, temperature 0.0. RQ6: simulator cải tiến. Danh sách RQ đầy đủ ở tab "Câu hỏi NC" của Bảng việc.
- Người thật chat với agent qua web của nhóm (bọc UserGymEnv của SEATauBench); hội thoại được chấm offline bằng evaluator gốc. Sim và real phải dùng cùng agent model, cùng judge, cùng dữ liệu task.

Related work chính: Seshadri et al., "Lost in Simulation" (ACL 2026); Zhou et al., "Mind the Sim2Real Gap" (arXiv 2603.11245). Bài gần, có rủi ro trùng: J-tau, tau-bench-LILT, CUE, RealUserSim. Điểm khác biệt dự kiến: tiếng Việt + người dùng thật + tool agent + trục có dấu/không dấu.

Repo nhóm: github.com/taminhduc987/nckh (private). Phân công thư mục, không sửa thư mục người khác:
- app/, viet_gym/, scripts/vietnamize/, docs/data_contract.md: Đức (web thu dữ liệu, chấm điểm)
- analysis/: Cường (thống kê; đọc dữ liệu export theo docs/data_contract.md)
- sim/: Hưng (user simulator)
- docs/ethics/: Quỳnh (consent, đạo đức, dữ liệu)
- paper/ (đề xuất): Trang (novelty, khung paper)

Quy tắc bắt buộc:
1. Đạo đức trước hết: có informed consent, ẩn danh, không thu PII (tên, SĐT, email), người tham gia rút lui được và dữ liệu bị xóa.
2. Không dùng người tham gia thật hay API key thật khi Đức chưa duyệt. Ước tính chi phí API trước mọi đợt chạy.
3. Tái lập được: mỗi lần chạy ghi model ID, ngày, temperature, seed, commit SEATauBench, chi phí token.
4. Không bịa paper, số liệu, API. Trích paper ghi đủ tác giả, venue, năm, link; không chắc thì nói không chắc.
5. Tách phân tích confirmatory (đăng ký trước) với exploratory; báo effect size, hiệu chỉnh so sánh nhiều lần.
6. Làm qua branch + pull request, không push thẳng main. Paper viết tiếng Anh, khuôn ACL, có Limitations và Ethics Statement.
7. Xin vốn sớm, chi tiền muộn: mọi khoản chi thật (API trả phí, host trả phí, thù lao) chỉ sau cổng vốn nv5 trên Bảng việc. Ngoại lệ (Đức duyệt): cổng pilot agent pl0 (chỉ sim, trần 3 USD), pilot nhỏ pl2 (trần khoảng 5 USD) và phần Qwen của RQ1 sim2q (chỉ sim, trần 2 USD, chạy sớm vì model có thể bị nhà cung cấp gỡ).
