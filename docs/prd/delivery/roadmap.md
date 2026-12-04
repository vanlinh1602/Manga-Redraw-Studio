# Roadmap, mốc phát triển và gate nghiệm thu

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Thứ tự và điều kiện chuyển giai đoạn

Các khoảng thời gian dưới đây là **ước lượng lập kế hoạch mới**, không phải mốc đã cam kết trong chat, không phải số liệu từ dự án đã triển khai. Giả định một lập trình viên có AI agent hỗ trợ, làm tập trung, đủ corpus/model hợp lệ; thời gian chờ quyền model và chất lượng không ổn có thể kéo dài. Không cộng số agent để chia tuyến tính thời gian GPU/QA.

| Gate | Phạm vi / ước lượng | Artifact bắt buộc để qua | Điều kiện dừng / quay lại |
|---|---|---|---|
| G0 — feasibility | 3–5 ngày công | Chốt dependency/runtime Windows; corpus/quyền dùng; 5 crop/backend; license ledger; số VRAM/RAM/timing thật; ADR preset và ngưỡng QC | Không chạy vừa/không có quyền: thay checkpoint/backend qua ADR, chưa hứa FLUX v1 |
| G1 — M0 an toàn | Ước lượng cũ cần rà lại | Import, baseline, mask editor, LaMa GPU, xem kết quả tùy chọn, compositor/export; AT-001/002/005/006/008/010/011/012/018/021/023/032 pass với phần M0 | Bất kỳ đổi pixel ngoài mask hoặc overwrite: không sang automation |
| G2 — M1 dùng được | Ước lượng cũ cần rà lại | Project/recovery, detector Hàn, UI review; AT-004/013/014/017/018/020/022/027 theo phạm vi M1; ngưỡng holdout đã chốt | Chất lượng chưa đủ: đánh experimental, ưu tiên chỉnh mask/manual; không quảng cáo tự động hóa đạt |
| G3 — Redraw FLUX | 5–10 ngày | Adapter/workflow/model pin, cancel/reconcile, best-of-4, GPU lease; AT-009/019/028; báo quality/VRAM máy đích; license dùng hợp lệ | FLUX chưa qua license/hardware/quality: giữ M1, gate FLUX blocked |
| G4 — v1 portable/batch | 7–12 ngày | Batch/resume, ZIP/CBZ, diagnostics/cache, portable sạch, full test matrix; AT-003/015/016/024/025/026/029/030; stress 100 trang và ảnh dài | OOM/leak, write ngoài tool do app, lỗi recovery/no-overwrite: không release v1 |
| Sau v1 | Chỉ lên lịch khi có dữ liệu và yêu cầu | Clean CPU/OpenCV, máy không GPU/NVIDIA, GPU AMD/Intel, PSD/ZIP export, detector tốt hơn, Nhật/Trung | Không thêm dịch/typesetting/crawler vào v1 để tiện mở rộng |

Ước lượng tổng cũ 27–47 ngày công chưa được cập nhật sau khi đưa LaMa GPU vào G1; cần lập lại theo kết quả G0, không xem là cam kết. Có thể dùng M0/M1 sớm theo gate nhưng không gắn nhãn v1.

Quy tắc qua gate: các FR/NFR bắt buộc thuộc mốc phải có test pass và bằng chứng đúng môi trường; G4 bao gồm AT-001…AT-032 thuộc phạm vi hiện tại, ngoại trừ AT-007/031 được hoãn sau v1 theo ADR-0003. Không xem test hoãn là pass. Mục tiêu PERF/quality chưa đạt phải báo số đo thật; chỉ được chấp nhận sai lệch khi chủ sản phẩm ghi quyết định, phạm vi và tác động vào ADR/release notes. Không được miễn trừ RAW LOCK, no overwrite, tính toàn vẹn dữ liệu, quyền sử dụng model hoặc yêu cầu offline. Test Windows/GPU chưa chạy không được thay bằng suy luận từ CPU/mock để qua gate.
