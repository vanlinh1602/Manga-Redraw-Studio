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
| DEC-006 | LaMa → FLUX theo nhu cầu trong phạm vi GPU; Auto không tự ghi nhận kết quả đã được người dùng đánh giá chất lượng | Theo ADR-0003 và ADR-0006; OpenCV CPU hoãn sau v1 |
| DEC-007 | FLUX Q5/Q4 + ComfyUI là ứng viên, không cam kết VRAM/tốc độ/giấy phép phù hợp | Chưa benchmark; khóa bản ở G0/G3 bằng ADR |
| DEC-008 | SQLite metadata + file ảnh immutable, relative paths, self-contained project | Khởi điểm; thêm nhiều người dùng là phạm vi mới |
| DEC-009 | PNG/no overwrite/run folder mới; PSD/ZIP export sau v1 | Phạm vi v1; thêm exporter không giảm pixel guard |
| DEC-010 | Ưu tiên quality/safety gate trước batch/portable polish; không train model v1 | Kế hoạch khởi điểm; chỉ đổi khi số liệu holdout chứng minh cần |
| DEC-011 | Chưa có bằng chứng triển khai/benchmark; mọi con số PERF/quality/ước lượng là mục tiêu | Chỉ đổi từng mục khi có report tái lập được |
| DEC-013 | Hỗ trợ nhiều cấu hình Windows, gồm Clean CPU không cần NVIDIA | Đã thay thế trong phạm vi G0–G4 bởi DEC-014; xem [ADR-0001](../../adr/0001-windows-hardware-support.md) |
| DEC-012 | Source raster không tự EXIF rotate; orientation khác 1 bị từ chối ở v1 | Khởi điểm an toàn; nếu thêm normalization phải công bố baseline policy mới |
| DEC-014 | G0–G4 tập trung Windows NVIDIA GPU; Clean CPU và máy không GPU/NVIDIA để sau v1 | Chủ sản phẩm chấp nhận 03/12/2026; [ADR-0003](../../adr/0003-nvidia-gpu-first.md) |
| DEC-015 | Duyệt chất lượng kết quả là tùy chọn, xuất candidate hiện hành phải qua QC kỹ thuật và không ghi approval giả | Chủ sản phẩm yêu cầu 04/12/2026; [ADR-0006](../../adr/0006-optional-result-review.md); duyệt mask và RAW LOCK không thay đổi |
| DEC-016 | UI dùng một mask trang và tự nhóm vùng xử lý; policy grouping thử nghiệm có version, không nới mask đã duyệt | Theo yêu cầu chủ sản phẩm 04/12/2026; [ADR-0007](../../adr/0007-automatic-mask-grouping.md); chưa có benchmark chất lượng |
| DEC-017 | Chọn và Clean mark riêng, giữ kết quả hợp lệ của mark không đổi | Theo yêu cầu chủ sản phẩm 04/12/2026; [ADR-0008](../../adr/0008-selective-mark-clean.md); chưa nghiệm thu GPU/hiệu năng |

Ngưỡng quality đã được chủ sản phẩm chốt trước holdout tại [ADR-0002](../../adr/0002-korean-sfx-quality-thresholds.md); kết quả chất lượng vẫn chưa đo. Quyết định chưa chốt: runtime Python/dependency versions và lock tool (spike G0); checkpoint LaMa/detector/FLUX, quantization/workflow (benchmark + license G0/G3); quyền phát hành code/model (release owner trước packaging); tile sizes và memory limits tối ưu (đo G0/G4). Không chờ các việc này để viết/test core RAW LOCK.

ADR đặt ở `docs/adr/NNNN-title.md`, gồm context, alternatives, decision, trạng thái, hậu quả, FR/NFR/AT bị ảnh hưởng và bằng chứng. Giữ lịch sử quyết định bị thay, ghi ID quyết định thay thế. Không đổi yêu cầu âm thầm trong code để “pass test”.

## Tài liệu liên quan

- [Mở rộng backend, exporter và compatibility](extensibility.md)
- [Roadmap, mốc phát triển và gate nghiệm thu](../delivery/roadmap.md)
