# ADR-0007 — Tự xác định nhóm xử lý từ mask trang

- Trạng thái: quyết định UX theo yêu cầu chủ sản phẩm, 04/12/2026; policy nhóm 1 là mặc định thử nghiệm, chưa được xác minh chất lượng trên corpus hay GPU thật.
- Phạm vi: FR-005/006/008/010/011/015/019/024; NFR-001/002/005/007/010/013; AT-005/006/010–012/016/022/023/026/032.
- Làm rõ [ADR-0004](0004-lama-tile-plan.md), [ADR-0005](0005-multi-region-page-review.md) và [ADR-0006](0006-optional-result-review.md); các bất biến ghép, stale, no-overwrite và duyệt mask vẫn giữ nguyên.

## Bối cảnh và lựa chọn

Một ký tự SFX có thể cần nhiều nét cọ, còn các mark ở xa nhau không nên tạo một crop bao cả trang dài. Danh sách vùng bắt người dùng tạo và chọn nhóm thủ công làm luồng chỉnh sửa phức tạp. Giữ nguyên thao tác thủ công và xem mỗi nét là một vùng đều không phù hợp với ý định người dùng. Chọn một mask trang để người dùng chỉnh, rồi tự xác định các nhóm xử lý từ snapshot mask đã duyệt.

## Quyết định thử nghiệm

- Quyết định một attempt cho toàn bộ trang đã được thay thế bởi [ADR-0008](0008-selective-mark-clean.md); policy grouping vẫn áp dụng. Tạo thành phần liên thông 8-neighbor trong mask nhị phân ở tọa độ gốc; policy grouping version 1 nối hai thành phần khi khoảng trống Chebyshev giữa pixel không quá **16 px** (tương đương d∞ ≤ 17), bao gồm nối bắc cầu. Có thể xác định bằng giãn vuông bán kính 8 và liên thông 8-neighbor. Sắp xếp nhóm ổn định theo bbox `(y0,x0,y1,x1)`; bbox có thể chồng nhưng mask con không chồng. Đây là mặc định có thể cần hiệu chỉnh dựa trên dữ liệu chất lượng, không phải tuyên bố benchmark.
- Phép nhóm chỉ xác định pixel nào cùng nhóm, không dilate hoặc thêm pixel vào quyền ghi: mỗi mask con chỉ chứa pixel mask gốc, các nhóm rời nhau và hợp mask con bằng chính approved mask. Một nét cọ không mặc nhiên là một vùng độc lập. Context 32 px quanh bbox nhóm chỉ dùng để inference.
- Các nhóm chạy tuần tự trên cùng GPU lease, lấy ảnh RAW gốc cho từng nhóm. Tile plan v1 có thể được dùng bên trong một nhóm lớn. Kết quả được hợp thành patch gắn attempt; chỉ ingest/công bố candidate nếu mọi nhóm thành công và snapshot vẫn hợp lệ. Lỗi/hủy/timeout hoặc mask thay đổi phải chặn xuất candidate dở dang và cách ly kết quả muộn.
- Giao diện chuẩn không yêu cầu tạo, chọn, đổi thứ tự hay ẩn vùng thủ công. Các thao tác mask, xem/so sánh và RAW LOCK vẫn hoạt động; không giả định đã đánh giá chất lượng.

## Tương thích và bằng chứng

LaMa preset v2 pin policy grouping 1 và gap 16; fingerprint/request và provenance ghi rõ policy, các nhóm/crop/hash cùng model/device/tile thực tế. Request/preset v1 vẫn được nhận theo semantics cũ; không tự gán metadata grouping mới cho kết quả cũ. Manifest M0 v3 và schema store hiện tại được giữ; không xóa, tự gộp hay ghi đè các region/candidate thuộc project cũ. UI mở lại project cũ nhiều region chưa có contract chuyển đổi tự động; xử lý an toàn và báo rõ thay vì âm thầm bỏ dữ liệu.

Kiểm thử bắt buộc: mask rỗng/1px/liền/xa/lỗ/biên, ngưỡng 16 px và nối bắc cầu; union chính xác, deterministic; nhiều nhóm chạy từ RAW, thứ tự cố định, một nhóm lỗi/hủy/stale không xuất một phần; RGB/RGBA, alpha, pixel ngoài mask sau PNG, source/output không đổi; tương thích request v1 và dữ liệu project cũ. Unit/integration CPU/mock không chứng minh chất lượng hay GPU. Windows/GPU thật, corpus, DPI và G0/G1: **not_run/chưa được xác nhận** cho đến khi có bằng chứng riêng.
