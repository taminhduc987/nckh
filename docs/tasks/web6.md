<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# WEB6: Đóng băng UI + config trước thu thật
- **Người phụ trách:** Đức
- **Hạng mục:** Web & chấm điểm
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PL2 (Pilot người thật nhỏ (3–5 người)); DD1 (Soạn consent chính thức v1.0); WEB4 (Bật Việt hóa (TAU2_DATA_DIR) trên staging); NV5 (Cổng vốn: chốt ngân sách theo vốn thực có)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Khóa giao diện và cấu hình web trước khi thu thật, không đổi gì trong lúc thu.

Nếu giữa đợt thu sửa giao diện, người vào trước và người vào sau trải nghiệm khác nhau, đó là 'confound' (yếu tố gây nhiễu). Khóa lại và ghi chép đầy đủ giúp người khác tái lập được thí nghiệm.

## Mục tiêu

Không đổi UI hay config trong lúc thu (tránh confound); mọi phiên có cùng config_hash.

## Đầu vào

UI v2 commit 0b9521c là ứng viên đóng băng.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: sau pilot, tổng hợp mọi sửa đổi UI/config cần thiết, áp vào một PR cuối, tạo git tag (ví dụ collect-v1), ghi lại config_hash, model ID, SEATauBench commit, TAU2_DATA_DIR, consent version vào docs/ (reproducibility).

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Cấu hình đóng băng trước thu thật | `docs/collect_config.md` |
| Git tag collect-v1 | `tag collect-v1 trên GitHub` |

## Tiêu chí nghiệm thu

- [ ] Có tag + bản ghi config đầy đủ
- [ ] Không còn PR nào sửa app/ trong lúc thu

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt và merge

## Công cụ gợi ý

AI lập trình làm việc được với repo GitHub: ví dụ Claude Code, GitHub Copilot (agent), Cursor, OpenAI Codex. Không có thì dùng AI chat bất kỳ để viết code, rồi tự chạy lệnh và tạo PR.
