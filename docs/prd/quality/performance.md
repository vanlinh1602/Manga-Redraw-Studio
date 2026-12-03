# Phần cứng, preset thử nghiệm và benchmark

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

Máy i7/RTX 4060 Ti là cấu hình tham chiếu, không phải bằng chứng mọi model chạy vừa. G0–G4 nhắm NVIDIA GPU/CUDA tương thích; cấu hình tối thiểu và hiệu năng trên các máy khác chỉ công bố sau kiểm thử thực tế. G0 ghi đúng model GPU, driver, Windows build, CPU, dung lượng đĩa và runtime đã thử. Không cần mặc định yêu cầu nâng GPU; chỉ quyết định sau spike.

## Preset FLUX để thử, không phải preset tối ưu

Các thông số kế thừa ý tưởng từ chat: FLUX.1 Fill GGUF Q5 hoặc Q4, T5 FP8, VAE tương thích, crop tối đa khởi điểm 1024 × 1024, batch model=1, 25–35 steps, guidance khoảng 30, Euler, scheduler Simple/Beta nếu workflow hỗ trợ; context 64–128 px, grow trước duyệt 4–12 px, feather trong mask 2–6 px. **Toàn bộ là trial**, phải validate input/node/checkpoint tại G0 và ghi thông số thực vào provenance. Không suy ra Q5_1 hoặc quantization cụ thể hoạt động chỉ từ tên repo.

ComfyUI-GGUF cung cấp hỗ trợ quantization cho một số model native; mức tương thích của pipeline Fill, encoder/VAE và bản node cụ thể vẫn cần smoke test. [Nguồn upstream ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF). Crop-and-stitch upstream là tham khảo kỹ thuật, compositor RAW LOCK của app vẫn là authority cuối cùng. [Nguồn upstream Crop and Stitch](https://github.com/comfyorg/comfyui-crop-and-stitch).

## Mục tiêu hiệu năng để đo

| ID | Mục tiêu ban đầu, chưa benchmark | Cách đo / hành động nếu không đạt |
|---|---|---|
| PERF-01 | Launcher tới UI usable ≤10 s khi chưa load model | Cold start trên máy đích; tách thời gian model loading |
| PERF-02 | Pan/zoom/input p95 ≤100 ms với preview đã cache; UI queue/cancel phản hồi ≤500 ms | Đo event latency 100 thao tác trong lúc GPU chạy; không đo thời gian CUDA dừng bằng latency UI |
| PERF-03 | Mở preview trang 1440×6151 ≤3 s khi file local, không tính model load | 5 lần cold file/cache state ghi rõ |
| PERF-04 | Hoàn thành bài stress ảnh 2048×40000 với 20 mask rải đều, không crash/OOM CPU | Theo dõi peak memory toàn process group, tile/crop rõ; baseline không downscale |
| PERF-05 | Peak RAM toàn app + worker/backend ≤48 GiB; GPU không OOM ở preset đã duyệt trên 16 GB | Đo cả driver/framework overhead; báo available VRAM thực; không ép số bằng cách bỏ job khó |
| PERF-06 | Batch 100 trang theo manifest test hoàn thành hoặc needs_review đúng, không mất trạng thái; không tăng RAM ròng >2 GiB từ sau warmup 10 trang tới sau trang 100 | Lặp workload cố định, đo lúc idle đã giải phóng mỗi trang; phân biệt cache bounded với leak |
| PERF-07 | Dự trù 100–150 GB SSD trống cho runtime/model/data khởi điểm | Tính theo file manifest + staging/export/backup thực; báo free space trước job; không cam kết mọi bộ model nằm trong 150 GB |

Chưa đặt SLA giây/crop cho LaMa/FLUX khi chưa đo. G0 đo 512/768/1024 ở cùng region, warmup riêng; báo load time, inference p50/p95, end-to-end (crop/I/O/QC), peak VRAM/RAM, OOM count. Tối thiểu 5 vùng đại diện × 3 lượt/preset cho spike; G3 mở rộng theo corpus. Không cộng số trang/giây từ OpenCV rồi gọi đó là tốc độ FLUX. Ước lượng ETA chỉ dựa vào lịch sử cùng backend/preset và hiển thị khoảng khi chưa đủ mẫu.

## Báo cáo bằng chứng bắt buộc

Lưu `docs/benchmarks/<date>-<run-id>/` gồm manifest dataset/hash, thông tin máy/runtime/commit, model/node/workflow hashes, preset/seed, raw measurements CSV/JSON, failure list và nhận xét người review. Dữ liệu ảnh có bản quyền nằm ngoài Git; report dùng sample-id/path local không nhúng trang truyện. Kết quả chưa chạy dùng `not_run` và null, không dùng số 0 để tượng trưng.

Chỉ chuyển nhãn trial sang validated cho **đúng** hardware/software/model/preset đã đo. Sai khác driver/model/quantization/crop policy cần đánh giá lại. GPU có thể không tái lập bitwise dù cùng seed; yêu cầu truy vết, an toàn pixel và ngưỡng chất lượng vẫn phải giữ.

## Tài liệu liên quan

- [Corpus và đánh giá chất lượng Korean SFX](korean-sfx.md)
- [Roadmap, mốc phát triển và gate nghiệm thu](../delivery/roadmap.md)
