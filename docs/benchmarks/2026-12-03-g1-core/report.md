# G1 — lõi thử nghiệm, chưa nghiệm thu

- Ngày: 03/12/2026. Gate G0: blocked; G1: chưa đạt, chưa đánh giá qua gate.
- Runtime: Windows, Python nhúng 3.12.10 và NumPy/Pillow/OpenCV trong `runtime/g0-probe`, là tổ hợp thử theo báo cáo G0, chưa được xác nhận portable hay license phân phối.
- FR-001/003/006/007/011/016/019 và NFR-001/002/009: mới có các primitive và test đơn vị, chưa đủ bằng chứng hoàn thành yêu cầu.
- Lệnh: `runtime\g0-python-3.12.10\python.exe -c "import sys; sys.path[:0]=['.', 'runtime/g0-probe']; import unittest; unittest.main(module=None, argv=['unittest','discover','-s','tests/unit'])"`.
- Kết quả: 11 test tổng hợp pass; không phải acceptance test của ứng dụng. Lệnh discovery với `-s tests` chạy 0 test vì các thư mục test chưa là package; không dùng kết quả đó làm bằng chứng pass.
- AT-001/002/005/006/007/010/011/012/021/023/031: not_run toàn bộ như acceptance test. Chưa kiểm fault injection disk full, race thực, UI, máy Windows không NVIDIA hay luồng đầu cuối.
- Chưa có model/workflow/corpus được dùng cho run này. Không có migration.

## Công việc còn lại

Chưa có giao diện desktop, import nhiều file/thư mục và báo lỗi từng file, lưu metadata project/SQLite và revision mask bất biến, thao tác canvas, xử lý bất đồng bộ và cách ly stale result, adapter contract đầy đủ, duyệt kết quả và run folder/manifest xuất. Các primitive chưa được nối thành ứng dụng; không dùng chúng như sản phẩm phát hành. Cần bổ sung kiểm thử biên, kiểm thử lỗi I/O và bảo mật, rồi chạy toàn bộ acceptance theo kế hoạch. Không pin dependency hoặc tuyên bố portable trước khi xác minh tổ hợp và giấy phép.

## Bổ sung: điều phối Clean và worker CPU

- Đã thêm điều phối revision/attempt trong bộ nhớ: thay mask hoặc bắt đầu attempt mới vô hiệu hóa candidate; kết quả muộn và kết quả của tác vụ đã yêu cầu hủy không được thu nhận. Duyệt mask và duyệt kết quả là hai thao tác riêng. Hủy worker là yêu cầu, không bảo đảm ngắt OpenCV đang chạy.
- Kiểm thử đơn vị: 17 pass, gồm kiểm tra stale attempt, hủy và approval; dùng cùng runtime thử nêu trên.
- Kiểm thử tích hợp: 1 pass với ảnh RGBA tổng hợp: import → OpenCV thực trên thread → duyệt → ghép → PNG đọc lại; source không đổi, alpha và pixel ngoài mask giữ nguyên. Lệnh thay `-s tests/unit` bằng `-s tests/integration` trong lệnh phía trên.
- AT-006/007/021/022/023: chưa thể đánh pass toàn bộ chỉ từ test tổng hợp này. G1 vẫn chưa đạt; UI, project bền vững, run folder, adapter contract, trường hợp lỗi và acceptance Windows không NVIDIA vẫn chưa hoàn thành.
