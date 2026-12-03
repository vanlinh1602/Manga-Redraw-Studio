# ADR-0003 — Phạm vi Windows NVIDIA GPU trước

- Status: accepted.
- Ngày: 03/12/2026.
- Người quyết định: chủ sản phẩm.
- Liên quan: DEC-013/014, FR-007/008/013/022, NFR-016/017, AT-007/008/031/032, G0–G4.
- Thay thế: [ADR-0001](0001-windows-hardware-support.md) về hỗ trợ phần cứng trong các giai đoạn hiện tại.

## Bối cảnh và phương án

Chủ sản phẩm yêu cầu tập trung máy có GPU, hoãn máy không GPU hoặc chạy CPU ra ngoài các giai đoạn đang triển khai. Các model hiện định hướng CUDA/NVIDIA; hỗ trợ GPU AMD/Intel vốn cũng để sau. Có thể giữ G1 dựa trên CPU hoặc đưa một backend GPU thật vào G1; chọn phương án sau để gate đầu tiên phản ánh phạm vi mới.

## Quyết định

G0–G4 và v1 nhắm Windows với GPU NVIDIA/CUDA tương thích được xác minh. G1 cần luồng LaMa GPU thật từ mask đã duyệt tới PNG được hậu kiểm. FR-007/AT-007 về OpenCV CPU và NFR-016/AT-031 về máy không NVIDIA được bảo lưu, hoãn sau v1; không đổi nghĩa ID hoặc đánh pass. Clean CPU, máy không GPU và backend GPU AMD/Intel không thuộc các giai đoạn hiện tại.

CPU vẫn được dùng cho UI, I/O, xử lý ảnh/compositor, kiểm thử lõi hoặc các tính toán phụ trợ trên máy có GPU. Các phép thử CPU trước đây là bằng chứng lịch sử, không chứng minh luồng GPU. Không âm thầm fallback inference từ GPU sang CPU khi GPU thiếu/OOM; báo trạng thái có hành động. Không có yêu cầu xóa code CPU hiện hữu.

## Ảnh hưởng và nghiệm thu

G1 thêm FR-008 và AT-008/032, loại AT-007/031 khỏi gate hiện tại; G2 vẫn cần detector/review/project, G3 FLUX, G4 batch/portable. G0 tiếp tục cần corpus, quyền model, benchmark và QC theo roadmap; được làm song song phần độc lập nhưng không tuyên bố pass khi thiếu bằng chứng. RAW LOCK, no overwrite, offline, license, tính toàn vẹn và các ngưỡng chất lượng không thay đổi.

GPU tương thích, driver, VRAM và cấu hình tối thiểu phải được công bố theo bằng chứng thực; RTX 4060 Ti là máy tham chiếu, không bảo đảm mọi model vừa VRAM. Thay đổi phạm vi không làm thay schema hay yêu cầu migration. Các smoke LaMa GPU trong [báo cáo](../benchmarks/2026-12-03-lama-cuda-crops/report.md) chỉ là khảo sát, chưa có AT-008/032 pass.
