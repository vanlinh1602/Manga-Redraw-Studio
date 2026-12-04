# Pipeline ảnh dài và crop stitch

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Crop/stitch có thể kiểm thử độc lập

1. Lấy bbox từng connected component/vùng người dùng; thêm context theo preset ở **pixel gốc**, clamp vào biên trang. Giữ offset `(x0,y0)` và pad riêng.
2. Nếu cần chia tile, tile có overlap/context xác định. Resize/pad chỉ crop để đáp ứng multiple/giới hạn backend. Mask nhị phân resize nearest-neighbor; alpha nội suy rồi chặn lại bằng `A` gốc. Lưu kích thước trước/sau và quy ước interpolation.
3. Chạy model trên crop kèm inference mask. Không gửi toàn ảnh dài chỉ vì backend không hỗ trợ crop; báo preset không hỗ trợ hoặc chia tile.
4. Bỏ pad, inverse-resize về đúng source crop W/H. Khi nhiều tile, blend overlap trong không gian crop theo thứ tự cố định; merge một patch nguồn cho vùng, seam phải được review.
5. Compositor ghép trong `A`, dùng baseline gốc cho pixel ngoài hợp mask. QC kiểm cả mép ảnh và mép tile.

MVP xử lý từng vùng độc lập; không gộp hai vùng chỉ để tiết kiệm một lần inference. Nếu các mask vùng chồng nhau, preview hiển thị cảnh báo. Candidate mỗi vùng suy luận từ original; ghép theo `(region.order_index, region.id)` tăng dần, patch sau thắng trong phần overlap. Thay thứ tự phải tạo composition revision mới và duyệt lại kết quả. Không ngầm dùng candidate vùng trước làm context của vùng sau. Chế độ iterative context chỉ thêm sau v1 với contract provenance riêng.

Detector xử lý ảnh dài bằng tile overlap và đưa polygon/bbox về tọa độ source; khử trùng lặp theo rule có version. Không downscale toàn trang đến mức chữ nhỏ biến mất rồi tuyên bố đã detect đủ. Tile size/overlap detector được chọn bằng benchmark; mask thủ công luôn hoạt động nếu detector thất bại.

## Tài liệu liên quan

- [RAW LOCK, baseline và quyền ghi pixel](raw-lock.md)
- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
