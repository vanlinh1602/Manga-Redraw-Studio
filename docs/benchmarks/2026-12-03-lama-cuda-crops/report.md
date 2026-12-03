# Big LaMa — 5 crop thực, mask tổng hợp trên CUDA

- Status: khảo sát kỹ thuật, không phải chất lượng SFX hoặc AT-008/011 pass. Ngày 03/12/2026, commit nền `0d1aa98` và mã chưa commit. Máy RTX 4060 Ti 16.380 MiB, driver 610.88; PyTorch 2.7.1+cu126, float32; upstream/checkpoint và trust boundary theo [CPU spike](../2026-12-03-lama-cpu-spike/report.md).
- Chọn crop giữa 512×512 của năm trang thuộc chương 1–5, đã được người dùng cho phép thử phi thương mại. Mỗi crop có mask chữ nhật 128×128 **tổng hợp**, một warmup và ba lượt đo; không lưu ảnh. Hash nguồn/crop/output và mọi lượt ở [metrics](metrics.json). Không dùng holdout hoặc nhãn SFX.
- p50 60,261 ms; p95 nearest-rank 75,834 ms trên 15 lượt, đồng bộ CUDA, chỉ tính tạo input tensor ghép và forward; không gồm giải mã ảnh, khởi tạo model, compositor sản phẩm, PNG hoặc UI. Mẫu nhỏ và các lượt lặp tương quan.
- Peak PyTorch allocated 454.728.704 byte, reserved 614.465.536 byte; không gồm đầy đủ overhead driver hay toàn bộ process group. Không có OOM trong run này; không suy bộ nhớ cho crop khác/FLUX.
- Thử ghép trực tiếp candidate vào crop theo mask nhị phân và đếm pixel ngoài mask: cả 5 crop đều **0**. Đây là phép kiểm trong script spike, không kiểm compositor sản phẩm hay PNG đọc lại và không thay AT-011/023.
- Cần benchmark vùng SFX có mask thật, kích thước 512/768/1024, thời gian end-to-end, RAM/VRAM toàn process group, review và hợp đồng adapter trước khi tuyên bố backend ứng dụng hoạt động. Corpus quality được hoãn theo yêu cầu; G0 vẫn blocked.
