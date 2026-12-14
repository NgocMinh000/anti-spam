# Tra cứu kiến trúc AntiSpam

Mở [AntiSpam.html](../AntiSpam.html) bằng trình duyệt. Tệp đã nhúng phông chữ, dữ liệu và các tệp tải xuống. Có thể sao chép riêng tệp này sang máy khác. Dùng Ctrl + K để tìm nhanh.

- `#flow` phát lại 9 mẫu kiểm thử qua 10 checkpoint V7. Nhấn một nút sơ đồ hoặc chạy lần lượt. Mẫu được chọn để giải thích các trường hợp khác nhau. Tất cả chỉ số tổng hợp dùng toàn bộ tập tương ứng.
- `#model`, `#features`, `#training` và `#data` giải thích kiến trúc XLM-R, đầu ra hai lớp, lịch sử, bộ cây và cách chia dữ liệu.
- `#metrics` chuyển giữa validation và test. Ngưỡng được lấy từ thí nghiệm. Chọn epoch trên trang chỉ đổi góc xem. E05 là ví dụ mở đầu, không phải quyết định triển khai. Các đường ROC và PR rút gọn còn 251 điểm để vẽ. AUC và AP được tính trên toàn bộ điểm.
- `#cpu` phát lại bốn trường hợp của demo cục bộ trên tập dữ liệu riêng. `#v8` mô tả notebook, chưa có số đo V8 trong gói này.

## Tạo lại tệp

Từ thư mục gốc dự án, chạy `python web/bundle.py` sau khi sửa giao diện. Chỉ cần thư viện chuẩn Python và các tệp nguồn, bao gồm notebook V8, báo cáo và bảng CSV V7. Giữ nguyên web/data.js nếu chỉ thay giao diện.

Để cập nhật số liệu, dùng môi trường của dự án có numpy, scipy, scikit-learn, joblib, lightgbm và tokenizers 0.22.2. Chạy lần lượt hai lệnh sau trên WSL với các kết quả gốc trong artifacts. Chỉ nạp tệp joblib do dự án tạo và đã tin cậy.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c 0 python web/build_data.py
python web/bundle.py
```

Script kiểm tra tokenizer, đọc kích thước tham số, phát lại cây, đối chiếu xác suất và tạo web/data.js. Nếu thay thí nghiệm, cần rà soát các hằng số, mô tả và ví dụ trong mã giao diện. Trình duyệt dùng điểm đã lưu, không huấn luyện hoặc chạy XLM-R trên tin mới.
