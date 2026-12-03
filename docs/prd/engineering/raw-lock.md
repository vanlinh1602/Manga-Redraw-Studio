# RAW LOCK, baseline và quyền ghi pixel

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Tọa độ và baseline

- `source_bytes`: file nguồn được copy vào project, SHA-256 giữ bất biến. Nguồn ngoài project cũng không bị ghi sửa.
- `original`: raster baseline sau decode theo policy v1: RGB hoặc RGBA, `uint8`, H × W × C, kênh theo RGB, alpha thẳng (không premultiply).
- PNG grayscale/palette được mở rộng xác định sang RGB/RGBA, không lượng tử hóa hay chuyển profile màu. JPEG/WEBP so pixel với baseline đã decode, không so byte file nén.
- PNG/JPEG/WEBP không được hỗ trợ về bit-depth/mode, ảnh động hoặc EXIF orientation khác 1 phải bị từ chối rõ lý do ở v1; không tự xoay hay giảm bit-depth. Giữ ICC nếu có trong export, không chuyển màu toàn trang. Kiểm thử riêng RGB/RGBA và grayscale/palette đã mở rộng.
- Lưu canonical baseline lossless và hash sample array để lần mở sau không phụ thuộc codec mới. W/H là raster baseline, không phải kích thước preview. Preview thu nhỏ chỉ để hiển thị.
- Gốc tọa độ `(0,0)` ở góc trên trái; `x` tăng sang phải, `y` tăng xuống dưới. Rectangle dùng `[x0,y0,x1,y1)`; mask phủ pixel nguyên, kích thước `(H,W)`.

## Ba loại mask phải tách riêng

1. `proposal_mask`: gợi ý detector/cọ, có thể grow/blur trước duyệt; chưa có quyền ghi.
2. `approved_mask` ký hiệu `A`: nhị phân ở độ phân giải gốc, PNG L8 chỉ 0 hoặc 255. Người dùng duyệt **sau khi** xem vùng grow/biên. Snapshot gồm revision + hash + thời điểm duyệt.
3. `inference_mask`: mask đưa vào model, có thể rescale/grow/context trong crop. Không có quyền mở rộng `A`.

`blend_alpha` ký hiệu `B` nằm trong `[0,1]`, cùng kích thước vùng ghép, bắt buộc `B=0` ở mọi pixel ngoài `A`. Feather chỉ làm mềm **bên trong** approved mask. Muốn sửa rộng hơn phải tạo revision mask mới và duyệt lại; blur/grow sau duyệt không được âm thầm mở rộng vùng ghi.

## Quy tắc ghép và kiểm chứng

Cho `O=original`, `C=canvas` của các patch đã chọn. Dựng `F=copy(O)`; chỉ gán RGB tại pixel thuộc `A` bằng giá trị làm tròn/clamp xác định của `(1-B)*O + B*C`. Không tính float rồi ghi lại cả ảnh. Nếu có alpha, giữ nguyên alpha gốc **trên toàn ảnh**, kể cả trong mask ở v1.

`A` của trang xuất là hợp các approved mask của những patch đã chọn; không bao gồm mask bị bỏ qua. Không có patch được chọn thì `A` rỗng và `F` bằng `O`. Quy tắc kiểm tra:

```python
# Hợp đồng tham chiếu; chưa phải mã triển khai được kiểm thử.
assert F.shape == O.shape and F.dtype == O.dtype
changed = (F != O).any(axis=2)
outside_changed_pixels = int((changed & ~A).sum())
assert outside_changed_pixels == 0
if O.shape[2] == 4:
    assert (F[..., 3] == O[..., 3]).all()
```

Kiểm tra lần nữa bằng **PNG đã ghi và decode lại**, so với canonical baseline. Hash source bytes không được đổi. Hash PNG output không cần bằng source: container và nén có thể khác. Metadata không phải pixel, nhưng ICC và chính sách metadata phải được ghi trong manifest; không nhúng prompt/path cá nhân vào PNG mặc định.

Backend không được ghi trực tiếp vào original/final/export. Dù backend trả ảnh đã thay mọi pixel trong crop, compositor vẫn chỉ chấp nhận phần trong `A`. Lỗi RAW LOCK là lỗi chặn cứng, không có nút “bỏ qua và xuất”. Người duyệt có thể chấp nhận suy đoán **bên trong** mask; ngoài mask luôn phải nguyên vẹn.

## Tài liệu liên quan

- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
- [Pipeline ảnh dài và crop stitch](crop-stitch.md)
- [Lưu trữ, no overwrite, export và migration](storage-export.md)
- [Acceptance tests và truy vết yêu cầu](../quality/acceptance-tests.md)
