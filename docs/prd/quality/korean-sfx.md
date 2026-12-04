# Corpus và đánh giá chất lượng Korean SFX

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Corpus cần chuẩn bị tại G0

Chủ sản phẩm cung cấp/cho phép sử dụng ít nhất 30 trang và 100 vùng SFX tiếng Hàn, gồm: nền phẳng; gradient; screentone; speed line; tóc/quần áo; mặt/tay; chữ nghiêng/viền/bóng/phát sáng; chữ nhiều màu; chữ sát biên; vùng giao tile. Một vùng có thể thuộc nhiều nhóm. Có thêm ảnh tổng hợp do dự án tự tạo để kiểm pixel, mask một pixel, mask rỗng/đặc, overlap, RGBA và lỗi file.

Chia tập tuning và holdout theo **chương/đầu truyện**, tối thiểu 30 vùng holdout, không chỉ random crop cạnh nhau để tránh rò ngữ cảnh. Cố định sample-id/hash, manual reference mask và nhãn vùng rủi ro trước đánh giá; thiếu corpus hợp lệ thì G2/G3 chất lượng bị blocked, không lấy ảnh không rõ quyền từ web thay thế.

## Detector và đánh giá phục hồi

Detector đo region recall/precision trên SFX Hàn với matching polygon IoU ≥0,5, matching một-một; báo riêng trường hợp chữ cách điệu và nhỏ. Ground truth nhóm chữ phải thống nhất trước chạy. Coverage mask và false positive trên nét vẽ báo riêng; OCR nhận ra chuỗi chữ không bảo đảm mask đủ viền/bóng.

Ngưỡng được chủ sản phẩm chốt trước holdout: recall ≥85%, precision ≥70% trên holdout theo [ADR-0002](../../adr/0002-korean-sfx-quality-thresholds.md); dùng như gợi ý hỗ trợ, không thay duyệt mask. Nếu chưa đạt, detector gắn nhãn experimental, vẫn cho clean thủ công ở M1; chưa được tuyên bố đã đạt phần nhận diện của v1.

Rubric mỗi region sau inpaint, xem 100% và trong ngữ cảnh:

| Điểm | Định nghĩa |
|---|---|
| 0 | Hỏng nghiêm trọng: biến dạng nhân vật/nét chính, sai nội dung rõ, còn chữ nhiều |
| 1 | Có thể nhận ra lỗi: chữ sót, seam, texture hoặc màu/nét đứt; cần sửa đáng kể |
| 2 | Dùng được sau chỉnh tay nhỏ, không sai giải phẫu/nét chính |
| 3 | Có thể chấp nhận để xuất, không cần chỉnh thêm theo người review |

Ngưỡng G2/G3 đã chốt: ≥80% vùng holdout đạt điểm ≥2 với tối đa 4 candidate/vùng; báo riêng điểm candidate đầu và best-of-4, thời gian người sửa, từng backend và từng nhóm khó. Trong đánh giá holdout, mọi candidate điểm 0 phải bị reject và 100% vùng mặt/tay/tóc rủi ro cùng vùng FLUX phải được reviewer đánh giá, kể cả điểm tự động cao. Đây là yêu cầu benchmark, không phải điều kiện duyệt thủ công cho từng lần xuất trong sản phẩm. Khi có hai người review thì lưu bất đồng; nếu chỉ một chủ sản phẩm, ghi rõ reviewer_count=1.

PSNR/SSIM trên ảnh tổng hợp có ground truth chỉ là phụ trợ, không chứng minh phục hồi đúng nét thật ở ảnh bị che. OCR chữ sót là cảnh báo có false negative/positive; RAW LOCK pass không đồng nghĩa chất lượng vẽ pass. Chủ sản phẩm chốt ngưỡng ngày 03/12/2026 trước holdout; thay ngưỡng sau chạy phải lưu cả kết quả ngưỡng cũ. Đánh giá theo ngưỡng này chưa chạy.

## Tài liệu liên quan

- [Acceptance tests và truy vết yêu cầu](acceptance-tests.md)
- [Giấy phép, quyền sử dụng và điều kiện phân phối](../governance/licenses.md)
