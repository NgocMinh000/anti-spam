# XLM-R trên 100.000 lượt mô phỏng · So sánh kiến trúc V3

[Colab đã chạy](https://colab.research.google.com/drive/12O_wq_csdB0BPY2hwzlhpFPpCRRezMb3) · [Notebook nguồn](AntiSpam_V3_100k_XLMR_T4.ipynb) · [CSV và bộ sinh](artifacts/v3/V3_100k_dataset.zip) · [Từ điển dữ liệu](v3/README.md) · [Bảng tương tác](artifacts/v3/so-sanh-v3.html) · [Trọng số và nhật ký](artifacts/v3/run/AntiSpam_V3_T4_20261213_090939.zip)

**Khuyến nghị cho lần thử tiếp theo.** Giữ mô hình cũ làm đối chứng và chạy song song XLM-R đa nhiệm ghép LightGBM có TF-IDF. Ở ngưỡng chốt từ validation, mô hình này giữ cả 934 lượt spam mà bản cũ nhận ra, tìm thêm 762 lượt và gắn nhầm 3 tin hợp lệ. Nếu luôn duyệt đúng 2.000 tin có điểm cao nhất, hai bản gần như ngang nhau. Chưa đủ căn cứ để tự động chặn tin hoặc thay mô hình CPU.

## 1. Hai kiến trúc được so thế nào?

Toàn bộ lượt học diễn ra trong Google Colab với Tesla T4. Dữ liệu và mã nguồn được tạo trong dự án. Colab tái tạo đúng 100.000 bản ghi và xác nhận giá trị SHA-256 giống bản CSV đã đọc lại. Dùng 70.000 lượt học, 10.000 hiệu chỉnh, 10.000 chọn ngưỡng, 10.000 kiểm thử. Các tập không chung mã sự việc, câu nguồn hoặc chuỗi văn bản chính xác. Mẫu câu trang trí và quy tắc mô phỏng vẫn chung.

- **Bản cũ** học nhãn spam tổng hợp bằng XLM-R. LightGBM nhận chênh lệch logit của mạng cùng 24 cột cũ, trong đó có điểm TF-IDF + hồi quy logistic. Mô hình được huấn luyện lại trên V3, không dùng điểm kiểm thử V2 làm chuẩn.
- **Bản tách ba nhiệm vụ** dùng XLM-R chung cho nội dung (7 lớp) và mức khẩn (4 lớp) với hai đầu ra riêng. Hàm mất mát là CE nội dung + 0,6 × CE mức khẩn. Một LightGBM sáu lớp học hành vi từ 21 đặc trưng lịch sử và GPS. Đặt C bằng tổng xác suất quảng cáo, lừa đảo, thử và vô nghĩa. Đặt B bằng xác suất ABUSE. Điểm ghép trước hiệu chỉnh là logit của 1 − (1 − C)(1 − B). Đây là quy tắc ghép thử nghiệm, không bảo đảm hai nguồn độc lập. Mức khẩn được đánh giá riêng.
- **Bản đa nhiệm ghép cây** giữ đầu ra nội dung và khẩn cấp. Dùng logit của C thay chênh lệch logit nhị phân trong cây cũ. Cây học trực tiếp nhãn tổng hợp từ đặc trưng lịch sử, không sử dụng dự đoán của bộ phân loại hành vi sáu lớp. Các biến thể bỏ TF-IDF loại một cột duy nhất và học lại cây.
- **Đầu vào** chỉ gồm text, timestamp, longitude, latitude và userid. Domain là lát cắt đánh giá. Không cấp nhãn, mã tình huống, mã mẫu hoặc ID thô cho cây. Không dùng dự đoán khẩn để loại tin khi đo FPR. Quy ước dương tính giống nhau cho mọi mô hình, kể cả khi nội dung là REPORT nhưng bộ sinh gán hành vi ABUSE.

Mỗi nhánh khởi tạo từ cùng phiên bản XLM-R của bangta/Scam-detection tại bốn mốc 25.000, 40.000, 55.000 và 70.000. Tinh chỉnh khối Transformer cuối và đầu ra bằng AdamW hai epoch, batch tối đa 128, tốc độ học 0,00003 cho khối cuối và 0,0001 cho đầu ra. Khác lần chạy V2 ở kích thước batch và dùng FP16 hỗn hợp. Lưu kết quả 11 khối cố định cho 54.793 chuỗi. Câu dài nhất có 90 token. Không chuỗi nào chạm giới hạn 128 token.

Ba mốc đầu dự đoán 15.000 lượt kế tiếp mỗi mốc, hình thành 45.000 dự đoán ngoài mẫu theo thời gian để học cây ghép. Mốc cuối chấm phần còn lại. Hai lượt học 70.000 tin đều thực hiện 1.094 bước cập nhật. Bộ phân loại hành vi riêng học trên 70.000 lượt đầu. Không đưa nhãn tương lai vào các đặc trưng lịch sử.

## 2. Kết quả phát hiện spam

Từng mô hình được hiệu chỉnh sigmoid độc lập và chọn ngưỡng tối đa hóa recall với FPR ≤ 1% trên 6.387 tin hợp lệ của tập validation. Tập kiểm thử gồm 3.844 lượt dương tính và 6.156 lượt hợp lệ. Precision đo tỷ lệ đúng trong số tin bị gắn cờ. Recall đo tỷ lệ spam bắt được. AP đo chất lượng xếp hạng trên nhiều ngưỡng.

| Mô hình | Ngưỡng | Bắt đúng | Nhầm | Precision | Recall | FPR | AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| XLM-R nhị phân riêng | 0,9607 | 1.002 | 64 | 94,00% | 26,07% | 1,04% | 0,761 |
| XLM-R đa nhiệm riêng | 0,7840 | 1.260 | 48 | 96,33% | 32,78% | 0,78% | 0,772 |
| Cũ · nhị phân + cây | 0,9921 | 934 | 0 | 100,00% | 24,30% | 0,00% | 0,917 |
| Cũ bỏ TF-IDF | 0,9960 | 1.196 | 47 | 96,22% | 31,11% | 0,76% | 0,891 |
| Đa nhiệm + cây có TF-IDF | 0,9514 | 1.696 | 3 | 99,82% | 44,12% | 0,05% | 0,920 |
| Đa nhiệm + cây bỏ TF-IDF | 0,8677 | 2.117 | 59 | 97,29% | 55,07% | 0,96% | 0,899 |
| Tách ba nhiệm vụ | 0,8538 | 1.882 | 42 | 97,82% | 48,96% | 0,68% | 0,895 |

[Chỉ số từng tập](artifacts/v3/run/metrics.csv) · [Điểm 20.000 lượt](artifacts/v3/run/scores.csv) · [So sánh từng cặp](artifacts/v3/run/paired.csv)

### Khi cùng số lượng tin cần duyệt

| 2.000 lượt điểm cao nhất | Spam đúng | Tin hợp lệ | Trong đó rất khẩn hợp lệ |
|---|---:|---:|---:|
| Cũ | 1.988 | 12 | 0 |
| Đa nhiệm + cây có TF-IDF | 1.987 | 13 | 0 |
| Đa nhiệm + cây bỏ TF-IDF | 1.963 | 37 | 1 |
| Tách ba nhiệm vụ | 1.943 | 57 | 7 |

Bản cũ chỉ gắn cờ 934 tin tại ngưỡng chốt. Bản đa nhiệm có TF-IDF gắn 1.699 tin. Chênh lệch recall lớn chịu ảnh hưởng của sự khác nhau giữa hai ngưỡng và thay đổi phân bố từ validation sang test. AP chênh khoảng 0,0031. Tại mức 2.000, hai bản chỉ khác một lượt bắt đúng. Không suy diễn rằng tách nhãn làm chất lượng xếp hạng tăng gấp đôi. [So sánh các mức duyệt, giữ nguyên nhóm đồng điểm](artifacts/v3/run/budget.csv)

### Theo lĩnh vực ở ngưỡng đã chốt

Mỗi ô là số spam phát hiện / số tin hợp lệ bị gắn nhầm. Các lượt spam ở miền 1–6 do kịch bản phát tán nội dung báo tin. Miền 7 chứa cả quảng cáo, thử ứng dụng và thông tin ngoài phạm vi. Không so độ khó giữa các miền chỉ dựa trên số lượng bắt đúng.

| Lĩnh vực | Spam / hợp lệ | Cũ | Đa nhiệm + cây có TF-IDF | Đa nhiệm + cây bỏ TF-IDF | Tách ba nhiệm vụ |
|---|---:|---:|---:|---:|---:|
| 1 · Trật tự công cộng | 232 / 1.029 | 13 / 0 | 36 / 0 | 43 / 7 | 69 / 8 |
| 2 · Điều kiện ANTT cơ sở | 139 / 808 | 8 / 0 | 22 / 0 | 25 / 2 | 38 / 4 |
| 3 · Tệ nạn xã hội | 257 / 925 | 27 / 0 | 51 / 0 | 60 / 0 | 91 / 3 |
| 4 · Nghi chứa chấp | 185 / 555 | 11 / 0 | 32 / 0 | 40 / 4 | 58 / 2 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 112 / 554 | 9 / 0 | 20 / 2 | 25 / 9 | 30 / 5 |
| 6 · Lừa đảo, ép giá du khách | 212 / 780 | 16 / 0 | 39 / 0 | 45 / 1 | 62 / 2 |
| 7 · Khác | 2.707 / 1.505 | 850 / 0 | 1.496 / 1 | 1.879 / 40 | 1.534 / 18 |

Tập trung vào sáu miền đầu, bản tách ba nhiệm vụ bắt 348/1.137 lượt lạm dụng, nhầm 24 tin. Bản đa nhiệm ghép cây có TF-IDF bắt 200/1.137, nhầm 2 tin. Tỷ lệ FPR tổng dưới 1% không bảo đảm mỗi miền đều đạt. Với bản bỏ TF-IDF, miền 5 có 9/554 và miền 7 có 40/1.505 báo nhầm. [Phân nhóm](artifacts/v3/run/slices.csv)

## 3. Hiệu quả của từng nhiệm vụ

| Nhiệm vụ | Accuracy | Macro F1 | Điểm cần chú ý |
|---|---:|---:|---|
| [Nội dung](artifacts/v3/run/content_confusion.csv) | 91,70% | 0,796 | 6.963/6.990 báo cáo được nhận diện. 109/408 tin SCAM lại bị gán REPORT. |
| [Hành vi](artifacts/v3/run/behavior_confusion.csv) | 79,71% | 0,639 | 402/1.035 lượt báo lại hợp lệ bị đầu ra sáu lớp xếp là ABUSE. Không nhận đúng UNKNOWN nào trong 153 lượt. |
| [Mức khẩn](artifacts/v3/run/urgency_confusion.csv) | 81,10% | 0,757 | 701/949 CRITICAL được xếp đúng, 178 bị xếp thấp hơn một mức thành URGENT. |

Macro F1 tính trung bình F1 theo lớp, mỗi lớp cùng trọng số. 402 trường hợp bị bộ phân loại hành vi chọn ABUSE theo lớp có điểm cao nhất không đồng nghĩa với 402 cảnh báo spam cuối. Khi ghép điểm và áp ngưỡng đã chốt, bản tách ba nhiệm vụ gắn nhầm 18/1.035 lượt báo lại. Bản cũ, đa nhiệm có TF-IDF, đa nhiệm bỏ TF-IDF lần lượt nhầm 0, 2 và 15 lượt.

**Báo cáo bị phát tán lại.** Trên 1.412 lượt có nội dung REPORT nhưng hành vi ABUSE, XLM-R chỉ đọc văn bản bắt 0, cây cũ bắt 101, đa nhiệm có TF-IDF bắt 243, đa nhiệm bỏ TF-IDF bắt 297, bản tách ba nhiệm vụ bắt 433. Nhánh hành vi có ích ở nhóm này, nhưng còn bỏ lọt 979 lượt. Trên toàn bộ chiến dịch ABUSE, bản tách bắt 93/490 lượt đầu và 1.326/2.562 lượt sau. Ý định của lượt đầu thường chưa quan sát được qua bốn trường đầu vào.

**An toàn tiếp nhận.** Trong 796 lượt CRITICAL hợp lệ, số bị gắn cờ spam trước điều phối là 0 ở cây cũ, 0 ở đa nhiệm ghép cây có TF-IDF, 1 ở đa nhiệm bỏ TF-IDF và 4 ở bản tách ba nhiệm vụ. Trên mọi lượt CRITICAL kể cả phát tán, quy tắc từ khóa cũ nhận 399/949, đầu ra CRITICAL nhận 701/949. Hợp hai tín hiệu nhận 863/949, nhưng vẫn bỏ qua 86 lượt. Đây là phân tích sau thử nghiệm. Không chặn tự động hoặc để điểm spam trì hoãn tiếp nhận khẩn. [So sánh ưu tiên](artifacts/v3/run/priority.csv)

## 4. Kết luận sử dụng

1. Nếu ưu tiên hạn chế gắn nhầm, giữ đối chứng cũ và thử đa nhiệm ghép cây có TF-IDF trên tin thật. Nếu cần bắt nhiều hơn tại ngưỡng đã chốt, bản đa nhiệm bỏ TF-IDF đạt recall cao nhất nhưng vẫn bỏ lọt 1.727 lượt và gắn nhầm 59 tin.
2. Nếu cần rà soát phát tán lại, xem điểm hành vi ở hàng đợi riêng. Cần dữ liệu về trạng thái tiếp nhận và bổ sung của cùng vụ việc. Nên biểu diễn UNKNOWN bằng cơ chế từ chối kết luận khi thiếu bằng chứng. Hiện nhãn này được gán cho một số lượt đơn một cách ngẫu nhiên.
3. Chưa thay luồng CPU. Thiết kế V3 vẫn phụ thuộc vào 555 câu nguồn và kịch bản do máy sinh. Cùng quy tắc có thể tạo dấu hiệu dễ học. Chưa chứng minh độ chính xác thực địa, khác biệt ổn định qua nhiều seed hay độ trễ CPU. Không so sánh trực tiếp tỷ lệ V2 và V3 để kết luận hiệu quả của việc tăng dữ liệu.

## 5. Kiểm chứng

Đã kiểm tra SHA-256 của ZIP và 20 tệp trong manifest, hình dạng hai bộ trọng số, nhật ký tám lượt fine-tune, tính khớp của dữ liệu và 20.000 dự đoán, tính lại ngưỡng và các chỉ số từ CSV. Trọng số safetensors chỉ lưu khối cuối và các đầu ra. Muốn nạp lại cần checkpoint gốc theo [manifest](artifacts/v3/run/manifest.json), tokenizer và mã [kiến trúc](v3/learn.py). Chưa phát lại mô hình đã lưu để chấm tin trên CPU.

```bash
cd /home/min/anti-spam
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python v3/verify.py artifacts/v3/run/AntiSpam_V3_T4_20261213_090939.zip c91f64897ed0ddf41da513a408a02e180eb36826ee34a9411f2824ee35f62899
python3 v3/dashboard.py
```
