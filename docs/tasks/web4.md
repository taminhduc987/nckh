<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB4: Bật Việt hóa (TAU2_DATA_DIR) trên staging
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** QD4 (Quyết cách tra cứu tên khi người dùng gõ không dấu)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Bật dữ liệu tên và địa chỉ kiểu Việt trên bản chạy thử của web.

Dữ liệu gốc có tên kiểu Mỹ ('John Smith, Seattle'). Người Việt đóng vai khách mà dùng tên đó thì thiếu tự nhiên. Bản Việt hóa đã có sẵn, chỉ chờ quyết định tra cứu tên (qd4) rồi bật.

## Mục tiêu

Người tham gia thấy tên/địa chỉ Việt; sim dùng cùng overlay.

## Đầu vào

Overlay build sẵn ở /opt/nckh_vi_data trong Docker; quyết định qd4.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: render.yaml, scripts/vietnamize/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: bật TAU2_DATA_DIR=/opt/nckh_vi_data cho service staging trong render.yaml theo phương án tra cứu tên đã chốt ở qd4, cập nhật test, ghi config_hash mới. Ghi chú cho Hưng/Cường để sim và score_runs.py dùng cùng TAU2_DATA_DIR.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Staging chạy dữ liệu Việt hóa | `render.yaml` |
| Ghi chú đồng bộ cho Hưng, Cường | `docs/vietnamize_notes.md` |

## Tiêu chí nghiệm thu

- [ ] Staging /healthz OK
- [ ] Gold 114/114, 50/50 trên overlay
- [ ] Ghi chú đồng bộ cho sim/

## Phần con người bắt buộc làm (AI không làm thay)

- Đức merge PR

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
