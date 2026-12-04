# Contracts ảnh, backend và tích hợp ComfyUI

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Contract ảnh/crop

| Kiểu | Trường bắt buộc | Validation |
|---|---|---|
| `ImageRef` | page_id, relative_path, file_sha256, pixel_sha256, width, height, channels, dtype, baseline_policy_version | Hash đúng; path nằm trong project; C=3/4, dtype=uint8 |
| `MaskRef` | region_id, revision, relative_path, sha256, page_width, page_height, approved_at nullable | PNG L8, chỉ 0/255, đúng W/H; approved_at chỉ có sau duyệt |
| `CropPlan` | bbox_source, context_px, pad_ltrb, source_crop_wh, model_input_wh, scale_xy, transform_version | Bbox half-open hợp lệ; pad không âm; kiểm inverse mapping |
| `PatchResult` | candidate_id, patch_path/hash, patch_wh, crop_plan, provenance, warnings | Patch RGB8 cùng kích thước crop nguồn **không gồm pad**; adapter phải bỏ pad/inverse-resize trước trả |
| `QCResult` | subject_revision/hash, technical_status, outside_changed_pixels, dimension_match, alpha_match, residual_status, warnings | Status pass/fail/not_run; thông số chưa đo là null, không giả bằng 0 |

Adapter chuyển input sang tensor/layout riêng bên trong; không để BGR, mask polarity hoặc resize convention rò sang core. Nếu kết quả model sai shape/corrupt/NaN thì `OUTPUT_INVALID`; không tự đoán resize để che lỗi.

Thử nghiệm LaMa adapter `0.2` mở rộng `CropPlan` v1 bằng các trường tùy chọn `tile_size`, `tile_overlap`, `tile_plan_version` khi crop lớn hơn 1024 px; phiên bản 1 dùng 1024/64 px, không resize, tile theo thứ tự hàng rồi cột và trung bình số nguyên ở phần chồng. Adapter lưu bbox tile trong không gian crop và ảnh gốc, hash output, device/precision, thời gian và cảnh báo cần review seam. Request crop nhỏ v1 cũ không có các trường này vẫn được hỗ trợ; tile plan version lạ bị từ chối. `max_input_wh` của capability vẫn là giới hạn mỗi lần inference model, không phải giới hạn tổng crop đã chia tile. Cách ghép là thử nghiệm chưa qua đánh giá chất lượng; xem [ADR-0004](../../adr/0004-lama-tile-plan.md).

Preset LaMa v2 thử nghiệm phân nhóm approved mask trang theo grouping policy 1: liên thông 8-neighbor, khoảng trống Chebyshev tối đa 16 px (d∞ ≤ 17), bắc cầu và thứ tự bbox `(y0,x0,y1,x1)`. Mỗi nhóm dùng RAW gốc, context 32 px và mask con chứa nguyên pixel đã duyệt; các bbox có thể overlap nhưng mask con không overlap. Phân nhóm và crop/tile là chi tiết thực thi của một attempt, candidate chỉ được ingest sau khi tất cả nhóm hoàn thành và snapshot vẫn hợp lệ. Fingerprint pin version/params; provenance ghi grouping, crop, hash, model/device/tile thực tế. Không tự đổi semantics request/preset v1 cũ hoặc bịa grouping cho provenance cũ. Chất lượng grouping/GPU thật chưa benchmark; [ADR-0007](../../adr/0007-automatic-mask-grouping.md).

## Contract backend tối thiểu

```text
BackendAdapter
  capabilities() -> BackendCapabilities
  healthcheck() -> HealthReport
  submit(InpaintRequest) -> BackendHandle
  poll(BackendHandle) -> JobSnapshot
  cancel(BackendHandle) -> CancelAck
  fetch_result(BackendHandle) -> PatchResult
```

