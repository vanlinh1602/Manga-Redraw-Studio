# Thư mục portable và dữ liệu tự chứa

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Gói chạy và project

```text
MangaRedrawStudio/
  MangaRedrawStudio.exe       # launcher dùng pythonw; tên có thể đổi khi build
  runtime/{app,ai,detector}/  # chỉ tạo runtime tách khi dependency cần
  app/
  backends/comfyui/
  models/                    # checkpoint, encoder, VAE theo manifest
  workflows/
  config/
  cache/{huggingface,torch,paddle,qt}/
  temp/
  logs/
  projects/<project-id>/
    project.sqlite3
    sources/<page-id>/<original-name>
    baselines/<page-id>.png
    masks/<region-id>/<revision>.png
    candidates/<candidate-id>/patch.png
    compositions/<revision>/
    qc/
    backups/
  exports/<project-id>/<run-id>/
    pages/<relative-source-path-with-png-extension>
    manifest.json
    qc.json
    qc.csv
  licenses/
```

Mặc định mọi đường dẫn writable được resolve từ thư mục launcher, không từ CWD. Set `TEMP/TMP`, `HF_HOME`, `TORCH_HOME`, cache Paddle/Qt và biến tương đương theo **phiên bản đã pin** trước khi import thư viện hoặc tạo subprocess. Chỉ set trong process con, không đổi env toàn Windows. Tắt auto-download/telemetry của từng dependency khi có hỗ trợ; kiểm bằng giám sát I/O/mạng, không chỉ đọc biến môi trường.

App phải chạy bằng tài khoản thường, từ ổ D hoặc thư mục có dấu/khoảng trắng. Nếu thư mục tool chỉ đọc hoặc thiếu dung lượng, báo và không lén chuyển cache sang AppData. Di chuyển cả thư mục tool khi app đóng phải mở lại project được nhờ relative paths. G0–G4 yêu cầu GPU/driver NVIDIA tương thích cho inference; Windows/VC runtime cần thiết là điều kiện môi trường, không được hứa “zero dependency” nếu smoke test chưa xác nhận. Windows/driver/antivirus có thể ghi Prefetch/shader cache/crash dump: không cam kết tuyệt đối OS không ghi ổ C; cam kết app và thư viện được cấu hình không chủ động đặt dữ liệu sản phẩm ngoài tool.

Source ngoài tool chỉ đọc lúc import, copy vào project trước commit. V1 không dùng project external-linked, không cần người dùng duy trì folder nguồn sau import. Export mặc định nằm dưới tool; sao chép PNG ra nơi khác là thao tác người dùng sau đó. Không cache ảnh truyện ngoài tool để tiện hiển thị.

## Tài liệu liên quan

- [Giới hạn input và an toàn archive](input-security.md)
- [Lưu trữ, no overwrite, export và migration](storage-export.md)
- [Giấy phép, quyền sử dụng và điều kiện phân phối](../governance/licenses.md)
