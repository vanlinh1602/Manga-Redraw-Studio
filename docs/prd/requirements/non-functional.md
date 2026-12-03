# Yêu cầu phi chức năng

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

| ID | Mức | Yêu cầu / thước đo | Test / bằng chứng |
|---|---|---|---|
| NFR-001 | Bắt buộc | RAW LOCK, kích thước và alpha theo [đặc tả RAW LOCK](../engineering/raw-lock.md), kiểm cả PNG đã decode lại | AT-010…AT-012, AT-023 |
| NFR-002 | Bắt buộc | No overwrite source/output; ghi artifact tạm rồi commit an toàn; disk-full/crash không phá bản hợp lệ | AT-021, AT-023 |
| NFR-003 | Bắt buộc | Inference offline, chỉ loopback; telemetry tắt và không được có analytics mặc định | AT-024, AT-025 |
| NFR-004 | Bắt buộc | Runtime/model/cache/config/log/temp/projects/exports tự chứa, không đổi PATH/registry/Python hệ thống; giới hạn OS tại [schema dữ liệu](../engineering/data-schema.md) | AT-024 |
| NFR-005 | Mục tiêu chưa đo | UI phản hồi theo PERF-01…PERF-03, kết quả không phụ thuộc tốc độ redraw để thao tác queue | AT-026 |
| NFR-006 | Mục tiêu chưa đo | Giới hạn memory/ảnh dài/batch theo PERF-04…PERF-07; model không đủ VRAM báo rõ | AT-028, benchmark |
| NFR-007 | Bắt buộc | Recovery có transaction và schema version; tối đa một writer cho mỗi project | AT-016, AT-020 |
| NFR-008 | Bắt buộc | Adapter cô lập model; core/domain không import Qt, Torch, Paddle hay ComfyUI; test lõi chạy CPU không tải model | AT-008/009, kiểm tra import; AT-007 hoãn |
| NFR-009 | Bắt buộc | Input/archive/model/workflow là trust boundary; có giới hạn tài nguyên, không chạy mã từ project | AT-002, AT-003, AT-019 |
| NFR-010 | Bắt buộc | Truy vết source/mask/model/workflow/preset/version/seed/attempt; không hứa bitwise reproducibility GPU | AT-013, AT-022 |
| NFR-011 | Bắt buộc | Mỗi dependency/model có nguồn, version/hash, license và quyết định dùng/phân phối; không hiểu “download miễn phí” là được thương mại hóa | AT-030 |
| NFR-012 | Bắt buộc | Unicode tiếng Việt/Hàn và path có khoảng trắng; không phụ thuộc current working directory | AT-001, AT-024 |
| NFR-013 | Bắt buộc | Phím tắt, focus, nhãn chữ cho trạng thái; không chỉ dùng màu; dùng được ở DPI Windows 100/150/200% | AT-026 |
| NFR-014 | Bắt buộc | Bản build dùng lockfile, manifest runtime và model; model/codec/driver thay đổi phải ghi nhận và rerun test bị ảnh hưởng | AT-024, AT-030 |
| NFR-015 | Bắt buộc | Không publish log/data truyện vào Git; quota/retention minh bạch; export manifest tránh lộ đường dẫn tuyệt đối mặc định | AT-025, AT-029 |
| NFR-016 | Hoãn sau v1 | Trên cấu hình Windows được hỗ trợ không có GPU NVIDIA, mở ảnh, chỉnh mask và Clean OpenCV bằng CPU; giữ định nghĩa lịch sử, không thuộc gate hiện tại | AT-031 (hoãn) |
| NFR-017 | Bắt buộc | G0–G4 nhắm Windows với NVIDIA GPU/CUDA tương thích; inference chạy trên device đã chọn, thiếu GPU/OOM báo rõ, không fallback CPU ngầm; thông số tối thiểu công bố theo benchmark | AT-008, AT-018, AT-032 |

## Tài liệu liên quan

- [Yêu cầu chức năng](functional.md)
- [Acceptance tests và truy vết yêu cầu](../quality/acceptance-tests.md)
