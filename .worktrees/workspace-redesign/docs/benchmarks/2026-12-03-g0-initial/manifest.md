# Manifest khảo sát G0

Corpus hiện tại nằm trong `projects/corpus/`, thay cho tham chiếu ngoài dự án. [Manifest JSON](corpus-manifest.json) ghi đường dẫn tương đối, byte, kích thước và SHA-256 của 39 ảnh. Metadata chỉ để nhận dạng dữ liệu được người dùng cung cấp; chưa chứng nhận quyền phân phối. Không đưa file ảnh hay path cá nhân vào Git. Tám thư mục chưa được xác nhận tương ứng các chương độc lập; chưa chọn holdout.

## Wheel thử Windows x64, Python 3.12

Nguồn: PyPI, tải bằng pip ngày 03/12/2026. Hash nhận dạng wheel đã tải, chưa là xác nhận provenance độc lập hay lockfile sản phẩm. License chi tiết của từng binary/bundled library còn phải kiểm.

| Artifact | SHA-256 |
|---|---|
| numpy-2.2.6-cp312-cp312-win_amd64.whl | `c1f9540be57940698ed329904db803cf7a402f3fc200bfe599334c9bd84a40b2` |
| opencv_python_headless-4.11.0.86-cp37-abi3-win_amd64.whl | `6c304df9caa7a6a5710b91709dd4786bf20a74d57672b3c31f7033cc638174ca` |
| pillow-11.2.1-cp312-cp312-win_amd64.whl | `14e33b28bf17c7a38eede290f77db7c664e4eb01f7869e37fa98a5aa95978941` |
| PySide6-6.8.3-cp39-abi3-win_amd64.whl | `722dc0061d8ef6dbb8c0b99864f21e83a5b49ece1ecb2d0b890840d969e1e461` |
| PySide6_Addons-6.8.3-cp39-abi3-win_amd64.whl | `67548f6db11f4e1b7e4b6efd9c3fc2e8d275188a7b2feac388961128572a6955` |
| PySide6_Essentials-6.8.3-cp39-abi3-win_amd64.whl | `3c0fae5550aff69f2166f46476c36e0ef56ce73d84829eac4559770b0c034b07` |
| shiboken6-6.8.3-cp39-abi3-win_amd64.whl | `bca3a94513ce9242f7d4bbdca902072a1631888e0aa3a8711a52cc5dbe93588f` |
