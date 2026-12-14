# V6 · Phát hiện spam trong tin báo tiếng Việt theo nội dung và lịch sử người gửi

**100.000 lượt mô phỏng · 7 lĩnh vực · 6 thí nghiệm chính · 8 lượt tinh chỉnh trên Tesla T4**

[Colab đã chạy](https://colab.research.google.com/drive/1YAUcDaqq8hJYGOrgvB6ZQiOFlas4vYmS) · [Dữ liệu](artifacts/v6/V6_100k.zip) · [Sổ dữ liệu và phương pháp](v6/README.md) · [Trọng số và nhật ký Colab](artifacts/v6/run/AntiSpam_V6_T4_20261213_173407.zip) · [So sánh đầy đủ](artifacts/v6/run/comparison.csv)

## Tóm tắt và quyết định

**Giữ V6.2 làm đối chứng cho lần đánh giá trên dữ liệu thật.** Nó đạt tỷ lệ gắn nhầm 0,44% trên test và đứng đầu về số spam trong 2.000 lượt có điểm cao nhất. V6.5 đạt recall cao nhất ở ngưỡng chốt nhưng tỷ lệ gắn nhầm tăng lên 0,66%. Cả hai đều gắn nhầm một lượt gửi lại rất khẩn. Chưa có cơ sở bật chặn tự động, bỏ tin hoặc trì hoãn tiếp nhận.

Thay đổi có tác dụng lớn nhất là huấn luyện lại trên phân bố V6. Giữ cấu trúc và cách chọn ngưỡng, từ V6.1 sang V6.2 bắt thêm ròng **696** spam trên 3.800 và nhầm thêm **22** lượt trên 6.200 tin hợp lệ. Việc bổ sung riêng 32 tọa độ ngữ nghĩa chỉ tăng ròng 3 lượt so với dùng chênh lệch logit của cùng đầu mới. Chưa chứng minh được chi phí phức tạp hơn là xứng đáng.

## 1. Dữ liệu được sửa thế nào?

Mỗi lượt chỉ có `text`, `longtitude`, `latitude`, `timestamp` và `userid`. Duy nhất đáp án nhị phân nằm ở tệp riêng làm đích học. Lĩnh vực, trường hợp gửi, mức khẩn mô phỏng và mã sự việc được tách để kiểm toán. Mã người gửi dùng làm khóa trong bộ nhớ lịch sử, không đưa vào XLM-R hay cây dưới dạng một biến nhận dạng.

- Đúng hạn mức từng lĩnh vực đã đề xuất. Tổng số hợp lệ là 62.000, spam là 38.000. Tập test 10.000 lượt giữ đúng tỷ lệ này. Các nhóm 1–6 có 2.600 spam gồm 1.120 lượt phát tán và 1.480 lượt spam nội dung. Bộ cũ ở sáu nhóm này chỉ có spam do phát tán.
- Có 63.013 chuỗi khác nhau, 50.742 sự việc và 19.934 mã người gửi. Bổ sung câu ngắn, tin phản ánh có trích dẫn quảng cáo, lời rao lẫn báo cáo, gửi lại, bổ sung và nhiều người báo cùng vụ. Hai lượt đầu khi phát tán câu có dạng báo cáo được giữ phía tiếp nhận. Không áp quy tắc này cho spam đã thể hiện trong nội dung.
- Tách theo thời gian 70.000 học, 10.000 hiệu chỉnh, 10.000 chọn ngưỡng, 10.000 kiểm thử. Không giao nhau giữa bốn phần về sự việc, khóa họ hoặc nguyên văn chuẩn hóa. Test mới không trùng câu chuẩn hóa với 70.000 lượt học V5. Tuy nhiên có dùng lại ngân hàng nguồn theo phân vùng V3 và một số quy tắc sinh chung. Đây chưa phải tập độc lập về nguồn ngôn ngữ.
- 580 lượt rất khẩn hợp lệ, trong đó 115 lượt gửi lại sau lần đầu. Cờ này chỉ phục vụ kiểm tra sau chấm. Nếu đưa ra triển khai, cần một đường tiếp nhận giữ nguyên tin gốc dù có cờ spam.

Chi tiết quy ước, định mức 7 nhóm, cửa sổ lịch sử và hạn chế của nhãn trong [sổ dữ liệu V6](v6/README.md).

## 2. Sơ đồ và thiết kế so sánh

```mermaid
flowchart TD
    I["Năm trường quan sát"] --> T["XLM-R • chỉ dùng văn bản"]
    I --> H["Thống kê trước thời điểm t<br/>theo người, mẫu câu và khoảng cách"]
    T --> O["V5 đã lưu"]
    T --> B["V6.2 • đầu nhị phân 768 → 2<br/>dùng chênh lệch logit"]
    T --> V["V6.3 • 768 → 128 → 32 → 2<br/>margin và vector 32"]
    T --> S["Trung bình token ở khối 11<br/>cosine và lịch sử 7/30 ngày"]
    H --> O
    H --> B
    H --> V
    H --> S
    O --> A["V6.0 • một ngưỡng<br/>V6.1 • hai ngưỡng"]
    B --> C["LightGBM • 29 biến"]
    V --> D["LightGBM • 61 biến"]
    D -->|Giữ bộ biến| E["V6.4 • LightGBM 78 biến"]
    S --> E
    S --> F["Cây hành vi 43 biến"]
    F --> G["V6.5 • logistic riêng theo có hoặc<br/>không có lịch sử 24 giờ"]
    E --> G
    V -->|Margin văn bản| G
    C --> P["Hiệu chỉnh và chốt ngưỡng"]
    D --> P
    E --> P
    G --> P
    A --> Q["Kiểm thử cùng 10.000 lượt"]
    P --> Q
```

V6.0 và V6.1 dùng đúng mạng và cây đã lưu của V5, hiệu chỉnh trên V6. Dòng frozen_V5 còn giữ nguyên cả hiệu chỉnh và ngưỡng V5 cũ để đo mức thay đổi phân bố. V6.2 dùng lại kiến trúc gốc với đầu Dense 768, tanh và Dense 2. V6.3 thay đầu mạng và thêm 32 số cho cây. V6.4 thêm 17 đặc trưng. V6.5 học hai phép ghép logistic từ ba điểm, theo trạng thái lịch sử. Đây là cách chọn nhánh theo điều kiện quan sát được, không có mạng định tuyến học sâu riêng.

Mỗi nhánh huấn luyện mới cập nhật khối Transformer cuối và đầu phân loại ở bốn mốc 25k, 40k, 55k, 70k. Mỗi mốc hai epoch. Mốc cuối 1.094 bước cập nhật cho mỗi nhánh. Dùng đầu ra ngoài mẫu theo thời gian để học cây. Trần FPR trên validation là 0,5% theo từng nhóm hoặc toàn bộ nếu dùng một ngưỡng. Không tối ưu ngưỡng trên test. Quy trình trong [notebook nguồn](AntiSpam_V6_SixStages_T4.ipynb).

## 3. So sánh trên cùng tập kiểm thử

TP là lượng spam phát hiện, FP là tin hợp lệ bị gắn cờ. Precision là phần đúng trong cảnh báo. Recall là phần spam phát hiện. FPR là phần tin hợp lệ bị gắn nhầm. AP đo xếp hạng qua nhiều ngưỡng. Cột cuối là số FP thuộc 580 tin rất khẩn hợp lệ, đã tính trong cột FP.

| Mô hình | TP | FP | Bỏ lọt | Precision | Recall | FPR | AP | Nhầm rất khẩn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frozen_V5 | 293 | 8 | 3.507 | 97,34% | 7,71% | 0,13% | 0,6858 | 0 |
| V6.0 | 296 | 9 | 3.504 | 97,05% | 7,79% | 0,15% | 0,6858 | 0 |
| V6.1 | 364 | 5 | 3.436 | 98,64% | 9,58% | 0,08% | 0,6858 | 0 |
| V6.2 | 1.060 | 27 | 2.740 | 97,52% | 27,89% | 0,44% | 0,8867 | 1 |
| V6.2_global | 837 | 12 | 2.963 | 98,59% | 22,03% | 0,19% | 0,8867 | 1 |
| V6.3_margin | 1.327 | 44 | 2.473 | 96,79% | 34,92% | 0,71% | 0,8850 | 1 |
| V6.3 | 1.330 | 44 | 2.470 | 96,80% | 35,00% | 0,71% | 0,8800 | 1 |
| V6.4 | 1.336 | 39 | 2.464 | 97,16% | 35,16% | 0,63% | 0,8884 | 2 |
| V6.5 | 1.356 | 41 | 2.444 | 97,07% | 35,68% | 0,66% | 0,8898 | 1 |

V6.2_global giữ V6.2 với một ngưỡng chung. V6.3_margin chỉ cấp chênh lệch hai logit của đầu mới cho cây bên cạnh các biến ngữ cảnh. Hai dòng này là đối chứng bổ sung. [Chỉ số validation và test](artifacts/v6/run/metrics.csv) · [Ngưỡng và hệ số](artifacts/v6/run/config.json) · [Chuyển quyết định trên cùng tin](artifacts/v6/run/paired.csv)

### 3.1. Điều gì thực sự giúp?

| Thay đổi | Chênh TP | Chênh FP | Chênh recall, điểm % | Khoảng phân vị 95% của chênh recall |
|---|---:|---:|---:|---:|
| V6.0 → V6.1, phân ngưỡng lịch sử | +68 | −4 | +1,79 | +1,15 đến +2,42 |
| V6.1 → V6.2, học lại trên V6 | +696 | +22 | +18,32 | +16,19 đến +20,17 |
| V6.2 → V6.3_margin, thay đầu mạng | +267 | +17 | +7,03 | +5,94 đến +8,26 |
| V6.3_margin → V6.3, nối 32 chiều | +3 | 0 | +0,08 | −0,56 đến +0,70 |
| V6.3 → V6.4, thêm 17 biến | +6 | −5 | +0,16 | −0,35 đến +0,74 |
| V6.4 → V6.5, ghép ba điểm | +20 | +2 | +0,53 | −0,16 đến +1,22 |

Mỗi lần so sánh dùng dự đoán của các mô hình ở ngưỡng riêng đã khóa. Khoảng phân vị dùng 3.000 lần lấy mẫu lại 20 khối 12 giờ, cùng khối cho hai mô hình, seed 605. Phép đo này giữ nguyên tham số và không bao gồm biến động do học lại hay bộ sinh khác. Không suy ra quan hệ nhân quả ngoài phân bố này. [Khoảng chênh lệch](artifacts/v6/run/intervals.csv)

**Cùng số lượng cần duyệt.** Trong 2.000 lượt điểm cao nhất, V6.2 bắt 1.852, V6.3 bắt 1.842, V6.4 bắt 1.851 và V6.5 bắt 1.850. V6.5 bắt thêm 296 tại ngưỡng riêng so với V6.2, nhưng tạo 1.397 cờ thay vì 1.087. Ưu thế recall đó không còn ở ngân sách 2.000. [Ngân sách khác](artifacts/v6/run/budget.csv)

### 3.2. Theo lĩnh vực và trạng thái lịch sử

Mỗi ô là **TP / FP**. Tổng các dòng 1–7 bằng tập kiểm thử. Những dòng còn lại là các lát cắt chồng nhau.

| Nhóm | Spam | Hợp lệ | V6.0 | V6.1 | V6.2 | V6.3 | V6.4 | V6.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 · Trật tự công cộng | 500 | 1.000 | 14 / 1 | 27 / 1 | 93 / 0 | 117 / 2 | 118 / 2 | 127 / 4 |
| 2 · Điều kiện ANTT | 500 | 1.000 | 13 / 2 | 30 / 1 | 131 / 1 | 162 / 2 | 168 / 1 | 167 / 3 |
| 3 · Tệ nạn | 500 | 1.000 | 25 / 0 | 37 / 0 | 119 / 2 | 138 / 3 | 140 / 2 | 148 / 3 |
| 4 · Nghi chứa chấp | 300 | 700 | 8 / 1 | 17 / 1 | 78 / 0 | 87 / 1 | 89 / 1 | 93 / 2 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 300 | 700 | 10 / 1 | 18 / 1 | 78 / 12 | 96 / 14 | 91 / 13 | 91 / 9 |
| 6 · Ép giá, lừa du khách | 500 | 1.000 | 17 / 0 | 25 / 0 | 150 / 2 | 211 / 13 | 210 / 13 | 217 / 14 |
| 7 · Khác | 1.200 | 800 | 209 / 4 | 210 / 1 | 411 / 10 | 519 / 9 | 520 / 7 | 513 / 6 |
| Gộp 1–6 | 2.600 | 5.400 | 87 / 5 | 154 / 4 | 649 / 17 | 811 / 35 | 816 / 32 | 843 / 35 |
| Không có lịch sử 24 giờ | 1.374 | 4.037 | 115 / 9 | 83 / 5 | 257 / 6 | 500 / 22 | 499 / 19 | 478 / 18 |
| Có lịch sử 24 giờ | 2.426 | 2.163 | 181 / 0 | 281 / 0 | 803 / 21 | 830 / 22 | 837 / 20 | 878 / 23 |
| Thiếu GPS | 639 | 1.106 | 37 / 1 | 44 / 0 | 169 / 6 | 216 / 9 | 218 / 6 | 215 / 6 |

V6.2 có FPR chung 27/6.200 nhưng riêng lĩnh vực 5 là 12/700, tương đương 1,71%. V6.5 bắt 843/2.600 spam của sáu lĩnh vực đầu, đạt 32,42%, dưới mục tiêu 50%. Vì lĩnh vực không phải dữ liệu sẵn có lúc dự đoán, không chọn ngưỡng theo lĩnh vực.

### 3.3. Theo kịch bản

| Nhóm | Tổng | Đo | V6.0 | V6.1 | V6.2 | V6.3 | V6.4 | V6.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Quảng bá, lừa đảo, thử | 1.549 | TP | 155 | 157 | 348 | 466 | 468 | 442 |
| Tin quảng bá ghép câu báo | 751 | TP | 0 | 0 | 331 | 463 | 464 | 461 |
| Nhiễu | 80 | TP | 60 | 48 | 71 | 72 | 73 | 72 |
| Phát tán từ lượt thứ ba | 1.420 | TP | 81 | 159 | 310 | 329 | 331 | 381 |
| Hai lượt đầu chuỗi phát tán | 664 | FP | 0 | 0 | 4 | 2 | 3 | 2 |
| Báo đơn | 1.431 | FP | 0 | 0 | 0 | 3 | 3 | 1 |
| Ngắn hoặc ngoài phạm vi | 494 | FP | 8 | 4 | 2 | 9 | 9 | 7 |
| Trích dẫn quảng cáo | 539 | FP | 0 | 0 | 2 | 9 | 6 | 10 |
| Gửi lại sau lần đầu | 1.011 | FP | 0 | 0 | 13 | 15 | 14 | 19 |
| Bổ sung sau lần đầu | 644 | FP | 0 | 0 | 2 | 2 | 1 | 0 |
| Nhiều người báo sau lần đầu | 650 | FP | 0 | 0 | 2 | 2 | 0 | 0 |
| Rất khẩn | 580 | FP | 0 | 0 | 1 | 1 | 2 | 1 |
| Rất khẩn gửi lại | 115 | FP | 0 | 0 | 1 | 1 | 1 | 1 |

Các dòng gửi lại, nhiều người báo và bổ sung chỉ đếm từ lượt thứ hai. Dòng rất khẩn giao với các nhóm khác. Xem [toàn bộ lát cắt](artifacts/v6/run/slices.csv).

## 4. Phân tích một lỗi rất khẩn

Cả V6.2, V6.3, V6.4 và V6.5 đều gắn nhầm dòng **90.987**. Đây là lần thứ sáu của một chuỗi gửi lại hợp lệ. Ở V6.5, điểm sáu lần lần lượt là 0,083 → 0,096 → 0,622 → 0,760 → 0,777 → 0,997. Ngưỡng của nhóm có lịch sử là 0,9104. Đến lượt cuối, cùng mã đã gửi năm lần trong 10 phút, bốn lượt cũ trùng nguyên văn với câu hiện tại.

Margin văn bản giữ ở −1,06 từ lượt thứ tư tới thứ sáu. Điểm thô cây hành vi tăng từ 1,44 lên 4,47 và điểm cây V6.4 từ 0,80 lên 5,07. Điều này cho thấy chuỗi lặp là lý do cần kiểm tra trước tiên. V6.4 còn nhầm lượt đầu tiên của một sự việc khác tại dòng 90.718. [Danh mục FP theo số dòng](artifacts/v6/run/false_positive_index.csv)

**Đổi ngưỡng không giải quyết đủ.** Phân tích bổ sung sau kiểm thử cho V6.5, khi siết trần validation về 0,25%, test còn 26 FP và 1.170 TP nhưng vẫn nhầm một tin rất khẩn. Ngay cả trần 0% trên validation cũng còn 5 FP trên test và vẫn nhầm chính lượt rất khẩn đó. Không thay ngưỡng chính bằng kết quả thăm dò này. [Độ nhạy theo ngưỡng](artifacts/v6/run/risk.csv)

## 5. Quyết định cho vòng tiếp theo

1. **Chưa chặn tự động.** Nếu đánh giá kín trên tin thật, giữ V6.2 làm đối chứng đơn giản. Mọi tin vẫn vào quy trình tiếp nhận gốc. Cờ spam chỉ dùng để người duyệt đánh giá độc lập.
2. **Tách “trùng” khỏi “spam”.** Khi một người gửi lại, hiển thị các lượt liên quan, nội dung thay đổi và thời gian. Đừng mặc định loại tin vì số lần lặp. Ưu tiên gán nhãn thêm các cặp gửi lại hợp lệ và phát tán có cùng tần suất, độ dài và khoảng cách. 
3. **Kiểm tra tổng quát hóa.** Dùng một khoảng thời gian mới chưa qua lựa chọn mô hình, có lượng spam theo thực tế. Đánh giá theo người gửi mới, người có lịch sử, tin khẩn, tin gửi lại và từng lĩnh vực trên mẫu kiểm toán. Không dùng test V6 làm tập điều chỉnh.
4. **Giới hạn đã biết.** Chưa đạt recall 70%, AP 0,95 và không lỗi rất khẩn cùng lúc. Chưa đo độ trễ CPU dưới 10 giây, chưa thử các kích thước vector khác ngoài 32 chiều, chưa tách riêng đóng góp của cosine với lịch sử dài. Chưa thay mô hình đang chạy.

## 6. Dấu vết xác minh

- Colab T4, PyTorch 2.14.1+cu130, LightGBM 4.6.0, scikit-learn 1.6.1. Bộ nhớ GPU cấp phát cao nhất PyTorch báo 4,323 GB. Mã hóa 63.013 chuỗi, dài nhất 80 token, không cắt chuỗi ở giới hạn 128.
- [Manifest](artifacts/v6/run/manifest.json) và [8 lượt huấn luyện](artifacts/v6/run/train.json). Đã xác minh 16 tệp theo SHA-256, dữ liệu, trọng số phần cập nhật, nạp lại 5 cây V6, tính lại các xác suất, ngưỡng và chỉ số từ điểm đã xuất. Không chạy lại toàn bộ Transformer trên CPU.
- ZIP kết quả có SHA-256 `9fcee65a3ca43f60074995ef441d95332357ea0792855f8f8c97dc288fe08056`. ZIP dữ liệu có SHA-256 `c375bc2fb7283c73da7d694d7966a77975773f7ee4adf8ec2a8c18ffbee41703`.
- [Kiểm tra không học lại](v6/verify.py) · [Tính các chênh lệch](v6/diagnostics.py) · [Phân tích ngưỡng](v6/risk.py) · [Dựng bảng](v6/tables.py) · [Điểm 30.000 lượt sau học](artifacts/v6/run/scores.csv).

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python v6/verify.py artifacts/v6/run/AntiSpam_V6_T4_20261213_173407.zip
.venv/bin/python v6/diagnostics.py
.venv/bin/python v6/risk.py
.venv/bin/python v6/tables.py
```