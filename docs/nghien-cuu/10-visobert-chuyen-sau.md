# 10 · ViSoBERT chuyên sâu: kiến trúc từng lớp, bộ tách token, huấn luyện, và kiểm chứng trên dữ liệu v2

Bản phân tích sâu của [01-visobert.md](01-visobert.md). File 01 tóm tắt kết quả. File này mổ xẻ mô hình từ đầu vào đến đầu ra, đối chiếu với `antispam/neural.py`, và kiểm chứng các khẳng định của bài trên chính `data/v2/dataset.csv`.

| | |
|---|---|
| Bài | Nguyen và cộng sự, *ViSoBERT: A Pre-Trained Language Model for Vietnamese Social Media Text Processing*, EMNLP 2023, [arXiv 2310.11166](https://arxiv.org/abs/2310.11166) |
| Đã đọc | Toàn văn và phụ lục A–F (Bảng 6–10) |
| Kiểm chứng thêm | Tệp `config.json` và `sentencepiece.bpe.model` của [uitnlp/visobert](https://huggingface.co/uitnlp/visobert). Chạy bộ tách token của ViSoBERT, PhoBERT (qua `bkai-foundation-models/vietnamese-bi-encoder`) và XLM-R trên 7.500 tin v2. |

## 0. Năm điều quan trọng nhất cho dự án

1. **Phần thân Transformer của ViSoBERT, PhoBERT-base và XLM-R base giống hệt nhau: khoảng 85 triệu tham số.** Khác biệt chỉ nằm ở bảng embedding (từ vựng) và dữ liệu huấn luyện trước. Vì vậy ta không "học" được kiến trúc từ bài này. Thứ cần chọn là checkpoint, cùng bộ tách token đi kèm.
2. **Lợi thế thật của ViSoBERT là bộ tách token ổn định khi văn bản không dấu.**
   - Trên v2, số token mỗi từ của ViSoBERT gần như không đổi giữa tin có dấu và không dấu (1,13 → 1,16).
   - PhoBERT tăng 45% (0,95 → 1,38).
   - Hệ quả: với `max_length=96` hiện tại, nhánh PhoBERT của V9 **cắt cụt 11,5% tin không dấu nhưng chỉ 1,3% tin có dấu**.
3. **Bẫy phiên bản.**
   - Với `transformers` 5.27, `AutoTokenizer.from_pretrained("uitnlp/visobert")` tách sai: "quán" thành "▁qu" + "án", dù "▁quán" có trong từ vựng. Số token mỗi từ tăng từ 1,13 lên 1,84.
   - Với 4.46 thì đúng.
   - `pyproject.toml` không ghim phiên bản `transformers`, nên cài mới sẽ dính lỗi mà không có cảnh báo.
4. **Tinh chỉnh toàn bộ hơn hẳn dùng embedding cố định.** Với bài review rác, embedding cố định đưa vào BiLSTM mất 3,4 điểm macro-F1 (ViSoBERT) và 7,9 điểm (PhoBERT-large). Kết quả này khớp với ghi chú trong `neural.py`: SetFit với thân mô hình cố định thua TF-IDF.
5. **Không tiền xử lý.** Chuẩn hóa teencode làm giảm điểm bài review rác, còn xóa emoji làm giảm điểm ViSoBERT. Cách V9 đang làm là đúng. Riêng việc chuyển chữ thường trước khi đưa vào mô hình thần kinh là thừa, vì ViSoBERT phân biệt hoa thường.

---

## 1. Luồng xử lý từ chuỗi ký tự đến dự đoán

```
"Quán karaoke hát tới 2h sáng 😡 ko ai xử lý"
 │
 │ (1) Chuẩn hóa của SentencePiece: nmt_nfkc (NFKC + gộp khoảng trắng). KHÔNG chuyển chữ thường.
 │ (2) Tách mảnh: thuật toán unigram, Viterbi trên lưới mảnh (15.000 mảnh)
 ▼
<s> ▁Quán ▁karaoke ▁hát ▁tới ▁2 h ▁sáng ▁😡 ▁ko ▁ai ▁xử ▁lý </s>      (n ≤ 128 khi tinh chỉnh)
 │
 │ (3) Ánh xạ sang id: 15.000 mảnh + 4 token đặc biệt = 15.004 dòng
 ▼
E = TokEmb[id] + PosEmb[pos+2] + TypeEmb[0]      15.004×768 · 514×768 · 2×768
E = Dropout_0.1( LayerNorm(E) )                  ∈ ℝ^{n×768}
 │
 │ (4) 12 lớp mã hóa giống nhau (mục 2)
 ▼
H ∈ ℝ^{n×768}
 │
 ├─ Huấn luyện trước: đầu MLM trên các vị trí bị che (mục 3)
 └─ Tinh chỉnh: đầu phân loại trên vị trí <s> (mục 4)
```

Các thông số trong `config.json`:

- `model_type = xlm-roberta`, `vocab_size = 15004`, `max_position_embeddings = 514` (512 token cộng 2 vị trí đệm như RoBERTa).
- `type_vocab_size = 2`, `layer_norm_eps = 1e-12`.
- `hidden_dropout = attention_dropout = 0.1`.
- Lưu bằng `transformers_version = 4.20.0`.

## 2. Một lớp mã hóa (lặp 12 lần, kiểu post-LayerNorm như BERT/RoBERTa)

Gọi đầu vào lớp ℓ là X ∈ ℝ^{n×768}.

```
Tự chú ý đa đầu (12 head × 64 chiều)
  Q = X·W_Q + b_Q,  K = X·W_K + b_K,  V = X·W_V + b_V          W_* ∈ ℝ^{768×768}
  head_h = softmax( Q_h K_hᵀ / √64 + M ) · V_h                   M = −∞ ở vị trí đệm
  A = Concat(head_1..head_12) · W_O + b_O                        W_O ∈ ℝ^{768×768}
  X' = LayerNorm( X + Dropout_0.1(A) )

Mạng truyền thẳng
  F = GELU( X'·W_1 + b_1 ) · W_2 + b_2                           W_1 ∈ ℝ^{768×3072}, W_2 ∈ ℝ^{3072×768}
  X_out = LayerNorm( X' + Dropout_0.1(F) )
```

**Đếm tham số.** Các con số tự tính khớp với số bài công bố:

| Khối | Công thức | ViSoBERT | PhoBERT-base | XLM-R base |
|---|---|---|---|---|
| Embedding token | V × 768 | 15.004 → **11,5 M** | 64.001 → **49,2 M** | 250.002 → **192 M** |
| Embedding vị trí và loại | (514 + 2) × 768 | 0,4 M | 0,2 M | 0,4 M |
| Một lớp mã hóa | 4·(768²+768) + 2·768·3072 + 3072 + 768 + 4·768 | 7,09 M | 7,09 M | 7,09 M |
| 12 lớp mã hóa | | **85,1 M** | **85,1 M** | **85,1 M** |
| Pooler | 768² + 768 | 0,6 M | 0,6 M | 0,6 M |
| **Tổng** | | **≈ 97,6 M** (bài: 97M) | **≈ 135 M** (bài: 135M) | **≈ 278 M** (bài: 270M) |

**Ý nghĩa.**

- **Chi phí tính toán gần như bằng nhau.** Bảng embedding chỉ là phép tra, nên số phép tính mỗi token của ba mô hình gần như như nhau. Một chuỗi 128 token cần khoảng 2 × 85M × 128 ≈ 22 GFLOP cho lượt chạy xuôi.
- **Bộ nhớ khác nhau rõ.** ViSoBERT nhẹ hơn PhoBERT khoảng 150 MB (fp32), khi lưu `model.joblib` hay nạp lên máy phục vụ.
- **"Mô hình ít tham số hơn mà tốt hơn" không có nghĩa là kiến trúc tốt hơn.** Toàn bộ 38M tham số chênh lệch so với PhoBERT nằm ở từ vựng.

## 3. Huấn luyện trước

**Dữ liệu.**

- Bình luận Facebook (2016–2022), TikTok (2020–2022), YouTube (2016–2022) lấy qua API chính thức.
- Đã loại: bình luận có link, spam lặp lại quá mức, bình luận vô nghĩa, bình luận chỉ có @tên. Giữ emoji.
- Còn **1 GB** văn bản.

> **Hệ quả cho dự án.** Mô hình gần như **không thấy quảng cáo có link và tin rác lặp** khi huấn luyện trước, vì chúng bị lọc bỏ. Kiểu văn bản ADVERTISING và FLOOD phải học hoàn toàn từ dữ liệu tinh chỉnh của ta. Nhánh TF-IDF ký tự thì không phụ thuộc vào điều này.

**Mục tiêu.**

- Masked LM với che động (dynamic masking): mỗi lần đọc lại một câu sẽ che các vị trí khác nhau.
- Tỉ lệ che **30%**. Bài không nói chia 80/10/10 (thay `<mask>`, thay ngẫu nhiên, giữ nguyên), nhưng đó là mặc định của RoBERTa/XLM-R.
- Đầu MLM kiểu RoBERTa: `dense 768×768 → GELU → LayerNorm → decoder 768×V`, decoder dùng chung trọng số với embedding token.
- Hàm mất mát là cross-entropy, chỉ tính trên vị trí bị che.

**Siêu tham số (Bảng 6).**

| | |
|---|---|
| Tối ưu | Adam, lr 5e-5, β = (0,9; 0,99), ε = 1e-8, weight decay 0,01 |
| Lịch lr | Khởi động 1.000 bước, sau đó giảm tuyến tính |
| Batch | 128 chuỗi × 128 token |
| Thời lượng | 1,2 triệu bước = 12 epoch, khoảng 3 ngày trên 2×RTX 4090 |
| Dropout | 0,1 (ẩn và chú ý) |

Kiểm tra chéo các con số: 1,2M bước / 12 epoch = 100k bước mỗi epoch, × 128 = 12,8 triệu chuỗi. Với bình luận ngắn khoảng 80 byte, tổng cỡ 1 GB, khớp với kích thước dữ liệu.

**Tỉ lệ che (Hình 1).** Thử 10, 15, 20, 30, 40, 50%:

- 30% tốt nhất xét trung bình.
- Riêng tác vụ thù ghét thì 50% tốt nhất.
- Bài chỉ có biểu đồ, không có bảng số.

**Một điểm không nhất quán trong bài.**

- Mục 4.1 viết "pretraining from scratch", mục 3.3 viết bộ tách token "tự xây trên toàn bộ dữ liệu". Nhưng phần Ethics viết "based on pre-training an existing pre-trained language model (i.e., XLM-R)".
- Tệp `sentencepiece.bpe.model` đã công bố cho thấy:
  - `trainer_spec.vocab_size = 250000`, đúng bằng XLM-R;
  - kiểu unigram, chuẩn hóa `nmt_nfkc` như XLM-R;
  - nhưng chỉ còn **15.000 mảnh**.
- **Suy luận của mình** (bài không nói rõ): nhiều khả năng từ vựng được tạo bằng cách **cắt bộ SentencePiece của XLM-R xuống 15k mảnh hay gặp nhất trên dữ liệu mạng xã hội**, rồi huấn luyện MLM, có thể khởi tạo từ XLM-R.
- Điều này quan trọng: **kỹ thuật cắt từ vựng cộng huấn luyện tiếp trên miền** nằm trong tầm tay của dự án nếu sau này có dữ liệu thật đủ lớn.

## 4. Tinh chỉnh: công thức trong bài so với V9

Bài dùng thư viện `simpletransformers`. Với XLM-R, thư viện này dùng `XLMRobertaForSequenceClassification`:

```
h = H[<s>]                                   vector ở vị trí đầu
z = W_out · tanh( W_d · Dropout_0.1(h) + b_d ) + b_out     W_d ∈ ℝ^{768×768}, W_out ∈ ℝ^{768×k}
(có Dropout_0.1 trước W_out)
loss = CE(softmax(z), y)
```

| Tham số | ViSoBERT (bài) | V9 `fit_phobert` (mặc định) | Nhận xét |
|---|---|---|---|
| Gộp vector | `<s>` qua dense+tanh | Trung bình có mặt nạ (mean pooling) | Không bài nào so sánh hai cách. Giữ mean, thử thêm `<s>` |
| Đầu ra | softmax k lớp | 1 logit rác + 9 sigmoid nhóm (đa nhiệm) | Đa nhiệm của V9 hợp lý hơn cho dự án |
| max_length | 128 | **96** | Xem mục 5: 96 cắt cụt tin không dấu |
| Batch | 40 | 32 | |
| lr | 2e-5, cùng một lr cho mọi lớp | 3e-5 cho thân, 1e-3 cho đầu | Đầu lr lớn là hợp lý. Thiếu lr giảm theo lớp (xem [12](12-multimodal-automl-chuyen-sau.md)) |
| Số epoch | **10, chọn epoch tốt nhất trên dev** | **2, không có dev** | Thiếu cơ chế chọn epoch là điểm yếu lớn nhất của V9 |
| Tiền xử lý | Không có | Chuyển chữ thường + tách từ bằng pyvi (bắt buộc với PhoBERT) | ViSoBERT không cần pyvi |
| Seed | Một lần chạy | 42 | Cả hai thiếu nhiều seed |

## 5. Kiểm chứng bộ tách token trên dữ liệu v2

**Cách đo.**

- Mẫu: 1.500 tin mỗi kiểu dấu (`style_diacritics` = FULL/NONE/MIXED/WRONG) và 1.500 tin có emoji, lấy từ `data/v2/dataset.csv`.
- Văn bản qua `data.normalize`: chữ thường, NFC, gộp khoảng trắng, đúng như V9 đưa vào mô hình.
- PhoBERT được tách từ bằng pyvi trước, như `neural.segment`.
- ViSoBERT dùng thẳng SentencePiece, tương đương `transformers` 4.x.
- Script nằm ở thư mục nháp của phiên, sẽ bị xóa khi dọn máy: `/tmp/claude-1020/s/993662829429/scratchpad/tools/tok_audit.py` và `spm_audit.py`. Môi trường đo: transformers 5.27.1 và 4.46.3, sentencepiece, pyvi.

| Bộ tách token | Kiểu dấu | Token/từ | p95 độ dài | % tin > 94 token | % tin > 126 token | % tin có `<unk>` |
|---|---|---|---|---|---|---|
| **ViSoBERT** (SPM 15k) | FULL | 1,13 | 95 | 5,0% | 0,4% | 5,1% |
| | NONE | 1,16 | 97 | 5,6% | 0,6% | 3,3% |
| | MIXED | 1,14 | 94 | 4,9% | 0,4% | 3,1% |
| | WRONG | 1,19 | 104 | 7,3% | 1,1% | 3,1% |
| | có emoji | 1,16 | 100 | 6,6% | 0,7% | **41,5%** |
| **PhoBERT** (BPE 64k + pyvi) | FULL | 0,95 | 78 | **1,3%** | 0,1% | 10,5% |
| | NONE | **1,38** | 115 | **11,5%** | 2,1% | 8,0% |
| | MIXED | 1,18 | 100 | 7,3% | 1,0% | 8,9% |
| | WRONG | 1,04 | 86 | 3,5% | 0,1% | 10,9% |
| | có emoji | 1,11 | 100 | 6,4% | 2,1% | **99%** |
| **XLM-R base** (SPM 250k) | FULL | 1,20 | 100 | 6,8% | 0,8% | 0% |
| | NONE | 1,43 | 119 | 13,2% | 3,7% | 0% |

("> 94 token" là ngưỡng bị cắt khi `max_length=96`, vì hai vị trí dành cho `<s>` và `</s>`.)

**Đọc bảng.**

1. **Độ dài của ViSoBERT ổn định theo kiểu dấu.** Số token mỗi từ dao động 1,13–1,19.
   - Từ vựng chứa sẵn các âm tiết không dấu. Ví dụ "quan karaoke hat toi sang" ra đúng `▁quan ▁k r aoke ▁hat ▁toi ▁sang`, mỗi âm tiết một mảnh.
   - Đây là cơ chế đứng sau kết quả "bỏ dấu ít bị ảnh hưởng" ở Bảng 8 của bài.
2. **PhoBERT thì phình 45% khi mất dấu.**
   - pyvi và từ vựng BPE của PhoBERT được học trên văn bản có dấu.
   - Tin có dấu được pyvi gộp từ ghép (`ồn_ào`, `xử_lý`) nên ngắn: 0,95 token mỗi từ.
   - Tin không dấu thì không gộp được (`on ao`, `xu ly`), và nhiều âm tiết bị cắt thành mảnh BPE.
3. **Lỗi đang có trong V9.**
   - `fit_phobert(max_length=96)` cắt cụt **11,5% tin không dấu so với 1,3% tin có dấu**.
   - Phần bị cắt là cuối tin: số điện thoại, lời kêu gọi, tên cơ sở. Mô hình bị mù có hệ thống đúng với nhóm tin khó nhất.
   - Sửa tối thiểu: `max_length=128`. Với PhoBERT, khi đó tin NONE bị cắt còn 2,1%.
   - Với ViSoBERT, tỉ lệ bị cắt gần như đều giữa các kiểu dấu ở cả hai mức (5–7% ở 96, 0,4–1,1% ở 128). Đó mới là tính chất cần có.
4. **Emoji.**
   - PhoBERT biến mọi emoji thành `<unk>`: 99% tin có emoji chứa `<unk>`.
   - ViSoBERT nhận đúng 9/13 emoji trong v2, nhưng **⚡ ⚠ 📢 💰 thành `<unk>`**. Đây đúng là nhóm emoji kiểu quảng cáo và cảnh báo.
   - Trong v2, các emoji này **không mang nhãn**: tỉ lệ rác ở tin chứa chúng là 17–24%, xấp xỉ mức chung 20%, vì v2 cố ý rải đều. Vậy trên v2 không mất gì, nhưng trên dữ liệu thật "📢 💰" nhiều khả năng là dấu hiệu quảng cáo. Cách xử lý ở [13 § 3.6](13-de-xuat-tang-van-ban-va-hop-nhat.md).
5. **Chữ hoa.**
   - SentencePiece của ViSoBERT phân biệt hoa thường, trong khi `data.normalize` chuyển hết sang chữ thường.
   - Trong v2, kiểu chữ (`style_case`) cũng được rải đều: tỉ lệ rác ở LOWER/NORMAL/UPPER lần lượt là 20,6/19,9/17,2%. Do đó mất chữ hoa không làm hại kết quả trên v2.
   - Với dữ liệu thật, nên giữ bản gốc cho nhánh thần kinh và thêm đặc trưng `upper_ratio`.

**Bẫy phiên bản (đã kiểm chứng).**

| `transformers` | Lớp tokenizer | `tokenize("quán karaoke hát tới 2h sáng")` | Token/từ trên v2 |
|---|---|---|---|
| 4.46.3 (slow hoặc fast) | `XLMRobertaTokenizer(Fast)` | `▁quán ▁karaoke ▁hát ▁tới ▁2 h ▁sáng` | 1,13 |
| 5.27.1 | `XLMRobertaTokenizer` | `▁qu án ▁k ar ao ke ▁h át ▁t ới ▁2 h ▁s áng` | **1,84** |

- **Nguyên nhân.** Repo `uitnlp/visobert` chỉ có `sentencepiece.bpe.model`, không có `tokenizer.json`. Bản 5.x tự chuyển đổi tệp này nhưng không tái tạo đúng phép tách Viterbi của SentencePiece: "▁quán" có điểm −12,96, còn "▁qu" + "án" có tổng điểm −19,49, vậy mà vẫn chọn cách sau.
- **Hậu quả.** Mô hình được tinh chỉnh trên chuỗi token khác hẳn lúc huấn luyện trước. Kết quả kém đi mà **không có lỗi nào được báo**.
- **Phòng tránh.**
  - Ghim `transformers<5` cho nhánh này, hoặc dựng tokenizer trực tiếp từ tệp SentencePiece.
  - Thêm một kiểm thử đơn vị: `tokenize("quán karaoke hát") == ["▁quán", "▁karaoke", "▁hát"]`.

## 6. Đọc lại kết quả của bài theo cơ chế

**Bài review rác (Bảng 4).**

| Mô hình | Acc | WF1 | MF1 |
|---|---|---|---|
| PhoBERT-base | 89,83 | 89,75 | 76,18 |
| PhoBERT-large | 90,12 | 90,03 | 76,88 |
| XLM-R large | 90,36 | 90,31 | 76,75 |
| TwHIN-BERT large | 90,47 | 90,42 | 77,28 |
| **ViSoBERT** | **90,99** | **90,92** | **79,06** |

- Accuracy chỉ hơn khoảng 1 điểm, còn macro-F1 hơn 2,2–2,9 điểm. Phần lợi nằm ở các lớp rác nhỏ: SPAM-1 có 54 mẫu test, SPAM-2 có 309.
- Với bộ test nhỏ như vậy, mỗi mẫu SPAM-1 đoán đúng thêm làm macro-F1 tăng khoảng 0,3–0,5 điểm. **Một khoảng chênh 2 điểm chỉ tương đương vài mẫu ở lớp nhỏ nhất.**

**Bỏ dấu (Bảng 8).** Cả tập huấn luyện và tập kiểm tra đều bị bỏ dấu. Bảng dưới là số điểm macro-F1 bị mất:

| Bỏ dấu | Mô hình | Cảm xúc | Thù ghét | Tích cực/tiêu cực | **Review rác** |
|---|---|---|---|---|---|
| 100% | PhoBERT-large | −18,6 | −9,7 | −13,9 | **−5,0** |
| 100% | TwHIN-BERT large | −17,6 | −13,0 | −10,2 | −2,7 |
| 100% | ViSoBERT | −7,4 | −3,9 | −4,8 | **−2,9** |
| 50% | PhoBERT-large | −8,5 | −5,7 | −9,8 | −3,8 |
| 50% | ViSoBERT | −5,3 | −3,5 | −3,0 | −1,8 |
| 25% | PhoBERT-large | −4,7 | −3,2 | −2,9 | −1,4 |
| 25% | ViSoBERT | −4,6 | −2,2 | −2,3 | −0,9 |

> **Đính chính.** Bản đầu của file 01 ghi nhầm hàng TwHIN-BERT thành PhoBERT-large ở mức bỏ dấu 100%. Số đúng của PhoBERT-large là −18,6 / −9,7 / −13,9 / −5,0. File 01 đã được sửa.

- **Rác so với ngữ nghĩa.** Bài review rác bị ảnh hưởng ít hơn các bài nặng về ngữ nghĩa (cảm xúc, thù ghét). Rác có nhiều dấu hiệu bề mặt như độ dài, ký tự lặp, gõ bừa, và các dấu hiệu này vẫn còn khi mất dấu.
- **Áp vào dự án.** Đầu ra 9 nhóm vi phạm là bài toán ngữ nghĩa, giống cảm xúc và thù ghét. **Lợi ích chống mất dấu của ViSoBERT sẽ thể hiện ở đầu nhóm rõ hơn ở đầu rác.**
- **Mức trung gian.** Ở mức bỏ dấu 25% hay 50%, khoảng cách giữa hai mô hình hẹp lại. Với dữ liệu v2 (25% NONE, 10% MIXED, 5% WRONG), lợi thế kỳ vọng nằm giữa các hàng này.

**Emoji, teencode, đặc trưng cố định (Bảng 5, 7, 9; cột review rác, macro-F1).**

| Thí nghiệm | PhoBERT-large | ViSoBERT | Kết luận cho V9 |
|---|---|---|---|
| Đổi emoji thành chữ | +0,14 | −0,81 | Với mô hình đã biết emoji thì giữ nguyên |
| Xóa emoji | +0,10 | −1,11 | Không xóa |
| Chuẩn hóa teencode | −0,76 | −0,29 | **Không chuẩn hóa.** Kẻ gửi rác kéo dài ký tự ("thêmmmm"), chuẩn hóa xóa mất dấu hiệu đó |
| Embedding cố định → BiLSTM (dev) | 68,95 (mất 7,9) | 75,71 (mất 3,4) | Tinh chỉnh toàn bộ, không chỉ dùng embedding |
| Embedding cố định → BiGRU (dev) | 62,54 | 76,57 | ViSoBERT hội tụ sau 1–3 epoch, PhoBERT cần 8–10 |

(Mức "mất" ở hai hàng embedding cố định là so với tinh chỉnh toàn bộ ở Bảng 4. Bảng 9 đo trên dev, Bảng 4 đo trên test, nên đây là so sánh gần đúng.)

## 7. Độ tin cậy của bằng chứng

| Điểm | Đánh giá |
|---|---|
| So sánh mô hình | Cùng siêu tham số, không tiền xử lý, có paired t-test (p < 0,01) cho 3 tác vụ. **Tốt.** |
| Phương sai | Mỗi cấu hình chạy một lần, không báo độ lệch giữa các seed. **Yếu.** |
| So base với large | ViSoBERT (base) thắng PhoBERT-large. Bản thân bài cũng thừa nhận so sánh base với large là không cân xứng. |
| Bỏ dấu | Bỏ dấu cả train lẫn test, **không đo** trường hợp train có dấu và test không dấu. |
| Mô tả bộ tách token | Không khớp hoàn toàn với tệp đã công bố (mục 3). |
| Giấy phép | **Chỉ cho nghiên cứu.** Muốn dùng trong sản phẩm phải xin tác giả, hoặc thay bằng PhoBERT-v2 / XLM-R. |

## 8. Áp dụng cho dự án

Thiết kế đầy đủ ở [13-de-xuat-tang-van-ban-va-hop-nhat.md](13-de-xuat-tang-van-ban-va-hop-nhat.md). Tóm tắt:

| # | Việc | Lý do | Chi phí |
|---|---|---|---|
| V1 | Thêm backend `visobert` vào `neural.py`: không dùng pyvi, `max_length=128`, mặc định không chuyển chữ thường | Mục 5 | Thấp |
| V2 | Ghim `transformers<5` và thêm kiểm thử tokenizer | Mục 5, bẫy phiên bản | Rất thấp |
| V3 | Sửa `fit_phobert` lên `max_length=128` | Đang cắt 11,5% tin không dấu | Rất thấp |
| V4 | Chọn epoch bằng dev theo thời gian (10% cuối cửa sổ huấn luyện), tối đa 4–5 epoch | Bài chọn epoch tốt nhất trong 10. V9 chạy cố định 2 epoch | Thấp |
| V5 | Tăng cường dữ liệu bằng bỏ dấu ngẫu nhiên 25/50/100% | Bảng 8: mức mất phụ thuộc tỉ lệ bỏ dấu | Thấp |
| V6 | Giữ bản văn bản gốc (NFC, gộp khoảng trắng) cho nhánh thần kinh, thêm `upper_ratio` | SentencePiece phân biệt hoa thường | Trung bình (sửa `data.parse_row`) |
| V7 | Xử lý emoji ngoài từ vựng: thêm token mới hoặc đổi sang từ giữ chỗ | ⚡ ⚠ 📢 💰 thành `<unk>` | Thấp |
| V8 | Về sau: cắt từ vựng và huấn luyện MLM tiếp trên tin báo thật (DAPT) | Mục 3 | Cao. Chỉ làm khi có ≥ vài trăm MB tin thật |
