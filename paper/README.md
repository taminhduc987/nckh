# paper/ — khung bài báo (PP2, phụ trách: Trang)

Khung paper tiếng Anh theo khuôn ACL, dựng sẵn để mỗi việc trên Bảng việc biết mình đổ số liệu vào mục nào.
Chưa có kết quả nào: mọi số liệu là `\todo{}` (chữ đỏ trong PDF). Bỏ hết `\todo` trước khi nộp.

## Biên dịch

```bash
sudo apt-get install texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended texlive-lang-other  # một lần
./paper/build.sh        # ra paper/main.pdf (không commit PDF)
```
Overleaf: tải cả thư mục `paper/` lên (hoặc import repo), compiler pdfLaTeX, file chính `main.tex`.
Đã kiểm 2026-12-16: biên dịch sạch (pdflatex + bibtex, không còn citation undefined), tiếng Việt trong ví dụ hiển thị đúng nhờ `\vi{...}` (font T5/vntex).

- `acl.sty`, `acl_natbib.bst`: chép **nguyên văn** từ [acl-org/acl-style-files](https://github.com/acl-org/acl-style-files) commit `d5adc823ff0f80f98c80405ca0ab66c68e684409` (29/06/2026). ACL cấm sửa file style.
- `inconsolata` là tùy chọn (nằm trong texlive-fonts-extra rất nặng); không có thì `main.tex` tự bỏ qua.
- `custom.bib`: chỉ chứa bài đã mở trang chính thức để kiểm metadata (ACL Anthology / arXiv / PMLR). Thêm bài mới phải mở trang gốc, ghi `url`.

## Mục nào lấy số liệu từ việc nào

| Mục | File | Việc cung cấp |
| --- | --- | --- |
| Abstract, Introduction, Conclusion | `sections/abstract.tex`, `introduction.tex`, `conclusion.tex` | PP3 (viết cuối), số từ PT2 |
| Related Work | `sections/related.tex` | PP1 (bảng related work đã kiểm) |
| Setup: task, agent, judge, điều kiện gõ, simulator | `sections/setup.tex` | QD1, QD2, QD3, QD4, WEB2, WEB4, PL0, SIM1, SIM2, SIM2Q |
| Data collection | `sections/data.tex` | WEB1, WEB5, WEB6, DD1, DD2, DD3, DD4, PL2, TD1, TD2 |
| Results | `sections/results.tex` | PT1 (pre-registration), PT2, PT3, TD3 |
| Analysis (exploratory, RQ6) | `sections/analysis.tex` | PT2, SIM3, PL3 |
| Limitations (bắt buộc, không tính trang) | `sections/limitations.tex` | PP3; ý đã liệt kê sẵn |
| Ethics Statement | `sections/ethics.tex` | DD1, DD2, DD3, TD2 |
| Appendix (tái lập) | `sections/appendix.tex` | mọi việc chạy model; `docs/data_contract.md` |

## Hạn nộp ARR / EMNLP 2027 (tra 2026-12-16)

**Kết luận: EMNLP 2027 CHƯA công bố hạn nộp.** Không có trang chính thức nào cho EMNLP 2027 tại ngày tra.

| Nguồn chính thức | Nội dung | Tra ngày |
| --- | --- | --- |
| [aclrollingreview.org/dates](https://aclrollingreview.org/dates) | Các kỳ ARR đã công bố: 03/08/2026 → EACL 2027; 12/10/2026 → NAACL 2027, COLING 2027; **04/01/2027 → ACL 2027** (commitment 15/03/2027). Không có kỳ nào gắn EMNLP 2027. Kỳ 25/05/2026 gắn EMNLP 2026 (commitment 02/08/2026). | 2026-12-16 (bản lưu của trang ngày 15/12) |
| [2027.aclweb.org](https://2027.aclweb.org/) | ACL 2027: Kyoto, 17–22/08/2027, hạn ARR 04/01/2027 AoE. | 2026-12-16 |
| [ACL Anthology, Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.502/) | EMNLP 2026 tổ chức tại Budapest, 10/2026. | 2026-12-16 |

- **Suy luận (chưa phải sự thật):** EMNLP 2026 nhận bài qua kỳ ARR cuối tháng 5/2026, nên EMNLP 2027 nhiều khả năng dùng một kỳ ARR khoảng cuối tháng 5/2027. Mốc `PLAN.deadline = 2027-05-24` trên Bảng việc vẫn là ước tính. [Suy đoán]
- **ACL 2027 (04/01/2027) không khả thi:** khi đó chưa có dữ liệu người thật (TD1 sau cổng vốn nv5). [Chắc chắn theo lịch dự kiến trên Bảng việc]
- **Việc lặp lại:** tra lại `aclrollingreview.org/dates` và trang EMNLP 2027 khi được công bố (thường đầu năm); cập nhật bảng này + `PLAN.deadline` trên Bảng việc + dòng decision_log.

## Còn chờ người

- ~~Đức chốt nơi viết~~ **Đã chốt 2026-12-16: viết trong repo `paper/`** (nguồn sự thật duy nhất, sửa qua branch + PR như code). Lý do: thành viên giao việc cho AI (Claude Code, Copilot…) sửa thẳng file `.tex`; có lịch sử và review; số liệu sinh từ `analysis/` nằm cùng repo nên tái lập được. Overleaf chỉ dùng như **bản sao chỉ đọc** (tải zip `paper/` lên khi cần xem PDF hoặc gửi GVHD đọc/bình luận); góp ý trên Overleaf phải chép về repo qua PR, không sửa song song hai nơi. Xem lại khi gần nộp nếu cả nhóm cần sửa cùng lúc.
- **Trang** đọc khung, sửa tiêu đề làm việc và danh sách đóng góp nếu cần.
