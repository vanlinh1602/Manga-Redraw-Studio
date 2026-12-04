# ADR-0006 — Không bắt buộc duyệt chất lượng kết quả để xuất

- Status: accepted, 04/12/2026; chủ sản phẩm yêu cầu bỏ bước duyệt kết quả.
- FR/NFR/AT liên quan: FR-006/011/016/018/019/020; NFR-001/002/010; AT-006/011/013/017/022/023/032.
- Thay thế một phần ADR-0005: điều kiện duyệt chất lượng toàn trang trước xuất; không thay thứ tự ghép hoặc quy tắc stale.

## Bối cảnh và phương án

Luồng M0 yêu cầu người dùng duyệt mask trước inference và trước đây còn yêu cầu duyệt chất lượng composition trước xuất. Chủ sản phẩm yêu cầu bỏ bước duyệt kết quả. Có thể giữ nút duyệt bắt buộc, tự ghi nhận đã duyệt, hoặc cho xuất kết quả hiện hành hợp lệ mà không ghi nhận đã review. Chọn phương án cuối để không bịa sự xác nhận của người dùng.

## Quyết định

Người dùng được xuất candidate hiện hành khi mask đã duyệt và toàn bộ kiểm tra kỹ thuật cần thiết đạt. Xem hoặc so sánh chất lượng là tùy chọn; kết quả chưa có review không được hiển thị hoặc ghi nhận như đã review. Những lỗi kỹ thuật như RAW LOCK, alpha, kích thước, integrity, stale và no-overwrite vẫn chặn xuất; không fallback hoặc bypass. Đổi mask, candidate, thứ tự hoặc danh sách vùng vẫn vô hiệu hóa kết quả/QC liên quan, và mọi vùng được ghép phải có candidate hiện hành hợp lệ.

Việc không bắt buộc review có thể để lọt lỗi nét, nội dung, chữ sót hoặc seam bên trong mask, kể cả ở mặt/tay/tóc; RAW LOCK không đánh giá chất lượng nghệ thuật. Người dùng có thể kiểm tra trước khi xuất. Yêu cầu reviewer và ngưỡng của benchmark Korean SFX vẫn áp dụng cho đánh giá holdout, không tự chứng nhận chất lượng sản phẩm.

## Ảnh hưởng và tương thích

UI bỏ bước duyệt kết quả, giữ thao tác xem/so sánh. Export kiểm tra composition hiện hành thay vì đòi bản ghi chấp thuận; không ghi approval giả. Store M0 giữ schema/marker hiện có và các bảng, cột approval lịch sử để đọc tương thích, không xóa hoặc viết lại dữ liệu cũ. Manifest M0 mới dùng version 3 với `quality_review_status: not_checked` cho output chưa review và selection/provenance một hoặc nhiều vùng; manifest v1/v2 hiện có được giữ nguyên, không overwrite. Consumer cần phân biệt version và không diễn giải `not_checked` là accepted.

PRD, UI, test và tài liệu liên quan thay đồng bộ. Nếu thực tế triển khai khác contract, sửa tài liệu trước khi báo hoàn thành; không suy từ mock ra hiệu năng hoặc chất lượng model.

## Bằng chứng và nghiệm thu

Kiểm thử cần chứng minh xuất được một/nhiều vùng có candidate hiện hành mà không có approval chất lượng; giữ RAW LOCK sau decode PNG, source/alpha bất biến, no-overwrite, stale/cancel/late-result và từ chối thiếu candidate/mask chưa duyệt. Cần kiểm tra đọc tương thích project/manifest cũ. GPU/model thật, corpus holdout và gate: **not_run** cho quyết định này cho đến khi có report riêng.
