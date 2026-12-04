# Lưu trữ, no overwrite, export và migration

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## No overwrite, atomicity và migration

Mỗi export dùng run-id duy nhất và tạo directory theo cơ chế create-new; hai tên nguồn `a.jpg` và `a.png` cùng đổi sang PNG phải được ánh xạ deterministically có suffix theo page-id, ghi mapping trong manifest, không ghi đè. Giữ subfolder và xử lý case-insensitive collision trước chạy. Output source name bất hợp lệ trên Windows được sanitize + suffix và ghi tên gốc trong metadata project.

Ghi PNG vào temp **cùng filesystem với đích**, flush/đóng file, decode lại, QC, rồi publish bằng thao tác không replace file đã tồn tại. Nếu đích xuất hiện giữa kiểm tra và publish, báo collision và chọn tên/run mới; không chỉ `exists()` rồi ghi bằng chế độ truncate. Run đang dở không là kết quả hoàn chỉnh; recovery có thể đánh partial và giữ các PNG đã commit. Không dùng replace-overwrite với output; atomic replace chỉ được dùng cho metadata mutable có backup khi cần. DB transaction không làm file PNG tự bền vững.

Trước migration: đóng writer khác, backup DB và toàn bộ file cần đổi, transaction/version bump sau kiểm integrity; failure rollback và giữ backup. Gói backup DB phải nhất quán với chế độ journal đang dùng, không copy một file SQLite còn WAL đang ghi. Project có schema mới hơn không được tự downgrade. Không xóa artifact đang tham chiếu từ composition/export để giảm dung lượng.

## Tài liệu liên quan

- [RAW LOCK, baseline và quyền ghi pixel](raw-lock.md)
- [Schema project, request, model registry và manifest](data-schema.md)
- [Acceptance tests và truy vết yêu cầu](../quality/acceptance-tests.md)
