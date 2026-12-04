# G0/G1 — tiến độ CPU và desktop

> Cập nhật phạm vi: [ADR-0003](../../adr/0003-nvidia-gpu-first.md) chuyển G1 sang LaMa GPU; AT-007/031 hoãn sau v1, AT-008/032 là bằng chứng bắt buộc. Các ghi nhận CPU và bảng dưới đây là lịch sử kiểm tra, không phải ma trận G1 đầy đủ theo PRD 1.5. G0/G1 chưa pass.

- Ngày: 03/12/2026. Máy Windows tham chiếu có NVIDIA; **không có máy Windows không NVIDIA** trong phiên. G0 blocked; G1 chưa đạt do thứ tự gate và bằng chứng còn thiếu.
- Mã trên nền commit `0d1aa98`, có thay đổi chưa commit. Python nhúng 3.12.10; các phiên bản wheel M0 thử và hash tại `requirements-m0-trial.lock`. Đã có smoke Big LaMa CPU và [5 crop CUDA với mask tổng hợp](../2026-12-03-lama-cuda-crops/report.md) ở runtime thử riêng; không phải test ứng dụng hay đánh giá chất lượng.
- Công việc: import file/thư mục và báo lỗi từng file; canvas mask thử nghiệm; worker OpenCV; crop/pad/inverse; compositor; export PNG và manifest M0; thử launcher `bootstrap_m0.py` offscreen. Kiểm thử là ảnh tổng hợp, ngoại trừ phép đo CPU ghi riêng bên dưới.
- Một phép đo OpenCV CPU trên 5 crop từ corpus với mask tổng hợp được ghi trong [báo cáo G0](../2026-12-03-g0-opencv-real/report.md). Đây không đánh giá chất lượng và không thay thế LaMa/FLUX thật.

## Tình trạng acceptance G1

| AT | Trạng thái | Bằng chứng / việc còn thiếu |
|---|---|---|
| AT-001 | not_run | Test tự động import RGB/RGBA, PNG palette/grayscale, JPEG/WEBP, tên Unicode và thứ tự; chưa chạy toàn bộ ma trận nghiệm thu. |
| AT-002 | not_run | Test tự động ảnh hỏng, ảnh động, CMYK/16-bit, EXIF xoay và decompression bomb; chưa chạy toàn bộ ma trận. |
| AT-005 | not_run | Test Qt offscreen polygon/cọ, zoom 25/100/400, pan, undo/redo; chưa kiểm thử tương tác Windows/DPI thực tế và ảnh dài theo acceptance. |
| AT-006 | not_run | Test revision, thu hồi approval và stale result; chưa chạy toàn bộ kịch bản acceptance UI. |
| AT-007 | not_run | Test OpenCV thật trên ảnh tổng hợp và 5 crop khảo sát; chưa xác nhận contract/provenance đầy đủ trong runtime sản phẩm đã pin. |
| AT-010 | not_run | Test góc, mask một pixel, pad và inverse với dữ liệu tổng hợp; chưa có property suite đầy đủ. |
| AT-011 | not_run | Test mask rỗng, đặc, lỗ, biên, RGBA và sửa pixel ngoài mask; chưa chạy toàn bộ acceptance. |
| AT-012 | not_run | Có test overlap và thứ tự compositor; UI/store nhiều region và seam review chưa hoàn thành. |
| AT-021 | not_run | Một run xuất được báo partial khi còn trang khác; chưa có batch/export manifest v1 đầy đủ và ma trận collision. |
| AT-023 | not_run | Có fault injection hỏng pixel, disk-full mô phỏng và race publish; chưa chạy fault injection Windows đầy đủ/disk-full thật. |
| AT-031 | not_run | Không có Windows được hỗ trợ mà không có NVIDIA; không thay bằng máy hiện tại hay mô phỏng. |

## Điều kiện còn thiếu

G0 đã có xác nhận phân chương, [phân tập chương dự kiến](../2026-12-03-g0-opencv-current/chapter-split.json) và [ngưỡng QC](../../adr/0002-korean-sfx-quality-thresholds.md); còn cần reference mask/nhãn, xác nhận đủ vùng và khóa holdout, runtime/model/workflow hợp lệ, license ledger đầy đủ và đo backend thật, VRAM/RAM/timing. Phiên bản thử chưa xác minh phân phối, máy sạch, toàn bộ file đã cài hoặc offline bằng giám sát I/O/mạng.

G1 còn thiếu composition nhiều region, review/seam, kiểm tra UI/DPI và ảnh dài, contract backend/provenance đầy đủ, ma trận export, kiểm thử bảo mật và AT-031. Store thử nghiệm từ chối marker phiên bản 1; migration, backup và recovery đầy đủ chưa có. Không gắn nhãn gate pass hoặc sản phẩm phát hành từ kết quả tự động một phần.

## Lệnh kiểm tra trong phiên

- `runtime\g0-python-3.12.10\python.exe -B scripts\verify_m0_runtime.py`: pass đối chiếu 7 hash wheel và metadata version; hash file đã cài, license và portable là not_run.
- Chạy `unittest discover` riêng `tests/unit`, `tests/integration`, `tests/ui` với `sys.path` thêm `.` và `runtime/g0-probe`, `TEMP/TMP` dưới `temp/`, UI dùng `QT_QPA_PLATFORM=offscreen`: lần cuối 30/30 unit, 35/35 integration và 11/11 UI pass; không có skip trong lần chạy này.
- Chạy `bootstrap_m0.py` offscreen từ CWD khác bằng Python nhúng: process còn chạy sau 3 giây, stderr rỗng; sau đó dừng process thử. Đây không phải nghiệm thu launcher Windows sạch hoặc AT-031.
- `git diff --check`: pass. Các thay đổi phiên này chưa commit. Xem [README](../../../README.md) để biết cách chạy bản M0 thử nghiệm.
- Người dùng xác nhận hiện chưa có máy không NVIDIA, chưa có encoder CLIP/T5, tám thư mục là tám chương độc lập và duyệt ngưỡng QC đề xuất. Không tự chấp nhận điều khoản model; holdout chưa được gán nhãn hoặc khóa.
