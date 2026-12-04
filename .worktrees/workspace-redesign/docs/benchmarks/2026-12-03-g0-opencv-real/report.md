# G0 — OpenCV CPU trên crop từ corpus

- Trạng thái: khảo sát một phần, không phải nghiệm thu G0 hoặc đánh giá chất lượng SFX. G0 vẫn blocked.
- Ngày: 03/12/2026; adapter OpenCV khi đo lấy từ `0d1aa98`; workspace có thay đổi khác chưa commit. Adapter đã được chỉnh sau phép đo, nên cần đo lại khi xác nhận runtime cuối. Windows, Python nhúng 3.12.10, các thư viện thử trong `runtime/g0-probe`; phiên bản chính xác và 5 hash nguồn/crop/patch ghi trong [metrics.json](metrics.json).
- Người dùng trước đó cho phép dùng corpus cung cấp để kiểm thử phi thương mại. Năm ảnh được chọn từ năm thư mục khác nhau; lúc đo chưa xác nhận phân chương. Chủ sản phẩm sau đó xác nhận tám thư mục là tám chương độc lập; các crop này chưa phải holdout.
- Phương pháp: lấy crop 512×512 ở giữa mỗi ảnh, đặt mask chữ nhật tổng hợp 128×128, OpenCV Telea CPU radius 3, context 32. Một lượt mỗi ảnh, không warmup và không đo end-to-end. Không lưu ảnh/crop vào Git.
- Lệnh: `runtime\g0-python-3.12.10\python.exe -B docs\benchmarks\2026-12-03-g0-opencv-real\probe.py`. Script tạo `metrics.json` create-new; khi tái chạy phải dùng run mới, không ghi đè kết quả.
- Kết quả 5 lượt: 22,492; 12,229; 15,618; 14,135; 15,441 ms. Đây chỉ là thời gian gọi crop/inpaint CPU trong điều kiện ghi ở trên; không đo RAM peak, VRAM, latency UI hay chất lượng. Không suy p95 có ý nghĩa từ 5 lượt.
- LaMa/FLUX, model/workflow hashes cho phép chạy đầy đủ và benchmark GPU: not_run; corpus/reference mask/threshold và license cần hoàn tất riêng. Không dùng mask tổng hợp làm bằng chứng chất lượng hoặc AT-027.
