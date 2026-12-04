# Pipeline ảnh dài và crop stitch

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Crop/stitch có thể kiểm thử độc lập

1. Phân nhóm các thành phần connected 8-neighbor của approved mask trang theo policy version; bbox từng nhóm ở tọa độ gốc, thêm context theo preset, clamp vào biên trang. Giữ offset `(x0,y0)` và pad riêng. Policy 1 dùng khoảng trống Chebyshev ≤16 px, nối bắc cầu, thứ tự bbox `(y0,x0,y1,x1)`; các bbox có thể chồng nhưng mask con không chồng và hợp mask đúng approved mask. Xem [ADR-0007](../../adr/0007-automatic-mask-grouping.md).
2. Nếu cần chia tile, tile có overlap/context xác định. Resize/pad chỉ crop để đáp ứng multiple/giới hạn backend. Mask nhị phân resize nearest-neighbor; alpha nội suy rồi chặn lại bằng `A` gốc. Lưu kích thước trước/sau và quy ước interpolation.
3. Chạy model trên crop kèm inference mask. Không gửi toàn ảnh dài chỉ vì backend không hỗ trợ crop; báo preset không hỗ trợ hoặc chia tile.
4. Bỏ pad, inverse-resize về đúng source crop W/H. Khi nhiều tile, blend overlap trong không gian crop theo thứ tự cố định; merge một patch nguồn cho vùng và cảnh báo seam để người dùng có thể kiểm tra.
5. Compositor ghép trong `A`, dùng baseline gốc cho pixel ngoài hợp mask. QC kiểm cả mép ảnh và mép tile.

Luồng mask trang mới nhóm các mark gần nhau theo policy để tạo crop; đây là phân hoạch nội bộ của cùng snapshot mask, không tự gộp các region độc lập lịch sử. Mỗi nhóm suy luận từ original, không ngầm dùng candidate trước làm context nhóm sau. Với project nhiều region lịch sử, các mask vùng chồng nhau và thứ tự `(region.order_index, region.id)` giữ semantics cũ: patch sau thắng, thay thứ tự vô hiệu hóa composition/QC trước đó. Composition hiện hành phải được kiểm tra kỹ thuật lại trước xuất, không yêu cầu duyệt chất lượng thủ công. Chế độ iterative context chỉ thêm sau v1 với contract provenance riêng.

Detector xử lý ảnh dài bằng tile overlap và đưa polygon/bbox về tọa độ source; khử trùng lặp theo rule có version. Không downscale toàn trang đến mức chữ nhỏ biến mất rồi tuyên bố đã detect đủ. Tile size/overlap detector được chọn bằng benchmark; mask thủ công luôn hoạt động nếu detector thất bại.

## Tài liệu liên quan

- [RAW LOCK, baseline và quyền ghi pixel](raw-lock.md)
- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
