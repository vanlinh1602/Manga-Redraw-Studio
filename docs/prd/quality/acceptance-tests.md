# Acceptance tests và truy vết yêu cầu

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

Các test dưới đây là **đặc tả cần triển khai**, chưa tồn tại/chưa chạy trong lần viết PRD. Bộ unit/integration CPU chạy không tải model; bộ GPU/Windows đánh dấu riêng. Mọi test phải ghi pass/fail/skipped/not_run cùng môi trường; skipped không được tính pass. Không dùng mock adapter để tuyên bố model thật hoạt động.

| ID | Given / When / Then rút gọn | Yêu cầu / tầng |
|---|---|---|
| AT-001 | Có PNG/RGB/RGBA, JPG, WEBP và tên Việt/Hàn; import thư mục → thứ tự ổn định, đúng W/H/baseline/hash, source byte không đổi, lỗi riêng được báo | FR-001, FR-003; NFR-012 / integration |
| AT-002 | Có file hỏng, ảnh động, CMYK/16-bit, EXIF xoay và ảnh vượt cap → từ chối đúng lý do trước xử lý; file hợp lệ không mất; không tự đổi mode/resize ngoài policy | FR-001; NFR-009 / integration |
| AT-003 | ZIP/CBZ có subfolder, traversal/UNC/drive, symlink, case collision, zip bomb và quá quota → không ghi ngoài staging/project, rollback phần chưa commit; bản sạch import theo natural sort | FR-002; NFR-009 / security integration |
| AT-004 | Detector thật chạy corpus Hàn có manifest → tọa độ trả về gốc đúng, có vùng bỏ sót báo qua review, không auto-approve; recall/precision được tính riêng | FR-004 / detector integration + evaluation |
| AT-005 | Vẽ/xóa polygon/cọ trên ảnh dài ở zoom 25/100/400%, pan và undo/redo → mask pixel đúng tọa độ gốc; view resize không đổi mask, thao tác tiếng Việt có phím tắt | FR-005, FR-024 / UI |
| AT-006 | Mask đã duyệt, sửa grow/biên/1 pixel hoặc undo về bản cũ → tạo revision, mất approval hiện tại; không dùng candidate/QC cũ cho bản mới nếu chưa tái xác thực | FR-006 / unit + integration |
| AT-007 | **Hoãn sau v1:** OpenCV chạy crop/mask chuẩn gồm vùng trắng và nét → shape/polarity đúng, input bất biến; cùng request cho kết quả xác định ở codec/runtime pin | FR-007; NFR-008 / CPU contract |
| AT-008 | LaMa checkpoint thật đã hash chạy 5 crop cố định → output đúng contract, trace đầy đủ, lỗi thiếu/hỏng model rõ; chất lượng ghi riêng, không mặc nhiên pass từ shape | FR-008 / GPU smoke + contract |
| AT-009 | ComfyUI instance quản lý riêng chạy workflow FLUX thật, mất WS rồi nối lại → map prompt_id đúng, không submit hai lần, result đúng crop và provenance; cancel không chạm job ngoài app | FR-009 / adapter mock + Windows GPU thật |
| AT-010 | Crop ở bốn góc/mép, kích thước lẻ và bbox 1 pixel; pad, scale, inverse, stitch → không lệch một pixel, không viền mới, W/H giữ nguyên. Mask một/nhiều thành phần, biên ngưỡng và bắc cầu → nhóm xác định, không thêm/mất/chéo pixel | FR-005, FR-010; NFR-001 / unit property tests |
| AT-011 | Backend giả cố đổi mọi pixel crop; có mask rỗng, một pixel, đặc, lỗ, sát biên, RGBA → chỉ pixel trong A có thể đổi; alpha giữ nguyên; cố vi phạm làm export fail | FR-011, FR-016; NFR-001 / unit + integration |
| AT-012 | Nhiều nhóm/tile và vùng lịch sử overlap, thứ tự cố định và seed cố định → compositor CPU xác định; grouping mask con hợp đúng A, lấy RAW cho mỗi nhóm; thay order vùng lịch sử tạo revision mới; feather không vượt A; seam được cảnh báo | FR-005, FR-010, FR-011 / unit + visual |
| AT-013 | Sinh 4 candidate với seed đã resolve; chọn/reject/chọn lại → lưu đúng provenance, chỉ patch được chọn đi vào composition; kết quả chưa review vẫn được xuất nếu hợp lệ, không ghi nhận đã review | FR-012, FR-018; NFR-010 / integration + UI |
| AT-014 | Chọn các chế độ GPU, Auto chưa hiệu chỉnh và sau hiệu chỉnh → kế hoạch backend/version rõ; vùng rủi ro không tự FLUX; sửa kế hoạch cập nhật request snapshot | FR-013 / integration |
| AT-015 | Batch nhiều trang gồm mask chưa duyệt và file lỗi → xử lý đúng vùng hợp lệ, trang còn lại needs_review/failed, pause không nhận việc mới, UI không báo complete giả | FR-014 / integration + UI |
| AT-016 | Kill UI/worker tại submit, file temp, commit DB và export → mở lại integrity scan đúng, running cũ interrupted; retry không nhân đôi candidate hoặc làm lại phần commit hợp lệ | FR-014, FR-015; NFR-007 / fault injection |
| AT-017 | Cố ý có chữ sót/seam/biến dạng và một ca sai RAW LOCK → kỹ thuật fail chặn; chữ sót/seam cảnh báo; OCR unavailable là not_run; không xem chưa review là đã duyệt | FR-016…FR-018 / integration + human QC |
| AT-018 | Thiếu/hỏng checkpoint, GPU unavailable, VRAM ít và license-blocked → báo mã đúng, không download hoặc đổi backend lén; mở project/chỉnh mask vẫn dùng được | FR-008, FR-022, FR-025, FR-028 / integration |
| AT-019 | Workflow thiếu node, node lạ, path output ngoài job hoặc result sai shape → reject trước ingest, không thực thi mã/ghi ngoài job; timeout không resubmit mù | FR-009; NFR-009 / adapter security |
| AT-020 | Save/open/move project, mở bằng hai app, migrate thành công/thất bại và schema tương lai → source/candidate/selection còn đủ; một writer; backup/rollback đúng, không downgrade | FR-003, FR-021; NFR-007 / storage integration |
| AT-021 | Export batch có stem trùng/case collision, source lẫn JPG/PNG và trang có mask chưa duyệt → run mới, mapping tên đầy đủ, không overwrite; manifest mọi input và trạng thái partial chính xác | FR-019, FR-020; NFR-002 / Windows integration |
| AT-022 | Trong lúc job chạy thay mask/candidate/source hash hoặc nhận event attempt cũ → result stale cách ly, không đổi selection/approval/QC hiện hành; một nhóm lỗi/hủy không công bố candidate dở dang; fingerprint truy vết được | FR-006, FR-015; NFR-010 / integration |
| AT-023 | PNG decode lại bị đổi 1 pixel ngoài A, file hỏng, disk-full, destination bị tạo đồng thời → chặn publish, giữ source/output cũ; output hợp lệ đúng sample baseline ngoài A | FR-019; NFR-001, NFR-002 / fault injection |
| AT-024 | Máy Windows sạch không Python hệ thống; tool ở D:\\Công cụ truyện\\, đủ model, ngắt mạng, đổi CWD rồi chạy/move folder → launcher/worker dùng runtime riêng, cache trong tool; không mở CMD thường trực | FR-022, FR-023, FR-028; NFR-003, NFR-004, NFR-012, NFR-014 / portable smoke |
| AT-025 | Chạy toàn phiên offline và tạo diagnostics → capture mạng chỉ loopback, log không token/ảnh/path tuyệt đối mặc định; theo dõi write ngoài tool phân biệt OS/driver với app | FR-023, FR-026; NFR-003, NFR-015 / Windows audit |
| AT-026 | UI ở 100/150/200% DPI, thao tác bàn phím khi GPU busy → nhãn đọc được, focus đúng, không chỉ màu; đo PERF-01…PERF-03 không bỏ outlier | FR-024; NFR-005, NFR-013 / UI benchmark |
| AT-027 | Holdout Hàn đã khóa có review/rubric → báo detector và candidate đầu/best-of-4, nhóm khó, failure; đạt ngưỡng đã chốt mới pass, không dùng tuning thay holdout | FR-004, FR-017 / evaluation |
| AT-028 | Stress PERF-04/05/06 và ép OOM thật/mô phỏng → GPU tuần tự, retry giới hạn, không mất project; actual params không bị đổi lén; metrics/failure được lưu | FR-025; NFR-006 / GPU + stress |
| AT-029 | Cache vượt quota và đang có candidate/model được tham chiếu → chỉ dọn artifact unreferenced/không dùng sau kiểm tra, báo disk cần, không xóa source/export/model active | FR-027; NFR-015 / integration |
| AT-030 | Chuẩn bị release với lockfile/SBOM/model manifest → mỗi thành phần có version/hash/nguồn/license/được dùng/phân phối; thành phần chưa rõ quyền bị loại khỏi gói và capability báo unavailable | NFR-011, NFR-014 / release review |
| AT-031 | **Hoãn sau v1:** trên Windows được hỗ trợ, không có GPU NVIDIA và runtime AI → mở ảnh, chỉnh và duyệt mask, Clean CPU rồi xuất PNG; AI báo unavailable, RAW LOCK và no overwrite vẫn được kiểm | NFR-016, FR-007, FR-028 / Windows integration |
| AT-032 | Trên Windows có NVIDIA GPU/CUDA được hỗ trợ, import ảnh → chỉnh/duyệt mask → chạy LaMa GPU thật → xuất PNG không cần duyệt chất lượng; kiểm device thực, provenance, RAW LOCK sau decode và no overwrite; thiếu GPU không tự chuyển CPU | FR-008, FR-018, FR-019; NFR-001/002/017 / Windows GPU integration |

Ngoài bảng: kiểm dependency/import cho NFR-008 bằng test import core khi không có Qt/Torch/Paddle, contract tests dùng cùng fixture cho tất cả adapter. Không viết snapshot UI thay cho chứng minh pixel. Tests bảo vệ bất biến phải fail khi cố tình bỏ bước clip mask hoặc decode verification.

## Tài liệu liên quan

- [Yêu cầu chức năng](../requirements/functional.md)
- [Yêu cầu phi chức năng](../requirements/non-functional.md)
- [Roadmap, mốc phát triển và gate nghiệm thu](../delivery/roadmap.md)
