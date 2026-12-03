# G0 — đo OpenCV phiên bản hiện tại

- Status: khảo sát; không phải acceptance hay đánh giá chất lượng. Ngày 03/12/2026. Commit nền `0d1aa98`, mã đang có thay đổi chưa commit; hash engine và crop module nằm trong [metrics](metrics.json).
- Máy Windows 11 build 26300, i7-14700K, RTX 4060 Ti; Python nhúng 3.12.10 và runtime thử trong tool. Chỉ CPU OpenCV Telea 4.11.0, radius 3, context 32; không gọi model, không đo GPU/VRAM.
- Năm crop 512×512 ở giữa năm trang từ năm thư mục, mỗi trang một warmup và ba lượt; mask chữ nhật 128×128 tổng hợp, không đại diện vùng SFX. Không lưu ảnh; nguồn, tọa độ, mask và patch được hash trong metrics.
- Thời gian `clean_crop`, gồm crop và khôi phục patch nhưng không gồm đọc/giải mã ảnh, QC hoặc export: p50 16,175 ms, p95 nearest-rank 18,115 ms trên 15 lượt. Mẫu ít và tương quan theo trang; không suy ra hiệu năng sản phẩm hoặc p95 đại diện.
- Peak working set của **một process benchmark**, gồm khởi động Python, import và giải mã trang: 228.044.800 byte. Không phải peak toàn ứng dụng + backend, không phải đo riêng inference. End-to-end, chất lượng và VRAM: not_run. Không OOM/lỗi trong run này; không đo độ ổn định dài hạn.
- Chủ sản phẩm xác nhận 8 thư mục là 8 chương độc lập sau khi khảo sát này chạy. Các crop trên không phải holdout hay benchmark SFX.
- [Phân tập chương dự kiến](chapter-split.json): chương 1–6 tuning, 7–8 holdout, được chọn theo số thư mục trước khi gán nhãn SFX; không chọn theo nội dung ảnh. Chưa khóa: phải xác nhận tối thiểu 100 vùng, 30 vùng holdout, độ phủ nhóm khó và reference mask; nếu thiếu thì xem lại trước khi khóa.

Chạy lại bằng `runtime/g0-python-3.12.10/python.exe -B docs/benchmarks/2026-12-03-g0-opencv-current/probe.py` sau khi tạo run directory mới và sao chép script vào đó; script dùng create-new để không ghi đè metrics. Đây không thay benchmark 512/768/1024, 5 vùng SFX đại diện × 3 lượt/preset, RAM toàn process group hoặc LaMa/FLUX thật.
