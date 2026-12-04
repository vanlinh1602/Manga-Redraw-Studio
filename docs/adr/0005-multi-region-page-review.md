# ADR-0005 — Duyệt composition nhiều vùng thử nghiệm

> [ADR-0007](0007-automatic-mask-grouping.md) đổi luồng UI mới sang một mask trang với nhóm xử lý tự động; region lịch sử và quy tắc ghép cũ vẫn giữ tương thích.

- Status: proposed; 04/12/2026. Quy định bắt buộc duyệt composition toàn trang đã được [ADR-0006](0006-optional-result-review.md) thay thế; các quyết định ghép, invalidation và tương thích lịch sử còn áp dụng. TASK-006/007; FR-011/016/019, NFR-001/002/007/010, AT-011/012/020/022/023.
- Bối cảnh: M0 chỉ cho duyệt một vùng; cần bảo đảm kết quả ghép nhiều vùng được duyệt toàn trang và không tái sử dụng approval sau thay đổi.
- Phương án: duyệt từng vùng độc lập, hoặc duyệt composition toàn trang. Chọn composition toàn trang vì overlap phụ thuộc thứ tự và một approval vùng không chứng minh ảnh cuối.
- Mỗi vùng dùng candidate hiện hành đã qua mask approval; yêu cầu mọi vùng có candidate. Ghép theo `(order_index,id)`, patch sau thắng trong overlap; mọi inference dùng baseline. Lưu revision, selection, hash ảnh và mask union; thay mask, candidate, thứ tự hoặc danh sách vùng đánh stale approval trang. Không tự chọn candidate khác khi thiếu.
- Store M0 marker 5 thêm bảng `m0_page_compositions`; backup/migration transaction từ v2/v3/v4. Approval một vùng cũ tiếp tục đọc được, không tạo approval trang giả. Manifest thử nhiều vùng version 2 liệt kê patch và provenance; manifest một vùng giữ version 1.
- Chưa hỗ trợ chọn nhiều candidate trong một vùng, đánh skip, mở project từ UI hoặc quality QC đầy đủ. Bằng chứng: [báo cáo](../benchmarks/2026-12-04-multi-region/report.md). Chưa tuyên bố G0/G1 pass.
