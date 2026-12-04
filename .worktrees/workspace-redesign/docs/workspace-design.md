# Bàn làm việc — thiết kế v1

Thiết kế này là bản phác thảo để review; các luồng ngoài M0 chưa được triển khai. Màu tối xanh là mặc định, sáng xanh dùng cùng thứ bậc và điều khiển. Tên hành động và trạng thái dùng chữ, không chỉ dùng màu.

```text
Manga Redraw Studio        Bàn làm việc          [Trang] [Công cụ] [Theme]
[Mở ảnh] [Mở thư mục]   [Cọ / Tẩy / Chữ nhật / Đa giác] [Hoàn tác] [Zoom]
┌─ Trang ─────┬────────────── Canvas ──────────────┬─ Vùng & xử lý ─────┐
│ Danh sách   │                                    │ Vùng hiện tại      │
│ trang       │      Ảnh gốc + mask hoặc kết quả  │ Duyệt mask         │
│             │                                    │ Clean / Hủy        │
│             │                                    │ Xem / Duyệt        │
│             │                                    │ Xuất PNG           │
└─────────────┴────────────────────────────────────┴────────────────────┘
Tọa độ ảnh gốc                        Trạng thái tác vụ / thông báo có hành động
```

**Trống:** canvas mời mở ảnh hoặc thư mục; danh sách và chi tiết chưa có nội dung. **Chỉnh mask:** canvas hiển thị ảnh gốc và lớp mask; công cụ, kích thước cọ, undo/redo và zoom ở thanh trên. Vùng hiện tại và thứ tự ở panel phải; duyệt mask tách biệt với duyệt kết quả.

**Review:** canvas hiển thị kết quả hoặc ảnh gốc theo lựa chọn; cảnh báo overlap và đường nối xuất hiện bằng chữ. Người dùng xem rồi duyệt kết quả trang trước khi xuất. **Đang xử lý/lỗi:** thanh thông báo ghi trạng thái thực, không ước lượng tiến độ; có nút hủy, lỗi ghi cách xử lý khi biết nguyên nhân.

Các panel có thể kéo đổi chiều rộng hoặc thu gọn, canvas được ưu tiên. Tooltip của hành động chỉ biểu tượng phải nêu tác dụng và phím tắt; thao tác quan trọng có nhãn chữ. Phím tắt undo/redo là Ctrl+Z/Ctrl+Y; pan bằng chuột giữa, kết thúc đa giác bằng chuột phải.

Vị trí dự kiến sau M0: project và danh sách trang ở trái; detector và vùng đề xuất ở phải trước duyệt mask; candidate, FLUX và QC trong panel phải khi có dịch vụ; batch và hàng đợi ở vùng trạng thái dưới. Các mục này hiện được đánh dấu chưa khả dụng, không tạo dữ liệu giả. Bản phác thảo chưa thay thế review thị giác trên Windows hoặc nghiệm thu các gate.
