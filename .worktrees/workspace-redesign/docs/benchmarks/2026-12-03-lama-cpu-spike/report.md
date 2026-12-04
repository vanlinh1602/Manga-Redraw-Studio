# Big LaMa — smoke CPU thử nghiệm

- Trạng thái: smoke model thật trên dữ liệu tổng hợp, **không phải AT-008 pass**, chất lượng hay adapter ứng dụng. Ngày 03/12/2026; commit nền `0d1aa98`, workspace chưa commit. FR-008/022/028, NFR-011/012, AT-008/018: mới khảo sát một phần.
- Checkpoint Big LaMa Places2 có SHA-256 `fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423`; config có hash trong [metrics](metrics.json). Kiến trúc lấy từ mã [LaMa upstream](https://github.com/advimman/lama) commit `786f5936b27fb3dacd2b1ad799e4de968ea697e7`, chưa tích hợp vào app.
- Windows 11 build 26300, i7-14700K, Python nhúng 3.12.10, PyTorch 2.7.1+cpu float32, 4 thread. Ảnh gradient 128×128 và mask vuông 32×32 tổng hợp; một lượt cold. Load generator 699,793 ms; inference 355,078 ms; output shape 1×3×128×128, hữu hạn, 989 tensor generator được nạp strict. Không suy hiệu năng ảnh thực, GPU hoặc chất lượng từ một lượt.

## Phương pháp và trust boundary

Checkpoint upstream chứa metadata Lightning/OmegaConf; `torch.load(weights_only=True)` từ chối checkpoint gốc. [Script thử](probe.py) kiểm hash chính xác checkpoint/config và commit nguồn, xác định prefix pickle chứa state_dict của đúng checkpoint đã pin, từ chối global ngoài danh sách tensor đơn giản, chép lại zip sang file mới trong `temp/` không chứa metadata huấn luyện, rồi mới gọi `torch.load(..., weights_only=True)`. Không gọi `weights_only=False`, không thực thi config checkpoint. Đây là phép chuyển đổi chỉ dành cho đúng hash, không phải importer tổng quát hay bảo đảm an toàn với checkpoint khác.

Script khởi tạo generator theo config đã kiểm hash, nạp trọng số strict và chạy forward thật. Hai import upstream không dùng trong config này được thay bằng đối tượng báo lỗi nếu gọi: spatial transform và utility `get_shape`. Không có mock cho model/forward. Không gọi mạng khi inference; chưa có giám sát mạng toàn hệ thống. Archive tạm đã tạo trong `temp/`; không commit hay phân phối nó.

## Chưa thực hiện

GPU, VRAM/RAM peak, 5 vùng đại diện, chất lượng, UI, cancel/stale, adapter contract, portable, license phân phối và nghiệm thu: not_run. Torch CPU và các dependency mới cài là runtime thử, chưa có lockfile wheel/hash đầy đủ. FLUX vẫn thiếu CLIP/T5 encoder, runtime và workflow. Tạm hoãn chuẩn bị corpus theo yêu cầu của chủ sản phẩm không thay điều kiện qua G0.
