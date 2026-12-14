# So sánh PhoBERT v2 và XLM-R cho tin báo tiếng Việt

**Kết luận của lần thử giữ nguyên trọng số**. Trên dữ liệu mô phỏng có tin gửi lại, XLM-R kết hợp với mô hình cũ cho ít cảnh báo nhầm nhất ở ngưỡng chọn trước. Mẫu spam mới vẫn là điểm yếu lớn. Xem [lần thử tiếp theo trên Colab T4](KET-QUA-COLAB-T4.md) để so sánh với embedding cố định và fine-tune khối cuối.

## Dữ liệu và luồng xử lý

[Chương trình tạo dữ liệu](antispam/scenarios.py) sinh hai bộ với cùng seed 913. Mỗi bộ có 2.400 dòng theo thứ tự thời gian. V2 thay đổi một phần V1, nên đây là hai tình huống kiểm thử có liên hệ với nhau. Không cộng thành 4.800 mẫu độc lập. Mỗi dòng có text, timestamp Unix giây, longitude, latitude, userid và label (1 spam, 0 hợp lệ). Mã, GPS, nội dung, nhãn và thời gian đều mô phỏng.

- [V1](artifacts/parallel-v1/synthetic.csv) có 737 nội dung phân biệt, chủ yếu là mẫu câu cố định. Cả bốn mô hình đều bắt 85/88 spam và gắn nhầm 5/152 tin hợp lệ. Cây gần như chỉ dùng điểm TF-IDF.
- [V2](artifacts/parallel-v2/synthetic.csv) có 619 nội dung phân biệt, 506 mã người dùng, 885 nhãn spam và 131 dòng thiếu GPS. Bổ sung báo lại cùng vụ, trích dẫn quảng cáo, nhiều nguồn và các đợt phát tán lại câu hợp lệ. Nhãn lạm dụng ở các đợt này do bộ sinh đặt, có thể không suy ra chắc chắn từ bốn trường quan sát. [Loại tình huống](artifacts/parallel-v2/tags.json) chỉ dùng để phân tích lỗi. Các mẫu có tiền tố new_ được dành riêng cho phần kiểm thử.
- Quy ước tạm thời coi thử ứng dụng và ký tự vô nghĩa là spam. Tin khẩn, tố cáo quảng cáo, báo lại và nhiều người báo cùng vụ là hợp lệ trừ khi nằm trong đợt lạm dụng được mô phỏng. Cần kiểm chứng quy ước với nhãn nghiệp vụ trước khi sử dụng.

```mermaid
flowchart TD
    A[Tin mới] --> B[Chuẩn hóa tiếng Việt]
    B --> C[TF-IDF ký tự và từ + Logistic Regression]
    B --> D[PhoBERT v2 giữ nguyên trọng số]
    B --> E[XLM-R giữ nguyên trọng số]
    A --> F[Hành vi theo mã, GPS và thời gian]
    B --> G[Trùng văn bản, trùng mẫu và Jaccard]
    H[Lịch sử trước thời điểm gửi] --> F
    H --> G
    C --> I[Ghép đặc trưng]
    D --> I
    E --> I
    F --> I
    G --> I
    I --> J[LightGBM]
    J --> K[Hiệu chỉnh sigmoid]
    K --> L[Ngưỡng spam và mức cần duyệt]
    L --> M[Đề xuất xử lý]
    B --> N[Cờ khẩn độc lập]
    N --> M
```

