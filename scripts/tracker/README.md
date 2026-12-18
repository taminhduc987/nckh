# Đồng bộ Bảng việc NCKH với GitHub

`gh_sync.py` đọc repo này bằng `gh api` (cây file nhánh `main`, PR đang mở, commit cuối) và sinh danh sách thao tác ghi cho collection `docs` + `meta/ghsync` của artifact "Bảng việc NCKH". Một scheduled task chạy hằng ngày trong phiên Claude có quyền repo và quyền ghi DB của artifact.

- Chỉ ghi tên file, link, ngày và mã commit. Không đọc nội dung file, không ghi tên hay email tác giả commit.
- File được liệt kê: `docs/**`, `analysis/results/**`, `analysis/reports/**`, `sim/results/**`, `results/**`, `paper/**`, và các file `.md` trong `analysis/`, `sim/`.
- Mục nhập tay trên trang có trường `ghPath` (hoặc `ghPR`) thì được cập nhật link và trạng thái; mục do máy tạo có `source: "github"` và bị xóa khi file không còn trên `main`. `ghPath` trỏ tới thư mục thì chỉ ghi link + commit cuối, không đổi trạng thái.
- Không có dữ liệu người tham gia trong repo, và script không được trỏ vào dữ liệu đó.

## Sinh brief nhiệm vụ vào repo

`gen_repo_tasks.py` sinh `docs/CONTEXT.md` (bối cảnh đề tài) và `docs/tasks/<mã>.md` (mỗi nhiệm vụ: mục tiêu, đầu vào, brief, kết quả đầu ra, tiêu chí nghiệm thu, phần con người) từ dữ liệu Bảng việc. Nhờ đó giao việc cho AI nào đọc được repo chỉ cần một câu: "Đọc `docs/CONTEXT.md` và `docs/tasks/<MÃ>.md` rồi làm đúng nhiệm vụ trong đó." Nội dung gốc nằm trên Bảng việc: sửa ở đó rồi sinh lại, không sửa tay các file sinh ra.

## Nhật ký (activity)
Mọi lần ghi thẳng vào dữ liệu Bảng việc (Claude dùng db_write, bản đồng bộ GitHub, script) phải ghi kèm một document `activity/<id>` với
`{at, member, actor, task, text}`: `actor` là ai/cái gì ghi (ví dụ "Claude", "Đồng bộ GitHub (tự động)"), `member` là người yêu cầu (ví dụ "duc") hoặc rỗng.
Trang hiển thị "actor (theo yêu cầu của member)". `gh_sync.py` tự thêm một dòng nhật ký khi có thay đổi.

## Lịch tự động (Đức duyệt 16/12/2026)
- **Hằng ngày 6:15 (giờ VN)**, "Đồng bộ hằng ngày Bảng việc": `gh_sync.py` (tab Tài liệu) rồi `sync_state.py` (kết quả có FILE thật -> "Đã có", thư mục tồn tại thì không tính; việc đủ kết quả -> "Chờ người duyệt", KHÔNG BAO GIỜ "Xong"). Chỉ ghi vào Bảng việc, không đụng repo.
- **Thứ Hai 7:00**, "Cập nhật repo hằng tuần": sinh lại `docs/tasks/*`, `docs/CONTEXT.md`, `docs/STATUS.md`, nháp dòng cho `docs/decision_log.md` và mục 6, 7 của CLAUDE.md, gom vào MỘT PR cố định (nhánh `claude/auto-weekly`). Người duyệt và merge, không tự merge.
- Bản tin 6:41 giữ nguyên. Công tắc dừng: ghi `meta/automation = {paused: true}` trên Bảng việc.
- `seed_from_db.py`: kéo tasks từ DB ra `seed.json` để `gen_repo_tasks.py` sinh file (DB là nguồn chính).
