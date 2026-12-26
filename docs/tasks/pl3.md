<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PL3: Chạy pipeline phân tích trên dữ liệu pilot
- **Người phụ trách:** Cường
- **Hạng mục:** Pilot
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PL2 (Pilot người thật nhỏ (3–5 người)); SIM4 (Hoàn thiện và merge PR #2 pipeline analysis)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Chạy thử code phân tích trên dữ liệu pilot để chắc dữ liệu chảy thông từ web đến bảng kết quả.

Nếu cột dữ liệu thiếu hoặc sai kiểu, đến lúc có dữ liệu thật mới biết thì phải thu lại. Kiểm sớm trên dữ liệu nhỏ.

## Mục tiêu

Kiểm schema end-to-end: export → loader → metric, trước khi có dữ liệu thật lớn.

## Đầu vào

Export zip từ /admin/export của staging; kết quả sim pilot.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: chạy loader + metrics trên export pilot và kết quả sim pilot. Báo mọi cột thiếu/sai kiểu so với docs/data_contract.md, kiểm tỉ lệ dấu (manipulation check), kiểm phiên practice bị loại. Không đưa dữ liệu thô ra ngoài repo/máy nhóm.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Báo cáo kiểm schema + manipulation check | `analysis/reports/pilot_check.md` |

## Tiêu chí nghiệm thu

- [ ] Pipeline chạy hết không lỗi
- [ ] Danh sách lệch schema (nếu có) giao cho Đức

## Phần con người bắt buộc làm (AI không làm thay)

- Đức cấp file export (không gửi token admin cho AI)

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
