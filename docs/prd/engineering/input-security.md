# Giới hạn input và an toàn archive

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Giới hạn input khởi điểm

Giới hạn an toàn v1: tối đa 100.000.000 pixel/ảnh, một cạnh tối đa 100.000 pixel; archive tối đa 10.000 entry, tổng kích thước khai báo và thực giải nén 20 GiB, tỉ lệ giải nén tối đa 100:1. Kiểm cả trước và trong streaming; không tin header. Đây là policy ban đầu, phải stress test tại G4. Vượt giới hạn phải từ chối cụ thể, không tự downscale. Chỉ nới sau đo RAM/disk và cập nhật test.

Archive không cho absolute path, `..`, drive/UNC path, symlink/reparse link, alternate data stream, tên thiết bị Windows hoặc path collision khi so không phân biệt hoa thường. Giải nén từng file ảnh vào staging project, kiểm đường dẫn sau resolve; không gọi shell. File không phải ảnh bỏ qua có báo cáo; archive lỗi/hết quota rollback phần import chưa commit. Kiểm page count và memory trước decode để ngăn decompression bomb.
