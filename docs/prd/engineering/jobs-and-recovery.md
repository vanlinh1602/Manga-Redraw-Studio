# Batch, trạng thái, checkpoint và recovery

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Trạng thái, approval và tính lặp an toàn

Job: `queued → running → succeeded | failed | cancelled | interrupted`. `cancel_requested` là cờ khi đang chạy, chưa phải trạng thái cuối. Resume tạo **attempt mới** cho interrupted/failed/cancelled khi người dùng yêu cầu; không sửa lịch sử attempt cũ. Từng region có `draft → mask_approved → processing → candidate_ready`; đánh giá chất lượng có thể được ghi riêng khi thực sự thực hiện, không là điều kiện xuất. Trạng thái trang là tổng hợp từ vùng và QC: `imported`, `editing`, `processing`, `needs_review`, `ready_to_export`, `exported`, `failed`; cảnh báo review không đồng nghĩa đã duyệt.

`ready_to_export` chỉ khi mọi vùng dự định sửa có mask approval hợp lệ, candidate được chọn và QC kỹ thuật pass trên composition hiện tại; không cần chấp thuận chất lượng thủ công. Vùng không muốn sửa phải đánh dấu skipped có lý do. Thay mask/source/backend parameters/candidate/order làm stale đúng các artifact phụ thuộc và thu hồi page approval lịch sử; không được xuất bản composition khác bằng QC cũ. Thay threshold cảnh báo không được sửa kết quả RAW LOCK.

Batch pause = dừng nhận vùng mới sau checkpoint hiện tại; UI ghi “đang chờ vùng hiện tại xong”. Cancel cố gắng dừng job hiện tại theo capability, không xóa kết quả đã commit. Với batch có vùng chưa duyệt mask, đánh `needs_review`, không tự sinh ảnh tại vùng đó. Xuất batch mặc định chỉ trang đủ điều kiện kỹ thuật; báo rõ danh sách còn lại, không gọi toàn run đã hoàn tất.

Scheduler có một GPU lease toàn app, một worker inference nặng cùng lúc; OCR GPU cũng phải xin lease. CPU thumbnail và xử lý phụ trợ có concurrency hữu hạn và memory budget; Clean OpenCV CPU hoãn sau v1. Không cho hai app mở cùng project để ghi; project lock chứa PID/instance và quy trình kiểm tra stale lock, không xóa lock chỉ vì nó tồn tại.

Mỗi submit có `request_fingerprint = hash(source, mask revision/hash, crop plan, backend/model/workflow versions, resolved params, seed)`, và attempt_id riêng. Request mới chọn random seed phải resolve thành số trước fingerprint. Retry network ưu tiên reconcile handle/history. Một candidate chỉ ingest một lần theo attempt/backend_job_id. Đủ job succeeded chưa có nghĩa page accepted hoặc export succeeded.

Với mask trang được tự phân nhóm, một attempt gắn snapshot approved mask/revision. Các nhóm chạy tuần tự trong attempt; không công bố candidate một phần nếu bất kỳ nhóm lỗi, bị hủy, timeout hay snapshot đã stale. Tiến độ chỉ báo số nhóm đã xử lý thực tế nếu có; khi không có sự kiện thì dùng trạng thái không xác định. Fingerprint pin grouping policy/params; provenance giữ các crop/model/device/tile thực tế. Xem [ADR-0007](../../adr/0007-automatic-mask-grouping.md).

## OOM, timeout, crash

- GPU OOM: giải phóng model/tensor của job, giữ UI và project; tối đa **một retry tự động** với cùng resolved parameters sau xác nhận worker phục hồi. Nếu vẫn lỗi thì failed, cho người dùng chọn preset nhỏ hơn/offload và tạo attempt mới. Không âm thầm giảm kích thước/steps/precision, đổi model hoặc nối candidate chất lượng thấp.
- Timeout: ngừng chờ chủ động nhưng đối soát trạng thái backend; không đánh succeeded/cancelled nếu chưa có bằng chứng. Nếu app không xác định được trạng thái thì interrupted và cách ly kết quả tới muộn.
- Crash: ghi candidate file tạm rồi rename thành artifact immutable, transaction DB lưu tham chiếu sau khi artifact hợp lệ. Crash ở giữa có thể để file orphan, không được tạo DB trỏ tới file nửa ghi. Khi mở lại, integrity scan, giữ các job xong, đánh running cũ interrupted và chỉ retry phần thiếu.
- DB và file không có một transaction chung: recovery phải đối chiếu hash/trạng thái, không giả định atomic toàn project. Disk-full khi save/export giữ bản commit cũ, báo dung lượng cần thêm.

## Tài liệu liên quan

- [Schema project, request, model registry và manifest](data-schema.md)
- [Lưu trữ, no overwrite, export và migration](storage-export.md)
- [Roadmap, mốc phát triển và gate nghiệm thu](../delivery/roadmap.md)
