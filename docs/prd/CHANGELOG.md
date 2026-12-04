# Lịch sử thay đổi PRD

[Quản lý tài liệu](README.md) · [PRD](../../PRD.md)

## 1.8 — 04/12/2026

- Cho phép chọn nhiều mark, xem từng kết quả và Clean riêng; giữ candidate hợp lệ của mark không đổi. Store thử nghiệm v6 và giới hạn migration được mô tả tại [ADR-0008](../adr/0008-selective-mark-clean.md).

## 1.7 — 04/12/2026

- Theo yêu cầu chủ sản phẩm, luồng UI dùng một mask trang và tự nhóm các phần gần nhau thay cho danh sách quản lý vùng thủ công. Policy thử nghiệm 1, preset LaMa v2 và quy tắc tương thích được ghi tại [ADR-0007](../adr/0007-automatic-mask-grouping.md). Approved mask, RAW LOCK, GPU tuần tự, invalidation và no-overwrite không thay đổi; chưa tuyên bố gate pass hay chất lượng grouping đã được benchmark.

## 1.6 — 04/12/2026

- Theo yêu cầu chủ sản phẩm, không bắt buộc duyệt chất lượng kết quả trước xuất; review là tùy chọn và không được ghi nhận giả. Giữ duyệt mask, QC kỹ thuật, RAW LOCK, no-overwrite và cách ly kết quả cũ. Cập nhật FR-018 và AT-013/017/032; manifest M0 mới là v3 với `quality_review_status: not_checked`, giữ dữ liệu approval và manifest v1/v2 lịch sử. Không thay ngưỡng đánh giá holdout, không tuyên bố gate pass. Xem ADR-0006.

## Bổ sung thử nghiệm — 04/12/2026

- Store M0 version 5 thử nghiệm approval toàn trang nhiều region và manifest nhiều patch version 2; giữ đường đọc approval một region cũ, không thay phạm vi gate.
- Ghi nhận extension tile plan v1 của LaMa adapter 0.2 và tương thích request crop nhỏ; chưa thay đổi phạm vi, gate hoặc ngưỡng nghiệm thu.

## 1.5 — 03/12/2026

- Chủ sản phẩm chuyển các giai đoạn G0–G4 sang Windows NVIDIA GPU; Clean CPU và máy không GPU hoãn sau v1. ADR-0003 thay ADR-0001; FR-007/NFR-016 và AT-007/031 được giữ lịch sử và hoãn, thêm NFR-017/AT-032. G1 cần LaMa GPU; không thay RAW LOCK hoặc ngưỡng QC.

## 1.4 — 03/12/2026

- Chủ sản phẩm xác nhận tám thư mục corpus là tám chương độc lập và chấp nhận ngưỡng chất lượng trước holdout theo ADR-0002. Chưa có kết quả holdout hoặc gate pass.

## 1.3 — 03/12/2026

- Chủ sản phẩm yêu cầu cấu trúc repository theo hình tham chiếu; giữ ranh giới lõi ảnh và backend, không thay layout portable hay contract.

## 1.2 — 03/12/2026

- Chủ sản phẩm chấp nhận hỗ trợ nhiều cấu hình Windows; CPU Clean không cần GPU NVIDIA, AI GPU AMD/Intel để sau v1. Thêm NFR-016 và AT-031; cấu hình tối thiểu chờ kiểm thử.

## 1.1 — 03/12/2026

- Chia bản PRD 1.0 thành tài liệu theo nhóm chủ đề; PRD.md trở thành tổng quan và mục lục.
- Giữ nguyên định nghĩa yêu cầu và các ID FR/NFR/AT/PERF/RISK/DEC.
- Thay tham chiếu số mục của bản một file bằng liên kết tương đối giữa các đặc tả.
- Thêm backlog theo G0–G4, quy tắc bảo trì tài liệu, mẫu ADR/benchmark/handoff và cầu nối CLAUDE.md.
- Đồng bộ AGENTS.md theo cấu trúc mới. Không bổ sung kết quả benchmark hoặc tuyên bố code đã hoàn thành.

## 1.0 — 03/12/2026

Bản PRD đầy đủ đầu tiên, dựa trên cuộc trao đổi “Công cụ redraw truyện” và yêu cầu Manga Redraw Studio; có AGENTS.md đi kèm. Chưa có triển khai/benchmark được xác minh.
