# Manga Redraw Studio — PRD

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản bộ PRD | 1.8 — chọn và xử lý từng mark |
| Ngày cập nhật | 04/12/2026, múi giờ Việt Nam |
| Nền tảng | Windows 11 x64, GPU NVIDIA/CUDA tương thích, Python/PySide6 portable, AI local |
| Máy tham chiếu | Intel Core i7 thế hệ 14, RAM 64 GB, RTX 4060 Ti 16 GB; không phải cấu hình bắt buộc |
| Người quyết định sản phẩm | Chủ repository / người dùng sở hữu máy đích |
| Trạng thái triển khai | Chưa xác minh; không kèm code sản phẩm, checkpoint, corpus hoặc benchmark |

## Mục tiêu sản phẩm

Bàn làm việc desktop tiếng Việt để clean/redraw truyện, ưu tiên Korean SFX và ảnh dài. Người dùng đánh dấu trên mask trang; ứng dụng tự nhóm các mark, cho phép chọn một hoặc nhiều mark để Clean và xem thay đổi riêng. Kết quả của mark đã Clean được giữ khi xử lý mark khác; mark chưa xử lý giữ ảnh gốc. Có thể xem kết quả trước khi xuất PNG; duyệt chất lượng thủ công không còn là điều kiện xuất. Pixel ngoài hợp mask đã duyệt của các patch được chọn phải giữ nguyên tuyệt đối; source và output cũ không bị ghi đè. Clean CPU và máy không GPU để sau v1.

Các thông số FLUX Q5/Q4, VRAM, tốc độ, chất lượng và thời gian phát triển là giả thuyết hoặc mục tiêu cho đến khi có bằng chứng. PRD không chứng nhận đã benchmark trên máy đích.

## Bắt đầu từ đâu

1. Đọc [AGENTS.md](AGENTS.md), [phạm vi](docs/prd/product/scope.md) và [RAW LOCK](docs/prd/engineering/raw-lock.md).
2. Tìm FR/NFR cần làm trong hai danh mục yêu cầu, rồi đọc contract và AT tương ứng.
3. Chọn công việc trong [backlog](docs/prd/delivery/backlog.md), tuân theo [gates](docs/prd/delivery/roadmap.md).
4. Thay quyết định ở [ADR](docs/adr/README.md), lưu bằng chứng ở [benchmarks](docs/benchmarks/README.md), bàn giao theo [mẫu handoff](docs/handoffs/TEMPLATE.md).

## Cấu trúc tài liệu

Mỗi chủ đề có một file nguồn duy nhất. Các mô tả ngắn tại trang này chỉ để điều hướng; định nghĩa chính thức nằm trong các file liên kết. ID FR/NFR/AT/PERF/RISK/DEC của bản 1.0 được giữ nguyên.

## Sản phẩm

- [Tổng quan sản phẩm và tiêu chuẩn thành công](docs/prd/product/overview.md)
- [Phạm vi, ưu tiên và non-goals](docs/prd/product/scope.md)
- [Luồng người dùng, giao diện và chế độ xử lý](docs/prd/product/user-workflow.md)

## Yêu cầu

- [Yêu cầu chức năng](docs/prd/requirements/functional.md)
- [Yêu cầu phi chức năng](docs/prd/requirements/non-functional.md)

## Kỹ thuật

- [RAW LOCK, baseline và quyền ghi pixel](docs/prd/engineering/raw-lock.md)
- [Kiến trúc ứng dụng và tổ chức mã nguồn](docs/prd/engineering/architecture.md)
- [Contracts ảnh, backend và tích hợp ComfyUI](docs/prd/engineering/backend-contracts.md)
- [Pipeline ảnh dài và crop stitch](docs/prd/engineering/crop-stitch.md)
- [Batch, trạng thái, checkpoint và recovery](docs/prd/engineering/jobs-and-recovery.md)
- [Thư mục portable và dữ liệu tự chứa](docs/prd/engineering/portable-layout.md)
- [Giới hạn input và an toàn archive](docs/prd/engineering/input-security.md)
- [Schema project, request, model registry và manifest](docs/prd/engineering/data-schema.md)
- [Lưu trữ, no overwrite, export và migration](docs/prd/engineering/storage-export.md)

## Chất lượng và nghiệm thu

- [Phần cứng, preset thử nghiệm và benchmark](docs/prd/quality/performance.md)
- [Corpus và đánh giá chất lượng Korean SFX](docs/prd/quality/korean-sfx.md)
- [Acceptance tests và truy vết yêu cầu](docs/prd/quality/acceptance-tests.md)

## Phát triển và quản trị

- [Roadmap, mốc phát triển và gate nghiệm thu](docs/prd/delivery/roadmap.md)
- [Definition of Done và công việc khởi đầu](docs/prd/delivery/definition-of-done.md)
- [Risk register và trách nhiệm xử lý](docs/prd/governance/risks.md)
- [Giấy phép, quyền sử dụng và điều kiện phân phối](docs/prd/governance/licenses.md)
- [Mở rộng backend, exporter và compatibility](docs/prd/governance/extensibility.md)
- [Quyết định hiện hành và việc chưa chốt](docs/prd/governance/decisions.md)

- [Backlog triển khai theo gate](docs/prd/delivery/backlog.md)
- [Nguồn yêu cầu và trạng thái bằng chứng](docs/prd/governance/documentation.md)
- [Quy tắc quản lý tài liệu](docs/prd/README.md)
- [Lịch sử thay đổi](docs/prd/CHANGELOG.md)