[Hai worker](pretrained/worker.py) dùng [PhoBERT v2 ViSpamReviews](https://huggingface.co/visolex/phobert-v2-spam-binary) và [XLM-R Scam Detection](https://huggingface.co/bangta/Scam-detection). Chỉ văn bản đã chuẩn hóa được truyền qua pipe cục bộ. Lấy logit lớp 1 trừ logit lớp 0, không dùng ngưỡng của mô hình nguồn để quyết định thay LightGBM. Chạy hai mạng song song, mỗi worker một luồng, cùng CPU logic 0 và nice +15. Mỗi chuỗi đã chuẩn hóa được suy luận một lần trong lần chạy. Không gộp các dòng cùng văn bản khi tính hành vi. Thông tin phiên bản, số lượt và thời gian có trong [manifest](artifacts/parallel-v2/manifest.json).

Các phần dữ liệu theo thời gian là 600 khởi động, 1.080 huấn luyện LightGBM, 240 hiệu chỉnh sigmoid, 240 chọn ngưỡng, 240 kiểm thử. TF-IDF và hồi quy logistic học lại trên 600, 960, 1.320 tin đầu để sinh điểm ngoài mẫu cho ba đoạn kế tiếp. Bản cuối học từ 1.680 tin. Lịch sử bỏ qua mọi tin cùng giây hoặc ở tương lai. Điểm Transformer được tính độc lập trên từng chuỗi bằng trọng số cố định, không học từ bất kỳ nhãn nào của hai bộ trên. Các nhãn không được đưa vào đặc trưng lịch sử.

## Kết quả V2

[Chỉ số và phân nhóm](artifacts/parallel-v2/fit/metrics.json) · [Từng dự đoán](artifacts/parallel-v2/fit/test_scores.csv) · [Phát lại mô hình](artifacts/parallel-v2/replay.json)

Bốn cấu hình dùng chung 24 đặc trưng gốc. Mỗi điểm Transformer bổ sung một cột. Mỗi cấu hình học cây và hiệu chỉnh riêng. Chọn ngưỡng để tối đa hóa tỷ lệ bắt spam với trần gắn nhầm 1% trên tập chọn ngưỡng. Không dò ngưỡng lại theo kết quả kiểm thử.

| Thành phần thêm vào mô hình gốc | Ngưỡng | Bắt đúng / 95 | Nhầm / 145 | Precision | Recall | FPR | AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Không thêm | 0,6524 | 54 | 11 | 83,08% | 56,84% | 7,59% | 0,861 |
| PhoBERT v2 | 0,6501 | 53 | 12 | 81,54% | 55,79% | 8,28% | 0,870 |
| XLM-R | 0,7178 | 52 | 5 | 91,23% | 54,74% | 3,45% | 0,877 |
| Cả hai | 0,6890 | 53 | 9 | 85,48% | 55,79% | 6,21% | 0,874 |

Khi đứng riêng với ngưỡng gốc 0,5 và 0,69, PhoBERT bắt 56/95 và gắn nhầm 82/145, XLM-R bắt 20/95 và gắn nhầm 29/145. Các ngưỡng này khác ngưỡng đã hiệu chỉnh cho mô hình kết hợp. Giả định lớp thứ hai của XLM-R là spam theo phép thử trước.

**Đọc lỗi của XLM-R kết hợp**

- So với bản gốc, giảm sáu lần gắn nhầm và bỏ lọt thêm hai spam. Cả năm tin hợp lệ bị gắn nhầm thuộc hai chuỗi gửi lại, ba tin tai nạn và hai tin đổ trộm rác. Cờ khẩn ưu tiên đưa ba tin tai nạn đi kiểm tra. Bảng tính theo cờ spam trước điều phối.
- Phát hiện 35/35 quảng cáo, 9/35 tin thử hoặc vô nghĩa và 8/25 bản phát tán lại. Trong 79 tin thuộc mẫu dành riêng, chỉ bắt 1/27 spam. Những lát cắt này có thể chồng lấp. Số dòng không phản ánh số sự việc độc lập.
- Tất cả cấu hình vượt trần gắn nhầm 1% khi chuyển sang kiểm thử. Chưa có cơ sở để tự động chặn. Đợt tiếp theo nên đánh dấu riêng gửi lại hợp lệ, spam cố tình và thiếu thông tin, đồng thời giữ riêng chiến dịch và mẫu chưa gặp khi đánh giá. Cần dùng tin thật trước khi cân nhắc fine-tune.

Đã tính lại điểm Transformer trên phần kiểm thử và đối chiếu với bộ nhớ đệm, sau đó phát từng tin qua bốn mô hình đã nạp lại. Không có sai lệch điểm hoặc cờ spam ở cả 240 dòng. Thử riêng 24 tin liên tiếp với cả hai mạng trong RAM cho P50 71,96 ms và P95 80,82 ms mỗi tin. Không gồm khởi động tiến trình, đọc CSV, truyền qua mạng, tải đồng thời hoặc xuất giải thích. Không dùng kết quả này để cam kết tốc độ dịch vụ.

## Chạy trong Ubuntu-D

Các tệp joblib lưu TF-IDF, hồi quy, cây, sigmoid, ngưỡng và mã phiên bản. Trọng số Transformer dùng chung ở `artifacts/pretrained/`, không được nhúng vào joblib. Cần giữ môi trường riêng và các trọng số đó. Chỉ nạp joblib tin cậy.

```bash
cd /home/min/anti-spam
# Sáu tin đầu tập kiểm thử, không kèm nhãn
bash run.sh predict --model artifacts/parallel-v2/fit/both.joblib \
  --history artifacts/parallel-v2/history.csv \
  --csv artifacts/parallel-v2/inbox.csv --explain

# Chạy lại các kiểm thử nhanh. Các phép thử tự động dùng điểm giả lập cho hai mạng.
bash run.sh test
# Kiểm tra lại mạng thật, điểm theo lô, từng tin và thời gian suy luận
bash run.sh check-pair artifacts/parallel-v2

# Chạy lại toàn bộ từ đầu vào thư mục trống
bash run.sh compare --out artifacts/mixed-02
bash run.sh compare --simple --out artifacts/simple-02
# Khi có CSV thật đúng quy ước
bash run.sh compare --csv private/train.csv --out artifacts/real-01 --max-fpr 0.01
```

Đổi tên tệp model thành `baseline.joblib`, `phobert.joblib` hoặc `xlm.joblib` để thử từng nhánh. Có thể dùng `--stream` để giữ mạng trong RAM và nhận nhiều tin JSON theo thời gian. Với dữ liệu thật, đầu ra đối chứng dùng chỉ số thứ tự sau sắp xếp thay cho nội dung. Giữ riêng tư cả từ điển, bộ đệm và các tệp mô hình. `--cached` dùng khi đã sinh xong manifest và frozen.npy nhưng chưa tạo fit. Quá trình kiểm tra hàm băm sẽ từ chối dữ liệu khác với lần sinh điểm ban đầu. Chế độ `check-pair` chỉ dùng cho bộ mô phỏng.
