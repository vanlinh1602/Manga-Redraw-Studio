# Tổng quan sản phẩm và tiêu chuẩn thành công

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

Người clean/redraw Manga, Manhwa và Manhua cần xóa chữ thoại, đặc biệt SFX tiếng Hàn cách điệu đè lên tóc, mặt, trang phục, nét tốc độ và nền phức tạp. Công cụ tái sinh cả ảnh thường làm đổi màu, lệch kích thước hoặc phá chi tiết ngoài vùng cần sửa. Thao tác gửi từng ảnh qua dịch vụ online cũng khó kiểm soát riêng tư và hàng loạt.

Manga Redraw Studio là bàn làm việc desktop tiếng Việt để phát hiện chữ, duyệt mask, phục hồi từng vùng nhỏ bằng nhiều backend, kiểm tra và ghép lại ảnh gốc. Phần người dùng đã duyệt quyết định quyền ghi pixel; backend AI chỉ đề xuất nội dung.

Thành công v1 khi người dùng xử lý được một chương truyện từ nhập đến PNG qua giao diện, có thể sửa mask và thử lại vùng khó, đóng/mở tiếp dự án, không mất ảnh gốc, không thay đổi pixel ngoài vùng cho phép, và chạy offline sau khi chuẩn bị đủ runtime/model. Không yêu cầu AI luôn dựng đúng nét tác giả bị chữ che hoàn toàn: đó là nội dung suy đoán, phải được người dùng đánh giá.

## Chỉ số thành công và bằng chứng

| Chỉ số | Ngưỡng / quy tắc nghiệm thu | Trạng thái ban đầu |
|---|---|---|
| Pixel thay đổi ngoài mask | **0** trên mọi trang xuất chính thức; sai 1 pixel là lỗi chặn xuất | Bắt buộc, chưa chạy test sản phẩm |
| Kích thước PNG | Bằng W × H của baseline, không thêm viền/crop toàn trang | Bắt buộc, chưa kiểm thử |
| An toàn dữ liệu | 0 ghi đè source; 0 ghi đè output cũ; lỗi không làm mất bản hợp lệ trước đó | Bắt buộc, chưa kiểm thử |
| Hoạt động local | Không request ngoài loopback trong phiên offline có đủ model | Bắt buộc, chưa kiểm thử |
| Chất lượng redraw | Theo rubric và bộ holdout tại [đánh giá Korean SFX](../quality/korean-sfx.md); ngưỡng G2 phải chốt trước chạy đánh giá | Chưa có số liệu |
| Hiệu năng và độ ổn định | Theo PERF-01…PERF-07 tại [kế hoạch benchmark](../quality/performance.md) | Mục tiêu chưa benchmark |
