<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# TD2: Giám sát đợt thu: chi phí, lỗi, trả thù lao
- **Người phụ trách:** Đức
- **Hạng mục:** Thu dữ liệu thật
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** TD1 (Tuyển và thu dữ liệu đợt chính)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Theo dõi đợt thu: chi phí, lỗi, phiên bị mất, và trả thù lao.

Phát hiện sớm khi agent lỗi nhiều hay chi phí vượt dự tính để dừng kịp, tránh mất tiền và dữ liệu hỏng.

## Mục tiêu

Phát hiện sớm lỗi agent, lost_session, vượt ngân sách; trả thù lao đúng mã.

## Đầu vào

/admin, /admin/codes, NCKH_BUDGET_USD.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: app/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: từ số liệu tổng hợp ở /admin (Đức dán vào, không đưa token), lập báo cáo mỗi đợt: số phiên, tỉ lệ lỗi/lost_session, retry, chi phí so trần, cân bằng điều kiện. Đề xuất dừng nếu lỗi > 5% hoặc chi phí vượt dự kiến.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Báo cáo mỗi đợt thu (chi phí, lỗi, thù lao) | `docs/collection/batch_reports.md` |

## Tiêu chí nghiệm thu

- [ ] Báo cáo mỗi đợt
- [ ] Không đổi code trong lúc thu (trừ hotfix có ghi lại)

## Phần con người bắt buộc làm (AI không làm thay)

- Đức đăng nhập admin, trả thù lao, quyết dừng/tiếp

## Công cụ gợi ý

AI chat bất kỳ để tổng hợp số đếm từ /admin. Không dán dữ liệu người tham gia vào AI.
