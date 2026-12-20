<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# NV1: Bảng chi phí 3 kịch bản + điểm cắt
- **Người phụ trách:** Đức
- **Hạng mục:** Nguồn vốn
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Tính xem đề tài cần bao nhiêu tiền ở 3 mức: tối thiểu, chuẩn, đầy đủ, và nếu thiếu thì bỏ bớt cái gì.

Không thể xin tiền khi chưa biết cần bao nhiêu. Phần lớn tiền là thù lao người tham gia (chỉ trả được bằng tiền mặt); tiền API thì có thể xin credit. Biết 'điểm cắt' trước giúp không phải quyết vội khi thiếu tiền.

## Mục tiêu

Biết chính xác cần bao nhiêu tiền cho từng mức (tối thiểu / chuẩn / đầy đủ) và cắt gì nếu thiếu, làm nền cho mọi hồ sơ xin vốn.

## Đầu vào

Ngân sách ước tính 15,7 triệu đồng (đề cương mục Ngân sách); giá agent model trong PR #8; ước tính 1 phiên agent gpt-4.1-mini khoảng $0.065 (PR #3); thù lao khoảng 98 người là khoản lớn nhất; app/pilot.py và score_runs.py in ước tính chi phí khi chạy không --yes. Giá user sim Qwen3-Instruct-2507 và tự host: docs/decisions/user_sim_qwen_route.md (PR #12).

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: docs/funding/. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: lập bảng chi phí theo 3 kịch bản. Tối thiểu: 40 người mỗi nhóm kiểu gõ, RQ1 với 3 họ model user (giữ Qwen3-235B-A22B-Instruct-2507; phần Qwen qua DeepInfra khoảng 0,5–2,5 USD, dòng dự phòng tự host vLLM khoảng 100–150 USD/đợt chỉ chi nếu không còn API). Chuẩn: như đề cương. Đầy đủ: thêm trục phương ngữ và RQ6. Mỗi dòng: hạng mục (thù lao, API agent, API sim, judge, host), số lượng, đơn giá có nguồn + ngày tra, tỉ giá dùng, thành tiền, dự phòng 20%. Ghi rõ khoản nào tín dụng API trả được, khoản nào chỉ tiền mặt trả được (thù lao). Liệt kê 'điểm cắt' theo thứ tự ưu tiên, và mỗi điểm cắt làm yếu claim nào của paper.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng chi phí 3 kịch bản + điểm cắt | `docs/funding/nv1_budget_scenarios.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng 3 kịch bản có nguồn giá + ngày tra
- [ ] Tách khoản trả bằng credit với khoản cần tiền mặt
- [ ] Danh sách điểm cắt kèm claim bị ảnh hưởng

## Phần con người bắt buộc làm (AI không làm thay)

- Đức duyệt kịch bản và điểm cắt

## Công cụ gợi ý

AI chat bất kỳ có tra web để kiểm giá (ghi nguồn); bảng tính Google Sheets/Excel. Muốn ước tính chi phí từ code thì dùng AI lập trình đọc được repo (Claude Code, Copilot, Cursor, Codex...) chạy app/pilot.py không --yes.
