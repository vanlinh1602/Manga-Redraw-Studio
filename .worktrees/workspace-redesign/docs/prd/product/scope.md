# Phạm vi, ưu tiên và non-goals

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

**M0**: lõi ảnh an toàn + chỉnh mask thủ công + LaMa GPU, chạy đầu cuối. **M1**: thêm nhận diện chữ Hàn, dự án và giao diện review đủ dùng. **V1**: thêm adapter FLUX/ComfyUI, batch, QC và portable đã nghiệm thu. Những bước này là các gate phát triển, không đổi định nghĩa v1 để che việc thiếu FLUX hoặc batch. Nếu FLUX chưa qua kỹ thuật/giấy phép, chỉ được phát hành bản M1 có ghi giới hạn rõ.

Windows v1 hướng tới GPU NVIDIA/CUDA tương thích. Clean CPU, máy không GPU và AI trên GPU AMD/Intel dành cho sau v1. CPU vẫn xử lý UI, I/O và lõi ảnh; không tự fallback inference khi GPU không khả dụng. Cấu hình tối thiểu và hiệu năng chưa được xác minh; công bố theo kiểm thử thực tế.

| Trong v1 | Ngoài phạm vi v1 / dành cho sau |
|---|---|
| PNG/JPEG/WEBP tĩnh, thư mục, ZIP/CBZ chỉ chứa ảnh; ảnh dài | PDF, PSD nhiều lớp, ảnh động, camera RAW, TIFF/PNG 16-bit, CMYK |
| Mask tự vẽ và gợi ý từ detector, ưu tiên Korean SFX | Nhận diện hoàn hảo mọi ngôn ngữ, tự hiểu chính xác mọi nét vẽ |
| LaMa, FLUX qua adapter GPU; chọn thủ công và Auto có kiểm soát | Clean OpenCV CPU, huấn luyện/fine-tune model riêng, model cloud bắt buộc, marketplace plugin |
| Crop/context, inpaint, stitch ở tọa độ gốc, RAW LOCK | Upscale/chỉnh màu toàn trang, thay phong cách, tái sinh toàn bộ trang |
| Lưu project, batch tuần tự GPU, retry/cancel/resume, QC | Cộng tác nhiều người, nhiều máy/GPU, đồng bộ cloud |
| PNG và báo cáo QC, giữ cấu trúc tên tương đối | Dịch truyện, typesetting, crawler/tải truyện từ website, trình vẽ thay Photoshop |
| 1–4 candidate cho một vùng khó, người dùng chọn | Sinh không giới hạn và tự chọn kết quả hoàn toàn không có người duyệt |

OCR dùng để hỗ trợ phát hiện/chữ sót, không phải module dịch. Tiếng Nhật/Trung là điểm mở rộng; không được làm giảm ưu tiên tiếng Hàn. Tư liệu tham khảo trong chat như Bear, KOMA, BallonsTranslator có thể giúp nghiên cứu, không mặc nhiên là dependency hoặc mã được phép sao chép.
