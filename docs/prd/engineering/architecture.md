# Kiến trúc ứng dụng và tổ chức mã nguồn

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Lựa chọn triển khai

Python 3.11 x64 là baseline **đề xuất**, chỉ khóa phiên bản sau spike dependency G0; Python 3.12 là phương án thay thế nếu tổ hợp thư viện yêu cầu. PySide6 cho desktop, NumPy/Pillow cho raster, OpenCV cho clean nhẹ, PyTorch/CUDA cho LaMa khi phù hợp, ComfyUI riêng cho FLUX. PaddleOCR/Comic Text Detector là **ứng viên** detector, không là bảo đảm sẵn có hay tốt với Korean SFX. SQLite cho metadata/checkpoint; ảnh lớn ở file lossless, không nhét tất cả vào BLOB.

Ba cách được cân nhắc: nhúng mọi model vào process UI giảm IPC nhưng crash/OOM ảnh hưởng UI; viết toàn bộ backend inference riêng tăng công bảo trì; app PySide6 + core độc lập + adapter/worker process tận dụng backend local có sẵn. Chọn cách thứ ba làm mặc định của đặc tả để bảo vệ dữ liệu và thay model được. Đây là quyết định tài liệu, không tuyên bố người dùng đã chọn từng chi tiết thư viện.

```mermaid
flowchart TD
    UI[PySide6: canvas, mask, review, queue] --> APP[Application services]
    APP --> CORE[Core: coordinate, crop, compositor, RAW LOCK]
    APP --> STORE[Project store: SQLite + immutable files]
    APP --> QUEUE[Scheduler + checkpoint + GPU lease]
    QUEUE --> DET[Detector worker adapter]
    QUEUE --> CV[OpenCV CPU adapter]
    QUEUE --> LAMA[LaMa worker adapter]
    QUEUE --> COMFY[ComfyUI local adapter]
    COMFY --> FLUX[FLUX workflow, pinned nodes/models]
    DET --> STORE
    CV --> CAND[Candidate patch artifacts]
    LAMA --> CAND
    FLUX --> CAND
    CAND --> CORE
    CORE --> QC[QC + review]
    QC --> EXP[PNG export + decode verification + manifest]
```

UI chỉ phát command và nhận state/event qua Qt signals, không sửa DB hay gọi model trực tiếp. Application service quyết định revision/approval, lưu transaction và điều phối. Core là các phép toán xác định, không biết ComfyUI node ID. Backend trả patch và metadata, không biết export path và không có quyền ghi original.

App có một process UI, một scheduler/store writer; worker inference được tạo khi cần. LaMa và ComfyUI không cùng giữ model nặng trong GPU: release/unload có xác nhận trước chuyển backend. Dùng subprocess để cô lập CUDA/Paddle và dependencies xung đột; nếu cần runtime riêng cho detector, vẫn nằm dưới `runtime/`, không cài toàn cục. Không tạo microservice ngoài máy hoặc plugin loader tổng quát trong v1.

## Layout repository

```text
run.bat                # sẽ chạy ứng dụng khi được triển khai
install.bat                 # sẽ chuẩn bị môi trường khi được triển khai
core/
  app.py                    # điểm vào ứng dụng
  ui/                       # giao diện PySide6
  engines/                  # adapter OpenCV, LaMa và ComfyUI
  detectors/                # adapter detector
  workflows/                # workflow API-format đã pin và allowlist
  domain/                   # IDs, states và contracts khi triển khai
  image_core/               # mask, crop, compositor và RAW LOCK khi triển khai
  application/              # commands, approvals và điều phối khi triển khai
  infrastructure/           # store, file I/O và registry khi triển khai
runtime/{python,ComfyUI}/
models/{detection,lama,flux,vae,text_encoders}/
download/
projects/
output/
tests/
logs/
pyproject.toml
<dependency-lockfile>        # chọn tại G0
docs/{prd,adr,benchmarks,handoffs}/
```

Cây theo hình tham chiếu do chủ sản phẩm yêu cầu; thư mục giữ chỗ không đồng nghĩa chức năng đã tồn tại. `core` là package bao, không phải toàn bộ lõi ảnh: `core/domain` và `core/image_core` phải độc lập Qt/Torch/Paddle/ComfyUI. Runtime/model/download/projects/output/logs là dữ liệu local không commit. Layout portable và tên thư mục export thực tế tiếp tục theo [đặc tả portable](portable-layout.md); chưa coi hai cây là cùng một artifact.

## Tài liệu liên quan

- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
- [Schema project, request, model registry và manifest](data-schema.md)
- [Thư mục portable và dữ liệu tự chứa](portable-layout.md)
