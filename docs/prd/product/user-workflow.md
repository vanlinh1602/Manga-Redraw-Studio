# Luồng người dùng, giao diện và chế độ xử lý

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Phiên làm việc chuẩn

1. Mở launcher, xem tình trạng model/driver/dung lượng; thiếu thành phần thì báo chính xác, vẫn cho mở project và chỉnh mask nếu có thể.
2. Tạo project trong thư mục portable; kéo thả ảnh/thư mục/ZIP/CBZ. Hiện thứ tự, tên, kích thước và lỗi từng file trước khi chạy.
3. Detector đề xuất vùng thoại/SFX khi sẵn sàng; người dùng có thể vẽ, thêm hoặc xóa mask trực tiếp trên trang mà không tạo vùng thủ công.
4. Xem mask trang ở 100%/overlay, chọn grow/biên và duyệt snapshot trước inference. Clean M0 chốt mask hiện tại khi người dùng nhấn chạy; Batch không tự duyệt các mask chưa được người dùng chọn.
5. Chọn Clean/LaMa, Redraw/FLUX hoặc Auto khi các backend tương ứng sẵn sàng. Tự xác định nhóm xử lý từ mask đã duyệt theo policy version; hiển thị kế hoạch và tiến độ thật khi khả dụng.
6. Xử lý crop nhóm tuần tự; mỗi nhóm lấy ảnh gốc, không công bố candidate dở dang. Tạo candidate, so trước/sau, thử seed khác khi cần.
7. Người dùng chọn candidate, QC kỹ thuật chạy tự động; QC chữ sót và cảnh báo chi tiết khó được hiển thị khi có. Xem chất lượng là tùy chọn; nên kiểm tra vùng mặt/tay/tóc và FLUX vì có thể xuất hiện sai lệch.
8. Xuất candidate hiện hành đủ điều kiện vào run folder PNG mới, không cần duyệt chất lượng; nhận báo cáo xuất, skipped/failed và trạng thái review thực tế. Đóng và mở lại tiếp tục được khi tính năng project đã sẵn sàng.

## Bố cục yêu cầu

Thanh trái: danh sách trang, thumbnail lazy-load, lọc trạng thái/lỗi. Giữa: canvas pan/zoom, fit width, 100%, trước/sau/đường chia, mask overlay, kiểm tra seam. Thanh phải: mask/crop, backend/preset, candidate, duyệt mask và kết quả QC. Dưới: queue, trạng thái GPU/RAM, thông báo có hành động sửa.

Các thao tác cọ vẽ/xóa, polygon/rectangle, undo/redo, lưu và hủy phải có nhãn tiếng Việt và phím tắt. Thay đổi zoom không làm đổi tọa độ mask. Trạng thái không chỉ biểu đạt bằng màu. Hiển thị kích thước gốc và pixel đang trỏ; không gọi preview đã resize là RAW.

## Các chế độ GPU

| Chế độ | Hành vi |
|---|---|
| Clean | LaMa với checkpoint đã đăng ký; kết quả luôn là candidate |
| Redraw chi tiết | FLUX inpainting thông qua backend ComfyUI local, model/workflow phải đủ dependency và giấy phép |
| Auto | Rule có version: dùng LaMa cho vùng đã duyệt; vùng rủi ro → cần review/đề xuất FLUX. Không tự chạy FLUX khi chưa được chọn rõ trong kế hoạch batch |

Trước khi có benchmark hiệu chỉnh rule, Auto dùng LaMa cho các vùng đã duyệt và báo “chưa phân loại độ khó”; không bịa confidence về chất lượng. Confidence detector và điểm đánh giá chất lượng là hai trường khác nhau.
