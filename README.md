# Phát hiện spam trong tin báo tiếng Việt

**[Website tương tác ngoại tuyến](AntiSpam.html)** · Mở tệp bằng trình duyệt, chọn tin mẫu rồi bấm **Chạy từng bước**. Trang Đánh giá mô hình đối chiếu 10 epoch V7 trên dữ liệu mô phỏng. Trang CPU dùng kết quả demo riêng. V8 là thiết kế thử nghiệm. [Mã nguồn và cách đóng gói](web/README.md)

**[V7 · Thử nghiệm từ 1 đến 10 epoch trên Colab T4](KET-QUA-V7.md)** · [Biểu đồ tương tác](artifacts/v7/epochs.html) · [Bảng kết quả](artifacts/v7/run/comparison.csv) · [Notebook](AntiSpam_V7_Epochs_T4.ipynb)

**[V6 · Sáu thí nghiệm XLM-R trên Colab T4](KET-QUA-V6.md)** · [Sổ dữ liệu](v6/README.md) · [100.000 lượt mô phỏng](artifacts/v6/V6_100k.zip) · [Notebook Colab](https://colab.research.google.com/drive/1YAUcDaqq8hJYGOrgvB6ZQiOFlas4vYmS). Các kết quả chỉ dùng để đánh giá, chưa thay hệ thống CPU.

**[V5 · Năm trường đầu vào và lịch sử theo userid](KIEN-TRUC-V5-USERID.md)** · [CSV không kèm nhãn](artifacts/v5/inputs.csv) · [Colab](https://colab.research.google.com/drive/1_x391L8OSe_SjGJHBkjpKw0DnZ6s96hX). V4 là đối chứng khi không có mã người gửi.

**[V4 · Bốn trường đầu vào, sơ đồ kiến trúc và kiểm thử theo bảy lĩnh vực](KIEN-TRUC-V4-BON-TRUONG.md)** · [CSV không có ID hay nhãn](artifacts/v4/inputs.csv) · [Colab](https://colab.research.google.com/drive/1ZM_FuUEgIlks-DTI8Fl5ma5xpUYLzW3T). Thử nghiệm riêng, chưa thay luồng dự đoán CPU.

[Kết quả XLM-R V3 trên T4](KET-QUA-V3-100K.md) · [So sánh tương tác theo lĩnh vực](artifacts/v3/so-sanh-v3.html) · [Tải dữ liệu và bộ sinh](artifacts/v3/V3_100k_dataset.zip)

**V3 · 100.000 lượt mô phỏng.** [Quy ước ba nhóm nhãn và bảy lĩnh vực](v3/README.md) · [Dữ liệu CSV](artifacts/v3/reports_v3.csv) · [Notebook nguồn](AntiSpam_V3_100k_XLMR_T4.ipynb) · [Chạy trên Colab T4](https://colab.research.google.com/drive/12O_wq_csdB0BPY2hwzlhpFPpCRRezMb3). Các mô hình V3 nằm ở thư mục riêng. Lệnh dự đoán CPU bên dưới vẫn dùng phiên bản trước.

[Luồng xử lý hiện tại và chẩn đoán lỗi](LUONG-XU-LY-VA-CHAN-DOAN-LOI.md) giải thích đường dự đoán CPU, các cấu hình trên Colab, giới hạn của nhãn và kiểm tra riêng nhóm gửi lại, thiếu GPS, tin khẩn cấp.

[Phân tích XLM-R và LightGBM](XLMR-PHAN-TICH-GHEP-DIEM.md) đối chiếu 27 lượt spam mẫu mới, kiểm tra tác động của TF-IDF, so sánh cách ghép điểm và thử thêm 80 câu mô phỏng trên [Colab T4](https://colab.research.google.com/drive/1-rVjUWVaqVFTj3guLErc9eaos35njifE).

[Kết quả ba giai đoạn trên Colab T4](KET-QUA-COLAB-T4.md) so sánh 16 cấu hình trên V2 mô phỏng, gồm điểm gốc, embedding cố định và fine-tune khối cuối của hai Transformer. [Notebook](AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb) chạy trong Colab. [Tệp kiểm chứng](colab/verify.py) chỉ đọc kết quả đã xuất.

Đã bổ sung [thử nghiệm song song PhoBERT v2 và XLM-R](THU-NGHIEM-SONG-SONG.md), gồm dữ liệu mô phỏng, bốn mô hình, cách chạy và phân tích lỗi. Các lệnh bên dưới vẫn dùng cho mô hình gốc.

Đã triển khai mô hình hai tầng chạy CPU trong Ubuntu-D. Mô hình ở `artifacts/demo/` học từ **2.400 tin mô phỏng**. Chỉ dùng bản này để kiểm tra luồng xử lý. Mã không tự động loại tin hoặc gửi tin ra ngoài.

![Sơ đồ mô hình](kien-truc-anti-spam-cpu.png)

## Chạy thử

Tại Ubuntu-D, thư mục `/home/min/anti-spam` đã có môi trường Python 3.12 và thư viện trong `.venv`. Script dùng uv với phiên bản trong `uv.lock`, chọn một CPU logic được phép và đặt mức ưu tiên thấp (nice +15). Các thư viện số và LightGBM chạy một luồng. Lệnh dự đoán dưới đây chỉ đọc tệp, in kết quả ra màn hình.

```bash
cd /home/min/anti-spam
bash run.sh predict --model artifacts/demo/model.joblib \
  --history artifacts/demo/synthetic.csv --csv examples/tin-moi.csv --explain

bash run.sh predict --model artifacts/demo/model.joblib \
  --json '{"text":"Có người đổ trộm rác","timestamp":"2026-01-11T08:00:00+07:00","userid":"demo_X","location":{"longitude":105.85,"latitude":21.03}}'

bash run.sh test
bash run.sh check-demo
```

Để tạo lại mô hình mô phỏng, chạy `bash run.sh demo --out artifacts/demo-02` với thư mục mới hoặc trống. Lệnh này tự chạy các phép thử bỏ từng nhóm tín hiệu. `bash run.sh check-demo artifacts/demo-02` nạp lại mô hình và đối chiếu kết quả suy luận tuần tự với cả lô. Tệp `benchmark_cpu.py` là thử nghiệm cũ, không cần chạy khi dùng mô hình hiện tại.

## Dữ liệu thật và huấn luyện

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

## Cách mô hình học và suy luận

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

## Kết quả chạy thử đã lưu

[Chỉ số theo mô hình](artifacts/demo/metrics.json) · [Kiểm tra tốc độ và phát lại](artifacts/demo/replay.json) · [Dự đoán ví dụ](artifacts/demo/examples.jsonl)

Với 2.400 tin mô phỏng, tập cuối gồm 62 spam và 178 hợp lệ. Mỗi biến thể được chọn ngưỡng riêng trên tập validation, cùng giới hạn FPR 1%. AP là Average Precision, đo chất lượng xếp hạng qua nhiều ngưỡng. Bảng dưới chỉ minh họa cách kiểm tra quy trình.

| Biến thể | Bắt đúng spam | Gắn nhầm tin hợp lệ | AP |
|---|---:|---:|---:|
| Chỉ văn bản | 50/62 | 0/178 | 0,976 |
| Kiến trúc đầy đủ | 47/62 | 0/178 | 0,982 |
| Bỏ nhóm đặc trưng theo người | 48/62 | 0/178 | 0,989 |
| Bỏ nhóm vị trí | 52/62 | 0/178 | 0,983 |
| Bỏ nhóm tương đồng | 57/62 | 0/178 | 0,980 |
| Bỏ điểm hồi quy văn bản | 45/62 | 1/178 | 0,938 |

Các phép bỏ nhóm chỉ loại cột khỏi cây. Một số đặc trưng dùng chung nguồn thông tin, ví dụ ứng viên Jaccard vẫn được tìm theo người và vị trí. Mẫu ít, có nhiễu nhãn và cùng bộ sinh văn bản ở các phần nên không dùng bảng để chọn mô hình triển khai. Đặc biệt, khi thử riêng câu “Có tai nạn giao thông” không kèm GPS và lịch sử, mô hình demo cho điểm khoảng 0,84. Cờ khẩn chuyển đề xuất sang ưu tiên kiểm tra. Đây là ví dụ cần đánh giá trên tin ngắn có thật.

Nạp lại mô hình, xử lý một tin mỗi lượt trên CPU logic 0, nice +15, một luồng. P50 1,115 ms, P95 1,434 ms, P99 1,620 ms trong 240 lượt. Điểm theo lô và từng tin trùng nhau trong lần chạy này. Thời gian chỉ gồm suy luận khi mô hình và lịch sử sẵn trong RAM, không gồm nạp tệp, mạng, thời gian chờ, hàng đợi, điều phối hay giải thích đóng góp. Không dùng phép đo này thay cho thử tải thực.
