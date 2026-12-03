# Manga Redraw Studio

Dự án desktop Windows portable để clean/redraw truyện với AI local. Bộ tài liệu hiện tại là nền tảng phát triển; chưa bao gồm mã ứng dụng, model hay kết quả chạy thử.

- [PRD và mục lục đặc tả](PRD.md)
- [Hướng dẫn cho agent](AGENTS.md)
- [Backlog có thể triển khai](docs/prd/delivery/backlog.md)
- [Roadmap và gates nghiệm thu](docs/prd/delivery/roadmap.md)
- [Cách quản lý và cập nhật tài liệu](docs/prd/README.md)

Đọc `PRD.md` trước khi bắt đầu. Giữ nguyên pixel ngoài approved mask, không overwrite và chạy local là các yêu cầu nền tảng.

## Môi trường phát triển

Python 3.11 là baseline đề xuất; phiên bản runtime và dependency sẽ được khóa sau kiểm chứng G0 trên Windows. Tạo môi trường ảo riêng và cài package cùng pytest trong môi trường đó khi đã chọn được dependency phù hợp. Cấu hình pytest tìm package `core` và đăng ký marker `gpu`; unit/integration không được tự tải model.

Hiện repository mới có cấu trúc nền, chưa có chức năng ứng dụng hoặc bộ test để chạy. Hai file `.bat` chỉ báo chưa triển khai. Runtime, model và dữ liệu làm việc không đưa vào Git; các thư mục này được tạo khi chuẩn bị môi trường portable.
