# G0 — khảo sát ban đầu trên máy Windows

- Trạng thái gate: **blocked**, không phải báo cáo hoàn thành G0. Ngày 03/12/2026; commit nền `4604360`, báo cáo và script chưa commit tại thời điểm đo.
- Người chạy: Codex trong phiên làm việc của chủ repository. FR-007/008/009; NFR-004/011/012/014/016; AT-007/008/009/024/030/031: chỉ khảo sát một phần, chưa acceptance pass.

## Máy và môi trường

Windows 11 Pro 64-bit build 26300; i7-14700K, 20 nhân/28 luồng; 66.865.612 KiB RAM Windows báo khả dụng tổng (~63,77 GiB). NVIDIA RTX 4060 Ti, driver 610.88, VRAM 16.380 MiB; lúc đọc còn 13.676 MiB. Ổ D còn 98.694.307.840 byte (~91,9 GiB) tại thời điểm kiểm kê. Số dung lượng/VRAM thay đổi theo thời gian. Chưa kiểm trên máy không NVIDIA.

Phiên thử dùng Python 3.12.14 từ runtime công cụ phát triển **ngoài thư mục dự án**, không phải runtime portable của sản phẩm; các gói thử cài offline vào `runtime/g0-probe` từ wheel PyPI được tải trước. `python` và `py` không có trên PATH phiên sandbox. Không chứng minh app tự chứa, máy sạch, hoặc chạy được bằng Python hệ thống. Kiểm tra token sandbox cho thấy nhóm quản trị không bật trong phiên; chưa xác minh toàn bộ điều kiện tài khoản thường ở môi trường sạch.

Tổ hợp thử: NumPy 2.2.6, Pillow 11.2.1, OpenCV headless 4.11.0.86, PySide6/Qt 6.8.3, shiboken6 6.8.3. [Hash wheel và corpus](manifest.md). Đây là phiên bản thử, chưa chọn làm lockfile sản phẩm; chưa kiểm đủ license thành phần nhúng và phương án phân phối Qt. Không suy ra có quyền bundle.

Lệnh kiểm kê: `Get-CimInstance Win32_OperatingSystem`, `Win32_Processor`, `Win32_LogicalDisk` và `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv,noheader`. WMI trong sandbox bị từ chối, kết quả Windows/CPU/đĩa lấy sau khi được cấp quyền chạy lệnh. Wheel tải qua pip sau khi sandbox chặn mạng; cài từ wheel bằng `pip install --no-index --no-cache-dir --find-links runtime/g0-wheels --target runtime/g0-probe ...`. Khi inference thử nghiệm không gọi mạng; **chưa giám sát mạng** để khẳng định offline end-to-end.

## Corpus

Corpus hiện tại là `projects/corpus/` do người dùng cung cấp: 39 JPEG trong 8 thư mục, 39 hash khác nhau, cao 7.892–30.000 pixel; metadata tại [manifest](corpus-manifest.json). Người dùng xác nhận mục đích hoàn toàn phi thương mại và cho phép sử dụng ảnh đã cung cấp để kiểm thử. Không đưa ảnh vào Git. Chưa xác nhận tám thư mục là các chương độc lập; chưa có phân tập, 100 vùng SFX được gán nhãn, mask tham chiếu hoặc 30 vùng holdout. Không dùng corpus này để tuyên bố chất lượng detector hay redraw khi các điều kiện đó còn thiếu.

## Model đã chuẩn bị

