# Ba giai đoạn thử nghiệm PhoBERT v2 và XLM-R trên Colab T4

13/12/2026 theo giờ Việt Nam · [Notebook đã chạy](https://colab.research.google.com/drive/1j6GWHgTnqV-fyK_Qo4VBCOUKZbQ3Gpb9) · [Bản nguồn](AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb) · [16 cấu hình](artifacts/colab-t4/metrics.csv) · [Điểm từng tin](artifacts/colab-t4/test_scores.csv)

**Kết luận**. Nếu ưu tiên giảm số tin hợp lệ bị gắn nhầm, hãy kiểm chứng tiếp PhoBERT v2 tinh chỉnh một phần trong kiến trúc đầy đủ và giữ PhoBERT embedding chỉ đọc văn bản làm đối chứng. Trong 10 cấu hình dùng LightGBM, bản PhoBERT tinh chỉnh có ít báo nhầm nhất, nhưng vẫn vượt mục tiêu 1% trên tập kiểm thử. Chưa đủ căn cứ để tự động chặn tin. Hãy giữ cờ khẩn cấp độc lập và dùng điểm spam để hỗ trợ người duyệt.

## Thiết kế

Dùng [2.400 tin mô phỏng V2](artifacts/parallel-v2/synthetic.csv) với 619 nội dung khác nhau. Cùng một câu có thể xuất hiện ở nhiều mốc. Dữ liệu đã được đánh giá ở [lần thử trước](THU-NGHIEM-SONG-SONG.md). Đây là kiểm thử quy trình, chưa đo khả năng tổng quát hóa trên người dân thật. Nhãn mô phỏng phản ánh cả hành vi gửi lặp do bộ sinh quy định. Điểm spam không xác minh sự kiện có thật hay không.

1. **Điểm gốc**. Lấy logit lớp 1 trừ logit lớp 0 của [PhoBERT v2 ViSpamReviews](https://huggingface.co/visolex/phobert-v2-spam-binary) và [XLM-R Scam Detection](https://huggingface.co/bangta/Scam-detection). Giữ nguyên các trọng số của checkpoint.
2. **Embedding cố định**. Chuẩn hóa L2 vector CLS 768 chiều. Học Logistic Regression với C = 10 riêng cho mỗi mạng.
3. **Fine-tune một phần**. Đóng băng embedding và 11 khối đầu. Học khối Transformer thứ 12 và đầu phân loại. PhoBERT cập nhật 7.089.410 tham số, XLM-R cập nhật 7.680.002. AdamW, batch 32, hai epoch, tốc độ học 0,00003 cho khối cuối và 0,0001 cho đầu phân loại. Hai mạng chạy lần lượt trên một Tesla T4 để giới hạn VRAM. Mọi lượt học diễn ra trong Colab.

**Phân chia thời gian**. Có 600 tin khởi động. Ở các mốc 600, 960 và 1.320, mô hình văn bản học từ đầu trên toàn bộ tiền tố tương ứng rồi chấm 360 tin tiếp theo. Gộp 1.080 dự đoán ngoài mẫu để học LightGBM. Bản cuối học trên 1.680 tin và chấm 720 tin còn lại. Chia 720 tin thành ba phần bằng nhau để hiệu chỉnh sigmoid, chọn ngưỡng và kiểm thử. Mỗi cấu hình tối đa hóa recall với FPR ≤ 1% trên **tập chọn ngưỡng**. Không sửa ngưỡng sau khi xem kết quả kiểm thử.

**Kiến trúc kết hợp**. 24 đặc trưng gốc bao gồm TF-IDF ký tự và từ qua hồi quy logistic, chiều dài, lịch sử theo userid, khoảng thời gian, GPS, số người báo gần nhau và độ trùng văn bản. Đặc trưng lịch sử chỉ xét tin trước thời điểm đang chấm. Mỗi Transformer bổ sung một điểm. Mỗi cấu hình kết hợp có cây, hiệu chỉnh và ngưỡng riêng. Các con số dưới đây tính trước khi điều phối tin khẩn.

## Kết quả trên cùng 95 spam và 145 tin hợp lệ

AP đo khả năng xếp hạng trên nhiều ngưỡng. FPR là tỷ lệ tin hợp lệ bị gắn nhầm. Cột cuối đếm spam phát hiện trong 27 tin spam thuộc nhóm mẫu dành riêng. Các tin có thể cùng một vụ việc.

### Kiến trúc kết hợp

| Giai đoạn | Mạng | Bắt đúng | Báo nhầm | Precision | Recall | FPR | AP | Mẫu mới |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Đối chứng | Không thêm | 54 | 11 | 83,08% | 56,84% | 7,59% | 0,861 | 1 |
| 1 | PhoBERT | 53 | 12 | 81,54% | 55,79% | 8,28% | 0,870 | 1 |
| 1 | XLM-R | 52 | 5 | 91,23% | 54,74% | 3,45% | 0,877 | 1 |
| 1 | Cả hai | 53 | 9 | 85,48% | 55,79% | 6,21% | 0,874 | 1 |
| 2 | PhoBERT | 63 | 12 | 84,00% | 66,32% | 8,28% | 0,893 | 11 |
| 2 | XLM-R | 53 | 12 | 81,54% | 55,79% | 8,28% | 0,861 | 1 |
| 2 | Cả hai | 59 | 13 | 81,94% | 62,11% | 8,97% | 0,883 | 7 |
| 3 | PhoBERT | 51 | 2 | 96,23% | 53,68% | 1,38% | 0,878 | 1 |
| 3 | XLM-R | 53 | 12 | 81,54% | 55,79% | 8,28% | 0,870 | 1 |
| 3 | Cả hai | 51 | 3 | 94,44% | 53,68% | 2,07% | 0,888 | 1 |

### Đối chứng chỉ dùng văn bản

Các bản này vẫn hiệu chỉnh sigmoid và chọn ngưỡng theo cùng quy trình. Ở giai đoạn 1, điểm đầu vào là điểm gốc, quyết định cuối dùng ngưỡng của thí nghiệm. XLM-R giai đoạn 1 không có ngưỡng bắt được spam mà thỏa trần trên tập chọn ngưỡng nên dùng 1,01 và không gắn cờ tin nào.

| Giai đoạn | Mạng | Bắt đúng | Báo nhầm | Precision | Recall | FPR | AP | Mẫu mới |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | PhoBERT | 14 | 0 | 100,00% | 14,74% | 0,00% | 0,507 | 10 |
| 1 | XLM-R | 0 | 0 | — | 0,00% | 0,00% | 0,462 | 0 |
| 2 | PhoBERT | 53 | 0 | 100,00% | 55,79% | 0,00% | 0,884 | 10 |
| 2 | XLM-R | 43 | 2 | 95,56% | 45,26% | 1,38% | 0,809 | 1 |
| 3 | PhoBERT | 41 | 0 | 100,00% | 43,16% | 0,00% | 0,885 | 10 |
| 3 | XLM-R | 59 | 3 | 95,16% | 62,11% | 2,07% | 0,872 | 17 |

## Những lỗi đáng chú ý

- **PhoBERT giai đoạn 3 kết hợp** giảm từ 11 xuống 2 báo nhầm so với đối chứng, đồng thời bỏ lọt thêm 3 spam. Hai dòng 2.319 và 2.320 đều là lượt báo lại hợp lệ “có người đổ trộm rác”. Trong 44 tin bỏ lọt có 26 mẫu vô nghĩa mới và 18 lượt phát tán lại.
- **PhoBERT giai đoạn 2 chỉ đọc văn bản** không báo nhầm trong 145 tin hợp lệ nhưng bỏ lọt toàn bộ 25 tin phát tán lại. Cùng một câu có thể là một tin hợp lệ hoặc bị phát tán lại để lạm dụng. Không ghi nhận báo nhầm trên tập nhỏ chưa đảm bảo FPR thực tế dưới 1%.
- **XLM-R giai đoạn 3 chỉ đọc văn bản** bắt 17/27 spam mới. Khi ghép qua LightGBM, con số này còn 1/27 tại ngưỡng riêng của cấu hình. Cần kiểm tra lại cách ghép và chọn ngưỡng trên một tập độc lập. Chưa thể quy nguyên nhân duy nhất cho cây vì cả hiệu chỉnh và ngưỡng cũng thay đổi.
- **Thử tiếp với dữ liệu thật**. Tách theo thời gian, giữ riêng các chiến dịch chưa xuất hiện và thống kê theo sự việc. Phân biệt lượt báo lại hợp lệ, trích dẫn nội dung quảng cáo và phát tán cố ý. So sánh các ứng viên với ngưỡng chốt trước khi mở tập kiểm thử. Đo riêng độ trễ CPU của mô hình mới trước khi triển khai.

## Kiểm chứng và sử dụng lại

[Gói ZIP](artifacts/colab-t4/AntiSpam_T4_20261212_193611.zip) có 29 tệp và [manifest](artifacts/colab-t4/manifest.json). Tên gói mang giờ UTC. Mã pho là PhoBERT, sms là XLM-R. Hậu tố only dùng riêng văn bản. Trong hai tệp scores.npz, 600 điểm đầu của embedding và tuned là vị trí giữ chỗ, không dùng để đánh giá.

- Các tệp layer12_head.safetensors chứa trọng số thay thế của khối cuối và đầu phân loại. Muốn khôi phục cần lấy đúng checkpoint và tokenizer gốc theo manifest, thay các tensor trùng tên. Mô hình ghép còn cần TF-IDF, cây, tệp JSON tương ứng cho thứ tự đặc trưng, sigmoid và ngưỡng. ZIP chưa phải mô hình độc lập cho lệnh predict cũ.
- Đã kiểm tra SHA-256 toàn gói và từng tệp, đối chiếu điểm gốc trên toàn bộ 2.400 dòng với V2. Sai lệch tuyệt đối lớn nhất dưới 0,000043. Đã tính lại TP, FP, TN, FN, AP và số spam mẫu mới cho cả 16 cấu hình. Chưa chạy thử suy luận từ checkpoint nạp lại trên CPU.
- Chạy `.venv/bin/python colab/verify.py` trong dự án để kiểm tra gói đã lưu. Lệnh chỉ đọc dữ liệu và tính lại chỉ số. Mở notebook trong Colab, chọn T4 và chạy tất cả để lặp thí nghiệm. Notebook chứa dữ liệu V2 mô phỏng đã tách token và sẽ tải trọng số từ hai phiên bản đã ghim.
