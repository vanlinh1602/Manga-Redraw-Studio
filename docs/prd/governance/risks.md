# Risk register và trách nhiệm xử lý

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Risk register

| ID | Rủi ro | Phòng ngừa / bằng chứng cần có | Chủ trách nhiệm |
|---|---|---|---|
| RISK-01 | Korean SFX detector bỏ sót chữ hoặc nhận nhầm nét vẽ | Corpus holdout, manual mask, không auto-approve, báo recall/precision theo nhóm | AI/QC |
| RISK-02 | AI bịa nét mặt/tay/tóc, sai ý tác giả; kết quả chưa review có thể được xuất | Cho phép xem/so sánh, cảnh báo vùng rủi ro và ghi trạng thái review thực; không hứa khôi phục đúng nét bị che | Chủ sản phẩm + AI |
| RISK-03 | Grow/blur/stitch làm đổi vùng ngoài mask | Quyền ghi A nhị phân, clip sau mọi transform, QC PNG sau decode, export hard block | Core/QC |
| RISK-04 | FLUX toàn pipeline vượt 16 GB hoặc quá chậm | G0 đo encoder/VAE/sampling/offload, một GPU lease, preset đã đo, giới hạn retry | Backend |
| RISK-05 | Ảnh dài/archive làm cạn RAM/SSD | Cap, lazy preview, crop/tile, memory budget, stress và disk-full test | Storage/QC |
| RISK-06 | Dependency CUDA/Paddle/Qt/custom node xung đột | Runtime riêng khi cần, pin/hash, portable clean-machine smoke, không auto-update | Packaging |
| RISK-07 | Model/code license không cho mục đích dùng hoặc redistribute | Ledger theo artifact; capability bị chặn trước release nếu chưa rõ | Chủ repository |
| RISK-08 | Mất dữ liệu do crash/overwrite/schema | Immutable source, transaction/checkpoint/backup, create-new output, fault injection | Storage |
| RISK-09 | Backend/custom node gửi mạng hoặc thực thi code lạ | Instance quản lý riêng loopback, allowlist/hash, không cài node từ project, audit offline | Backend/Packaging |
| RISK-10 | Tuyên bố hiệu năng sai do chỉ thử crop dễ | Corpus/holdout, đo p50/p95/failure + máy/model chính xác, kết quả not_run trung thực | QA |

Một người có thể giữ nhiều vai trò; vai trò không ngụ ý phải tạo nhiều agent. Các việc GPU phải xếp hàng dù phần code phát triển song song.
