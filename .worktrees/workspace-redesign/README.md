# Manga Redraw Studio

Dự án desktop Windows tiếng Việt để clean/redraw truyện, với yêu cầu RAW LOCK: pixel ngoài approved mask và alpha nguồn phải giữ nguyên; source và output cũ không bị ghi đè. Đặc tả chính thức nằm tại [PRD](PRD.md) và [AGENTS](AGENTS.md).

## Chạy bản M0 thử nghiệm trên máy đã chuẩn bị

Bản hiện tại **chưa qua G0 hoặc G1**, chưa phải bản phát hành. Trên máy đã có Python nhúng và các wheel thử trong `runtime/g0-python-3.12.10` và `runtime/g0-probe`, chạy `run.bat`. Launcher dùng runtime thử dưới thư mục dự án, không cài Python hệ thống. Nếu thiếu runtime, launcher sẽ báo lỗi; `install.bat` chưa phải trình cài đặt hoàn chỉnh.

Trong cửa sổ: mở ảnh/thư mục → chọn cọ, tẩy, hình chữ nhật hoặc đa giác → duyệt mask → Clean LaMa GPU → xem và duyệt kết quả → xuất PNG. Nhấn chuột phải kết thúc đa giác, kéo bằng nút giữa để pan; chọn zoom hoặc cuộn chuột để zoom. Kết quả mặc định nằm trong `exports/<run-id>/`, kèm manifest M0 thử nghiệm. Mỗi lần khởi động tạo project mới trong `projects/`; giao diện chưa hỗ trợ mở lại project.

Bàn làm việc có thể thu gọn hai panel bằng nút Trang và Công cụ, hoặc kéo vạch phân cách để đổi chiều rộng. Chọn Tối xanh hoặc Sáng xanh ở góc trên; lựa chọn lưu tại `config/ui.json` trong thư mục tool. File thiếu hoặc không hợp lệ sẽ dùng Tối xanh. Các mục project, detector, candidate, QC, FLUX và batch được ghi là chưa khả dụng.

Có thể thêm nhiều vùng trên một trang, chọn vùng đang chỉnh và đổi thứ tự ghép. Mỗi vùng cần mask được duyệt và một candidate hiện hành; xem và duyệt kết quả toàn trang trước khi xuất. Chưa có danh sách chọn nhiều candidate cho cùng vùng. LaMa GPU thử nghiệm cần runtime `runtime/lama-cuda-probe`, mã upstream đã pin trong `runtime/lama-upstream`, checkpoint và config đúng hash trong `models/lama-05cb2be7/`; không tự tải model hoặc chuyển sang CPU. Bản thử dành cho mục đích phi thương mại đã khai báo; quyền phân phối weights chưa được xác nhận. Crop lớn được chia tile tối đa 1024 px, overlap 64 px; kiểm tra đường nối trước khi duyệt kết quả. FLUX chưa khả dụng. Giao diện, runtime portable, ảnh dài và offline chưa được nghiệm thu; giữ bản sao an toàn cho dữ liệu quan trọng.

## Phát triển và bằng chứng

- [Backlog](docs/prd/delivery/backlog.md) và [roadmap/gates](docs/prd/delivery/roadmap.md)
- [Bằng chứng G0 ban đầu](docs/benchmarks/2026-12-03-g0-initial/report.md), [5 crop CPU](docs/benchmarks/2026-12-03-g0-opencv-real/report.md)
- [Lõi G1](docs/benchmarks/2026-12-03-g1-core/report.md) và [project store thử nghiệm](docs/benchmarks/2026-12-03-g1-core/project-store-report.md)

`requirements-m0-trial.lock` chỉ ghi các wheel CPU thử trên Windows/Python 3.12; `runtime/g0-python-3.12.10/python.exe -B scripts/verify_m0_runtime.py` đối chiếu hash wheel và metadata phiên bản đã cài. Danh sách này chưa chứng minh license phân phối, hash toàn bộ file đã cài, runtime AI hoặc khả năng portable trên máy sạch.
