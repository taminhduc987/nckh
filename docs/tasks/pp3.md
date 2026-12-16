<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# PP3: Viết bản thảo và nộp ARR
- **Người phụ trách:** Đức
- **Hạng mục:** Paper & novelty
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** PT3 (Hình và bảng cho paper); PP2 (Khung paper theo khuôn ACL + kiểm hạn ARR); DD2 (Hồ sơ chấp thuận đạo đức (IRB) với trường)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Viết bản thảo hoàn chỉnh và nộp lên ARR.

Bước cuối: gom mọi kết quả thành bài báo. Mỗi con số phải truy được về code; claim không được rộng hơn bằng chứng.

## Mục tiêu

Bản thảo hoàn chỉnh, claim không rộng hơn bằng chứng, nộp đúng hạn.

## Đầu vào

Khung (pp2), kết quả (pt2, pt3), hồ sơ đạo đức (dd2).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: paper/ (đề xuất), chỉ đọc analysis/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: viết từng mục bằng tiếng Anh theo khung, mỗi con số trích từ output của analysis/. Đóng vai Reviewer 2 soi: cỡ mẫu, confound, task leak, claim quá rộng. Kiểm danh sách tài liệu tham khảo có thật (link).

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bản thảo nộp ARR | `paper/` |

## Tiêu chí nghiệm thu

- [ ] Mọi số có nguồn trong code
- [ ] Một vòng review nội bộ 'Reviewer 2'

## Phần con người bắt buộc làm (AI không làm thay)

- Cả nhóm + GVHD duyệt
- Đức nộp và chịu trách nhiệm tác giả

## Công cụ gợi ý

AI chat bất kỳ để viết tiếng Anh theo khuôn ACL + AI lập trình đọc được repo để kéo số liệu từ analysis/.
