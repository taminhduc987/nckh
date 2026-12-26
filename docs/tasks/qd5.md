<!-- Sinh tự động từ Bảng việc NCKH ngày 2026-12-21. Đừng sửa tay file này: sửa trên Bảng việc (https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz) rồi sinh lại bằng scripts/tracker/gen_repo_tasks.py. -->

# QD5: Thống nhất ranh giới sim/ (Hưng) và analysis/run_sim.py (Cường)
- **Người phụ trách:** Đức
- **Hạng mục:** Quyết định nền
- **Trạng thái, hạn dự kiến:** xem trên [Bảng việc](https://claude.ai/artifact/SKmyRvw4C5irYkdLPcv3kz)

> Đọc `docs/CONTEXT.md` trước. Làm đúng phạm vi dưới đây, xong thì báo lại theo mục "Kết quả đầu ra" và "Tiêu chí nghiệm thu".

## Việc này là gì

Phân rõ ai giữ phần 'người dùng mô phỏng': Hưng hay Cường, tránh hai người làm trùng.

PR #2 của Cường đã có sẵn hướng dẫn cho người dùng mô phỏng (có dấu/không dấu), trong khi việc này được giao cho Hưng. Làm trùng là phí công, và tệ hơn là có hai phiên bản khác nhau, không biết dùng cái nào khi chạy thí nghiệm.

## Mục tiêu

Tránh hai người cùng viết hướng dẫn user simulator và runner sim.

## Đầu vào

PR #2 (analysis/) đã có run_sim.py + prompts/user_instructions_co_dau.md, khong_dau.md; CLAUDE.md giao sim/ cho Hưng.

## Nhiệm vụ (brief)

Bối cảnh đề tài: khối BỐI CẢNH ĐỀ TÀI kèm theo, hoặc file docs/CONTEXT.md trong repo github.com/taminhduc987/nckh. Nếu đọc được repo thì đọc thêm CLAUDE.md ở gốc repo (tài liệu bối cảnh chung, đọc như README).
Phạm vi được sửa: không sửa code. Nếu bạn làm trực tiếp trên repo: làm trên branch riêng và mở PR, không push thẳng main (push main = web tự deploy lại). Nếu bạn không truy cập được repo: trả kết quả thành file hoặc đoạn văn hoàn chỉnh để tôi tự đưa lên.
Không dùng người tham gia thật hay API key thật khi trưởng nhóm (Đức) chưa duyệt. Không hỏi và không nhận API key, mật khẩu, dữ liệu cá nhân.
Trình bày lập luận và giả định trước kết quả, ghi rõ chỗ nào chưa chắc. Nếu có điều cần chốt, kết thúc bằng một dòng 'QUYẾT ĐỊNH đề xuất: ...' để người duyệt chép vào decision_log.

Nhiệm vụ: đọc PR #2 và CLAUDE.md, liệt kê phần trùng giữa analysis/run_sim.py + analysis/prompts/ với việc (b) user simulator tiếng Việt và sim/. Đề xuất ranh giới: ai sở hữu prompt simulator, ai sở hữu runner, định dạng output trung gian (run_manifest.json) mà analysis/ đọc. Viết thành mục ngắn để thêm vào CLAUDE.md phần 2b.

## Kết quả đầu ra

| Đầu ra cần có | Lưu ở đâu (đề xuất) |
| --- | --- |
| Bảng ai sở hữu file nào (sim/ vs analysis/) | `CLAUDE.md` |
| Dòng QUYẾT ĐỊNH | `docs/decision_log.md` |

## Tiêu chí nghiệm thu

- [ ] Bảng 'ai sở hữu file nào' không chồng lấn
- [ ] Đoạn bổ sung CLAUDE.md 2b

## Phần con người bắt buộc làm (AI không làm thay)

- Đức, Cường, Hưng thống nhất

## Công cụ gợi ý

AI lập trình đọc được repo để so PR #2 với sim/ + họp nhanh 3 người.
