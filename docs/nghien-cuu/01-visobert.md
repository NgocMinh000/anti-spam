# 01 · ViSoBERT: mô hình ngôn ngữ cho văn bản mạng xã hội tiếng Việt

| | |
|---|---|
| Tác giả | Quoc-Nam Nguyen, Thang Chau Phan, Duc-Vu Nguyen, Kiet Van Nguyen (UIT, ĐHQG TP.HCM) |
| Nơi công bố | EMNLP 2023 · [arXiv 2310.11166](https://arxiv.org/abs/2310.11166) |
| Mô hình | [huggingface.co/uitnlp/visobert](https://huggingface.co/uitnlp/visobert), **chỉ dùng cho nghiên cứu** |
| Bài toán con của dự án | 1. Biểu diễn văn bản tiếng Việt ngắn, nhiễu, không dấu |
| Đã đọc | Toàn văn, gồm phụ lục C (Bảng 7, 8). Phân tích sâu: [10-visobert-chuyen-sau.md](10-visobert-chuyen-sau.md) |

## 1. Bài báo giải quyết gì

Các mô hình tiếng Việt như PhoBERT, viBERT, vELECTRA được huấn luyện trước trên Wikipedia và báo chí. Văn bản mạng xã hội lại có teencode, emoji, lỗi gõ và **thiếu dấu**. Bộ tách từ của PhoBERT không mã hóa được các dạng này: chúng bị cắt vụn hoặc thành `<unk>`. Bài báo huấn luyện một mô hình riêng cho miền mạng xã hội.

## 2. Cách làm

| Thành phần | Chi tiết |
|---|---|
| Dữ liệu huấn luyện trước | Bình luận từ Facebook (2016–2022), TikTok (2020–2022), YouTube (2016–2022), qua API chính thức. Sau làm sạch còn **1 GB** văn bản. Đã bỏ bình luận có link, spam lặp, bình luận chỉ có @tên. **Giữ emoji.** |
| Kiến trúc | Kiểu XLM-R base: 12 lớp, 768 chiều, 12 head. **97 triệu tham số** (PhoBERT-base 135M, XLM-R base 270M). |
| Bộ tách từ | SentencePiece huấn luyện trên chính dữ liệu mạng xã hội, từ vựng 15k. Cho chuỗi token **ngắn nhất** trên mọi tác vụ, tức phủ dữ liệu tốt nhất. Không cần tách từ như PhoBERT. |
| Huấn luyện trước | Masked LM, tỉ lệ che **30%** (thử 10–50%; 15% kiểu BERT không tối ưu). 1,2 triệu bước, 2×RTX 4090, khoảng 3 ngày. |
| Tinh chỉnh | Giống nhau cho mọi mô hình: batch 40, max_len 128, lr 2e-5, AdamW, 10 epoch, chọn epoch tốt nhất trên dev. **Không tiền xử lý.** |

**Năm tác vụ đánh giá** (tập train / dev / test):

- Cảm xúc UIT-VSMEC: 5,5k / 0,7k / 0,7k, 7 lớp.
- Thù ghét UIT-HSD: 24k / 2,7k / 6,7k, 3 lớp, mất cân bằng mạnh.
- Cảm xúc tích cực/tiêu cực VLSP2016: 5,1k / 1k.
- **Review rác ViSpamReviews**: 14,3k / 1,6k / 4k, 4 lớp.
- Đoạn thù ghét ViHOS.

## 3. Kết quả chính

**Macro-F1 (Bảng 4)**

| Mô hình | Tham số | Cảm xúc | Thù ghét | Review rác | Trung bình 5 tác vụ |
|---|---|---|---|---|---|
| PhoBERT-base | 135M | 61,41 | 65,01 | 76,18 | 72,81 |
| PhoBERT-large | 370M | 62,55 | 65,14 | 76,88 | 73,47 |
| XLM-R large | 550M | 60,25 | 65,13 | 76,75 | 73,40 |
| TwHIN-BERT large | 550M | 61,12 | 65,23 | 77,28 | 73,42 |
| **ViSoBERT** | **97M** | **65,88** | **68,77** | **79,06** | **75,65** |

- Chênh lệch trên tác vụ cảm xúc, thù ghét và review rác có ý nghĩa thống kê (p < 0,01, paired t-test).
- Với review rác, ViSoBERT hơn PhoBERT-base khoảng 2,9 điểm macro-F1. Accuracy chỉ hơn khoảng 1 điểm, vì cái khó nằm ở các lớp rác nhỏ.

**Khi bỏ dấu (Bảng 8, phụ lục C).** *(Đã đính chính hàng PhoBERT-large ở mức 100%: bản đầu ghi nhầm số của TwHIN-BERT.)* Cả tập huấn luyện và tập kiểm tra đều bị bỏ dấu. Bảng dưới là số điểm macro-F1 bị mất:

| Bỏ dấu | Mô hình | Cảm xúc | Thù ghét | Tích cực/tiêu cực | Review rác |
|---|---|---|---|---|---|
| 100% | PhoBERT-large | −18,6 | −9,7 | −13,9 | −5,0 |
| 100% | **ViSoBERT** | **−7,4** | **−3,9** | **−4,8** | −2,9 |
| 50% | PhoBERT-large | −8,5 | −5,7 | −9,8 | −3,8 |
| 50% | **ViSoBERT** | −5,3 | −3,5 | −3,0 | −1,8 |
| 25% | ViSoBERT | −4,6 | −2,2 | −2,3 | −0,9 |

**Các phân tích khác**

- **Emoji.** Với ViSoBERT, giữ nguyên emoji tốt hơn đổi emoji thành chữ hoặc xóa đi (xóa mất khoảng 1,4 điểm). Với PhoBERT, xóa emoji lại giúp, vì PhoBERT coi emoji là `<unk>`.
- **Chuẩn hóa teencode** tăng ít và không ổn định. Với review rác còn **giảm**, vì kẻ gửi rác lặp ký tự để kéo dài tin, và chuẩn hóa làm mất tín hiệu đó.
- **Dùng làm đặc trưng cố định** (embedding đưa vào BiLSTM/BiGRU): ViSoBERT đạt đỉnh sau 1–3 epoch. Các mô hình khác cần 8–10 epoch.

## 4. Đánh giá

**Điểm mạnh**

- So sánh công bằng: cùng siêu tham số, không tiền xử lý, có kiểm định thống kê.
- Có thí nghiệm bỏ dấu theo mức 25/50/75/100%. Đây chính là điều dự án cần biết.

**Hạn chế**

- Mô hình ngôn ngữ chỉ một lần huấn luyện. Chỉ ViSoBERT được thử tỉ lệ che 30%, nên một phần lợi thế có thể đến từ thiết lập huấn luyện trước.
- Mô hình PhoBERT so sánh là base hoặc large, không phải PhoBERT-v2 (huấn luyện thêm 120 GB, có một phần dữ liệu không dấu).
- Không báo độ lệch qua nhiều seed.
- Thí nghiệm bỏ dấu áp cho **cả** train và test. Không đo trường hợp train có dấu mà test không dấu, là tình huống của dự án nếu dữ liệu sinh chủ yếu có dấu.
- **Giấy phép chỉ cho nghiên cứu.** Không dùng được trong sản phẩm thật nếu chưa có thỏa thuận với tác giả.

## 5. Ứng dụng cho AntiSpam

**Liên hệ trực tiếp**

- Tin phản ánh của người dân giống bình luận mạng xã hội: ngắn, viết tắt, hay thiếu dấu.
- Bảng 8 cho thấy cách biểu diễn văn bản quyết định mức sụt khi mất dấu: ở các tác vụ nặng về ngữ nghĩa, PhoBERT-large mất 10–19 điểm, ViSoBERT chỉ mất 4–7 điểm.
- Holdout hiện có quá ít tin không dấu để đo mức sụt này. Chỉ có 47 tin, và độ chính xác nhóm của chúng (74%) không thấp hơn mức chung (71–76%). Cần một holdout có nhiều tin không dấu hơn.

**Nên làm**

1. **Đưa ViSoBERT vào danh sách backend thử nghiệm** trong `antispam/neural.py`. Backend PhoBERT hiện có thể tái sử dụng gần như nguyên vẹn: ViSoBERT dùng giao diện `AutoModel` kiểu XLM-R và **không cần tách từ**, nên bỏ bước `segment()`.
2. **Dùng đúng cấu hình tinh chỉnh của bài làm mốc:** lr 2e-5, max_len 128, batch 32–40, chọn epoch theo dev. Không chạy 1 epoch và chỉ mở 2 lớp như thử nghiệm `v9-small`.
3. **Thí nghiệm "lệch dấu".** Huấn luyện trên v2 (chủ yếu có dấu) rồi đo trên holdout tách hai phần có dấu và không dấu. Lặp lại với tăng cường bỏ dấu 25–50% số tin. Bài báo không đo trường hợp này, nên đây là chỗ dự án tự trả lời.
4. **Không chuẩn hóa teencode hay ký tự lặp trước mô hình.** Bài báo cho thấy chuẩn hóa làm mất tín hiệu rác. Với dự án, "ồn quáaaaa" hay "uy tínnnn" có thể là dấu hiệu, nên giữ nguyên văn bản thô.
5. **Giữ emoji.** `data.normalize` hiện chỉ viết thường, gộp khoảng trắng và chuẩn hóa NFC, nên emoji vẫn được giữ. Cần giữ nguyên điều này khi thêm mô hình ngôn ngữ, vì emoji 😂 là tín hiệu của NONSENSE và PRANK.

**Khớp với thử nghiệm sẵn có trong repo**

- Ghi chú trong `antispam/neural.py` (nghiên cứu SetFit trên 20k tin sinh) cho biết: đầu phân loại chỉ dùng embedding **thua TF-IDF, chủ yếu ở tin không dấu**. Thân mô hình là PhoBERT-v2 của BKAI.
- Kết quả này khớp với Bảng 8: mô hình dựa trên PhoBERT mất nhiều điểm nhất khi bỏ dấu.
- Nó cũng khớp với phát hiện "embedding chưa tinh chỉnh thua n-gram" ở [03](03-multimodal-automl-stacking.md).
- Vì vậy thí nghiệm tiếp theo nên là **ViSoBERT tinh chỉnh đầy đủ**, không phải tiếp tục dùng embedding đông cứng.

**Rủi ro và phương án thay thế**

- Giấy phép: nếu cần đưa vào sản phẩm, liên hệ nhóm UIT. Phương án dự phòng là PhoBERT-base-v2 hoặc `bkai-foundation-models/vietnamese-bi-encoder` kèm tăng cường bỏ dấu.
- Độ trễ: 97M tham số, max_len 64–128, trên CPU khoảng 10–30 ms/tin. Mức này chấp nhận được, nhưng lớn hơn nhiều so với 3,2 ms của V9. Có thể chưng cất (distill) về mô hình nhỏ nếu cần.
