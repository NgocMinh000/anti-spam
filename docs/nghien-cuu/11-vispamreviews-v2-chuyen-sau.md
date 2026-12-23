# 11 · ViSpamReviews v2 chuyên sâu: kiến trúc hai giai đoạn, phép ghép siêu dữ liệu, và mức tăng thật nằm ở đâu

Bản phân tích sâu của [02-vispamreviews-v2-metadata.md](02-vispamreviews-v2-metadata.md). File 02 tóm tắt kết quả. File này:

- vẽ lại từng tầng của mô hình, với kích thước tensor;
- giải thích ba phép tùy biến theo biến phân loại;
- **tính lại F1 từng lớp từ ma trận nhầm lẫn** để xem mức tăng macro-F1 thực sự đến từ đâu;
- chỉ ra hai điểm yếu trong thiết kế mà dự án phải tránh.

| | |
|---|---|
| Bài | Co Van Dinh, Son T. Luu, *Metadata Integration for Spam Reviews Detection on Vietnamese E-commerce Websites*, IJALP 2024, [arXiv 2405.13292](https://arxiv.org/abs/2405.13292). Bộ dữ liệu v1: [arXiv 2207.14636](https://arxiv.org/abs/2207.14636) |
| Đã đọc | Toàn văn cả hai bài (v1 cho quy trình thu thập và gán nhãn) |
| Mã nguồn | [github.com/sonlam1102/vispamdetection](https://github.com/sonlam1102/vispamdetection) (chưa đọc mã. Các chỗ bài không ghi rõ được đánh dấu *suy luận*) |

## 0. Năm điều quan trọng nhất cho dự án

1. **Mức tăng +1,93 macro-F1 (loại rác) chủ yếu đến từ lớp SPAM-1**, không phải SPAM-2.
   - Tính lại từ Hình 7: F1 của SPAM-1 tăng 4,1 điểm, chiếm 54% tổng mức tăng. Lý do là **10 review hợp lệ không còn bị gọi nhầm là SPAM-1**.
   - Số SPAM-1 đoán đúng lại giảm từ 31 xuống 30.
   - Lớp mà bài nhấn mạnh là SPAM-2 chỉ góp 3,1 điểm.
2. **Có khả năng rò nhãn qua danh tính sản phẩm.**
   - Bộ dữ liệu lấy tối đa 15 review mỗi sản phẩm rồi chia ngẫu nhiên, nên cùng một sản phẩm xuất hiện ở cả train và test.
   - Vector mô tả v được học **bằng nhãn rác của tập train**.
   - Vì vậy v có thể đóng vai "tỉ lệ rác của sản phẩm này" thay vì "review có liên quan đến sản phẩm không".
3. **Giai đoạn 2 không đo được mức liên quan.**
   - Tầng phân loại chỉ là tuyến tính trên phép nối [d_c; v].
   - Phép này không biểu diễn được tích vô hướng giữa review và mô tả.
   - Phần tương tác |u − v| học ở giai đoạn 1 bị bỏ đi ở giai đoạn 2.
4. **Biến phân loại giúp mô hình yếu, làm hại mô hình mạnh.**
   - Với TextCNN: tăng tới +5,3.
   - Với PhoBERT: giảm tới −1,9. Với BERT4News: giảm tới −6,5 (linear cust).
   - Cơ chế: ma trận riêng cho từng ngành được học từ khoảng 18 mẫu SPAM-1 mỗi ngành.
5. **Bài học thiết kế cho dự án.**
   - Mọi đặc trưng ngữ cảnh *được học bằng nhãn* phải được sinh **ngoài mẫu, theo thời gian**.
   - Đặc trưng *độ giống nhau* nên lấy từ bộ mã hóa **không dùng nhãn**, rồi đưa vào cây dưới dạng vài số vô hướng.

---

## 1. Bài toán và dữ liệu

| | |
|---|---|
| Nguồn | Shopee và Tiki. Chọn sản phẩm bán chạy mỗi ngành, **tối đa 15 review mỗi sản phẩm** (bài v1). 19.868 review, còn 19.836 ở v2 |
| Gán nhãn | 3 người, hướng dẫn được sửa sau vòng thử. κ cuối = 0,72 (rác/không), nhãn cuối theo đa số |
| Nhãn | NO-SPAM; SPAM-1 review giả (tâng bốc hoặc bôi xấu); SPAM-2 chỉ nói về thương hiệu hoặc shop; SPAM-3 không liên quan (gõ bừa, viết để lấy xu) |
| Chia | Ngẫu nhiên 8:2, rồi lấy 10% train làm dev. Train 14.284 / dev 1.589 / test 3.963 |
| Lớp nhỏ nhất | SPAM-1: 211 train, 17 dev, **54 test** |
| Siêu dữ liệu | Ngành (12 nhóm sau khi gộp hai sàn), tên sản phẩm, mô tả (trung bình 239 từ), số đã bán, số đánh giá |
| Bỏ đi | Số đã bán và số đánh giá: hai sàn có quy mô khác nhau, không so được |

**Đối chiếu với dự án.** Phép tương ứng này là cơ sở cho các đề xuất ở mục 6.

| ViSpamReviews | AntiSpam | Ghi chú |
|---|---|---|
| Review | Tin báo | Cùng độ dài: 17 từ ở bài, 32 từ (trung vị) ở v2 |
| NO-SPAM | Tin hợp lệ (có nhóm 1–9) | |
| SPAM-3 (gõ bừa, không liên quan) | NONSENSE, ADVERTISING | Dấu hiệu bề mặt, luật làm tốt |
| SPAM-1 (giả nhưng trông thật) | **PRANK** | Lớp khó nhất ở cả hai. Holdout V9: PRANK recall 20/32 |
| SPAM-2 (lạc đối tượng) | Tin ngoài phạm vi (`out_of_scope`) | Thật lòng nhưng không phải phản ánh cơ sở kinh doanh |
| — | FLOOD, HARASSMENT | Bài không có. FLOOD là hành vi, không phải nội dung |
| Ngành hàng (biến phân loại) | Giờ, vùng, ô lưới, loại cơ sở gần vị trí | |
| Mô tả sản phẩm (văn bản ngữ cảnh) | Tin trước của cùng người, tin gần trong ô lưới, **hồ sơ cơ sở ở vị trí đó** (nếu có sổ đăng ký) | |

## 2. Kiến trúc từng tầng

### 2.1 Tiền xử lý (Hình 5)

```
review, mô tả
  → (1) chuẩn hóa ký tự Unicode
  → (2) tách từ VnCoreNLP            "giao hàng nhanh" → "giao_hàng nhanh"
  → (3) bỏ stopword tiếng Việt       (cả review lẫn mô tả)
  → (4) bỏ emoji, link, tag, email   (CHỈ mô tả. Review giữ lại vì link và emoji là dấu hiệu rác)
  → (5) chữ thường
```

Bước (3) đi ngược khuyến nghị của ViSoBERT ([10 § 6](10-visobert-chuyen-sau.md)). Với bài toán rác, từ chức năng như "ạ", "nhé", "vs", "thì" mang thông tin về văn phong. V9 không bỏ stopword, và điều đó là đúng.

### 2.2 Giai đoạn 1: tinh chỉnh SBERT (mạng song sinh, dùng chung trọng số)

```
review c ──► PhoBERT_θ ──► H_c ∈ ℝ^{100×768} ──► mean pooling ──► u ∈ ℝ^768
                (cùng θ)
mô tả d ───► PhoBERT_θ ──► H_d ∈ ℝ^{100×768} ──► mean pooling ──► v ∈ ℝ^768

o = softmax( W_t · [u; v; |u − v|] ),   W_t ∈ ℝ^{k×2304},   loss = CE(o, nhãn review)
```

| Thông số | Giá trị |
|---|---|
| Thân mô hình | PhoBERT (→ SPhoBert) hoặc BERT4News (→ SBert4News) |
| max_len | 100 token cho **cả** review và mô tả |
| Huấn luyện | 20 epoch, batch 16 |
| k | "số nhãn". Bài không nói dùng nhãn Task 1 hay Task 2 |

Ba điều đáng chú ý:

- **Mô tả bị cắt.** Mô tả dài trung bình 239 từ. Sau tách từ, PhoBERT cần khoảng 1 token mỗi từ, nên 100 token chỉ giữ khoảng **40% đầu mô tả**: tên sản phẩm lặp lại, thương hiệu, vài tính năng. Vì vậy v chủ yếu mã hóa *đây là sản phẩm gì, của hãng nào*. Nói cách khác, v gần với một "ngành hàng chi tiết" hơn là nội dung mô tả.
- **Mục tiêu học là nhãn rác, không phải mức liên quan.** Mạng song sinh được huấn luyện để dự đoán nhãn review từ cặp (review, mô tả). Không có nhãn "liên quan / không liên quan" nào. Mức liên quan chỉ được học ngầm, trong chừng mực nó giúp đoán nhãn.
- **Rò nhãn qua sản phẩm (suy luận).**
  - Bộ dữ liệu có tối đa 15 review mỗi sản phẩm (khoảng ≥ 1.300 sản phẩm) và chia ngẫu nhiên, nên phần lớn sản phẩm ở test đã có review trong train.
  - Mọi review của một sản phẩm có cùng mô tả, nên có cùng v.
  - SBERT học v bằng nhãn của train, rồi giai đoạn 2 lại học trên chính các review đó. v trở thành một dạng **mã hóa mục tiêu theo sản phẩm** (target encoding) **không ngoài mẫu**.
  - Bài không có thí nghiệm chia theo sản phẩm để loại trừ khả năng này.

### 2.3 Giai đoạn 2: ghép đặc trưng và phân loại

```
review c ──► bộ mã hóa E (huấn luyện ở giai đoạn này) ──► d_c
                 TextCNN: 3 Conv2D, 32 bộ lọc, cỡ 2/3/5, dropout 0,5
                 BiLSTM/BiGRU: ẩn 64 mỗi chiều, nối avg-pool và max-pool, ReLU, dropout 0,5
                 PhoBERT/BERT4News: vector câu 768 (bài không nói CLS hay trung bình)

mô tả d ──► SPhoBert (ĐÃ CỐ ĐỊNH, tính trước) ──► v ∈ ℝ^768

h = [d_c ; v]                                       ← chỉ NỐI, không có |d_c − v| hay d_c ⊙ v
ŷ = softmax( f_cust(h, ngành) )                     ← ba cách ghép ngành, mục 3
```

| Thông số | DNN | BERT |
|---|---|---|
| Epoch | 40, dừng sớm với patience 10 | 10, dừng sớm với patience 3 |
| Batch | 256 | 16 |
| max_len | 100 | 100 |
| Seed | 42, **một lần chạy** | 42, **một lần chạy** |

**Vì sao phép nối không đo được mức liên quan.**

- Với tầng tuyến tính, điểm của lớp j là `z_j = a_jᵀ d_c + b_jᵀ v + c_j`, tức một **tổng** của phần từ review và phần từ mô tả.
- Muốn đánh giá "review này có nói về sản phẩm này không", ta cần một số hạng **nhân**, như `d_cᵀ M v` hay `cos(d_c, v)`. Phép nối rồi qua tầng tuyến tính không tạo ra được số hạng đó.
- PhoBERT ở giai đoạn 2 vẫn được tinh chỉnh, nên d_c có thể tự điều chỉnh. Nhưng v đã cố định, và đầu ra vẫn là tổng.
- Suy ra: phần v đóng góp phải là **phần bù cố định theo sản phẩm**. Khối `[u; v; |u − v|]` ở giai đoạn 1 có thể biểu diễn mức liên quan, nhưng chỉ v được giữ lại.

**Cách làm đúng nếu muốn đo mức liên quan:**

- **Cross-encoder**: đưa `<s> review </s></s> mô tả </s>` vào cùng một mô hình, để tự chú ý giữa hai phần biểu diễn được tương tác.
- Hoặc giữ bi-encoder nhưng đưa **đặc trưng tương tác tường minh** vào tầng sau: `cos(u, v)`, `|u − v|`, `u ⊙ v`.

## 3. Ba cách ghép biến phân loại (theo Kim và cộng sự, TACL 2019)

Ký hiệu: h ∈ ℝ^D là vector văn bản (với PhoBERT + mô tả, D = 1536), k là số lớp, ngành c thuộc 12 giá trị, vector ngành e_c ∈ ℝ^64.

| Cách | Công thức | Số tham số thêm | Ý nghĩa |
|---|---|---|---|
| **bias cust** | `z = W·[h; e_c] + b` (bài viết gọn là các b_c riêng) | 12·64 + k·64 | Chỉ dời ngưỡng theo ngành: một **tiên nghiệm** p(y \| ngành) |
| **linear cust** | `z = W_c·h + b`, mỗi ngành một W_c ∈ ℝ^{k×D} | 12·k·D ≈ 74k (k=4) | Mỗi ngành một bộ phân loại riêng. Dữ liệu chia 12 phần |
| **basis cust** | `W_c = Σ_i γ_i B_i`, `γ = softmax(e_cᵀ K)`, có m ≪ 12 ma trận cơ sở B_i và khóa K | m·k·D + m·64 | Các ngành dùng chung vài "khuôn" trọng số. Ít tham số, ít quá khớp hơn |

**Vì sao linear cust làm hại mô hình mạnh.**

- SPAM-1 có 211 mẫu train. Chia cho 12 ngành còn khoảng **18 mẫu mỗi ngành** để học một hàng của W_c.
- Với BERT4News, kết quả loại rác giảm 6,51 điểm. Với PhoBERT giảm 1,93.
- basis cust giảm thiệt hại vì dùng chung cơ sở, nhưng vẫn không giúp PhoBERT (−1,44).

**Vì sao biến phân loại giúp TextCNN.**

- Tính lại từ Hình 6 (TextCNN → TextCNN + linear basis), số đoán đúng tăng chủ yếu ở NO-SPAM (+125: 2458 → 2583) và SPAM-3 (+31).
- SPAM-1 không đổi (29) và SPAM-2 giảm nhẹ (192 → 189).
- Đây đúng là dáng của một **tiên nghiệm theo ngành**: các ngành ít rác kéo dự đoán về NO-SPAM.
- Mô hình mạnh đã tự đoán ra ngành từ nội dung review ("áo", "sạc", "sách"), nên tiên nghiệm này thành thừa.

**Áp vào V9.** Tiên nghiệm theo giờ, vùng, ô lưới thuộc về **cây LightGBM**, nơi nó được học như một phép tách. Không đưa vào mô hình ngôn ngữ. V9 đang làm đúng, và [12](12-multimodal-automl-chuyen-sau.md) cho cùng kết luận.

## 4. Mức tăng thật nằm ở đâu: tính lại F1 từng lớp

Ma trận nhầm lẫn ở Hình 7 (Task 2, test, hàng là nhãn thật, cột là dự đoán):

```
PhoBERT              NS    S1    S2    S3   │  PhoBERT + SPhoBert   NS    S1    S2    S3
NO-SPAM (2911)     2700    21   105    85   │                     2710    11   139    51
SPAM-1  (  54)       16    31     0     7   │                       17    30     1     6
SPAM-2  ( 309)      147     0   151    11   │                      120     1   180     8
SPAM-3  ( 689)       72     5    15   597   │                       92     4    23   570
```

| Lớp | P → P' | R → R' | F1 → F1' | ΔF1 | Phần của mức tăng macro |
|---|---|---|---|---|---|
| NO-SPAM | 92,0 → 92,2 | 92,8 → 93,1 | 92,37 → 92,65 | +0,28 | 4% |
| **SPAM-1** | 54,4 → **65,2** | 57,4 → 55,6 | 55,86 → 60,00 | **+4,14** | **54%** |
| SPAM-2 | 55,7 → 52,5 | 48,9 → **58,3** | 52,07 → 55,21 | +3,14 | 41% |
| SPAM-3 | 85,3 → 89,8 | 86,6 → 82,7 | 85,96 → 86,10 | +0,14 | 2% |
| **Macro** | | | **71,57 → 73,49** | **+1,93** | khớp Bảng 6 |

**Đọc bảng.**

- **Hơn một nửa mức tăng đến từ precision của SPAM-1**: số tin hợp lệ bị gọi nhầm là SPAM-1 giảm từ 21 xuống 11, tức **10 review**. Recall của SPAM-1 thậm chí giảm (31 → 30). Không có cơ chế nào trong bài giải thích vì sao mô tả sản phẩm làm việc này.
- **SPAM-2 tăng recall** (+29 đúng), đúng như tác giả nói. Nhưng NO-SPAM bị gọi nhầm là SPAM-2 tăng thêm 34 (105 → 139), và SPAM-3 bị gọi nhầm là NO-SPAM tăng thêm 20 (72 → 92).
- **Độ nhạy với nhiễu.** Ở lớp 54 mẫu, mỗi mẫu đoán đúng hay sai làm F1 của lớp đó đổi khoảng 1–2 điểm, tức macro-F1 đổi khoảng 0,3–0,5. Mức +1,93 tương đương **khoảng 5–10 quyết định ở lớp nhỏ**, với một seed. Kết luận "mô tả giúp" chưa vững.

**Bài học đo lường cho dự án.** PRANK (tương ứng SPAM-1) và HARASSMENT là hai lớp nhỏ, khó và chủ quan. Mọi so sánh kiến trúc cần:

- **≥ 3 seed**, báo trung bình ± độ lệch;
- **bootstrap khoảng tin cậy** trên holdout;
- báo **từng lớp**, không chỉ macro.

Đây là điều kiện để quyết định có thêm một thành phần mới hay không.

## 5. Các kết quả khác đáng giữ

| Quan sát | Số liệu | Hàm ý |
|---|---|---|
| Mô tả giúp DNN nhiều hơn BERT | BiLSTM + SBert4News: +4,73 (Task 2). PhoBERT + SPhoBert: +1,93 | Mô hình yếu được lợi nhiều từ bất kỳ đặc trưng thêm nào. Với mô hình mạnh, đặc trưng thêm phải mang thông tin **mới** |
| Ghép cả hai không cộng dồn | PhoBERT + cả hai: 72,57 < 73,49 (chỉ mô tả) | Các đặc trưng ngữ cảnh chồng lấn nhau |
| BERT4News + mô tả: Task 2 giảm | −0,66 | Cùng phương pháp, khác thân mô hình, kết quả đổi dấu. Thêm bằng chứng cho dao động |
| Tác giả đề xuất luật cho SPAM-3 | Ví dụ "jsjssjdjdjdjdjsksiiejdj… rất đẹp" | Gõ bừa nhận ra được ở mức ký tự. TF-IDF ký tự của V9 đã bắt tốt: holdout NONSENSE 39/42 |
| Độ dài khác nhau theo lớp | SPAM-1 25 từ, SPAM-2 14 từ, NO-SPAM 18 từ | V9 đã có `length`. Không cần thêm |

## 6. Áp dụng cho dự án

### 6.1 Đặc trưng "ngữ cảnh" kiểu cặp: làm đúng hơn bài báo

Ngữ cảnh tự nhiên của một tin báo là:

1. tin trước của **cùng người gửi** trong 24 giờ;
2. các tin trong **cùng ô lưới 300 m** trong 1 giờ;
3. về sau, nếu có: **hồ sơ cơ sở kinh doanh** gần vị trí trong sổ đăng ký ANTT (tên, loại hình, giờ được phép hoạt động). Đây là thứ tương đương trực tiếp với "mô tả sản phẩm".

Thiết kế, tránh cả hai lỗi ở mục 2:

```
bộ mã hóa câu KHÔNG dùng nhãn (cố định), ví dụ bkai vietnamese-bi-encoder đang có trong neural.py
  text → e ∈ ℝ^768 → chiếu PCA/ngẫu nhiên xuống 128 chiều, lượng tử int8 → lưu trong Event của BehaviorStore

đặc trưng vô hướng cho LightGBM (tính chỉ từ quá khứ, giống các đặc trưng hiện có):
  sem_max_cos_user_24h      max cos(e, e_j) với j trong 6 tin gần nhất của cùng người
  sem_max_cos_cell_1h       max cos(e, e_j) với j trong ≤ 8 tin trong bán kính 300 m
  sem_n_para_24h            số tin trong khung khuôn mẫu/ô/người có cos ≥ 0,92 (gần trùng theo nghĩa)
  sem_users_para_24h        số người gửi khác nhau trong nhóm trên
```

- **Vì sao dùng bộ mã hóa không dùng nhãn.** Đặc trưng giống nhau không cần nhãn. Bộ mã hóa cố định không bị rò nhãn giữa các lát thời gian (điểm 2 ở mục 0), và cache embedding sẵn có (`EmbeddingCache`) dùng được cho mọi lát.
- **Vì sao đưa số vô hướng thay vì vector.** Đây là phép nhân mà phép nối của bài không có. Đồng thời không đưa 768 chiều vào cây ([12 § 4](12-multimodal-automl-chuyen-sau.md)).
- **Bổ sung cho cái gì.** `max_trigram_jaccard` và `template_key` hiện chỉ bắt gần trùng **về chữ**. FLOOD được diễn đạt lại ("quán hát ồn quá" / "karaoke ầm ĩ không ngủ được") sẽ lọt. `sem_*` bổ sung đúng chỗ đó.
- **Chi phí.** 200k sự kiện × 128 byte = 25 MB RAM. Mỗi tin thêm ≤ 14 tích vô hướng 128 chiều, không đáng kể.

### 6.2 Hồ sơ cơ sở kinh doanh (quyết định sản phẩm, cần dữ liệu thật)

Nếu cơ quan có danh sách cơ sở kinh doanh có điều kiện về ANTT kèm tọa độ:

- **Biến phân loại** `loại cơ sở gần nhất` và `khoảng cách tới cơ sở gần nhất cùng loại với nội dung tin` đưa vào cây. Đây là tiên nghiệm theo "ngành", đúng chỗ của nó (mục 3).
- **Cặp (tin, hồ sơ cơ sở)** đưa vào cross-encoder để đo mức khớp. Đây là phiên bản đúng của ý tưởng trong bài.
- Hai thứ này giúp nhất cho **PRANK** (tin bịa về nơi không có cơ sở như vậy) và các nhóm **1–4** (không phép, sai phép, quá giờ, không khai báo lưu trú), vốn phụ thuộc vào giấy phép.
- **Không** thử trên v2: `establishment_id` và `establishment_type` trong v2 là biến của bộ sinh dữ liệu, dùng sẽ đo ra mức tăng giả.

### 6.3 Những điều không làm

- Không ghép biến phân loại vào mô hình ngôn ngữ (bias, linear hay basis cust). Đưa vào cây.
- Không bỏ stopword, không tách từ bằng công cụ cho nhánh ViSoBERT.
- Không chuẩn hóa teencode.
- Không dùng embedding **được học bằng nhãn** của ngữ cảnh mà không sinh ngoài mẫu theo thời gian.

### 6.4 Đầu loại rác (tương ứng Task 2)

- Bài cho thấy phân loại loại rác khó hơn hẳn phát hiện rác: 73 so với 87 macro-F1.
- V9 hiện không học `spam_type`, dù dữ liệu có cột này.
- Thêm một đầu softmax 5 lớp (chỉ tính trên tin rác) cho cả TF-IDF lẫn mô hình thần kinh mang lại:
  - **giám sát phụ**, giúp lớp biểu diễn tách các kiểu rác;
  - 5 đặc trưng mới cho cây;
  - **giải thích** cho người duyệt ("nghi QUẢNG CÁO 0,82").
- Chi tiết ở [13 § 2](13-de-xuat-tang-van-ban-va-hop-nhat.md).
