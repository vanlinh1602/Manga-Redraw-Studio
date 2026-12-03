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

## Layout repository đề xuất

```text
PRD.md
AGENTS.md
CLAUDE.md                   # có thể thêm cầu nối chỉ dẫn đọc AGENTS.md, không chép hai bộ quy tắc
pyproject.toml
<dependency-lockfile>        # chọn một cơ chế khóa tại G0, không duy trì nhiều lock song song
src/manga_redraw_studio/
  domain/                   # IDs, dataclasses, states, contracts
  core/                     # masks, coordinates, crop, compose, raw_lock
  application/              # commands, job orchestration, approvals
  infrastructure/           # project store, file I/O, model registry, diagnostics
  backends/                 # opencv, lama, comfyui, detector adapters
  ui/                       # PySide6 views/controllers
  __main__.py
workflows/                  # API-format ComfyUI workflow đã whitelist và version
presets/                    # preset schema + bản khởi điểm đã ghi trạng thái kiểm thử
tests/{unit,integration,gpu,fixtures}/
scripts/                    # build portable, smoke test, benchmark khi được triển khai
docs/{prd,adr,benchmarks,handoffs}/
licenses/                   # notices, SBOM và bản license gắn version
```

Đây là cấu trúc cần tạo khi phát triển, không phải các file đang tồn tại. Không scaffold module rỗng chỉ để khớp cây. Đặt một chức năng vào lớp tương ứng khi có code thực. Runtime/model/projects/exports không commit vào Git.

## Tài liệu liên quan

- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
- [Schema project, request, model registry và manifest](data-schema.md)
- [Thư mục portable và dữ liệu tự chứa](portable-layout.md)
