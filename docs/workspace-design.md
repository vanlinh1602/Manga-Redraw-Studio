# Bàn làm việc — thiết kế v1

Thiết kế này là bản phác thảo để review; các luồng ngoài M0 chưa được triển khai. Màu graphite là mặc định; chế độ sáng là tùy chọn. Tên hành động và trạng thái dùng chữ, không chỉ dùng màu.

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

**Trống:** canvas mời mở ảnh hoặc thư mục với hai nút bắt đầu; danh sách và chi tiết chưa có nội dung. **Chỉnh mask:** canvas hiển thị ảnh gốc và lớp mask; công cụ, kích thước cọ, undo/redo và zoom ở thanh trên. Panel phải nhóm theo vùng và mask, làm sạch, xem và xuất. Duyệt mask vẫn là bước cấp quyền ghi; xem chất lượng kết quả là tùy chọn.

**Xem kết quả:** canvas hiển thị kết quả hoặc ảnh gốc theo lựa chọn; cảnh báo overlap và đường nối xuất hiện bằng chữ. Người dùng có thể xem trước khi xuất, không phải thực hiện bước duyệt chất lượng. **Đang xử lý/lỗi:** thanh thông báo ghi trạng thái thực, không ước lượng tiến độ; có nút hủy, lỗi ghi cách xử lý khi biết nguyên nhân.

Các panel có thể kéo đổi chiều rộng hoặc thu gọn, canvas được ưu tiên. Tooltip của hành động chỉ biểu tượng phải nêu tác dụng và phím tắt; thao tác quan trọng có nhãn chữ. Phím tắt undo/redo là Ctrl+Z/Ctrl+Y; pan bằng chuột giữa, kết thúc đa giác bằng chuột phải.

Vị trí dự kiến sau M0: project và danh sách trang ở trái; detector và vùng đề xuất ở phải trước duyệt mask; candidate, FLUX và QC trong panel phải khi có dịch vụ; batch và hàng đợi ở vùng trạng thái dưới. Các mục này hiện được đánh dấu chưa khả dụng, không tạo dữ liệu giả. Bản phác thảo chưa thay thế review thị giác trên Windows hoặc nghiệm thu các gate.



## Trạng thái triển khai

Xem [bàn giao UI ngày 04/12/2026](handoffs/2026-12-04-ui-workspace.md) để biết phạm vi, kiểm tra và các phần chưa hoàn tất. UI_DESIGN.md vẫn là đặc tả tham chiếu; bản hiện tại chưa đạt toàn bộ đặc tả hoặc gate.
