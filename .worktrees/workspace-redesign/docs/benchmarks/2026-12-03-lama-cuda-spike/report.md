# Big LaMa — smoke CUDA thử nghiệm

- Status: model thật chạy một lượt dữ liệu tổng hợp, không phải AT-008 pass hoặc adapter ứng dụng. Ngày 03/12/2026, commit nền `0d1aa98` và workspace chưa commit.
- Windows 11 build 26300, RTX 4060 Ti 16.380 MiB, driver 610.88, PyTorch 2.7.1+cu126, float32; Big LaMa Places2 và upstream code cùng hash/commit như [CPU spike](../2026-12-03-lama-cpu-spike/report.md). Không fallback CPU.
- Gradient 128×128, mask tổng hợp 32×32; một lượt cold 560,247 ms, có synchronize GPU; 989 tensor generator load strict, output đúng shape và hữu hạn. Xem [metrics](metrics.json). Lượt đầu có chi phí khởi tạo, không so trực tiếp với đo warm.
- Đo bộ nhớ GPU theo PyTorch là memory allocated/reserved trong process, không phải tổng mức tiêu thụ driver hoặc toàn hệ thống. Không suy chất lượng, hiệu năng thực tế, tính portable hay nghiệm thu từ run này.

Script, giới hạn trust boundary và runtime riêng như báo cáo CPU; không tự tải model khi chạy. CUDA, GPU, model và thông số được chỉ rõ; không đổi ngầm nếu OOM. Xem thêm [5 crop thực, mask tổng hợp](../2026-12-03-lama-cuda-crops/report.md).