Đã tải archive Big LaMa từ [nguồn được upstream dẫn tới](https://github.com/advimman/lama#inference), revision và hash ghi tại [provenance](model-provenance.md). Hash archive khớp metadata LFS; checkpoint đã được giải nén trong `models/`. Chưa load pickle/checkpoint, chưa có runtime AI hoặc smoke test thật, chưa kết luận quyền phân phối và chưa xác nhận chất lượng manga. Người dùng cũng đã cung cấp FLUX.1 Fill và VAE chính thức; kích thước và SHA-256 hai file khớp metadata nguồn. Các text encoder, workflow, runtime và smoke test vẫn thiếu.

## Bổ sung: thử Python nhúng

Sau phép đo trên, tải bản `python-3.12.10-embed-amd64.zip` từ `https://www.python.org/ftp/python/3.12.10/` vào `runtime/` và giải nén dưới tool. SHA-256 artifact đã tải: `4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3`; chưa đối chiếu chữ ký hoặc hash độc lập. Dùng Python nhúng 3.12.10, thêm `runtime/g0-probe` vào `sys.path` trong process, khởi tạo PySide6 6.8.3 offscreen và chạy `cv2.inpaint` 4.11.0 trên ảnh tổng hợp 64×64: **pass** kiểm tra shape. Các wheel đã cài từ nguồn offline của phép thử trước.

Phép thử này dùng interpreter trong tool, nhưng bước chuẩn bị wheel trước đó dùng Python của công cụ phát triển bên ngoài. Chưa kiểm chạy trên máy sạch, các dependency hệ điều hành, di chuyển thư mục tool, giám sát I/O/mạng hay giấy phép phân phối; không coi là AT-024 hoặc runtime portable hoàn chỉnh. Thời gian trong bảng bên dưới vẫn thuộc lần chạy Python 3.12.14 trước đó, không phải số đo của Python nhúng.

## Spike OpenCV CPU tổng hợp

[Raw metrics](opencv-synthetic.json); [script](opencv-synthetic-probe.py). Đo CPU 5 ảnh gradient tổng hợp khác nhau, mỗi kích thước 512/768/1024: một warmup/mẫu và 3 lượt/mẫu (15 lượt/kích thước), mask hình chữ nhật; `cv2.inpaint` Telea, radius 3. Thời gian chỉ bao gồm lệnh inpaint; không gồm khởi tạo, I/O hay QC. p95 là nearest-rank trên 15 lượt, mang tính thăm dò. Ảnh tổng hợp không đại diện truyện và không đo chất lượng SFX.

| Kích thước | Lượt thành công | p50 ms | p95 ms | Lỗi |
|---|---:|---:|---:|---:|
| 512×512 | 15 | 2,374 | 3,242 | 0 |
| 768×768 | 15 | 4,566 | 5,106 | 0 |
| 1024×1024 | 15 | 8,014 | 8,546 | 0 |

Mỗi lượt kiểm shape/dtype output và hash input/mask không đổi. Qt khởi tạo offscreen; PNG tổng hợp được đọc từ đường dẫn Việt/Hàn có khoảng trắng bằng Pillow và OpenCV `imdecode`. Không kiểm UI thật, pipeline mask/crop/export của app, p95 tương tác, RAM peak, end-to-end, hay tái lập nhiều runtime. Kết quả thư viện không thay AT-007 hoặc AT-031.

Tái chạy sau khi chuẩn bị cùng gói và Python 3.12 x64: `python -B docs/benchmarks/2026-12-03-g0-initial/opencv-synthetic-probe.py`. Script ghi kết quả vào `temp/g0-opencv-rerun.json` với create-new; nếu file tồn tại phải chọn run mới hoặc lưu đi trước khi chạy lại. Ghi nhận riêng mọi sai khác phiên bản/máy. Script lưu ảnh tổng hợp tại `temp/Ảnh thử 한글/`; không dùng ảnh truyện.

## Chưa thực hiện / quyết định còn thiếu

| Mục | Trạng thái | Lý do |
|---|---|---|
| LaMa, FLUX, workflow, GPU VRAM/timing/OOM | not_run | Đã có checkpoint LaMa và FLUX/VAE cùng hash; thiếu runtime, encoder, workflow và smoke test, không dùng mock làm bằng chứng. |
| 5 crop thực/backend, latency end-to-end và RAM | not_run | Chưa có mẫu vùng SFX được gán nhãn cùng runtime/backend đủ điều kiện. |
| Detector, holdout, rubric | blocked | Chưa xác nhận phân chương và đủ vùng SFX, thiếu reference mask, phân tập và ngưỡng được chủ sản phẩm chốt trước đánh giá. |
| Runtime portable, lockfile đầy đủ, license distribution, AT-024/030/031 | not_run | Python nhúng mới được smoke test; chưa kiểm quy trình chuẩn bị độc lập, máy sạch, không NVIDIA, license và kiểm thử app. |
| G0 preset/QC ADR accepted | blocked | Chưa có kết quả backend thật và quyết định của chủ sản phẩm. |

Không có migration/schema mới. Tiếp tục xác thực corpus và chuẩn bị runtime AI, text encoder và workflow đã kiểm tra quyền trước khi chạy thử.
