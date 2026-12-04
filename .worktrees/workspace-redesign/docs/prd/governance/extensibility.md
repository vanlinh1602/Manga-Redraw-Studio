# Mở rộng backend, exporter và compatibility

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Điểm mở rộng có chủ đích

- Backend mới (ví dụ model inpainting khác) triển khai cùng contract và contract tests; đăng ký capability/model/preset, không sửa RAW LOCK hay UI theo tên model.
- Detector mới trả annotation/mask proposal theo tọa độ source; có benchmark Hàn, không có quyền approve.
- Exporter mới sau v1 nhận composition đã QC, không nhận trực tiếp tensor từ model. Nếu định dạng lossy làm sai pixel ngoài mask thì không được gắn nhãn RAW LOCK.
- Công việc dịch/typesetting sau này là pipeline riêng với mask/approval layer riêng; không trộn text rasterization vào clean v1. Thiết kế hiện tại không xây framework plugin trước nhu cầu.
- Contract version và schema version tăng độc lập. Adapter không hiểu contract phải fail rõ; thay model registry/preset không làm sửa lịch sử job đã chạy. Dự án cũ mở sau update dùng baseline và provenance cũ, không tự regenerate bằng model mới.
