# Phát hiện spam trong tin báo tiếng Việt

Mở [AntiSpam.html](AntiSpam.html) bằng trình duyệt để xem sơ đồ xử lý, 29 đặc trưng, 9 tin mẫu và kết quả 10 epoch. Website đã nhúng dữ liệu để xem ngoại tuyến. [Hướng dẫn cập nhật](web/README.md).

| Thành phần | Nội dung |
|---|---|
| [V8 · Notebook Colab T4](AntiSpam_V8_Recall_T4.ipynb) | Thử nghiệm epoch 5 và 6 để tăng recall với FPR dưới 0,5%. Chưa có kết quả trong dự án. |
| [V7 · Notebook Colab T4](AntiSpam_V7_Epochs_T4.ipynb) | [Kết quả đã đo](KET-QUA-V7.md) trên dữ liệu mô phỏng và [mã kiểm tra](v7/check.py). |
| [Dữ liệu V6](v6/README.md) | 100.000 lượt mô phỏng trong 7 lĩnh vực, có mã người gửi ổn định. |
| [Tổng quan nghiên cứu](nghien-cuu-chong-spam-tin-bao.md) | Tài liệu tham khảo và các hướng tiếp cận. |

V7 và V8 dùng năm trường `text`, `timestamp`, `longtitude`, `latitude`, `userid`. Cách viết `longtitude` được giữ theo dữ liệu gốc. Nhãn và trường kiểm toán tách riêng. Điểm spam không xác minh tính xác thực của sự việc.

## Tái lập

- Hai notebook có sẵn bộ sinh dữ liệu. Dùng Google Colab T4 để fine-tune. Chạy `python v7/build.py` để tạo lại notebook V7 từ mã nguồn, không cần kết quả thử nghiệm cũ.
- Chạy `python v6/prepare.py` nếu cần tạo lại dữ liệu V6 trên máy. Chạy `python pretrained/fetch.py` nếu cần tải đúng phiên bản XLM-R nền.
- Các đường dẫn `artifacts/` trong báo cáo trỏ tới tệp cục bộ, không có trong Git. Dữ liệu nằm trong `artifacts/v6/`, mô hình nền ở `artifacts/pretrained/sms/`, kết quả và checkpoint V7 ở `artifacts/v7/run/`.
- Với Python 3.12 và uv trên Linux hoặc WSL, dùng `bash run.sh test` để chạy kiểm thử. Khi có ZIP V7 gốc trong thư mục kết quả và dữ liệu V6, chạy `uv run --frozen python v7/check.py` để kiểm tra và viết lại bảng đánh giá. Kết quả epoch 2 được đối chiếu với [SHA-256 và ngưỡng gốc](v7/epoch2_reference.json). Bước `uv run --frozen python v7/validate_files.py` kiểm tra thêm tệp E05.safetensors đã lưu riêng.

## Công cụ CSV trên CPU

Hai lệnh `train` và `predict` dùng TF-IDF, hồi quy logistic và LightGBM độc lập với các notebook XLM-R. CSV cho công cụ này dùng tên cột `longitude`.

Mẫu CSV UTF-8 cho lệnh train, chỉ dùng để minh họa cách điền các cột.

```csv
text,timestamp,longitude,latitude,userid,label
"Có người dán quảng cáo cho vay ở cổng trường",2026-01-11T08:00:00+07:00,105.85,21.03,id_A,0
"Cho vay nhanh, đăng ký ngay",2026-01-11T08:05:00+07:00,,,id_B,1
```

- Giả định `label=1` là spam, `0` là tin hợp lệ. Xác nhận cách gán nhãn, nhất là tin trùng, ngoài phạm vi, thiếu thông tin hay chưa xác minh. Mô hình học cách phân loại của bộ nhãn, không xác minh hiện trường.
- Giờ ISO không kèm múi giờ được hiểu theo giờ Việt Nam. Cũng nhận Unix giây. Thời điểm được quy về giây UTC, các tin cùng giây không thấy nhau. Giả định thứ tự theo giờ gửi phản ánh đúng trình tự thông tin có sẵn. Nếu có tin gửi bù nên dùng thời điểm máy chủ nhận để phát lại lịch sử.
- Tọa độ thiết bị phải đủ cặp hoặc để trống cả hai. Mã người gửi là chuỗi ổn định không rỗng, chỉ dùng tra lịch sử. Không có trường thời điểm xác nhận nhãn nên chưa đưa tỷ lệ spam lịch sử đã duyệt vào mô hình.
- Lệnh predict nhận CSV cùng cấu trúc bỏ cột label hoặc bỏ qua label nếu có. Kết quả JSONL theo thứ tự thời gian tăng dần, trong cùng giây giữ thứ tự ban đầu. `chronological_index` là thứ tự đã sắp xếp, không nhất thiết là dòng gốc.
- Khi dùng JSON, tọa độ có thể ở hai trường cấp cao nhất, trong `location` hoặc đặt `location` bằng null. Lịch sử từ `--history` phải kết thúc trước tin đầu tiên. Nếu không nạp lịch sử, mỗi lệnh bắt đầu với trạng thái trống. Dùng `--stream` thay `--csv` để đọc một đối tượng JSON mỗi dòng từ stdin, giữ lịch sử trong lúc chạy và từ chối tin đến ngược thời gian.
- Tệp huấn luyện và mô hình có thể chứa dữ liệu nhạy cảm, bao gồm các đoạn văn bản trong từ điển. Lưu trong thư mục riêng, chỉ nạp tệp joblib do mình tạo hoặc tin cậy.

