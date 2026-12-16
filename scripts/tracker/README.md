# Đồng bộ Bảng việc NCKH với GitHub

`gh_sync.py` đọc repo này bằng `gh api` (cây file nhánh `main`, PR đang mở, commit cuối) và sinh danh sách thao tác ghi cho collection `docs` + `meta/ghsync` của artifact "Bảng việc NCKH". Một scheduled task chạy hằng ngày trong phiên Claude có quyền repo và quyền ghi DB của artifact.

- Chỉ ghi tên file, link, ngày và mã commit. Không đọc nội dung file, không ghi tên hay email tác giả commit.
- File được liệt kê: `docs/**`, `analysis/results/**`, `analysis/reports/**`, `sim/results/**`, `results/**`, `paper/**`, và các file `.md` trong `analysis/`, `sim/`.
- Mục nhập tay trên trang có trường `ghPath` (hoặc `ghPR`) thì được cập nhật link và trạng thái; mục do máy tạo có `source: "github"` và bị xóa khi file không còn trên `main`.
- Không có dữ liệu người tham gia trong repo, và script không được trỏ vào dữ liệu đó.

## Sinh brief nhiệm vụ vào repo

`gen_repo_tasks.py` sinh `docs/CONTEXT.md` (bối cảnh đề tài) và `docs/tasks/<mã>.md` (mỗi nhiệm vụ: mục tiêu, đầu vào, brief, kết quả đầu ra, tiêu chí nghiệm thu, phần con người) từ dữ liệu Bảng việc. Nhờ đó giao việc cho AI nào đọc được repo chỉ cần một câu: "Đọc `docs/CONTEXT.md` và `docs/tasks/<MÃ>.md` rồi làm đúng nhiệm vụ trong đó." Nội dung gốc nằm trên Bảng việc: sửa ở đó rồi sinh lại, không sửa tay các file sinh ra.
