# Thử ba mô hình có sẵn trên tin báo tiếng Việt

Đây là phép thử cục bộ, giữ nguyên trọng số, không huấn luyện. Các tệp [24 câu tự soạn](cases.tsv), [điểm từng câu](results.tsv) và [thống kê](summary.json) cùng nằm trong thư mục này. Để chạy lại trên Ubuntu-D, dùng lệnh sau. Lệnh này ghi lại hai tệp kết quả, không ghi đè mô hình.

```bash
cd /home/min/anti-spam
bash pretrained/probe.sh
```

## Cách đọc

Nhãn thử nghiệm gồm 12 tin hợp lệ (4 khẩn, 4 phản ánh thông thường, 4 phản ánh có nội dung quảng cáo hoặc lừa đảo), 8 quảng cáo và 4 tin thử hoặc vô nghĩa. Quy ước tạm thời 1 là spam, gồm cả tin thử. Các câu được chọn để tìm lỗi dễ gặp, không lấy mẫu từ dữ liệu dân gửi. Kết quả không đo được tỷ lệ sai ngoài thực tế. Điểm của từng mô hình chưa được hiệu chỉnh cho kênh tiếp nhận.

| Cột | Cách chạy | Bắt đúng / 12 spam | Gắn nhầm / 12 hợp lệ | P95 trên CPU |
|---|---|---:|---:|---:|
| sms | [XLM-R Scam Detection](https://huggingface.co/bangta/Scam-detection), ngưỡng 0,69 | 7 | 4 | 54,50 ms |
| pho | [PhoBERT v2 ViSpamReviews](https://huggingface.co/visolex/phobert-v2-spam-binary), ngưỡng 0,50 | 8 | 11 | 53,71 ms |
| nli | [MiniLMv2 L6 XNLI](https://huggingface.co/MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli), chọn ý định có điểm suy diễn cao nhất | 1 | 0 | 28,50 ms |

- sms dùng lớp thứ hai là spam/lừa đảo theo quy ước nhị phân và hành vi trên các câu đối chứng. Cấu hình tải về không khai báo tên nhãn, cần xác nhận quy ước trước tích hợp. Ngưỡng 0,69 và giới hạn 128 token lấy từ tác giả. F1 86,15% trên 597 SMS tiếng Việt là số tác giả công bố. Trang mô hình không nêu rõ giấy phép sử dụng.
- pho dùng nội dung nguyên câu theo ví dụ của tác giả, không chạy thêm bộ tách từ. Dùng đúng lớp tuyến tính từ token đầu như [mã của tác giả](https://huggingface.co/visolex/phobert-v2-spam-binary/blob/main/models.py), nạp khớp toàn bộ trọng số. Macro-F1 89,21% được công bố trên đánh giá thương mại điện tử. Hai chỉ số công bố không cùng phép đo hay dữ liệu.
- nli là mô hình suy luận ngôn ngữ đa ngôn ngữ. Thử ba giả thuyết tiếng Việt trong [probe.py](probe.py) về báo việc, quảng cáo và tin thử. Cột nli là sigmoid của chênh lệch giữa điểm suy diễn cao nhất trong hai giả thuyết spam và điểm của giả thuyết báo việc. Kết quả phụ thuộc cách viết giả thuyết.
- Mỗi cột có hậu tố _flag cho biết có gắn cờ không. Thời gian đo cho từng câu sau một lượt khởi động, gồm tách token và chạy mạng trên CPU, không gồm tải mô hình và các nhánh lịch sử. Mỗi mô hình nạp riêng, một luồng, CPU logic 0, nice +15. Không chạy mạng khi dự đoán.

## Phạm vi và sử dụng tiếp

Các trọng số và môi trường riêng nằm tại `artifacts/pretrained/`. [fetch.py](fetch.py) cố định phiên bản và kiểm tra mã băm tệp từ Hugging Face trước khi dùng. Môi trường Python 3.12 dùng torch 2.15.0+cpu, transformers 4.57.6, numpy 2.4.6, sentencepiece 0.2.1 trở lên và safetensors 0.8.0. Không dùng mã thực thi tải từ kho mô hình. Lớp phân loại hiện tại và `artifacts/demo/model.joblib` vẫn độc lập với phép thử này.

Nên thử XLM-R ở nhánh văn bản trên tập thật đã ẩn định danh và có nhãn, lấy riêng tin trích quảng cáo, tin ngắn không dấu, người mới và mẫu chưa gặp. So sánh với TF-IDF trên cùng mốc thời gian và giới hạn giữ nhầm. Khi fine-tune, tách tập huấn luyện, hiệu chỉnh, chọn ngưỡng và kiểm thử theo thời gian. Không dùng 24 câu đã xem làm tập kiểm thử cuối. Giữ các nhánh lịch sử người gửi, vị trí và độ lặp hiện có. Cần học lại tầng LightGBM nếu thay đặc trưng văn bản hoặc thêm điểm mới.
