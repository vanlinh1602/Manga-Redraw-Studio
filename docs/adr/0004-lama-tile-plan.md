# ADR-0004 — Tile plan thử nghiệm cho LaMa

> [ADR-0007](0007-automatic-mask-grouping.md) bổ sung grouping trước tile cho preset mới; tile plan v1 và semantics request cũ vẫn áp dụng.

- Status: proposed; ngày 04/12/2026. Liên quan TASK-006, FR-010/011/016, NFR-001/010, AT-010/011/012/023/032.
- Bối cảnh: mask có bbox lớn hơn giới hạn 1024 px của inference LaMa M0 bị từ chối, cản trở ảnh dài. RAW LOCK và approval vẫn là quyền ghi duy nhất.
- Phương án: giảm kích thước crop, từ chối crop lớn hoặc chia crop gốc thành tile. Giảm kích thước làm thay đổi chi tiết inference; từ chối không đáp ứng nhu cầu ảnh dài. Thử chia tile không resize, tối đa 1024 px với overlap 64 px; context 32 px vẫn được cộng ở biên crop chung.
- Quyết định thử nghiệm: tile plan version 1, thứ tự hàng rồi cột, bỏ tile mask rỗng, mỗi tile lấy từ cùng crop nguồn; ghép trung bình số nguyên tại overlap và đưa về kích thước crop nguồn. Không tự áp candidate nếu một tile lỗi/hủy. UI yêu cầu xem đường nối; compositor và kiểm tra PNG vẫn chặn thay đổi ngoài approved mask và giữ alpha.
- Compatibility: adapter 0.2 tiếp tục nhận request v1 crop nhỏ cũ; request crop lớn cần ba trường tùy chọn tile size/overlap/version trong crop plan và ghi fingerprint. Store M0 version 4 không đổi; provenance cũ không được bổ sung dữ liệu giả. Version tile không biết bị từ chối.
- Hậu quả: ảnh/tổng bộ đệm trung gian vẫn theo kích thước crop, chưa benchmark RAM trên ảnh cực dài; overlap 64 là thông số thử nghiệm, chưa đánh giá chất lượng seam hoặc SFX. Không tuyên bố G0/G1 pass hoặc model/weight được phép phân phối. Bằng chứng xem [báo cáo tile](../benchmarks/2026-12-04-lama-tiles/report.md).
