# ADR-0002 — Ngưỡng QC Korean SFX trước holdout

- Status: accepted.
- Ngày: 03/12/2026.
- Người quyết định: chủ sản phẩm, xác nhận trong phiên làm việc.
- Liên quan: FR-004, FR-017, NFR-011, AT-027; G0/G2/G3.
- Thay thế / bị thay thế bởi: không có.

## Bối cảnh

Đánh giá cần ngưỡng cố định trước khi xem kết quả holdout. Corpus đã có 39 trang trong 8 thư mục được chủ sản phẩm xác nhận là 8 chương độc lập; chưa có đủ vùng gán nhãn, reference mask hoặc kết quả holdout. Các số dưới đây là tiêu chí chấp nhận, không phải số đo.

## Phương án

Chấp nhận các ngưỡng đã đề xuất trong PRD, hoặc đặt các ngưỡng khác trước đánh giá. Chủ sản phẩm chọn phương án đầu.

## Quyết định

Detector đạt recall ≥85% và precision ≥70% trên holdout theo phương pháp matching trong [rubric](../prd/quality/korean-sfx.md). Phục hồi đạt khi ≥80% vùng holdout có điểm ≥2 với tối đa 4 candidate mỗi vùng; báo riêng candidate đầu và best-of-4. Điểm 0 phải reject; vùng mặt/tay/tóc rủi ro và mọi vùng FLUX phải được người dùng duyệt.

Các ngưỡng áp dụng cho đánh giá holdout theo rubric, không thay RAW LOCK, license hoặc các điều kiện gate khác. Thay đổi ngưỡng sau chạy phải lưu kết quả theo cả ngưỡng cũ và mới cùng quyết định có thẩm quyền.

## Ảnh hưởng và bằng chứng

Không thay schema, runtime hay model; không có migration. Cần khóa tập theo chương, tối thiểu 30 vùng holdout, nhãn/reference mask và reviewer trước đánh giá. Chất lượng detector và redraw: **not_run**. Preset/backend vẫn chưa chốt và cần ADR riêng sau spike thật.
