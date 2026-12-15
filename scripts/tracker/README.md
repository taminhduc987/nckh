# Đồng bộ Bảng việc NCKH với GitHub

`gh_sync.py` đọc repo này bằng `gh api` (cây file nhánh `main`, PR đang mở, commit cuối) và sinh danh sách thao tác ghi cho collection `docs` + `meta/ghsync` của artifact "Bảng việc NCKH". Một scheduled task chạy hằng ngày trong phiên Claude có quyền repo và quyền ghi DB của artifact.

- Chỉ ghi tên file, link, ngày và mã commit. Không đọc nội dung file, không ghi tên hay email tác giả commit.
- File được liệt kê: `docs/**`, `analysis/results/**`, `analysis/reports/**`, `sim/results/**`, `results/**`, `paper/**`, và các file `.md` trong `analysis/`, `sim/`.
- Mục nhập tay trên trang có trường `ghPath` (hoặc `ghPR`) thì được cập nhật link và trạng thái; mục do máy tạo có `source: "github"` và bị xóa khi file không còn trên `main`.
- Không có dữ liệu người tham gia trong repo, và script không được trỏ vào dữ liệu đó.
