# Yêu cầu chức năng

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

Mỗi ID dưới đây có test tại [acceptance tests](../quality/acceptance-tests.md). “V1” gồm tất cả M0/M1. Mức P0 là chặn bản phát hành thuộc mốc đó; P1 vẫn phải xong trước v1 trừ khi ghi sau v1.

| ID | Mốc / ưu tiên | Yêu cầu và điều kiện hoàn thành | Test |
|---|---|---|---|
| FR-001 | M0/P0 | Import file/thư mục PNG, JPG/JPEG, WEBP tĩnh; xác thực decode, mode, W/H; lỗi từng file không làm mất phần hợp lệ | AT-001, AT-002 |
| FR-002 | V1/P1 | Import ZIP/CBZ an toàn; natural sort theo path tương đối, tie-break ổn định; không đọc file thực thi hay liên kết | AT-003 |
| FR-003 | M0/P0 | Tạo project tự chứa, copy source không sửa đổi; lưu baseline, hash, kích thước, thứ tự và nguồn gốc import | AT-001, AT-020 |
| FR-004 | M1/P0 | Detector adapter đề xuất bbox/polygon/mask và confidence nếu có; ưu tiên SFX Hàn; không tự duyệt | AT-004, AT-027 |
| FR-005 | M0/P0 | Editor brush/eraser, rectangle/polygon, zoom/pan, grow và undo/redo; tọa độ ảnh gốc. Tự xác định mark từ một mask trang theo policy có version, cho chọn một/nhiều mark để Clean và xem so sánh riêng; giữ kết quả hợp lệ của mark không đổi | AT-005, AT-010, AT-012, AT-022 |
| FR-006 | M0/P0 | Duyệt mask có revision/hash; sửa mask làm mất approval và vô hiệu hóa candidate/QC phụ thuộc | AT-006, AT-022 |
| FR-007 | Hoãn sau v1 | OpenCV adapter chạy crop ở CPU, thống nhất mask polarity, trả patch đúng contract; giữ ID và định nghĩa lịch sử | AT-007 (hoãn) |
| FR-008 | M0/P0 | LaMa adapter load đúng checkpoint/hash, chạy NVIDIA GPU, không phụ thuộc UI; thiếu model/GPU báo có cách khắc phục, không fallback CPU ngầm | AT-008, AT-018, AT-032 |
| FR-009 | V1/P0 | FLUX qua ComfyUI adapter có health, submit, progress, result, cancel; workflow/version kiểm soát, không cần dùng UI ComfyUI | AT-009, AT-019 |
| FR-010 | M0/P0 | Crop/context/pad/rescale và inverse mapping chính xác; không resize/crop toàn trang output | AT-010, AT-012 |
| FR-011 | M0/P0 | Compositor duy nhất thực thi RAW LOCK theo [đặc tả RAW LOCK](../engineering/raw-lock.md); overlap và thứ tự patch xác định | AT-011, AT-012 |
| FR-012 | V1/P1 | Cho 1–4 candidate/vùng, seed và tham số riêng; chọn một hoặc bỏ tất cả; không ghi candidate thành final tự động | AT-013 |
| FR-013 | M1/P1 | Các chế độ GPU tại [các chế độ xử lý](../product/user-workflow.md), Auto có rule version, kế hoạch backend có thể sửa trước khi chạy | AT-014 |
| FR-014 | V1/P0 | Batch chỉ chạy vùng đã duyệt; queue có start/pause/resume/cancel/retry, tiến độ theo đơn vị thật | AT-015, AT-016 |
| FR-015 | V1/P0 | Checkpoint bền vững, resume sau crash; kết quả đến muộn/revision cũ không được tự áp dụng | AT-016, AT-022 |
| FR-016 | M0/P0 | QC kỹ thuật: source hash, dimension/mode, ngoài mask, alpha, integrity của artifact; fail chặn xuất | AT-011, AT-017 |
| FR-017 | V1/P1 | QC chữ sót và seam là cảnh báo; detector không thấy chữ không đồng nghĩa sạch; thiếu OCR báo not_run | AT-017, AT-027 |
| FR-018 | M0/P0 | Xem và đánh giá chất lượng kết quả là tùy chọn, độc lập với duyệt mask; không yêu cầu chấp thuận kết quả để xuất candidate hiện hành hợp lệ. Không ghi kết quả chưa đánh giá thành đã được người dùng duyệt | AT-013, AT-017, AT-032 |
| FR-019 | M0/P0 | Xuất PNG lossless đúng W/H; tên stem và path tương đối; run folder mới, không overwrite; decode lại và QC trước công bố | AT-021, AT-023 |
| FR-020 | V1/P0 | Xuất manifest + QC JSON/CSV kèm PNG, báo đủ trang bị skip/fail/chưa sẵn sàng và trạng thái review khi có; partial run phải ghi rõ | AT-021 |
| FR-021 | M1/P0 | Save/open project, tự lưu thao tác đã commit; migration có backup/transaction; schema mới hơn chỉ mở read-only hoặc từ chối | AT-020 |
| FR-022 | M0/P0 | Preset/model registry có version, checksum, license, capabilities; thiếu model không tự tải từ mạng khi inference | AT-018, AT-024 |
| FR-023 | V1/P0 | Launcher portable một thao tác, không cần Python hệ thống, không cửa sổ CMD thường trực, diagnostics không lộ ảnh | AT-024, AT-025 |
| FR-024 | M1/P0 | Giao diện tiếng Việt, canvas ảnh dài, undo/redo và thông báo lỗi có hành động; UI không chạy inference trên main thread | AT-005, AT-026 |
| FR-025 | V1/P0 | Tối đa một tác vụ GPU nặng; OOM có retry giới hạn và log thay đổi, không âm thầm hạ chất lượng hay đổi backend | AT-018, AT-028 |
| FR-026 | M1/P1 | Log cấu trúc theo job/page/region, thông tin môi trường và thời gian; gói chẩn đoán bỏ nội dung ảnh/path nhạy cảm mặc định | AT-025 |
| FR-027 | V1/P1 | Quản lý cache/temp trong tool, quota và dọn phần không còn tham chiếu; không xóa source/candidate được chọn/model đang dùng | AT-029 |
| FR-028 | V1/P0 | Hiển thị backend unavailable/license-blocked độc lập; thiếu FLUX không làm mất khả năng mở project hoặc Clean đã sẵn sàng | AT-018, AT-024 |

## Tài liệu liên quan

- [Yêu cầu phi chức năng](non-functional.md)
- [Acceptance tests và truy vết yêu cầu](../quality/acceptance-tests.md)
- [Backlog triển khai theo gate](../delivery/backlog.md)
