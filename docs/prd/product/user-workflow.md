# Luồng người dùng, giao diện và chế độ xử lý

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Phiên làm việc chuẩn

1. Mở launcher, xem tình trạng model/driver/dung lượng; thiếu thành phần thì báo chính xác, vẫn cho mở project và chỉnh mask nếu có thể.
2. Tạo project trong thư mục portable; kéo thả ảnh/thư mục/ZIP/CBZ. Hiện thứ tự, tên, kích thước và lỗi từng file trước khi chạy.
3. Detector đề xuất vùng thoại/SFX; người dùng thêm vùng bị sót và xóa vùng nhận nhầm nét vẽ. Có thể bỏ detector và vẽ mask ngay.
4. Xem mask ở 100%/overlay, chọn grow/biên, duyệt từng vùng hoặc duyệt rõ danh sách vùng đang chọn. Không có “duyệt tất cả” ngầm từ việc bấm Batch.
5. Chọn Clean nhanh/OpenCV, Clean/LaMa, Redraw/FLUX hoặc Auto. Xem kế hoạch vùng nào dùng backend nào trước khi chạy.
6. Xử lý crop; hiển thị tiến độ thật theo trang/vùng/bước nếu backend có. Tạo candidate, so trước/sau, thử seed khác khi cần.
7. Người dùng chọn candidate, QC kỹ thuật chạy tự động, QC chữ sót và cảnh báo chi tiết khó dẫn đến danh sách cần duyệt. Vùng mặt/tay/tóc quan trọng phải review thủ công.
8. Duyệt kết quả của trang, xuất PNG vào run folder mới; nhận báo cáo accepted/skipped/failed/needs_review. Đóng và mở lại tiếp tục được.

## Bố cục yêu cầu

Thanh trái: danh sách trang, thumbnail lazy-load, lọc trạng thái/lỗi. Giữa: canvas pan/zoom, fit width, 100%, trước/sau/đường chia, mask overlay, kiểm tra seam. Thanh phải: mask/crop, backend/preset, candidate, nút duyệt và kết quả QC. Dưới: queue, trạng thái GPU/RAM, thông báo có hành động sửa.

Các thao tác cọ vẽ/xóa, polygon/rectangle, undo/redo, lưu và hủy phải có nhãn tiếng Việt và phím tắt. Thay đổi zoom không làm đổi tọa độ mask. Trạng thái không chỉ biểu đạt bằng màu. Hiển thị kích thước gốc và pixel đang trỏ; không gọi preview đã resize là RAW.

## Bốn chế độ

| Chế độ | Hành vi |
|---|---|
| Clean nhanh | OpenCV Telea hoặc Navier–Stokes, chọn preset đã kiểm thử; dùng vùng đơn giản, không hứa phục hồi nét phức tạp |
| Clean | LaMa với checkpoint đã đăng ký; kết quả luôn là candidate |
| Redraw chi tiết | FLUX inpainting thông qua backend ComfyUI local, model/workflow phải đủ dependency và giấy phép |
| Auto | Rule đơn giản, có version: vùng nền đơn giản theo ngưỡng đã hiệu chỉnh → OpenCV, còn lại → LaMa; vùng rủi ro → cần review/đề xuất FLUX. Không tự chạy FLUX khi chưa được chọn rõ trong kế hoạch batch |

Trước khi có benchmark hiệu chỉnh rule, Auto dùng LaMa cho các vùng đã duyệt và báo “chưa phân loại độ khó”; không bịa confidence về chất lượng. Confidence detector và điểm đánh giá chất lượng là hai trường khác nhau.