```bash
# Ví dụ khi đã có private/train.csv. Không tự chạy khi mở dự án.
bash run.sh train --csv private/train.csv --out artifacts/model-01 --max-fpr 0.01
bash run.sh predict --model artifacts/model-01/model.joblib \
  --history private/history.csv --csv private/inbox.csv --explain
```

Train có tùy chọn `--ablate` để huấn luyện thêm bốn biến thể. Mỗi lần train mặc định so sánh với mô hình chỉ dùng văn bản. Cần cả hai lớp trong phần khởi động, huấn luyện cây, hiệu chỉnh và chọn ngưỡng. Lệnh dừng khi các phần bị rỗng do quá ít mốc thời gian. Dữ liệu đọc vào RAM, TF-IDF huấn luyện theo từng lần chia và mỗi lần dùng lại phần quá khứ. Chưa đo RAM hoặc thời gian huấn luyện trên hàng trăm nghìn tin thật. Khi bắt đầu nên thử một phần nhỏ liên tục theo thời gian có đủ hai nhãn.

### Cách công cụ CPU học và suy luận

1. [Đọc dữ liệu](antispam/data.py) chuẩn hóa Unicode, chữ thường và khoảng trắng. Giữ bản có dấu và số. Tạo mẫu thay nhóm chữ số bằng ký hiệu chung chỉ cho phép tìm tin tương tự.
2. [Mô hình văn bản](antispam/model.py) ghép TF-IDF ký tự 3–5 và cụm từ 1–2 đơn vị phân tách theo khoảng trắng. Hồi quy logistic trả về điểm thô. Ba lượt huấn luyện mở rộng từ 25%, 40%, 55% để chấm phần tiếp theo đến 70%. Từ điển, IDF và trọng số chỉ học từ dữ liệu cũ hơn. Mô hình văn bản cuối học trên 70% đầu.
3. [Lịch sử](antispam/context.py) cung cấp 21 đặc trưng, gồm tần suất theo người, vị trí trong 300 m và 1 giờ, số mã khác nhau, trùng nguyên văn, trùng mẫu và Jaccard bộ ba ký tự. Chỉ giữ 24 giờ và tối đa 50.000 tin, đọc tối đa 256 bản ghi mỗi khóa hoặc ô. Cờ `history_limited` báo khả năng hụt đếm. Phép Jaccard so sánh tối đa 20 ứng viên, dùng 512 ký tự đầu. Không thể kết luận hai câu giống nhau là cùng một vụ.
4. [Huấn luyện](antispam/training.py) LightGBM nhận 24 đặc trưng gồm 21 tín hiệu lịch sử, điểm văn bản, chiều dài và tỷ lệ ký tự khác nhau. Cấu hình 160 cây, tối đa 15 lá, độ sâu 5. Bốn phần sau khởi động lần lượt dành 45% cho học cây từ điểm ngoài mẫu, 10% cho hiệu chỉnh sigmoid, 10% chọn ngưỡng và 10% kiểm thử. Ranh giới được dời để giữ các tin cùng giây trong một phần.
5. [Đánh giá](antispam/evaluation.py) chọn ngưỡng cao tối đa hóa recall với trần giữ nhầm trên tập chọn ngưỡng, mặc định 1% để thử. Nếu không có ngưỡng khả thi, đặt 1,01 để tắt gắn cờ spam. Ngưỡng thấp thử nghiệm bằng giá trị nhỏ hơn của 0,20 và nửa ngưỡng cao. Cần xác định lại theo chi phí sai và năng lực duyệt thực. Giới hạn FPR áp dụng cho cờ spam trên tập chọn ngưỡng, không bảo đảm FPR tương lai hoặc giới hạn số ca cần duyệt.

### Ý nghĩa kết quả

- `spam_probability` là đầu ra sau hiệu chỉnh, `suspected_spam` là cờ vượt ngưỡng cao. Trạng thái xác minh luôn là `UNVERIFIED`.
- `ACCEPT`, `REVIEW`, `SUSPECTED_SPAM` là đề xuất định tuyến. Nếu có dấu hiệu khẩn thì `PRIORITY_REVIEW` ưu tiên hơn điểm spam. Cờ khẩn là danh sách cụm từ minh họa, có thể bỏ sót hoặc báo nhầm. Hệ thống chưa kết nối người trực. Không dùng cờ này để bảo đảm an toàn vận hành.
- `duplicate_candidate` gợi ý khi trùng văn bản hoặc Jaccard từ 0,90, không tự gộp hay loại bỏ tin. `--explain` trả bốn đóng góp lớn nhất vào điểm thô của cây. Đó không phải phần trăm xác suất hay quan hệ nhân quả.
- Lệnh `predict` không tự lưu lịch sử giữa các lần chạy. `Session` trong Python cho phép giữ ngữ cảnh khi xử lý dòng tin đến tuần tự. Hết phiên, phải cấp lại lịch sử. Không tách các dòng cùng giây giữa CSV lịch sử và lô đầu vào.
