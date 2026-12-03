# Kết quả benchmark và kiểm thử thực tế

[Kế hoạch hiệu năng](../prd/quality/performance.md) · [Korean SFX](../prd/quality/korean-sfx.md) · [Mẫu report](TEMPLATE.md)

Hiện chưa có benchmark sản phẩm trên máy đích trong bộ tài liệu này. Mẫu report không là kết quả đo.

Mỗi run thật đặt ở `<date>-<run-id>/`, có report theo mẫu, manifest/hash corpus, thông tin môi trường, params/model/workflow hashes, raw metrics CSV/JSON và failure list. Giữ ảnh truyện có bản quyền ngoài Git; chỉ tham chiếu sample-id/hash và vị trí private được phép.

Thiếu phép đo dùng not_run và null; không điền 0. Tách load/warmup/inference/end-to-end, candidate đầu/best-of-4 và từng nhóm khó. Link report từ task/ADR/gate tương ứng; dữ liệu của máy/model khác không tự chứng nhận máy đích.
