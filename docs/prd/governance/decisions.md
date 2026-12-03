# Quyết định hiện hành và việc chưa chốt

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Quyết định hiện hành

| ID | Quyết định / lý do | Trạng thái và khi cần xem lại |
|---|---|---|
| DEC-001 | Tên Manga Redraw Studio, Windows portable Python/PySide6, UI tiếng Việt, AI local | Ràng buộc người dùng; không đổi nền tảng nếu chưa có yêu cầu mới |
| DEC-002 | Source immutable + canonical RGB/RGBA8 baseline, không camera RAW; PNG lossless final | Khởi điểm; thêm mode/bit-depth cần contract và test riêng, không giảm chuẩn pixel |
| DEC-003 | RAW LOCK thực thi ở compositor và PNG hậu kiểm, không giao cho model/plugin | Bất biến sản phẩm, không có override |
| DEC-004 | Approved mask nhị phân riêng với inference mask và blend alpha, revision bất biến | Khởi điểm bắt buộc để giữ phạm vi sửa; mọi thay đổi cần tương thích project |
| DEC-005 | GPU tuần tự, một project writer, worker tách UI | Khởi điểm cho 16 GB; chỉ song song sau benchmark và scheduler memory model |
| DEC-006 | OpenCV → LaMa → FLUX theo nhu cầu; Auto không tự chấp nhận kết quả | Khởi điểm, backend mặc định cần G0/G2 xác minh |
| DEC-007 | FLUX Q5/Q4 + ComfyUI là ứng viên, không cam kết VRAM/tốc độ/giấy phép phù hợp | Chưa benchmark; khóa bản ở G0/G3 bằng ADR |
| DEC-008 | SQLite metadata + file ảnh immutable, relative paths, self-contained project | Khởi điểm; thêm nhiều người dùng là phạm vi mới |
| DEC-009 | PNG/no overwrite/run folder mới; PSD/ZIP export sau v1 | Phạm vi v1; thêm exporter không giảm pixel guard |
| DEC-010 | Ưu tiên quality/safety gate trước batch/portable polish; không train model v1 | Kế hoạch khởi điểm; chỉ đổi khi số liệu holdout chứng minh cần |
| DEC-011 | Chưa có bằng chứng triển khai/benchmark; mọi con số PERF/quality/ước lượng là mục tiêu | Chỉ đổi từng mục khi có report tái lập được |
| DEC-013 | Hỗ trợ nhiều cấu hình Windows; mở ảnh, chỉnh mask và Clean CPU không cần NVIDIA; AI GPU AMD/Intel sau v1 | Chủ sản phẩm chấp nhận 03/12/2026; xem [ADR](../../adr/0001-windows-hardware-support.md) |
| DEC-012 | Source raster không tự EXIF rotate; orientation khác 1 bị từ chối ở v1 | Khởi điểm an toàn; nếu thêm normalization phải công bố baseline policy mới |

Quyết định chưa chốt nhưng có hướng xử lý: mã CPU/Windows/driver thật (inventory G0); runtime Python/dependency versions và lock tool (spike G0); checkpoint LaMa/detector/FLUX, quantization/workflow (benchmark + license G0/G3); ngưỡng quality (chủ sản phẩm chốt trước holdout G2); quyền phát hành code/model và mục đích sử dụng (release owner trước packaging); tile sizes và memory limits tối ưu (đo G0/G4). Không chờ các việc này để viết/test core RAW LOCK và OpenCV.

ADR đặt ở `docs/adr/NNNN-title.md`, gồm context, alternatives, decision, trạng thái, hậu quả, FR/NFR/AT bị ảnh hưởng và bằng chứng. Giữ lịch sử quyết định bị thay, ghi ID quyết định thay thế. Không đổi yêu cầu âm thầm trong code để “pass test”.

## Tài liệu liên quan

- [Mở rộng backend, exporter và compatibility](extensibility.md)
- [Roadmap, mốc phát triển và gate nghiệm thu](../delivery/roadmap.md)
