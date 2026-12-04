# Provenance model thử G0

## Big LaMa — kiểm kê ban đầu và theo dõi

Tại thời điểm kiểm kê ban đầu model chưa chạy. Sau đó đã chạy [smoke CPU tổng hợp](../2026-12-03-lama-cpu-spike/report.md) và [5 crop CUDA](../2026-12-03-lama-cuda-crops/report.md); chưa phải adapter ứng dụng hoặc acceptance.

- Checkpoint Places2 Big LaMa gốc, **không** tự nhận là checkpoint manga chuyên biệt. Chủ dự án xác nhận mục đích phi thương mại.
- [Hướng dẫn LaMa upstream](https://github.com/advimman/lama#inference) dẫn tới [archive Big LaMa](https://huggingface.co/smartywu/big-lama). Trang model công bố nhãn Apache-2.0; cần hoàn tất kiểm tra quyền weights/dữ liệu và nghĩa vụ riêng trước phân phối. Chưa đánh dấu license phân phối đã duyệt.
- Revision Hugging Face: `05cb2be7f8dbe6ca7c6e78f4fc827a4b2baaa4a9`; archive `big-lama.zip`, 381.428.720 byte. Metadata LFS SHA-256 và hash file đã tải đều là `f1b358ca24093b93a106183b98a3dea6e8ed09f3b43ea7251eb2c81e7b4575f6`.
- File cục bộ: `models/big-lama-05cb2be7.zip` và `models/lama-05cb2be7/big-lama/`. Config SHA-256 `4fdeed49926e13b101c4dd9e193acec9e58677dfdb4ba49dd6a3a8927964e2a7`; `models/best.ckpt` SHA-256 `fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423`.
- Kiểm archive: đúng hai file dự kiến và các thư mục tương ứng, giải nén trong thư mục dự án; chưa thực thi config hoặc deserialize checkpoint. File checkpoint có thể chứa pickle: chỉ load sau khi xử lý trust boundary và chuẩn bị runtime phù hợp. Model không được đưa vào Git.
- Tại thời điểm kiểm kê ban đầu runtime/adapter, device/precision, chất lượng và AT-008 đều `not_run`. Xem báo cáo smoke tiếp theo; chất lượng và AT-008 vẫn `not_run`. Hash khớp không tự chứng minh model an toàn.

## FLUX.1 Fill [dev] — đã có hai file, chưa chạy

[Trang model chính thức](https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev) áp dụng FLUX.1 [dev] Non-Commercial License và yêu cầu người dùng tự đăng nhập, chấp nhận điều kiện truy cập. Người dùng xác nhận dự án hoàn toàn phi thương mại và tự cung cấp hai file tại `models/flux/`; không lưu token. Metadata công khai của revision `7326a96224b2513681b5d97281c83af967926bb6` được truy vấn để đối chiếu ngày 03/12/2026:

| File | Byte | SHA-256 metadata và file cục bộ |
|---|---:|---|
| `flux1-fill-dev.safetensors` | 23.804.922.408 | `03e289f530df51d014f48e675a9ffa2141bc003259bf5f25d75b957e920a41ca` |
| `ae.safetensors` | 335.304.388 | `afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38` |

Hash và kích thước khớp metadata chính thức. Chưa có text encoder CLIP/T5, workflow và runtime đã pin, chưa chạy GPU, chưa kiểm tra quyền phân phối hoặc tính tương thích của toàn pipeline; không suy ra một file 23,8 GB chạy vừa VRAM 16 GB. FP8/offload là phương án thử cần ghi actual params và kiểm chất lượng, không phải fallback ngầm. Backend này `not_run` và G0 chưa pass.
