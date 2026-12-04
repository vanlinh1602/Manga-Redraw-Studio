# Bàn giao giao diện M0 — 04/12/2026

## Nhiệm vụ / gate

Thay shell UI theo `UI_DESIGN.md` và prototype. G0 còn blocked, G1 chưa được xác nhận; thay đổi này không nâng gate. FR-001/005/006/008/016/018/019/024/028, NFR-001/002/005/008/013 và AT-005/018/026/032 liên quan; chưa tuyên bố đạt toàn bộ AT.

## Thay đổi và cách chạy

`core/ui/chrome.py`, `inspector.py`, `workspace_layout.py` dựng title/options/rail/page/document/inspector/status theo mockup; `main_window.py` nối Workspace hiện có. Panel dùng QSplitter và có thể ẩn hoặc thu gọn. `canvas.py` cung cấp RAW chỉ đọc, mask/opacity là preview, fit width, cuộn, Ctrl+cuộn zoom và Space kéo. `compare_view.py` so sánh RAW và candidate thực, liên kết zoom/cuộn, cả hai cột chỉ đọc. `theme.py` chứa palette; `icons.py` render Lucide 0.468.0 offline, nguồn và ISC tại `core/ui/resources/lucide/`. Có package-data cho các SVG. Export không cần duyệt chất lượng dùng manifest M0 v3; schema project cũ không đổi, xem ADR-0006.

Chạy `run.bat` với runtime đã chuẩn bị theo README. Nhấn Clean hiện duyệt mask đang chọn trước khi gửi job; xem chất lượng là tùy chọn, xuất không yêu cầu duyệt thủ công và không tự ghi nhận đã duyệt. Chế độ ẩn vùng chỉ dùng để so sánh và chặn xuất khi vùng đang ẩn. RAW LOCK và no-overwrite vẫn thực thi ở core.

## Kiểm tra / bằng chứng

- Windows, Python portable 3.12.10, `runtime/g0-probe`: unittest unit/integration/UI ngoài sandbox **173/173 pass**. Lần chạy trong sandbox trước đó có 11 lỗi `WinError 5` tại `os.link` xuất PNG; không sửa cơ chế publish để né lỗi sandbox.
- Chạy cửa sổ Qt Windows, tương tác mở ảnh, vẽ mask, đổi hiển thị mask, chạy backend kiểm thử, so sánh và ẩn/hiện panel. Có ảnh chụp tạm trong `temp/ui-check/` ở 1280×720 và 1920×1080, dùng ảnh hình học tự tạo; không phải corpus hay bằng chứng chất lượng model.
- UI tests dùng backend thử/mock khi thích hợp; không chứng minh inference LaMa thật. `not_run`: GPU/model thật, corpus, DPI Windows 100/125/150/200%, máy portable sạch/offline, stress ảnh dài và toàn bộ UI-T01…UI-T12. Không chứng nhận AT-005/026/032 chỉ từ các kiểm tra trên.

## Công việc còn lại

Tiếp tục UI_DESIGN: action registry và kiểm soát shortcut khi nhập liệu; lưu layout; capability discovery và cập nhật enabled theo trạng thái backend; thumbnail bất đồng bộ và tile/cache ảnh dài; queue/export dialog đầy đủ. Kiểm thử Windows DPI, GPU busy và RAW LOCK theo AT tương ứng. Detector, FLUX, batch, mở lại project và candidate gallery phụ thuộc backend/gate chưa hoàn thiện; nút tương ứng không giả lập thành công. Các thay đổi workspace chưa commit từ trước phải được giữ lại.

## Cập nhật panel Thuộc tính

Panel được làm gọn theo mockup: heading và icon từng mục, số vùng và thẻ vùng, công tắc mask đồng bộ với thanh công cụ; nút hủy chỉ xuất hiện khi tác vụ đang chạy. Thông tin kích thước và RAW LOCK phản ánh dữ liệu thực; không thêm vùng hoặc trạng thái giả. Duyệt kết quả vẫn không bắt buộc theo ADR-0006. Kiểm tra Qt Windows dùng fixture và backend kiểm thử, không chứng minh chất lượng model hoặc AT-026 đầy đủ.
