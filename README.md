# Manga Redraw Studio

Dự án desktop Windows tiếng Việt để clean/redraw truyện, với yêu cầu RAW LOCK: pixel ngoài approved mask và alpha nguồn phải giữ nguyên; source và output cũ không bị ghi đè. Đặc tả chính thức nằm tại [PRD](PRD.md) và [AGENTS](AGENTS.md).

## Chạy bản M0 thử nghiệm trên máy đã chuẩn bị

Bản hiện tại **chưa qua G0 hoặc G1**, chưa phải bản phát hành. Trên máy đã có Python nhúng và các wheel thử trong `runtime/g0-python-3.12.10` và `runtime/g0-probe`, chạy `run.bat`. Launcher dùng runtime thử dưới thư mục dự án, không cài Python hệ thống. Nếu thiếu runtime, launcher sẽ báo lỗi; `install.bat` chưa phải trình cài đặt hoàn chỉnh.

Trong cửa sổ: mở ảnh/thư mục → chọn vùng và dùng cọ, tẩy, hình chữ nhật hoặc đa giác → nhấn nút Clean để duyệt mask hiện tại và chạy LaMa GPU → có thể xem, so sánh kết quả → xuất PNG từ thanh trên mà không cần duyệt chất lượng thủ công. Nhấn chuột phải kết thúc đa giác; giữ Space hoặc kéo bằng nút giữa để di chuyển, Ctrl+cuộn để zoom, cuộn thường để di chuyển ảnh. Các panel có thể kéo, ẩn độc lập hoặc dùng F để tập trung. Kết quả mặc định nằm trong `exports/<run-id>/`, kèm manifest M0 thử nghiệm. Mỗi lần khởi động tạo project mới trong `projects/`; giao diện chưa hỗ trợ mở lại project. Trạng thái UI và những phần còn thiếu được ghi tại [bàn giao giao diện](docs/handoffs/2026-12-04-ui-workspace.md).

Bàn làm việc có thể thu gọn hai panel bằng nút Trang và Công cụ, hoặc kéo vạch phân cách để đổi chiều rộng. Chọn Tối xanh hoặc Sáng xanh ở góc trên; lựa chọn lưu tại `config/ui.json` trong thư mục tool. File thiếu hoặc không hợp lệ sẽ dùng Tối xanh. Các mục project, detector, candidate, QC, FLUX và batch được ghi là chưa khả dụng.

Các nét mask được tự nhóm thành mark trong panel Thuộc tính. Đánh dấu một hoặc nhiều mark để Clean riêng; nút Clean chính xử lý toàn bộ nếu không chọn mark. Chọn một mark trong danh sách để xem vị trí hoặc so sánh RAW và kết quả của riêng mark đó. Kết quả hợp lệ của mark không thay đổi được giữ khi Clean mark khác; mark chưa Clean giữ nguyên RAW khi xuất. Thay đổi mask có thể làm nhóm tách hoặc gộp và cần Clean lại các nhóm bị thay đổi. Xem [ADR-0008](docs/adr/0008-selective-mark-clean.md) về giới hạn và tương thích.

Nút mắt ở mỗi mark ẩn/hiện mark và kết quả của mark trong canvas; thao tác này không thay đổi PNG xuất. Khi danh sách mark đang được chọn, Ctrl+H chuyển trạng thái hiển thị của dòng hiện tại. Khi vẽ có bản xem trước; Escape hủy nét đang vẽ.

LaMa GPU thử nghiệm cần runtime `runtime/lama-cuda-probe`, mã upstream đã pin trong `runtime/lama-upstream`, checkpoint và config đúng hash trong `models/lama-05cb2be7/`; không tự tải model hoặc chuyển sang CPU. Bản thử dành cho mục đích phi thương mại đã khai báo; quyền phân phối weights chưa được xác nhận. Crop lớn được chia tile tối đa 1024 px, overlap 64 px; nên kiểm tra đường nối và chi tiết quan trọng vì chất lượng có thể sai. FLUX chưa khả dụng. Giao diện, runtime portable, ảnh dài và offline chưa được nghiệm thu; giữ bản sao an toàn cho dữ liệu quan trọng.

## Phát triển và bằng chứng

- [Backlog](docs/prd/delivery/backlog.md) và [roadmap/gates](docs/prd/delivery/roadmap.md)
- [Bằng chứng G0 ban đầu](docs/benchmarks/2026-12-03-g0-initial/report.md), [5 crop CPU](docs/benchmarks/2026-12-03-g0-opencv-real/report.md)
- [Lõi G1](docs/benchmarks/2026-12-03-g1-core/report.md) và [project store thử nghiệm](docs/benchmarks/2026-12-03-g1-core/project-store-report.md)

`requirements-m0-trial.lock` chỉ ghi các wheel CPU thử trên Windows/Python 3.12; `runtime/g0-python-3.12.10/python.exe -B scripts/verify_m0_runtime.py` đối chiếu hash wheel và metadata phiên bản đã cài. Danh sách này chưa chứng minh license phân phối, hash toàn bộ file đã cài, runtime AI hoặc khả năng portable trên máy sạch.
