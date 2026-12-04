# ADR-0008: Chọn và xử lý từng mark

Trạng thái: chấp nhận theo yêu cầu người dùng, 04/12/2026. Thay thế phần một attempt cho cả trang của [ADR-0007](0007-automatic-mask-grouping.md); policy nhóm vẫn giữ nguyên.

## Bối cảnh và lựa chọn

Người dùng cần xem kết quả từng mark, chọn một hoặc nhiều mark để Clean và giữ các kết quả trước đó. Xử lý lại toàn bộ mask khiến mất quyền chọn và có thể thay đổi kết quả đã chấp nhận. Không phục hồi danh sách region thủ công; thay vào đó dùng các nhóm tự động từ mask trang.

## Quyết định

- Tách mask theo policy 1 (liên thông 8 hướng, khoảng trống Chebyshev tối đa 16 pixel, bắc cầu). Mask con là phân hoạch của mask trang, không nới quyền ghi. ID theo nội dung và bbox; tối đa 512 nhóm trong phiên bản thử nghiệm.
- Danh sách cho phép chọn nhiều mark, chuyển tới vị trí, xem RAW/kết quả riêng và Clean. Nút Clean chính xử lý các mark được chọn; nếu không có mark được chọn thì xử lý tất cả. Mỗi mark là một attempt riêng chạy tuần tự từ RAW gốc.
- Mark không đổi giữ candidate hợp lệ khi mark khác được Clean hoặc sửa; mark bị thay đổi, gộp hay tách không dùng candidate cũ. Mark chưa có kết quả giữ RAW. Các candidate đã xong vẫn được giữ khi một mark khác lỗi hoặc hủy; kết quả trễ/stale không được nhận. Export chặn khi job đang chạy hoặc chờ nhận, và vẫn kiểm tra RAW LOCK.
- Store M0 version 6 thêm nhóm và liên kết mask cha/con; migrate có backup từ version 2–5. Dữ liệu lịch sử được giữ; project có candidate cũ ở region trang hoặc nhiều region không tự chuyển sang mô hình mark. UI chưa hỗ trợ mở lại project.

## Hệ quả và bằng chứng

FR-005/006/008/010/011/015/019/024, NFR-001/002/007/010/013, AT-005/006/010–012/016/022/023/026/032 tùy phạm vi. Test unit, integration và Qt dùng backend kiểm thử, không chứng minh chất lượng hoặc tốc độ GPU. Chưa benchmark ảnh dài, DPI, grouping, model thật hoặc portable/offline; G0/G1 chưa được tuyên bố pass. Đồng bộ nhóm hiện tạo mask độ phân giải gốc và có thể làm UI chậm với ảnh dài/nhiều mark; cần đo và tối ưu trước nghiệm thu hiệu năng. Khi sửa mask trang, phải Clean lại sau khi duyệt snapshot để đồng bộ các mark; candidate cũ vẫn được giữ trong store nhưng không được ghép khi snapshot chưa hợp lệ.
