<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-16. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# NV5: Cổng vốn: chốt ngân sách theo vốn thực có
- **Người phụ trách:** Đức
- **Hạng mục:** Nguồn vốn
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)
- **Cần xong trước:** NV2 (Hồ sơ xin kinh phí NCKH sinh viên cấp trường/khoa); NV3 (Xin tín dụng API nghiên cứu (GVHD đứng tên)); QD1 (Chọn agent model + judge (trên giấy, chưa chi tiền))

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Cột mốc mở khóa chi tiền: đếm số vốn thực có, chọn kịch bản phù hợp, rồi mới được chi.

Đức muốn lùi mọi khoản chi thật về sau hết mức. Cổng vốn bảo đảm không ai chi tiền trước khi biết tổng vốn, và có hạn chót để vốn về chậm không kéo lùi cả đề tài.

## Mục tiêu

Mở khóa mọi khoản chi thật (host trả phí, API đầy đủ, thù lao) theo đúng kịch bản mà số vốn thực có cho phép.

## Đầu vào

Kết quả nv2, nv3, nv4; bảng 3 kịch bản nv1; agent model + judge đã chốt (qd1). Hạn chót cổng vốn dự kiến khoảng 05/02/2027 (theo lịch dự kiến; trùng thời gian chờ kết quả đợt xét tháng 12 của OpenAI): có bao nhiêu thì chạy kịch bản tương ứng.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/funding/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: tổng hợp vốn đã có (tiền mặt, credit từng nhà cung cấp, hạn dùng credit), chọn kịch bản của nv1 khớp với vốn, áp điểm cắt nếu cần, và liệt kê việc nào trên Bảng việc phải sửa theo kịch bản đó (cỡ mẫu, số model RQ1, agent model nếu credit chỉ dùng được cho một nhà cung cấp). Kiểm hạn dùng credit có phủ hết đợt thu và chấm điểm không.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng vốn thực có + kịch bản đã chọn | `docs/funding/nv5_budget_gate.md` |
| Dòng QUYẾT ĐỊNH kịch bản | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng vốn thực có + hạn dùng
- [ ] Một dòng QUYẾT ĐỊNH: kịch bản = ..., điểm cắt = ...
- [ ] Danh sách việc cần sửa theo kịch bản

## Phần con người bắt buộc làm (AI không làm thay)

- Đức chốt kịch bản
- Đức nạp tiền / kích hoạt credit và tự nhập key (không qua AI)

## Công cụ gợi ý

AI chat bất kỳ; bảng tính từ nv1.
