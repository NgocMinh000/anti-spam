# 07 · TESSERACT: loại bỏ thiên lệch thực nghiệm theo không gian và thời gian

| | |
|---|---|
| Tác giả | Feargus Pendlebury, Fabio Pierazzi, Roberto Jordaney, Johannes Kinder, Lorenzo Cavallaro (King's College London, Royal Holloway, Bundeswehr Univ. Munich) |
| Nơi công bố | USENIX Security 2019 · [arXiv 1807.07838](https://arxiv.org/abs/1807.07838) · bản mở rộng [arXiv 2402.01359](https://arxiv.org/abs/2402.01359) |
| Mã nguồn | TESSERACT (Python, công khai) |
| Bài toán con của dự án | 7. Cách đánh giá; 6. Ngưỡng; vận hành sau triển khai |
| Đã đọc | Toàn văn phần chính (mục 1–5) |

## 1. Bài báo giải quyết gì

Các bài phát hiện mã độc Android báo F1 tới 0,99. Bài báo chỉ ra những con số đó **bị thổi phồng** bởi hai loại thiên lệch trong cách làm thí nghiệm:

- **Thiên lệch thời gian**: dữ liệu huấn luyện chứa thông tin từ tương lai so với dữ liệu kiểm tra.
- **Thiên lệch không gian**: tỉ lệ độc hại/sạch trong tập kiểm tra khác với thực tế.

Đây là bài toán gốc của mọi hệ thống lọc phải chạy lâu dài trước kẻ tấn công thay đổi, trong đó có AntiSpam.

## 2. Dữ liệu và phát hiện chính

**Dữ liệu**

- 129.728 ứng dụng (10% mã độc), 1/2014 – 12/2016, lấy đều theo tháng, tỉ lệ mã độc mỗi tháng 8–12%.
- **Bỏ vùng xám**: các ứng dụng có 1–3 phần mềm diệt virus báo độc không được gắn nhãn nào.
- Huấn luyện năm 2014, kiểm tra 2015–2016.

**F1 dưới các thiết lập (Bảng 1)**

| Thiết lập | ALG1 (SVM) | ALG2 (RF) |
|---|---|---|
| 10-fold CV, 90% mã độc trong test (giống bài gốc) | 0,91 | 0,97 |
| Huấn luyện trước, kiểm tra sau, 10% mã độc (**thực tế**) | **0,58** | **0,32** |

Kết quả giảm tới hơn 60% chỉ vì đổi cách chia dữ liệu.

**Ba nguồn thiên lệch**

1. **Chia ngẫu nhiên hoặc k-fold**: tập huấn luyện chứa biến thể của cùng "họ" với tập kiểm tra, nên mô hình nhận ra họ chứ không phải nhận ra mã độc.
2. **Hai lớp đến từ hai khoảng thời gian khác nhau**, thường do lấy từ hai nguồn khác nhau. Mô hình học cách **phân biệt nguồn hoặc thời kỳ** (ví dụ phiên bản API), không phải phân biệt độc với sạch.
3. **Tỉ lệ lớp trong test không thực tế.** Nhiều mã độc hơn thực tế làm precision và F1 tăng giả. Tỉ lệ trong *train* thì được phép chỉnh, nhưng phải chỉnh có chủ đích.

## 3. Cách làm đề xuất

**Ba ràng buộc khi chia dữ liệu**

- **C1. Nhất quán thời gian.** Mọi mẫu huấn luyện phải có thời điểm **trước** mọi mẫu kiểm tra.
- **C2. Hai lớp cùng khung thời gian.** Trong mỗi lát kiểm tra, mẫu sạch và mẫu độc phải từ cùng khoảng thời gian. Với tập huấn luyện, vi phạm không làm sai số đo nhưng khiến mô hình học dấu vết không liên quan.
- **C3. Tỉ lệ thực tế trong test.** Tỉ lệ độc trong test phải xấp xỉ tỉ lệ ngoài đời, ước lượng từ báo cáo hoặc đo đạc.

**Độ đo AUT (Area Under Time)**

- Chia tập kiểm tra theo lát Δ (ví dụ 1 tháng).
- Tính chỉ số (F1, precision, recall) **riêng từng lát**, không cộng dồn.
- Lấy diện tích dưới đường theo quy tắc hình thang, chuẩn hóa về [0, 1].
- Kết quả: một con số tóm tắt **khả năng chống suy giảm theo thời gian**.

**Thuật toán chỉnh tỉ lệ huấn luyện φ**

- Mục tiêu: tối đa F1, precision hoặc recall trên lớp độc, **với ràng buộc lỗi** ≤ E_max. Ví dụ nếu tối đa recall thì ràng buộc FPR.
- Cách làm: giảm mẫu lớp sạch trong train theo lưới φ từ tỉ lệ thực tế đến 0,5, đánh giá AUT trên tập kiểm định lấy **sau** tập huấn luyện theo thời gian.

**Kết quả so sánh khi đã loại bỏ thiên lệch**

| Mô hình | F1 theo bài gốc | AUT(F1, 24 tháng) |
|---|---|---|
| ALG1 (SVM tuyến tính) | ~0,9 | 0,58 |
| ALG2 (RF trên chuỗi Markov API) | 0,99 | **0,32** |
| DL (mạng nơ-ron, cùng đặc trưng với ALG1) | — | **0,64** |

Thứ hạng **đảo ngược**: ALG2 tốt nhất theo bài gốc nhưng suy giảm nhanh nhất. Đặc trưng thiết kế tay, quá khớp với dữ liệu huấn luyện, lỗi thời nhanh.

**Làm chậm suy giảm, có tính chi phí (Bảng 3, ALG1)**

| Cách | Số mẫu cần gán nhãn mỗi tháng | AUT(F1) |
|---|---|---|
| Không cập nhật | 0 | 0,58 |
| Từ chối (đưa vào cách ly) các dự đoán thiếu tự tin | 0 nhãn, ~10k mẫu cách ly | 0,72 |
| **Học chủ động 1%** (gán nhãn mẫu mô hình kém chắc nhất) | 709 tổng | **0,71** |
| Học chủ động 5% | 3.589 | 0,78 |
| Huấn luyện lại mỗi tháng với **toàn bộ** nhãn | 71.988 | 0,82 |

Chỉ gán nhãn **1%** số mẫu mà mô hình kém chắc nhất đã thu được phần lớn lợi ích.

## 4. Đánh giá

**Điểm mạnh**

- Định lượng rõ mức thổi phồng.
- Ràng buộc đơn giản, áp dụng được cho mọi lĩnh vực bảo mật.
- Độ đo AUT dễ tính.
- Có phân tích chi phí gán nhãn so với hiệu năng.

**Hạn chế**

- Chỉ có một lĩnh vực (Android) và một mốc chia.
- AUT phụ thuộc lát Δ và số mẫu mỗi lát.
- Bản mở rộng 2024 cho thấy ngay cả huấn luyện lại cũng không giữ được hiệu năng ổn định.

## 5. Ứng dụng cho AntiSpam

**Đối chiếu V9 với ba ràng buộc**

| Ràng buộc | V9 hiện tại | Đánh giá |
|---|---|---|
| C1 thời gian | Chia theo mốc 25/40/55/70/80/90%, mô hình văn bản fit trên tiền tố, hành vi chỉ nhìn quá khứ | **Đạt.** Đây là điểm mạnh của V9 |
| C2 cùng nguồn | Tin rác và tin hợp lệ trong v1 sinh bằng **nhánh và mẫu khác nhau** (83 mẫu rác riêng; k/j/s/d chỉ có trong rác; "(khu vực…)" chỉ ở OOS) | **Vi phạm, dạng "nguồn"** thay vì "thời gian". Mô hình học phân biệt *script sinh* thay vì *rác với thật*. Đây chính là cơ chế bài báo mô tả, và giải thích vì sao test nội bộ cao còn holdout thấp. |
| C3 tỉ lệ thật | Tỉ lệ rác trong test do kịch bản sinh quyết định | **Chưa rõ.** Cần ước lượng tỉ lệ rác thật (từ hệ thống cũ hoặc thí điểm) và đặt tỉ lệ holdout theo đó. Precision và FPR ở ngưỡng phụ thuộc trực tiếp vào tỉ lệ này. |

**Việc cần làm**

1. **Mở rộng C2 thành "cùng nguồn sinh".**
   - Mỗi kịch bản sinh (mẫu, prompt, người viết) phải tạo **cả** tin rác **và** tin hợp lệ có cùng đặc điểm bề mặt: độ dài, viết tắt, số điện thoại, không dấu.
   - Kiểm chứng bằng phép thử "đoán nguồn": nếu một mô hình đoán được tin đến từ script nào, thì mô hình rác cũng sẽ học được điều đó.
   - Bổ sung cho cổng kiểm định ở [09 mục C](../../data/09-sua-v1-thanh-v2.md).
2. **Báo AUT, không chỉ một con số.**
   - Với dữ liệu sinh có trục thời gian 1 năm, chia test theo tuần hoặc tháng và vẽ đường recall và FPR theo từng lát.
   - Khi có dữ liệu thật: AUT(recall@FPR≤1%, N tháng).
   - So sánh TF-IDF với ViSoBERT ([01](01-visobert.md)) bằng AUT. Bài báo cho thấy mô hình học biểu diễn có thể **bền hơn theo thời gian** dù lúc đầu không hơn.
3. **Bỏ vùng xám khỏi huấn luyện và đánh giá chính.**
   - Như bài bỏ ứng dụng có 1–3 báo độc.
   - Với dự án: các ca mà định nghĩa ghi "không sinh" (≥ 5 tin trải dài hơn 30 phút) và các tin có độ đồng thuận thấp ([06](06-synthetic-llm-data.md)). Báo riêng, không trộn vào chỉ số chính.
4. **Chỉnh tỉ lệ rác trong huấn luyện có chủ đích.** Dùng thuật toán chỉnh φ của bài: tối đa recall với ràng buộc FPR ≤ 1% trên lát kiểm định *sau* tập huấn luyện. Thay việc để tỉ lệ rác trong train tùy theo kịch bản sinh.
5. **Kế hoạch sau triển khai**, dựa trên Bảng 3:
   - Mỗi tuần, cán bộ gán nhãn **khoảng 1–2%** số tin mà mô hình kém chắc nhất (học chủ động theo độ bất định). Đây cũng chính là các tin rơi vào REVIEW.
   - Huấn luyện lại hằng tháng. Ngưỡng hiệu chỉnh lại theo NP ([05](05-neyman-pearson-umbrella.md)).
   - Theo dõi AUT theo tháng. Nếu một khối đặc trưng suy giảm nhanh (như ALG2), giảm phụ thuộc vào nó.

**Bài học lớn nhất**

Thứ hạng mô hình có thể **đảo ngược** khi đổi từ đánh giá thiên lệch sang đánh giá thực tế. Mọi quyết định kiến trúc trong [00-tong-hop](00-tong-hop.md) phải dựa trên holdout độc lập và AUT, không dựa trên test nội bộ của dữ liệu sinh.
