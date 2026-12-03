# Definition of Done và công việc khởi đầu

[Mục lục PRD](../../../PRD.md) · [Quy tắc quản lý tài liệu](../README.md)

## Definition of Done cho một thay đổi

- Nêu FR/NFR/AT liên quan và các caller/schema/UI/config/fixture bị ảnh hưởng; không chỉ sửa adapter rồi bỏ compositor/caller cũ.
- Code tối thiểu đúng contract, test phù hợp chạy pass; bug có ca tái hiện trước/sau. Không tải model hoặc chạy GPU trong unit suite mặc định.
- Thay contract/schema/preset có version, migration/compatibility và ADR nếu ảnh hưởng thiết kế; cập nhật PRD/AGENTS chỗ liên quan.
- Không log ảnh/token, không ghi ngoài tool, không overwrite source/output; kiểm RAW LOCK cho thay đổi liên quan ảnh.
- Handoff ghi commit, đã chạy/chưa chạy, máy/model, artifact bằng chứng, giới hạn và bước kế tiếp. Không báo “GPU đã pass” từ mock.

## Backlog có thể bắt đầu ngay

1. Kiểm repository hiện có, đọc AGENTS và xác nhận chưa có triển khai nào mâu thuẫn. Tạo skeleton tối thiểu cho core/test, lock dependency sau spike.
2. Tạo fixture ảnh tổng hợp có texture/alpha và bộ test RAW LOCK thất bại có chủ đích; viết compositor/crop làm test pass.
3. Tạo import baseline + project store + export create-new/decode verification; chứng minh một luồng PNG→mask thủ công→LaMa GPU→PNG giữ pixel.
4. Lấy corpus hợp lệ và benchmark LaMa/FLUX/ứng viên detector trên Windows máy đích. Ghi kết quả vào docs/benchmarks và ADR; không thay mục tiêu bằng kết quả tự suy ra.
5. Hoàn thiện UI mask/review, rồi queue/checkpoint và portable theo từng gate. Không xây dashboard/marketplace/plugin framework trước lõi an toàn.
