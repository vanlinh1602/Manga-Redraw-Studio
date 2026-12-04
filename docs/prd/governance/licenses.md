# Giấy phép, quyền sử dụng và điều kiện phân phối

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## License ledger khởi điểm

Thông tin nguồn công khai kiểm tra ngày 03/12/2026; **phải kiểm lại license của đúng revision/artifact được chọn trước tích hợp/phân phối**. Bảng này không cấp quyền cho một checkpoint chưa chọn. Giấy phép ứng dụng do chủ repository quyết định sau khi xét thành phần thực dùng.

| Thành phần | Điều đã xác minh / chưa chốt | Hành động bắt buộc |
|---|---|---|
| PySide6/Qt for Python | Có các lựa chọn LGPL/commercial và thành phần bên thứ ba; không suy rộng quyền của một module sang mọi Qt module. [Tài liệu giấy phép Qt](https://doc.qt.io/qtforpython-6/licenses.html), [Commercial Use](https://doc.qt.io/qtforpython-6/commercial/index.html) | Chọn module thực dùng, lưu notices và phương án đóng gói đáp ứng license đã chọn |
| Lucide 0.468.0 | SVG theo [tag 0.468.0](https://github.com/lucide-icons/lucide/tree/0.468.0/icons), license ISC và notice tại `core/ui/resources/lucide/LICENSE` | Giữ license và notice cùng SVG khi đóng gói; danh sách nguồn trong `SOURCE.txt` |
| ComfyUI | Upstream công bố GPL-3.0. [License upstream](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE) | Rà nghĩa vụ khi bundle/sửa đổi; tách process không tự chứng minh mọi nghĩa vụ license đã hết |
| ComfyUI-GGUF | License code upstream Apache-2.0, không cấp quyền thay cho weights. [License upstream](https://github.com/city96/ComfyUI-GGUF/blob/main/LICENSE) | Ghi commit, notices, license riêng cho quantized checkpoint và nguồn model gốc |
| FLUX.1 Fill dev | Model dùng FLUX.1 [dev] Non-Commercial License; điều khoản cho weights/model và output khác nhau. [License model chính thức](https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev/blob/main/LICENSE.md) | Đọc đúng bản license; xác minh quyền chạy cho mục đích khai báo, quyền phân phối weights, yêu cầu review/notice liên quan; không dùng “output thương mại được” để suy ra chạy model cho dịch vụ trả phí được |
| LaMa / “LaMa Manga” | [Dự án LaMa upstream](https://github.com/advimman/lama) là điểm xuất phát; checkpoint manga/ONNX/wrapper cụ thể chưa được chọn | Rà code + checkpoint + training-data/model terms riêng; chưa rõ thì không bundle |
| Detector/OCR | [Tài liệu PaddleOCR chính thức](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html); phiên bản/checkpoint detector chưa pin | Kiểm code, weights, khả năng Hàn và runtime Windows; không tải/cài tự động khi inference |
| Crop and Stitch | [Repo tham khảo upstream](https://github.com/comfyorg/comfyui-crop-and-stitch); không mặc nhiên cần nhúng | Chỉ tích hợp nếu có lợi và đã rà license đúng commit; core compositor vẫn do app kiểm |
| Python/PyTorch/OpenCV/Pillow/NumPy/CUDA runtime/encoder/VAE | Chưa chọn toàn bộ artifact/version | Lập SBOM và kiểm license redistribution/notice theo gói thực tế, không gắn một nhãn cho cả stack |

### Rà soát LaMa ngày 04/12/2026

- Mã upstream ở commit `786f5936b27fb3dacd2b1ad799e4de968ea697e7` có [LICENSE Apache-2.0 tại đúng commit](https://github.com/advimman/lama/blob/786f5936b27fb3dacd2b1ad799e4de968ea697e7/LICENSE). Đây là bằng chứng cho mã repository, không tự xác nhận điều khoản cho checkpoint.
- Với checkpoint SHA-256 `fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423`, chưa tìm được điều khoản weights và quyền phân phối được xác nhận cho đúng artifact. Một [yêu cầu làm rõ upstream](https://github.com/advimman/lama/issues/365) vẫn nêu điểm chưa rõ này; nội dung issue là câu hỏi của người dùng, không phải kết luận của chủ sở hữu quyền. Trạng thái weights tiếp tục `unreviewed`, không bundle. Thử nghiệm phi thương mại đã ghi nhận không tự xác lập quyền dùng hoặc phân phối rộng hơn.

Không phân phối model bị gated bằng token tài khoản của tác giả app. Mặc định package app và model tách, nhưng sau khi người dùng chuẩn bị model hợp lệ thì mọi file runtime phải nằm trong thư mục tool để chạy offline. Import model thủ công có checksum và trạng thái license chưa duyệt; việc người dùng có file không tự chứng minh quyền dùng. Với FLUX restricted, chỉ cho declared use đã được rà hoặc chọn backend khác hợp lệ; dùng có trả phí/thương mại phải có cơ sở quyền tương ứng, không chỉ tick một hộp để bỏ hạn chế.

Dữ liệu truyện cần quyền sử dụng thích hợp; không commit truyện riêng tư/có bản quyền vào public fixtures. Phần AI suy đoán và kết quả xuất cần người dùng review theo mục đích phân phối. Chi phí API bắt buộc bằng 0 theo thiết kế local; không cam kết tổng chi phí bằng 0 vì điện, SSD và quyền model có thể phát sinh.