- `BackendCapabilities`: id, adapter_version, modes, device_types, supported_input_modes, input_multiple, max_input_wh, seed_supported, cancel_scope (`job`/`process`/`none`). Khả năng chưa biết phải khai unknown và chặn preset không xác thực.
- `InpaintRequest`: contract_version=1, job_id, attempt_id, project_id, page_id, region_id, source_pixel_sha256, approved_mask_revision/hash, crop_plan, crop_image_ref, inference_mask_ref, backend_id, model_id/hash, workflow_id/hash nullable, preset_id/version, resolved_parameters, seed nullable, timeout_s, output_temp_dir.
- `BackendHandle`: opaque_handle, attempt_id, backend_job_id (ví dụ prompt_id), process_instance_id, submitted_at. Không dùng URL/path từ backend làm lệnh thực thi.
- `JobSnapshot`: state, completed_units, total_units nullable, progress_message, retryable, error nullable. Không bịa % khi backend không có tổng.
- `provenance`: request_fingerprint, adapter/runtime versions, model files + hashes, workflow hash, resolved_parameters, requested/actual device/precision, requested/actual seed, timings, warnings. Tất cả fallback phải hiện rõ trong actual.
- `CancelAck`: requested/confirmed/unsupported. Chưa confirmed không được báo đã dừng; kết quả đến muộn bị cách ly nếu attempt bị hủy hoặc stale.

Mã lỗi thống nhất: `INPUT_INVALID`, `UNSUPPORTED_FORMAT`, `SOURCE_CHANGED`, `MASK_NOT_APPROVED`, `STALE_REVISION`, `MODEL_MISSING`, `MODEL_HASH_MISMATCH`, `LICENSE_BLOCKED`, `BACKEND_UNAVAILABLE`, `WORKFLOW_INCOMPATIBLE`, `GPU_OOM`, `TIMEOUT`, `CANCELLED`, `DISK_FULL`, `OUTPUT_INVALID`, `RAW_LOCK_VIOLATION`, `PROJECT_LOCKED`, `SCHEMA_TOO_NEW`. Error gồm code, thông báo tiếng Việt, chi tiết chẩn đoán đã lọc, retryable và hành động khắc phục.

## ComfyUI adapter và ranh giới tin cậy

Tài liệu upstream mô tả `/prompt`, `/ws`, `/history/{prompt_id}`, upload/view, queue và interrupt. Adapter dùng API-format workflow đã pin, lưu prompt_id và đối soát history khi WebSocket mất kết nối; **không submit lại mù** khi timeout vì job có thể đã được nhận. [Tài liệu API chính thức ComfyUI](https://docs.comfy.org/development/comfyui-server/comms_routes).

Phiên bản API thực và tên node kiểm tra tại G0/G3 bằng healthcheck/object_info, không coi endpoint tồn tại ở mọi bản. Chỉ bind `127.0.0.1`; không dùng `0.0.0.0`, không cloud/API node. V1 dùng instance ComfyUI riêng do ứng dụng quản lý, cổng chọn khi launch, token phiên nếu tích hợp hỗ trợ; không gắn vào queue cá nhân của người dùng. `/interrupt` có phạm vi instance: chỉ gọi khi xác nhận instance thuộc app và không có job khác. Không có bảo đảm hủy tức thì trong một CUDA kernel.

Template workflow chỉ thay các trường được schema cho phép, không nhận arbitrary custom node hoặc đường dẫn thực thi từ project. Chỉ cài node đã duyệt từ package manifest, không auto-install khi mở project. Output path từ backend phải được resolve và kiểm nằm trong sandbox thư mục job, đúng kích thước/hash trước ingest. Bản FLUX candidate không tự quyết định quyền phân phối; xem [giấy phép](../governance/licenses.md).

## Tài liệu liên quan

- [RAW LOCK, baseline và quyền ghi pixel](raw-lock.md)
- [Schema project, request, model registry và manifest](data-schema.md)
- [Batch, trạng thái, checkpoint và recovery](jobs-and-recovery.md)
