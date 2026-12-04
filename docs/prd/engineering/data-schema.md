# Schema project, request, model registry và manifest

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Schema logic v1

SQLite là nguồn sự thật metadata; `schema_version=1` ở bảng `meta`. ID dùng UUID string; thời gian ISO 8601 UTC; tọa độ pixel integer; path POSIX tương đối tới project/tool root, cấm traversal. JSON dưới đây là contract cho trường JSON trong DB và manifest, không là kho metadata cạnh tranh với SQLite. Mọi FK bật kiểm tra; xóa logic mặc định, không cascade xóa source.

| Bảng | Trường chính ngoài `id` | Ràng buộc |
|---|---|---|
| `projects` | name, created_at, updated_at, app_version, baseline_policy_version, settings_json | Một project/DB, schema version ở meta |
| `pages` | project_id, source_relpath, source_sha256, baseline_relpath, pixel_sha256, width, height, channels, source_mode, icc_relpath nullable, import_origin_json, order_index, state | width/height >0, hash bất biến, index thứ tự ổn định |
| `regions` | page_id, kind, language_hint, detector_id nullable, detector_confidence nullable, bbox_json, order_index, current_mask_revision, state, skipped_reason nullable | kind: dialogue/sfx/unknown; confidence null hoặc [0,1] |
| `mask_revisions` | region_id, revision, mask_relpath, mask_sha256, parent_revision nullable, approved_at nullable, approval_actor nullable | unique(region_id,revision); nội dung revision immutable |
| `jobs` | region_id, mask_revision, request_fingerprint, request_json, state, created_at | Snapshot request, không lấy tham số mutable lúc trả kết quả |
| `job_attempts` | job_id, attempt_no, state, backend_job_id nullable, process_instance_id, started_at, ended_at nullable, error_json nullable | unique(job_id,attempt_no); trạng thái cuối không ghi đè |
| `candidates` | attempt_id, patch_relpath, patch_sha256, crop_plan_json, provenance_json, created_at, status | Mỗi patch bất biến; status: available/rejected/stale |
| `compositions` | page_id, revision, selection_json, mask_union_sha256, canvas_relpath/hash, accepted_at nullable, approval_actor nullable | selection gồm region/mask revision/candidate/order; revision bất biến |
| `qc_runs` | composition_id, checker_versions_json, report_relpath/hash, technical_status, residual_status, created_at | QC gắn đúng composition/hash, not_run khác pass |
| `export_runs` | project_id, run_relpath, manifest_relpath/hash nullable, state, started_at, ended_at nullable | state: staging/completed/partial/failed; mỗi run path mới |
| `export_items` | export_run_id, page_id, composition_id, output_relpath/hash nullable, state, reason nullable | unique(export_run_id,page_id); source→output mapping rõ |
| `audit_events` | entity_type, entity_id, event_type, payload_json, created_at | Approval/retry/fallback/migration/export; không chứa ảnh/token |

`settings_json` lưu các lựa chọn UI/preset mặc định, không lưu token. Binary mask là quyền ghi; polygon detector chỉ là annotation, không dùng làm authority lúc export. Một region có nhiều mask revision/candidate nhưng composition chỉ chọn một candidate tại một revision cụ thể.

## Store thử nghiệm M0

Store thử nghiệm dùng các bảng `m0_attempts`, `m0_candidates`, `m0_compositions`, `m0_page_compositions`, `m0_candidate_provenance`, `m0_request_snapshots`, `m0_mark_sets`, `m0_mark_groups` và marker `m0_store_version=6`. Đây là tập con nội bộ, chưa phải schema project v1 đầy đủ. Khi mở version 2, 3, 4 hoặc 5, store khóa writer, kiểm integrity, tạo backup SQLite tên mới rồi migrate trong transaction; version 1 và version mới hơn bị từ chối. Attempt cũ không có snapshot và candidate cũ không có provenance trả `null`; không bịa dữ liệu lịch sử. Luồng LaMa lưu request contract v1 trước submit; các worker thử khác vẫn có thể dùng snapshot M0 cũ.

