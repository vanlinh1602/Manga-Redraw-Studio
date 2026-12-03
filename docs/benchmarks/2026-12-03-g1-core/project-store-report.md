# G1 — project store thử nghiệm

- Ngày: 03/12/2026. Một phần TASK-004/005, FR-003/006/007/016, NFR-001/007/009/010. G0 vẫn blocked; G1 chưa đạt.
- Runtime thử: Windows, Python nhúng 3.12.10 và gói `runtime/g0-probe`; không dùng model hoặc corpus thật.
- `m0_store_version=2` là tập con thử nghiệm của schema logic, không phải schema project v1 đầy đủ. Phiên bản 1 bị từ chối mà không sửa dữ liệu; chưa có migration hay backup tự động.
- Project store lưu source, baseline, mask, attempt, candidate và hash composition một vùng. `PersistentCleanSession` nối store với worker OpenCV; sửa mask hoặc bắt đầu attempt mới làm stale candidate. Khi mở lại, attempt đang chạy hoặc chờ hủy chuyển `interrupted`. Hủy chỉ là yêu cầu, không khẳng định worker đã ngừng.
- Duyệt kết quả lưu hash composition và mask cùng QC kỹ thuật. Đọc lại kiểm source, baseline, ICC, mask, patch và hash composition. Trang nhiều region bị chặn chờ triển khai review toàn trang.
- Test tổng hợp chạy OpenCV thật, mở lại project, xuất PNG và so pixel; kiểm tra stale, hủy, thay đổi file, traversal, writer thứ hai, schema khác, lỗi SQLite, ghi hỏng artifact và collision tên candidate. Khi ghi đồng bộ thất bại, file mới được dọn; crash giữa file và DB vẫn có thể để orphan; `find_orphans` liệt kê file mask/patch chưa được tham chiếu mà không tự xóa.
- Chưa có kiểm thử crash process/disk-full thật, provenance backend đầy đủ, adapter contract, UI hoặc recovery và migration đầy đủ. AT-006/007/020/021/022/023/031 chưa nghiệm thu. Không dùng store thử nghiệm làm project sản phẩm.
