# ADR-0001 — Hỗ trợ nhiều cấu hình Windows

- Status: superseded bởi [ADR-0003](0003-nvidia-gpu-first.md).
- Ngày: 03/12/2026.
- Người quyết định: chủ sản phẩm.
- Liên quan: DEC-013, FR-007, FR-028, NFR-016, AT-031.

## Bối cảnh

Máy i7/RTX 4060 Ti là cấu hình tham chiếu; sản phẩm cần dùng được trên nhiều cấu hình Windows. Chưa có benchmark hoặc cấu hình tối thiểu được xác minh.

## Phương án

Yêu cầu NVIDIA cho mọi chức năng sẽ loại máy không có GPU này. Hỗ trợ AI GPU AMD/Intel ngay mở rộng phạm vi runtime và kiểm thử chưa có bằng chứng.

## Quyết định

Mở ảnh, chỉnh mask và Clean OpenCV chạy CPU không cần GPU NVIDIA. Ưu tiên AI GPU NVIDIA; AI GPU AMD/Intel để sau v1. AI không khả dụng không chặn luồng CPU.

## Ảnh hưởng

Runtime và UI phải hoạt động khi thiếu AI; kiểm thử AT-031 trên Windows không có NVIDIA. Không thay contract dữ liệu hoặc giảm RAW LOCK. Cấu hình tối thiểu và hiệu năng công bố sau kiểm thử; không có migration vì chưa có triển khai được xác minh.

## Bằng chứng và nghiệm thu

Quyết định do chủ sản phẩm xác nhận trong phiên làm việc. AT-031 và benchmark: not_run; cần máy Windows đại diện và báo cáo thực tế.