Trang nhiều region dùng `m0_page_compositions` với revision, selection gồm region/candidate/mask/order/hash, hash ảnh và hợp mask, trạng thái accepted/stale lịch sử; chỉnh mask, tạo vùng, chạy candidate mới hoặc đổi thứ tự thu hồi approval trang cũ. Các bản ghi approval cũ ở `m0_compositions`/`m0_page_compositions` và tên cột lịch sử vẫn được giữ và đọc tương thích; xuất mới không tự tạo approval hoặc coi dữ liệu cũ là đã review. Export M0 dùng `m0_manifest_version=3`, ghi `quality_review_status: not_checked` cho output chưa review cùng selection/provenance, áp dụng cả một và nhiều vùng; phiên bản manifest 1/2 là dữ liệu lịch sử và không tự sửa hoặc ghi đè. Chưa hỗ trợ nhiều candidate để người dùng chọn trong một region. Provenance M0 và recovery chưa đầy đủ như schema v1; không xem store này là bằng chứng nghiệm thu G1/G2.

Mask trang được phân hoạch thành mark với ID theo nội dung và region con lưu mask được duyệt. Mỗi mark được chọn có attempt và candidate riêng; mark không đổi giữ candidate, mark thay đổi không tái sử dụng candidate cũ. Export ghép các candidate hợp lệ và ghi selection/provenance vào manifest v3. Migration không tự gộp hoặc xóa region lịch sử; project cũ có candidate ở region trang hoặc nhiều region bị chặn chuyển sang mark cho đến khi có migration tường minh. UI mở lại project chưa sẵn sàng. Xem [ADR-0008](../../adr/0008-selective-mark-clean.md).

## Ví dụ request snapshot

```json
{
  "contract_version": 1,
  "job_id": "00000000-0000-4000-8000-000000000001",
  "attempt_id": "00000000-0000-4000-8000-000000000002",
  "project_id": "00000000-0000-4000-8000-000000000003",
  "page_id": "00000000-0000-4000-8000-000000000004",
  "region_id": "00000000-0000-4000-8000-000000000005",
  "source_pixel_sha256": "<sha256-64-hex>",
  "approved_mask_revision": 3,
  "approved_mask_sha256": "<sha256-64-hex>",
  "crop_plan": {
    "bbox_source": [100, 200, 612, 712],
    "context_px": 96,
    "pad_ltrb": [0, 0, 0, 0],
    "source_crop_wh": [512, 512],
    "model_input_wh": [1024, 1024],
    "scale_xy": [2.0, 2.0],
    "transform_version": 1
  },
  "crop_image_ref": "temp/job-001/crop.png",
  "inference_mask_ref": "temp/job-001/mask.png",
  "backend_id": "comfyui.flux_fill",
  "model_id": "flux-fill-candidate-q5",
  "model_sha256": "<sha256-64-hex>",
  "workflow_id": "flux-fill-crop-v1",
  "workflow_sha256": "<sha256-64-hex>",
  "preset_id": "flux-trial-1024",
  "preset_version": 1,
  "resolved_parameters": {"steps": 30, "guidance": 30},
  "seed": 12345,
  "timeout_s": 600,
  "output_temp_dir": "temp/job-001/result"
}
```

Đây là ví dụ hình dạng dữ liệu, không phải fixture production hợp lệ: hash placeholder phải thay bằng SHA-256 thật, preset/backend phải có trong registry; không thể chạy ví dụ trực tiếp. Path của request temp resolve dưới **tool root**, ImageRef/MaskRef persistent resolve dưới **project root**; serializer phải dùng kiểu path có root rõ ràng, không suy đoán theo chuỗi. `bbox_source` đã gồm context và clamp; không cộng context lần hai.

## Model registry và manifest export

Model entry phải có `model_id`, family/task, upstream_url, upstream_revision, files[{role,relative_path,sha256,size_bytes}], runtime_requirements, precision/quantization, compatible_workflows, license_name/url/text_hash, usage_status (`unreviewed`, `restricted`, `approved_for_declared_use`, `blocked`), redistribution_status, reviewed_at, benchmark_status (`not_tested`, `tested`, `rejected`). Encoder/VAE là file độc lập cũng phải kiểm license/hash; tên “LaMa Manga” hoặc “Q5” không đủ định danh checkpoint.

Export manifest có `manifest_version`, run/project/app/schema versions, thời gian, declared_use, danh sách **mọi** trang input với status/reason, source file/pixel hashes, output path/hash, W/H, composition hash, mask union hash, selected patch provenance, QC summary và report paths. Không lưu absolute source path hay prompt mặc định; prompt có thể được người dùng chọn đưa vào bản chẩn đoán riêng. Manifest chưa hoàn tất phải mang trạng thái staging/partial, không được báo completed trước khi mọi output đã commit.

## Tài liệu liên quan

- [Contracts ảnh, backend và tích hợp ComfyUI](backend-contracts.md)
- [Lưu trữ, no overwrite, export và migration](storage-export.md)
- [Batch, trạng thái, checkpoint và recovery](jobs-and-recovery.md)
