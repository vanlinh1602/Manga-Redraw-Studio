# Backlog triển khai theo gate

[PRD](../../../PRD.md) · [Roadmap/gates](roadmap.md) · [Definition of Done](definition-of-done.md)

## Cách sử dụng

Đây là các lát công việc để bắt đầu triển khai, không thay bảng FR/NFR hoặc acceptance tests. Trạng thái và bằng chứng từng task được ghi dưới đây; chưa có chức năng ứng dụng hay model được xác minh. Khi triển khai, cập nhật status/owner và thêm link commit/report vào task, hoặc chuyển chi tiết sang issue tracker nhưng giữ mapping ID.

Dependency mô tả đầu vào kỹ thuật; nghiên cứu có thể chạy độc lập khi không sửa chung file. Các gate phát hành vẫn theo thứ tự roadmap: việc spike FLUX ở G0 không nghĩa G3 đã pass. Công việc GPU luôn dùng chung một lease.

| Task | Gate | Công việc | Phụ thuộc | Trạng thái |
|---|---|---|---|---|
| [TASK-001](#task-001) | G0 | Kiểm kê máy Windows, driver và runtime | — | in_progress |
| [TASK-002](#task-002) | G0 | Chuẩn bị corpus và quyền sử dụng | TASK-001 | blocked |
| [TASK-003](#task-003) | G0 | Spike model và backend trên máy đích | TASK-001 | blocked |
| [TASK-004](#task-004) | G1 | Baseline immutable và import ảnh an toàn | TASK-001 | in_progress |
| [TASK-005](#task-005) | G1 | Mask revision, approval và editor tối thiểu | TASK-004 | in_progress |
| [TASK-006](#task-006) | G1 | Crop compositor và pixel guard | TASK-004, TASK-005 | in_progress |
| [TASK-007](#task-007) | G1 | Export PNG create-new; OpenCV CPU hoãn | TASK-006 | in_progress |
| [TASK-008](#task-008) | G2 | Project store, migration và stale result | TASK-004, TASK-005 | planned |
| [TASK-009](#task-009) | G1 | LaMa GPU adapter và model registry | TASK-003, TASK-006 | in_progress |
| [TASK-010](#task-010) | G2 | Detector Hàn và mask proposals | TASK-002, TASK-005 | planned |
| [TASK-011](#task-011) | G2 | UI review, candidate, chế độ và QC | TASK-008, TASK-009, TASK-010 | planned |
| [TASK-012](#task-012) | G3 | ComfyUI managed instance và FLUX adapter | TASK-003, TASK-008, TASK-009 | planned |
| [TASK-013](#task-013) | G3 | Best-of-4 và nghiệm thu vùng khó | TASK-002, TASK-011, TASK-012 | planned |
| [TASK-014](#task-014) | G4 | Batch queue, pause/cancel/resume và fault injection | TASK-008, TASK-011, TASK-012 | planned |
| [TASK-015](#task-015) | G4 | ZIP/CBZ và quota/cache an toàn | TASK-004, TASK-008 | planned |
| [TASK-016](#task-016) | G4 | Portable launcher và diagnostics offline | TASK-014, TASK-015 | planned |
| [TASK-017](#task-017) | G4 | Chạy release matrix và quyết định phát hành | TASK-013, TASK-014, TASK-015, TASK-016 | planned |

<a id="task-001"></a>

## TASK-001 — Kiểm kê máy Windows, driver và runtime

- Gate: G0. Status: in_progress. Owner: Codex, phiên 03/12/2026.
- Phụ thuộc: —.
- Yêu cầu: NFR-004, NFR-012, NFR-014, NFR-017.
- Nghiệm thu: AT-024, AT-030, AT-032 theo phạm vi; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Inventory Windows/NVIDIA và driver; tổ hợp Python/Qt/AI pin được và lockfile; ghi rõ phần chưa thử. Không suy cấu hình tối thiểu từ một máy.
- Bằng chứng: [khảo sát Windows và runtime thử](../../benchmarks/2026-12-03-g0-initial/report.md); runtime portable và lockfile hoàn chỉnh chưa xác minh. AT-031 hoãn sau v1.

<a id="task-002"></a>

## TASK-002 — Chuẩn bị corpus và quyền sử dụng

- Gate: G0. Status: blocked. Owner: Codex phối hợp chủ sản phẩm.
- Phụ thuộc: TASK-001.
- Yêu cầu: FR-004, FR-017, NFR-011.
- Nghiệm thu: AT-004, AT-027, AT-030; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Manifest/hash, chia tuning/holdout, nhãn/reference mask; chốt ngưỡng trước đánh giá.
- Bằng chứng: [manifest 39 ảnh](../../benchmarks/2026-12-03-g0-initial/corpus-manifest.json); chủ sản phẩm xác nhận 8 thư mục là 8 chương độc lập và [chốt ngưỡng QC](../../adr/0002-korean-sfx-quality-thresholds.md). [Phân tập chương dự kiến](../../benchmarks/2026-12-03-g0-opencv-current/chapter-split.json) chưa khóa; còn thiếu đủ 100 vùng SFX, nhãn/reference mask và xác nhận độ phủ.

<a id="task-003"></a>

## TASK-003 — Spike model và backend trên máy đích

- Gate: G0. Status: blocked. Owner: Codex phối hợp chủ sản phẩm.
- Phụ thuộc: TASK-001.
- Yêu cầu: FR-008, FR-009, FR-022, FR-028.
- Nghiệm thu: AT-008, AT-009, AT-018; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Báo 5 crop/backend, VRAM/RAM/timing/lỗi, model/workflow hashes và license ledger; không thay bằng mock.
- Bằng chứng: [kiểm kê model](../../benchmarks/2026-12-03-g0-initial/report.md), [OpenCV CPU](../../benchmarks/2026-12-03-g0-opencv-current/report.md), [Big LaMa CPU](../../benchmarks/2026-12-03-lama-cpu-spike/report.md) và [Big LaMa CUDA 5 crop](../../benchmarks/2026-12-03-lama-cuda-crops/report.md). FLUX chưa smoke và còn cần encoder, runtime, workflow; các backend cần benchmark mẫu SFX đủ điều kiện.

<a id="task-004"></a>

## TASK-004 — Baseline immutable và import ảnh an toàn

- Gate: G1. Status: in_progress. Owner: chưa giao.
- Phụ thuộc: TASK-001.
- Yêu cầu: FR-001, FR-003, NFR-009, NFR-012.
- Nghiệm thu: AT-001, AT-002; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Import valid/invalid, source và canonical baseline có hash, mode policy và cap được kiểm.
- Bằng chứng: [Báo cáo lõi G1](../../benchmarks/2026-12-03-g1-core/report.md) và [project store thử nghiệm](../../benchmarks/2026-12-03-g1-core/project-store-report.md); chưa đủ bằng chứng nghiệm thu.

<a id="task-005"></a>

## TASK-005 — Mask revision, approval và editor tối thiểu

- Gate: G1. Status: in_progress. Owner: chưa giao.
- Phụ thuộc: TASK-004.
- Yêu cầu: FR-005, FR-006.
- Nghiệm thu: AT-005, AT-006; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Vẽ/xóa/undo, tọa độ gốc; sửa mask thu hồi approval/candidate phụ thuộc.
- Bằng chứng: [Báo cáo lõi G1](../../benchmarks/2026-12-03-g1-core/report.md) và [project store thử nghiệm](../../benchmarks/2026-12-03-g1-core/project-store-report.md); chưa đủ bằng chứng nghiệm thu.

<a id="task-006"></a>

## TASK-006 — Crop compositor và pixel guard

- Gate: G1. Status: in_progress. Owner: chưa giao.
- Phụ thuộc: TASK-004, TASK-005.
- Yêu cầu: FR-010, FR-011, FR-016, NFR-001.
- Nghiệm thu: AT-010, AT-011, AT-012; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Test biên/tile/overlap/alpha, mask rỗng và 1 pixel; backend giả đổi mọi pixel vẫn không vượt A.
- Bằng chứng: [Báo cáo lõi G1](../../benchmarks/2026-12-03-g1-core/report.md), [project store thử nghiệm](../../benchmarks/2026-12-03-g1-core/project-store-report.md), [LaMa tile thử nghiệm](../../benchmarks/2026-12-04-lama-tiles/report.md) và [review nhiều vùng](../../benchmarks/2026-12-04-multi-region/report.md); chưa đủ bằng chứng nghiệm thu.

<a id="task-007"></a>

## TASK-007 — Export PNG create-new và OpenCV lịch sử

- Gate: G1. Status: in_progress. Owner: chưa giao.
- Phụ thuộc: TASK-006.
- Yêu cầu: FR-019, NFR-002; FR-007 được hoãn sau v1.
- Nghiệm thu: AT-021, AT-023, AT-032; AT-007 hoãn sau v1.
- Kết quả cần có: Luồng đầu cuối mask thủ công→LaMa GPU→PNG, decode hậu kiểm; race/collision/disk-full không overwrite. Phần OpenCV CPU cũ được bảo lưu, không thuộc gate.
- Bằng chứng: [Báo cáo lõi G1](../../benchmarks/2026-12-03-g1-core/report.md), [project store thử nghiệm](../../benchmarks/2026-12-03-g1-core/project-store-report.md) và [review nhiều vùng](../../benchmarks/2026-12-04-multi-region/report.md); chưa đủ bằng chứng nghiệm thu.

<a id="task-008"></a>

## TASK-008 — Project store, migration và stale result

- Gate: G2. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-004, TASK-005.
- Yêu cầu: FR-015, FR-021, NFR-007, NFR-010.
- Nghiệm thu: AT-016, AT-020, AT-022; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Một writer, transaction/recovery, relative path, backup; late result không tự áp.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-009"></a>

## TASK-009 — LaMa GPU adapter và model registry

- Gate: G1. Status: in_progress. Owner: Codex.
- Phụ thuộc: TASK-003, TASK-006.
- Yêu cầu: FR-008, FR-022, FR-028.
- Nghiệm thu: AT-008, AT-018, AT-032; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Checkpoint pin/license/hash, GPU device rõ, contract tests + smoke thật, output và provenance đúng; nối UI, duyệt và export.
- Bằng chứng: [spike LaMa CUDA](../../benchmarks/2026-12-03-lama-cuda-crops/report.md), [tích hợp thử LaMa GPU](../../benchmarks/2026-12-04-lama-integration/report.md), [snapshot request](../../benchmarks/2026-12-04-task-009-request/report.md), [snapshot bền vững và timeout](../../benchmarks/2026-12-04-task-009-lifecycle/report.md), [adapter v1 thử nghiệm](../../benchmarks/2026-12-04-task-009-contract/report.md) và [lỗi backend/UI](../../benchmarks/2026-12-04-task-009-errors/report.md). Luồng thử đã nối UI và GPU; registry, provenance, acceptance và runtime phân phối chưa đầy đủ, task vẫn in_progress.

<a id="task-010"></a>

## TASK-010 — Detector Hàn và mask proposals

- Gate: G2. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-002, TASK-005.
- Yêu cầu: FR-004, FR-017.
- Nghiệm thu: AT-004, AT-017, AT-027; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Tile tọa độ gốc, không auto-approve, báo recall/precision/false positive và not_run nếu thiếu OCR.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-011"></a>

## TASK-011 — UI review, candidate, chế độ và QC

- Gate: G2. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-008, TASK-009, TASK-010.
- Yêu cầu: FR-012, FR-013, FR-016, FR-018, FR-024.
- Nghiệm thu: AT-005, AT-013, AT-014, AT-017, AT-026; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Duyệt mask bắt buộc; xem chất lượng kết quả tùy chọn, không ghi đã duyệt giả; Auto rõ kế hoạch, QC kỹ thuật hard-block; UI không chạy model main thread.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-012"></a>

## TASK-012 — ComfyUI managed instance và FLUX adapter

- Gate: G3. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-003, TASK-008, TASK-009.
- Yêu cầu: FR-009, FR-025, FR-028.
- Nghiệm thu: AT-009, AT-018, AT-019, AT-028; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Workflow allowlist/pin, prompt_id reconcile, instance riêng loopback, GPU lease và retry có giới hạn.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-013"></a>

## TASK-013 — Best-of-4 và nghiệm thu vùng khó

- Gate: G3. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-002, TASK-011, TASK-012.
- Yêu cầu: FR-012, FR-018, NFR-010.
- Nghiệm thu: AT-013, AT-017, AT-027; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Báo first/best-of-4 và review vùng rủi ro; seed/actual params/provenance đầy đủ.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-014"></a>

## TASK-014 — Batch queue, pause/cancel/resume và fault injection

- Gate: G4. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-008, TASK-011, TASK-012.
- Yêu cầu: FR-014, FR-015, FR-020, FR-025.
- Nghiệm thu: AT-015, AT-016, AT-022, AT-028; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Job state bền vững, chỉ mask duyệt, partial manifest thật; crash/retry không nhân đôi kết quả.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-015"></a>

## TASK-015 — ZIP/CBZ và quota/cache an toàn

- Gate: G4. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-004, TASK-008.
- Yêu cầu: FR-002, FR-027, NFR-009, NFR-015.
- Nghiệm thu: AT-003, AT-029; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Archive traversal/bomb/collision được chặn; dọn cache không xóa artifact được tham chiếu.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-016"></a>

## TASK-016 — Portable launcher và diagnostics offline

- Gate: G4. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-014, TASK-015.
- Yêu cầu: FR-023, FR-026, NFR-003, NFR-004, NFR-013.
- Nghiệm thu: AT-024, AT-025, AT-026; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Windows sạch/offline, path Unicode, cache tự chứa; diagnostics đã lọc, DPI và phím tắt đạt.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

<a id="task-017"></a>

## TASK-017 — Chạy release matrix và quyết định phát hành

- Gate: G4. Status: planned. Owner: chưa giao.
- Phụ thuộc: TASK-013, TASK-014, TASK-015, TASK-016.
- Yêu cầu: FR-001…FR-028 trừ FR-007 hoãn; NFR-001…NFR-017 trừ NFR-016 hoãn.
- Nghiệm thu: AT-001…AT-032 trừ AT-007/031 hoãn; đọc định nghĩa tại [acceptance tests](../quality/acceptance-tests.md).
- Kết quả cần có: Đủ bằng chứng test/quality/PERF/license; gate pass hoặc blocked có lý do, không gắn nhãn v1 khi còn thiếu bắt buộc.
- Bằng chứng: chưa có; điền commit/PR, lệnh và môi trường kiểm tra, report/ADR khi thực hiện.

## Phạm vi chưa đưa vào backlog v1

Clean OpenCV CPU, máy không GPU/NVIDIA, AI GPU AMD/Intel, PSD/ZIP export, dịch/typesetting/crawler, train model, multi-GPU/cloud hoặc marketplace plugin để sau v1. Ghi ý tưởng thành đề xuất riêng thay vì tạo task planned và ngầm mở rộng v1.
