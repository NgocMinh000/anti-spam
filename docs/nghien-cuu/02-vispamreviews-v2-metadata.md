# 02 · ViSpamReviews v2: ghép siêu dữ liệu để phát hiện review rác tiếng Việt

| | |
|---|---|
| Tác giả | Co Van Dinh, Son T. Luu (UIT, ĐHQG TP.HCM) |
| Nơi công bố | International Journal of Asian Language Processing, 2024 · [arXiv 2405.13292](https://arxiv.org/abs/2405.13292) · bản v1 của bộ dữ liệu: ACIIDS 2022, [arXiv 2207.14636](https://arxiv.org/abs/2207.14636) |
| Mã nguồn | [github.com/sonlam1102/vispamdetection](https://github.com/sonlam1102/vispamdetection) |
| Bài toán con của dự án | 1 (văn bản), 2 (phân loại loại rác), 5 (ghép văn bản với thông tin khác) |
| Đã đọc | Toàn văn. Phân tích sâu: [11-vispamreviews-v2-chuyen-sau.md](11-vispamreviews-v2-chuyen-sau.md) |

## 1. Bài báo giải quyết gì

Đây là bài toán gần nhất với dự án: **văn bản tiếng Việt do người dùng viết, cần phát hiện rác và phân loại loại rác**. Ở bản v1, tác giả thấy chỉ nhìn nội dung review thì không đủ. Ví dụ "giao hàng chậm" có thể là review hợp lệ, cũng có thể là rác loại "chỉ nói về shop, không nói sản phẩm". Bản v2 thêm **siêu dữ liệu của sản phẩm** để mô hình có ngữ cảnh.

## 2. Dữ liệu

- 19.836 review từ Shopee và Tiki, gán tay, nhãn cuối lấy theo đa số.
- Bản v2 giữ nguyên nhãn và chia lại 8:2, lấy 10% tập train làm dev.
- Kèm theo: ngành hàng (12 nhóm sau khi gộp), tên sản phẩm, mô tả sản phẩm, số lượt bán, số đánh giá.

**Phân bố nhãn (train / test)**

| Nhãn | Ý nghĩa | Train | Test |
|---|---|---|---|
| NO-SPAM | Review hữu ích | 10.490 | 2.911 |
| SPAM-1 | Review giả: bôi xấu hoặc tâng bốc | **211** | **54** |
| SPAM-2 | Chỉ nói về thương hiệu hoặc shop, không nói sản phẩm | 1.103 | 309 |
| SPAM-3 | Không liên quan gì tới sản phẩm (gõ bừa, viết để lấy xu) | 2.480 | 689 |

**Thống kê đáng chú ý**

- Độ dài trung bình khoảng 17 từ.
- Tỉ lệ rác khác nhau nhiều theo ngành: thời trang 34%, điện tử 15%.
- SPAM-1 dài nhất (25 từ), SPAM-2 ngắn nhất (14 từ).

## 3. Cách làm

Có hai giai đoạn.

1. **Tinh chỉnh SBERT** (PhoBERT và BERT4News làm thân) trên cặp *(review, mô tả sản phẩm)*.
   - Mỗi bên lấy trung bình token để được vector u (review) và v (mô tả).
   - Bộ phân loại nhận `[u; v; |u − v|]` rồi qua softmax.
   - Mục đích: học **mức liên quan** giữa review và sản phẩm.
2. **Ghép đặc trưng.** Embedding mô tả từ SBERT được **nối** vào vector của bộ mã hóa review (TextCNN, BiLSTM, BiGRU, PhoBERT hoặc BERT4News) trước tầng phân loại.

**Ghép ngành hàng (biến phân loại)** có các cách sau, theo Kim và cs.:

- **Bias cust**: mỗi ngành có vector bias riêng, tương đương nối one-hot.
- **Linear cust**: mỗi ngành có ma trận trọng số riêng.
- **Basis cust**: trọng số riêng cho từng ngành là tổ hợp có trọng số của một bộ vector cơ sở nhỏ, với hệ số tính bằng attention từ vector ngành.

**Thiết lập huấn luyện**

- Tiền xử lý: chuẩn hóa Unicode, tách từ VnCoreNLP, bỏ stopword, viết thường. Chỉ bỏ emoji và link ở *mô tả*; review giữ nguyên, vì link và emoji là tín hiệu rác.
- PhoBERT: 10 epoch, batch 16, early stopping với patience 3.
- **Chỉ một seed (42).**

## 4. Kết quả (Bảng 6, macro-F1 %)

| Mô hình | Rác hay không | Loại rác (4 lớp) |
|---|---|---|
| TextCNN | 77,18 | 60,64 |
| TextCNN + ngành (linear basis) | 79,87 (+2,7) | 65,96 (+5,3) |
| BiLSTM + mô tả (SBert4News) | 79,44 (+3,0) | 65,77 (+4,7) |
| PhoBERT | 85,58 | 71,56 |
| PhoBERT + ngành (các cách) | 85,2–86,3 | 69,9–72,2 (*thường giảm*) |
| **PhoBERT + mô tả (SPhoBert)** | **87,22 (+1,6)** | **73,49 (+1,9)** |
| PhoBERT + cả hai | 85,71 | 72,57 |

**Phân tích lỗi (Hình 7)**

- Thêm mô tả giúp SPAM-2 nhiều nhất: số dự đoán đúng tăng từ 151 lên 180 trên 309.
- Nhưng tin hợp lệ bị đoán thành SPAM-2 cũng tăng, từ 105 lên 139. Tức là **đổi nhầm loại này lấy nhầm loại khác**.
- SPAM-1 (review giả) vẫn rất khó, vì chỉ có 54 mẫu test.

**Kết luận của tác giả**

- Siêu dữ liệu giúp mô hình yếu (CNN, RNN) nhiều. Với PhoBERT chỉ giúp khi là **văn bản ngữ cảnh**, không giúp khi là biến phân loại.
- Tác giả đề xuất **dùng luật** cho SPAM-3 (gõ bừa) và chuẩn hóa từ viết tắt.

## 5. Đánh giá

**Điểm mạnh**

- Bài toán, ngôn ngữ và độ dài văn bản rất gần dự án.
- Có phân tích ma trận nhầm lẫn và ví dụ cụ thể.

**Hạn chế**

- **Chỉ một seed, không kiểm định thống kê.** Mức tăng 1–2 điểm của PhoBERT có thể nằm trong độ dao động giữa các lần chạy.
- Lớp SPAM-1 có 54 mẫu test, nên F1 của nó dao động mạnh và kéo macro-F1 theo.
- Chia ngẫu nhiên, không theo thời gian.
- Không đo tác động khi chuyển nền tảng (Shopee sang Tiki).
- Không báo FPR ở ngưỡng vận hành. Với hệ thống lọc, đây là chỉ số quan trọng nhất, quan trọng hơn macro-F1.
- Tiền xử lý tách từ và bỏ stopword cho PhoBERT có thể làm mất tín hiệu. ViSoBERT ([01](01-visobert.md)) cho thấy giữ văn bản thô tốt hơn.

## 6. Ứng dụng cho AntiSpam

**Bài học về số liệu**

- Mô hình mạnh nhất của bài đạt khoảng **72–73% macro-F1 cho phân loại loại rác** (4 lớp, khoảng 20k review thật).
- Dự án có 5 loại rác cộng 9 nhóm vi phạm, nên kỳ vọng thực tế cho phân loại chi tiết trên **dữ liệu thật** nên ở cùng mức. Các con số trên 90% trên dữ liệu sinh là dấu hiệu dữ liệu quá dễ (xem [06](06-synthetic-llm-data.md)).

**Mẫu kiến trúc đáng học: cặp "tin hiện tại – ngữ cảnh"**

- Ở bài báo, ngữ cảnh là mô tả sản phẩm. Ở dự án, ngữ cảnh tự nhiên là **tin gần nhất của cùng người gửi** và **tin gần nhất trong cùng ô lưới**.
- Dùng bộ mã hóa SBERT kiểu `[u; v; |u − v|]` để học:
  - **Gần trùng theo nghĩa** với tin trước, phục vụ FLOOD và `FL_VARIANT`.
  - **"Tin bổ sung"**: tin ngắn như "vẫn chưa ai đến" đứng sau một phản ánh. Định nghĩa nhãn ở 02 yêu cầu hiểu tin này theo phản ánh trước, mà V9 hiện không có cơ chế nào làm việc đó.
- Đầu ra cặp đưa vào LightGBM như 2–3 đặc trưng: cosine với tin trước của cùng người, cosine lớn nhất trong ô lưới 1 giờ, xác suất "là tin bổ sung".

**Biến phân loại nên đưa vào cây, không đưa vào mô hình ngôn ngữ**

- Bài báo cho thấy ghép ngành hàng vào PhoBERT thường *giảm* kết quả.
- Với dự án: đặc trưng hành vi và thời gian nên vào LightGBM (như V9 đang làm), không trộn vào đầu vào của mô hình ngôn ngữ.

**Luật cho rác hiển nhiên**

- Tác giả tự đề xuất luật cho SPAM-3, tương ứng với `NS_KEYBOARD` và `NS_SYMBOL` của dự án.
- Một bộ lọc luật trước mô hình (tỉ lệ ký tự không phải chữ, chuỗi phụ âm vô nghĩa, entropy ký tự) giúp mô hình không phải tốn dung lượng cho loại dễ.

**Đánh giá**

- Báo cáo theo lớp, kèm ma trận nhầm lẫn.
- Chạy ≥ 3 seed. Bài này là ví dụ cho thấy chênh 1–2 điểm từ một seed không đủ để kết luận.
