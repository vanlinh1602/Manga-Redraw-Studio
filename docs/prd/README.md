# Quản lý và mở rộng bộ PRD

[PRD tổng quan](../../PRD.md) · [Lịch sử thay đổi](CHANGELOG.md)

## Bố cục và nguồn sự thật

| Nhóm | Trách nhiệm |
|---|---|
| `product/` | Người dùng, mục tiêu, scope, workflow, UI và chế độ xử lý |
| `requirements/` | Danh mục FR/NFR; định nghĩa yêu cầu và liên kết tới AT |
| `engineering/` | RAW LOCK, kiến trúc, contracts, pipeline, job, schema và portable/storage/security |
| `quality/` | Hiệu năng, corpus Korean SFX, rubric và acceptance tests |
| `delivery/` | Roadmap/gates, Definition of Done, backlog và trạng thái công việc |
| `governance/` | Nguồn yêu cầu, rủi ro, giấy phép, khả năng mở rộng và quyết định |
| `../adr/` | Quyết định kỹ thuật thực sự đã đề xuất/chấp nhận/thay thế |
| `../benchmarks/` | Kết quả đo thực tế và môi trường tái lập |
| `../handoffs/` | Bàn giao theo nhiệm vụ/phiên làm việc |

Không copy toàn bộ một đặc tả sang file khác. File nguồn định nghĩa chi tiết; những nơi cần tham chiếu dùng link tương đối và ID. `PRD.md` là mục lục; `AGENTS.md` là quy tắc làm việc, không phải bộ yêu cầu thứ hai. Bản monolith 1.0 không nằm trong bộ tài liệu hoạt động này.

## Quy trình thay đổi

1. Xác định yêu cầu/decision bị ảnh hưởng và đọc file nguồn, caller, contract, tests liên quan.
2. Sửa định nghĩa ở file sở hữu chủ đề. Yêu cầu mới dùng ID tiếp theo: FR-029, NFR-016, AT-031, PERF-08, RISK-11 hoặc DEC-013; kiểm lại ID mới nhất trước khi cấp.
3. Cập nhật test/traceability/backlog và liên kết chéo. Nếu bỏ yêu cầu, giữ ID với trạng thái deprecated và lý do, không tái sử dụng.
4. Thay contract/schema/hành vi tương thích hoặc quyết định có tác động lớn: thêm ADR, ghi version/migration, cập nhật quyết định hiện hành.
5. Thay scope, gate hoặc threshold: ghi ai chấp nhận, ngày và tác động. Không hạ tiêu chuẩn sau benchmark mà che kết quả theo ngưỡng cũ.
6. Cập nhật `CHANGELOG.md`, metadata version ở PRD nếu tạo phiên bản bộ tài liệu mới, và AGENTS nếu quy trình thay đổi.
7. Kiểm link tương đối, ID, Markdown/JSON và sự nhất quán. Việc tài liệu hợp lệ không đồng nghĩa acceptance test ứng dụng đã pass.

## Trạng thái và bằng chứng

Backlog dùng: `planned`, `in_progress`, `blocked`, `done`, `cancelled`. Mọi task mới hiện là planned vì chưa xác minh code. Done cần link commit/PR, test và artifact; không đánh done bằng cách đã tạo file mô tả. Gate chỉ pass theo roadmap, độc lập với việc đã hoàn thành task giấy tờ.

Benchmark/test report dùng `not_run`, `pass`, `fail`, `skipped`; số chưa đo là null, không là 0. Quyết định dùng `proposed`, `accepted`, `superseded`, `rejected`; mẫu ADR là proposed, không mặc nhiên accepted. Bộ tài liệu phân biệt ràng buộc sản phẩm, lựa chọn khởi điểm, mục tiêu chưa đo và bằng chứng thực tế.

## Quy ước đặt file

Tên file ASCII `kebab-case.md`, tiêu đề tiếng Việt rõ chủ đề. Mỗi file một chủ đề; tách khi việc sửa thường chạm hai trách nhiệm độc lập hoặc quá dài khó review. Khi đổi tên/chuyển file phải sửa mọi backlink. Thư mục bổ trợ chỉ thêm khi có nội dung thật; không cần scaffold package sản phẩm để khớp cây kiến trúc.

Không lưu model/runtime/truyện hoặc ảnh riêng tư trong docs. Dùng sample-id/hash và manifest đã lọc thông tin; binary corpus nằm ngoài Git. Các path trong tài liệu là cấu trúc dự kiến trừ các file Markdown thực có trong bộ này.
