# Tích hợp thử LaMa GPU

- Gate G0 blocked; G1 chưa qua. TASK-009 in_progress. FR-008/018/019/022/028, NFR-001/002/017, AT-008/018/023/032: bằng chứng một phần, chưa acceptance pass.
- Windows, Python nhúng 3.12.10; PyTorch 2.7.1+cu126; GPU NVIDIA `cuda:0`. Checkpoint SHA-256 `fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423`; mã generator upstream pin theo hash, nguồn commit `786f5936b27fb3dacd2b1ad799e4de968ea697e7`. Không đánh giá quyền phân phối.
- Test GPU: `MRS_GPU_TEST=1`, `QT_QPA_PLATFORM=offscreen`, chạy `tests/gpu/test_lama_pipeline.py` bằng unittest và runtime thử: 3 pass. Gồm 5 crop giữa từ 5 chương corpus với mask chữ nhật tổng hợp, luồng workspace RGBA → PNG kiểm alpha, pixel ngoài mask và source, cùng luồng UI offscreen. Không phải holdout hay đánh giá chất lượng SFX, không phải UI Windows tương tác thực.
- Store M0 version 3 lưu provenance thử nghiệm, migration version 2 có SQLite backup và transaction. Không phải schema project v1 đầy đủ. Chưa có kiểm thử crash process/disk-full thực.
- Backend đang là callable thử nghiệm, chưa đáp ứng đầy đủ interface submit/poll/cancel/fetch_result, timeout và provenance theo contract. Giới hạn crop 1024, một region. Chưa chứng minh portable, offline bằng giám sát mạng, GPU OOM thực, license phân phối hoặc AT-008/018/023/032 toàn bộ. Không dùng mock để kết luận model thật hoạt động.
