# 12 · Multimodal AutoML chuyên sâu: Text-Net, ba kiểu hợp nhất, stack ensemble, và V9 đứng ở đâu

Bản phân tích sâu của [03-multimodal-automl-stacking.md](03-multimodal-automl-stacking.md). File này:

- mô tả từng tầng của các mạng trong bài, theo phụ lục A–B;
- viết lại các thuật toán (giảm lr theo lớp, trung bình checkpoint, bagging k-fold, chọn ensemble) dưới dạng giả mã;
- đọc kỹ ba bộ dữ liệu gần dự án nhất trong benchmark;
- đặt V9 vào phân loại kiến trúc của bài để tìm khoảng trống.

| | |
|---|---|
| Bài | Shi, Mueller, Erickson, Li, Smola, *Benchmarking Multimodal AutoML for Tabular Data with Text Fields*, NeurIPS 2021 Datasets & Benchmarks, [arXiv 2111.02705](https://arxiv.org/abs/2111.02705) |
| Đã đọc | Toàn văn, phụ lục A (A.1–A.4), B (B.1–B.6), Bảng 3 và S1 |
| Mã | [awslabs/autogluon](https://github.com/awslabs/autogluon), [automl_multimodal_benchmark](https://github.com/sxjscience/automl_multimodal_benchmark) |

## 0. Năm điều quan trọng nhất cho dự án

1. **V9 đã là một "Stack-Ensemble" nhưng chỉ có một mô hình nền văn bản** (TF-IDF + LR). Thiết kế thắng của bài có:
   - mô hình nền gồm Transformer tinh chỉnh **cùng** nhiều mô hình bảng;
   - một tầng stacker nhận dự đoán ngoài mẫu cộng đặc trưng gốc;
   - chọn ensemble ở cuối.

   Việc cần làm là **thêm mô hình nền**, không thay đổi bộ khung.
2. **Không đưa embedding vào cây.**
   - Trên jigsaw (bình luận độc hại, gần dự án nhất), cây đọc embedding Transformer chỉ đạt AUC **0,586–0,587**, **đúng bằng cây bỏ qua văn bản** (0,587). Tức là cây không dùng được chút nào.
   - Cùng bộ dữ liệu, đưa **dự đoán** của Transformer vào stack thì đạt 0,967.
3. **Giảm lr theo lớp** (τ = 0,8) là mẹo tinh chỉnh có tác dụng lớn nhất. Trên "fake" (tin tuyển dụng lừa đảo, gần rác nhất), nó kéo ELECTRA từ AUC 0,824 lên 0,963. Trung bình checkpoint chỉ thêm rất ít.
4. **N-gram vẫn mạnh với dạng rác dựa trên chữ.**
   - Trên fake, stack N-gram đạt 0,968, ngang hoặc hơn mọi phương án Transformer.
   - Trên jigsaw, N-gram (0,915) thua xa Transformer (0,965).
   - Dự án có cả hai dạng: ADVERTISING, FLOOD, NONSENSE giống fake; HARASSMENT, PRANK và 9 nhóm giống jigsaw. Vì vậy **giữ TF-IDF và thêm Transformer**, không thay thế.
5. **Bài chia ngẫu nhiên (i.i.d.), dự án chia theo thời gian.**
   - V9 dùng 4 lát thời gian mở rộng thay cho bagging 5-fold. Đó là phiên bản đúng cho dữ liệu dòng chảy.
   - Nhưng nó tạo ra một **lệch độ mạnh**: stacker học trên điểm của mô hình văn bản huấn luyện trên 30–66k tin, rồi dùng điểm của mô hình huấn luyện trên 84k tin. Với Transformer, lệch này lớn hơn TF-IDF nhiều (mục 8.3).

---

## 1. Benchmark và ba bộ dữ liệu gần dự án nhất

18 bộ dữ liệu thật, mỗi bộ có ≥ 1 cột văn bản cùng cột số và cột phân loại. Gồm phân loại nhị phân (đo AUC), đa lớp (accuracy) và hồi quy (R²).

| Bộ | Train | Cột văn bản / phân loại / số | Nhiệm vụ | Vì sao gần dự án |
|---|---|---|---|---|
| **jigsaw** | 100.000 | 1 / 2 / 27 | Bình luận độc hại (AUC) | Văn bản mạng xã hội ngắn, nhãn ngữ nghĩa, chủ quan |
| **fake** | 12.725 | 3 / 2 / 0 | Tin tuyển dụng lừa đảo (AUC) | Rác và lừa đảo có dấu hiệu từ vựng |
| **prod** | 5.091 | 1 / 1 / 0 | Cảm xúc review sản phẩm (accuracy) | Biến phân loại mang nhiều tín hiệu |

## 2. Cách bài thiết kế thí nghiệm: ba tầng quyết định nối tiếp

```
Tầng 1: mạng chỉ đọc văn bản (Text-Net)   RoBERTa hay ELECTRA? thêm mẹo nào?   → ELECTRA + giảm lr theo lớp + trung bình 3 checkpoint
            │ giữ phương án tốt nhất
Tầng 2: mở rộng sang dữ liệu bảng          All-Text / Fuse-Early / Fuse-Late?    → Fuse-Late
            │ giữ phương án tốt nhất
Tầng 3: kết hợp với mô hình bảng           embedding vào cây / trung bình / stack? → Stack-Ensemble
```

Cách chọn tham lam theo tầng này rẻ, nhưng không thử mọi tổ hợp. Ví dụ, không thử stack với Text-Net thay vì Multimodal-Net.

## 3. Text-Net: từng tầng và mẹo tinh chỉnh

### 3.1 Đưa nhiều cột văn bản vào một Transformer (Hình S1)

```
[CLS] x¹₁ x¹₂ … [SEP] x²₁ x²₂ … [SEP] x³₁ … [SEP]
seg:  0   0   0  …   0    1   1  …   1    0  …   0       ← segment ID xen kẽ 0/1 giữa các cột
pos:  0   1   2  …                                        ← vị trí đánh số trên toàn chuỗi đã nối
```

- **Cắt bớt khi vượt 512 token:** lặp lại việc *bỏ 1 token khỏi cột đang dài nhất* cho tới khi vừa. Cột ngắn được giữ nguyên, cột dài bị cắt đều.
- **Đầu ra:** vector ở [CLS] → **2 tầng dense** → logit hoặc giá trị hồi quy.
- **Với dự án:** một tin báo chỉ có một cột văn bản. Kỹ thuật này hữu ích khi ghép *(tin, ngữ cảnh)* thành cặp cho cross-encoder ([11 § 6.2](11-vispamreviews-v2-chuyen-sau.md)).

### 3.2 Thân mô hình

| | RoBERTa-base | ELECTRA-base (discriminator) |
|---|---|---|
| Huấn luyện trước | MLM: đoán token bị che (15% vị trí) | Phát hiện token bị thay: phân loại *mọi* token là thật hay bị thay |
| Tín hiệu học | Chỉ ở vị trí bị che | Ở **mọi** vị trí, hiệu quả hơn trên mỗi bước |
| Trung bình 18 bộ (Bảng 3) | 0,572 | **0,605** |

Với tiếng Việt, không có ELECTRA nào nổi trội. vELECTRA thua PhoBERT và ViSoBERT ở Bảng 4 của [ViSoBERT](10-visobert-chuyen-sau.md). Bài học chuyển được sang dự án là **các mẹo tinh chỉnh**, không phải việc chọn ELECTRA.

### 3.3 Giảm lr theo lớp (layer-wise learning-rate decay)

```
lr(lớp ℓ) = lr_max · τ^(L − ℓ)        L = 12 lớp, ℓ = 12 là lớp trên cùng; lớp embedding có số mũ L
đầu phân loại: lr_max (hoặc lớn hơn)
```

Lớp gần đầu vào giữ tri thức chung từ huấn luyện trước, nên chỉ được sửa ít. Lớp gần đầu ra được sửa nhiều. Ví dụ với lr_max = 5e-5:

| Lớp | Hệ số τ = 0,8 | lr | Hệ số τ = 0,9 | lr |
|---|---|---|---|---|
| 12 (trên cùng) | 1 | 5,0e-5 | 1 | 5,0e-5 |
| 9 | 0,512 | 2,6e-5 | 0,729 | 3,6e-5 |
| 6 | 0,262 | 1,3e-5 | 0,531 | 2,7e-5 |
| 3 | 0,134 | 6,7e-6 | 0,387 | 1,9e-5 |
| 1 | 0,086 | 4,3e-6 | 0,314 | 1,6e-5 |
| embedding | 0,069 | 3,4e-6 | 0,282 | 1,4e-5 |

**Kết quả (Bảng 3).**

- Trung bình 18 bộ: 0,605 → **0,632**.
- **fake: 0,824 → 0,963.** ELECTRA không có giảm lr theo lớp gần như hỏng trên fake (tỉ lệ dương thấp, 12,7k mẫu), còn có giảm thì ổn định.
- jigsaw: 0,965 → 0,963, không đổi.

> **Cơ chế:** với dữ liệu nhỏ và lệch lớp, gradient lớn ở đầu huấn luyện phá hỏng các lớp dưới, hiện tượng "catastrophic forgetting". Giảm lr theo lớp giới hạn mức phá hỏng đó. Dữ liệu của dự án có lớp nhỏ (PRANK, HARASSMENT khoảng 3% mỗi lớp), và `fit_phobert` hiện dùng **một lr chung 3e-5 cho mọi lớp**.

### 3.4 Trung bình 3 checkpoint tốt nhất

```
trong lúc huấn luyện: sau mỗi lần đánh giá trên dev, giữ (điểm, state_dict) của 3 lần tốt nhất
kết thúc: θ_final = (θ₁ + θ₂ + θ₃) / 3          (trung bình từng tensor)
```

- Trung bình 18 bộ: 0,632 → 0,635, tức +0,003. Nhỏ, nhưng gần như không tốn gì.
- Chỉ đúng khi ba checkpoint thuộc **cùng một lượt chạy** (cùng "thung lũng" của hàm mất mát).

### 3.5 Tối ưu (B.3)

| | |
|---|---|
| Tối ưu | AdamW, weight decay 1e-4 |
| Lịch lr | Tam giác xiên (slanted triangular): tăng tuyến tính từ 0 tới 5e-5 trong 10% số bước đầu, rồi giảm tuyến tính về 0 |
| Batch | 128 |
| Epoch | 10, dừng sớm theo dev |
| Chọn siêu tham số | Grid search trên **một** bộ nhỏ, rồi dùng cho cả 18 bộ |

## 4. Ba kiểu hợp nhất văn bản với dữ liệu bảng (Hình S2, B.2)

**Khối MLP cơ bản**, dùng khắp nơi: `Linear(in → bottleneck) → LayerNorm → LeakyReLU(0,1) → Linear(→ out)`.

```
(a) All-Text      số và phân loại → chuỗi (số làm tròn 3 chữ số có nghĩa) → nối như cột văn bản → Transformer
(b) Fuse-Early    phân loại: Embedding(32) → MLP(64) → ℝ^d      (mỗi cột một bảng embedding)
                  số: nối tất cả → MLP → ℝ^d
                  [token văn bản ; vector phân loại ; vector số] → Transformer 6 lớp (64 đơn vị, 4 head, FFN 256, GeLU)
(c) Fuse-Late     văn bản → Transformer → h_text ∈ ℝ^d (vị trí [CLS])
                  phân loại: mỗi cột Embedding(32) → MLP(64); nối → MLP(128) → h_cat ∈ ℝ^d
                  số: nối → MLP(128) → h_num ∈ ℝ^d
                  [h_text ; h_cat ; h_num] ∈ ℝ^{3d} → 2 tầng dense → đầu ra
```

(d = 768 với bản base.) Tham số: All-Text 109,0M, Fuse-Late 109,1M, Fuse-Early 109,3M, gần như bằng nhau.

| Kiểu | Trung bình 18 bộ | jigsaw | fake | prod |
|---|---|---|---|---|
| Text-Net (chỉ văn bản) | 0,635 | 0,965 | 0,961 | 0,729 |
| All-Text | 0,662 | 0,967 | 0,967 | 0,907 |
| Fuse-Early | 0,658 | 0,967 | 0,960 | 0,913 |
| **Fuse-Late** | **0,664** | 0,966 | 0,961 | 0,907 |

**Đọc bảng.**

- Khác biệt giữa ba kiểu hợp nhất < 0,6 điểm trung bình. **Cách hợp nhất trong mạng ít quan trọng.**
- Thêm dữ liệu bảng chỉ quan trọng khi dữ liệu bảng có tín hiệu: prod 0,729 → 0,907, còn jigsaw và fake gần như không đổi.
- Kết luận của bài, "Fuse-Late kiểu cũ không thua cross-attention kiểu mới", có nghĩa thực tế là: **không cần mạng đa phương thức phức tạp**.

## 5. Kết hợp với mô hình bảng (Hình S3, A.3–A.4, B.4)

### 5.1 Ba họ phương án

| Phương án | Cách làm | Trung bình | jigsaw | fake |
|---|---|---|---|---|
| Pre-Embedding | Embedding của Transformer *chưa tinh chỉnh* → thay cột văn bản bằng 768 cột số → mô hình bảng | 0,593 | **0,586** | 0,926 |
| Text-Embedding | Như trên, nhưng Transformer đã tinh chỉnh trên nhãn (chỉ đọc văn bản) | 0,638 | **0,587** | 0,962 |
| Multimodal-Embedding | Như trên, Transformer là Fuse-Late | 0,644 | **0,587** | 0,967 |
| Weighted-Ensemble | Trung bình có trọng số các **dự đoán**, trọng số chọn bằng ensemble selection | 0,676 | 0,957 | 0,923 |
| **Stack-Ensemble** | Stacker học trên [dự đoán ngoài mẫu của mọi mô hình nền ; đặc trưng bảng gốc] | **0,684** (MRR 0,69) | **0,967** | 0,964 |
| *Mốc*: AG-Stack (bỏ văn bản) | Chỉ mô hình bảng | 0,407 | 0,587 | 0,697 |
| *Mốc*: AG-Stack + N-Gram | N-gram của văn bản làm đặc trưng cho mô hình bảng | 0,663 | 0,915 | **0,968** |

### 5.2 Vì sao embedding thất bại trong cây (jigsaw)

- Trên jigsaw, cả ba phương án embedding cho đúng AUC của mô hình **không có văn bản** (0,587). Tức là cây không tách được gì từ 768 chiều.
- Cách giải thích phù hợp với Grinsztajn, Oyallon, Varoquaux (*Why do tree-based models still outperform deep learning on tabular data?*, NeurIPS 2022, [arXiv 2207.08815](https://arxiv.org/abs/2207.08815)):
  - Cây chỉ tách được **theo từng trục**.
  - Một embedding lưu thông tin **phân tán theo các hướng xiên**. Các chiều của nó là một phép xoay tùy ý của những hướng có nghĩa.
  - Grinsztajn và cộng sự cho thấy chỉ cần xoay ngẫu nhiên các đặc trưng là thứ hạng cây và mạng nơ-ron **đảo ngược**.
- Muốn cây dùng được thông tin văn bản, phải **chiếu nó về một trục có nghĩa trước**. Đầu ra dự đoán (logit) là phép chiếu tốt nhất. Độ giống cosine ([11 § 6.1](11-vispamreviews-v2-chuyen-sau.md)) là một phép chiếu khác.

### 5.3 Stack-Ensemble: thuật toán đầy đủ

```
Tầng 1, mô hình nền M = {Multimodal-Net, MLP, LightGBM, LightGBM (siêu tham số khác), ExtraTrees, CatBoost}
  với mỗi m trong M:
     chia train thành 5 phần (phân tầng theo nhãn)
     với phần k: huấn luyện m trên 4 phần còn lại, dự đoán phần k  → OOF_m (ngoài mẫu cho mọi hàng train)
     dự đoán test = trung bình 5 mô hình con
Tầng 2, stacker S = {MLP, LightGBM, LightGBM', ExtraTrees, CatBoost}   (KHÔNG dùng Transformer làm stacker)
  đầu vào: [OOF_m với mọi m] ⊕ đặc trưng bảng gốc
  mỗi stacker cũng được bagging 5-fold
Tầng 3, ensemble selection (Caruana và cộng sự 2004) trên các stacker:
  E ← rỗng
  lặp T lần:
     chọn s* = argmax_s điểm_dev( trung bình dự đoán của E ∪ {s} )   (cho phép chọn lại)
     E ← E ∪ {s*}
  trọng số w_s = (số lần s được chọn) / T
```

Bài nhấn mạnh hai chi tiết:

- **Chống quá khớp bằng bagging.** Stacker chỉ thấy dự đoán ngoài mẫu. Nếu học trên dự đoán trong mẫu, stacker sẽ tin mô hình nền quá mức.
- **Ensemble selection** được ưa hơn hồi quy trọng số vì rẻ, ít quá khớp và cho trọng số thưa.

### 5.4 Vì sao stack thắng trung bình có trọng số

- Trung bình có trọng số chỉ tạo được `w₁·p_text + w₂·p_tab`, không biểu diễn được tương tác.
- Stacker dạng cây học được quy tắc như "tin text nói là rác, **trừ khi** người gửi chưa từng gửi và văn bản dài". Đó chính là tương tác giữa các phương thức.
- Trên jigsaw và fake, trung bình có trọng số còn **thua** Text-Net đơn lẻ (0,957 so với 0,965; 0,923 so với 0,961). Mô hình bảng yếu kéo điểm xuống, còn stacker biết bỏ qua chúng.

### 5.5 Mức độ quan trọng theo hoán vị (permutation importance)

- Cách làm: xáo trộn **cả một cột gốc** giữa các hàng trên tập test, đo mức giảm chính xác. Một cột văn bản được xáo trộn nguyên cột, nên điểm không phụ thuộc cách tạo đặc trưng.
- Kết luận của bài: khi văn bản được mô hình hóa mạnh hơn, mô hình dựa vào văn bản nhiều hơn. Ngược lại, mạng nơ-ron dựa vào cột bảng ít hơn cây.
- Với dự án, công cụ này dùng để **chẩn đoán holdout** (mục 8.2).

## 6. Độ tin cậy của bằng chứng

| Điểm | Đánh giá |
|---|---|
| Độ rộng | 18 bộ dữ liệu thật, đa dạng; kiểm chứng thêm trên 5 cuộc thi (hạng 1–2). **Tốt.** |
| Phương sai | Mỗi phương án chạy một lần, không có seed lặp. Tác giả chọn "nhiều bộ dữ liệu thay vì nhiều seed" |
| Khoảng cách stack và trung bình có trọng số | Trung bình chỉ +0,008, nhưng MRR 0,69 so với 0,25: stack **thường xuyên** đứng đầu, không phải thắng lớn |
| Siêu tham số | Gần như không tinh chỉnh, mặc định của AutoGluon |
| Cách chia | Ngẫu nhiên, i.i.d. **Không có dữ liệu theo thời gian**, không có lệch phân phối |
| Chỉ số | AUC cho nhị phân. Không có chỉ số ở ngưỡng vận hành (FPR ≤ 1%) |

## 7. V9 đặt cạnh kiến trúc thắng

```
            BÀI BÁO (Stack-Ensemble)                              V9 hiện tại
Tầng 1  ┌───────────────────────────────┐                ┌─────────────────────────────────────────┐
mô hình │ Multimodal-Net (ELECTRA)      │                │ TF-IDF ký tự 3–5 + từ 1–2 → LR          │
nền     │ MLP, LightGBM×2, ExtraTrees,  │                │   margin rác, 9 xác suất nhóm, max nhóm │
(OOF)   │ CatBoost                      │                │ (không có Transformer, không có mô hình │
        │ bagging 5-fold ngẫu nhiên     │                │  bảng riêng)                            │
        └──────────────┬────────────────┘                │ 4 lát thời gian mở rộng (30k→84k)       │
                       │                                 └──────────────────┬──────────────────────┘
Tầng 2  ┌──────────────▼────────────────┐                ┌──────────────────▼──────────────────────┐
stacker │ 5 stacker trên [OOF ⊕ bảng]   │                │ 1 LightGBM (160 cây, 15 lá) trên        │
        │ bagging 5-fold                │                │ [11 đầu ra TF-IDF ⊕ 3 thống kê chữ      │
        └──────────────┬────────────────┘                │  ⊕ 2 giờ ⊕ 25 hành vi] = 41 cột         │
                       │                                 └──────────────────┬──────────────────────┘
Tầng 3  ┌──────────────▼────────────────┐                ┌──────────────────▼──────────────────────┐
        │ ensemble selection (Caruana)  │                │ Platt trên cửa sổ hiệu chỉnh            │
        └───────────────────────────────┘                │ ngưỡng FPR 1% trên cửa sổ kiểm định     │
                                                         └─────────────────────────────────────────┘
```

**Những gì V9 đã làm đúng theo bài:**

- Đưa **dự đoán**, không đưa embedding, vào cây. Ghi chú trong `neural.py` về SetFit với thân cố định thua TF-IDF là cùng hiện tượng.
- Stacker nhận cả dự đoán văn bản **và** đặc trưng bảng gốc.
- Dự đoán văn bản cho các hàng của stacker đều **ngoài mẫu** (`prepare_training` chỉ dùng mô hình huấn luyện trên quá khứ).
- Stacker nhẹ, không dùng mạng nơ-ron làm stacker.

## 8. Khoảng trống của V9

### 8.1 Chỉ một mô hình nền văn bản

- Giao diện `text_backend` trong `training.train` cho phép **thay** TF-IDF bằng SetFit hoặc PhoBERT, nhưng không cho **cùng lúc**.
- Bài cho thấy cách thắng là cộng dồn các mô hình nền có điểm mạnh khác nhau. TF-IDF giỏi dấu hiệu chữ, như bộ fake. Transformer giỏi ngữ nghĩa, như jigsaw.
- Cách sửa ở [13 § 3.1](13-de-xuat-tang-van-ban-va-hop-nhat.md).

### 8.2 Chưa có chẩn đoán vì sao stack tệ trên holdout

`artifacts/holdout/holdout.json`, 1.000 tin viết tay, 815 tin hợp lệ:

| Backend | Chỉ văn bản: AP | Chỉ văn bản: recall / FPR | Stack: FPR |
|---|---|---|---|
| tfidf-120k | 0,681 | 63,2% / 8,0% | **23,9%** |
| tfidf-20k | 0,734 | 42,7% / 2,0% | **20,0%** |
| lai-bkai-20k (TF-IDF + embedding bkai) | **0,829** | **70,8% / 3,9%** | **29,0%** |

- **Mô hình văn bản có ngữ nghĩa tốt hơn rõ trên tin viết tay.** AP tăng 0,10–0,15 so với TF-IDF thuần. Đây là bằng chứng nội bộ đầu tiên ủng hộ việc thêm Transformer.
- **Stack làm FPR tệ hơn hẳn chỉ văn bản**, và tệ nhất đúng ở backend có mô hình văn bản tốt nhất. Tức là stacker dựa vào các đặc trưng hành vi và thống kê chữ mà phân phối trên holdout khác v2. Đó là dấu hiệu của **lối tắt học từ bộ sinh dữ liệu** ([07](07-tesseract-temporal-bias.md)).
- Việc cần làm trước mọi thay đổi kiến trúc: **permutation importance theo từng họ đặc trưng trên holdout**, tính bằng mức tăng FPR ở ngưỡng đã chọn khi xáo trộn họ đó.
- `training.ABLATIONS` hiện chỉ huấn luyện lại không có họ đặc trưng trên phần test nội bộ. Nó không đo holdout và không đo khi xáo trộn.

### 8.3 Lệch độ mạnh giữa lúc huấn luyện stacker và lúc dùng

Với `boundaries` mặc định (25/40/55/70/80/90%) trên 120k tin:

| Hàng stacker học | Điểm văn bản đến từ mô hình huấn luyện trên |
|---|---|
| 30k–48k | 30k tin |
| 48k–66k | 48k tin |
| 66k–84k | 66k tin |
| *Hiệu chỉnh, kiểm định, test, vận hành* | **84k tin** |

- Stacker học "logit văn bản = 2 nghĩa là gì" từ các mô hình yếu hơn mô hình được dùng thật.
- Với TF-IDF + LR, độ lớn logit khá ổn định theo cỡ dữ liệu, nên lệch nhỏ.
- Với Transformer tinh chỉnh, độ lớn logit và độ sắc tăng mạnh theo dữ liệu và số bước. Lệch sẽ lớn hơn.
- **Cách giảm:**
  - báo AP từng lát của mô hình văn bản trong `report["folds"]` để thấy lệch;
  - nếu lệch lớn, chuẩn hóa logit trong từng lát (trừ trung vị, chia độ trải của lát) trước khi đưa vào cây;
  - hoặc bỏ lát đầu khỏi dữ liệu của stacker.

  Platt trên cửa sổ hiệu chỉnh, vốn được chấm bằng mô hình 84k, sửa được độ lệch **tổng thể** nhưng không sửa được việc cây đã học sai điểm cắt.

### 8.4 Một stacker, không chọn ensemble

- Đây là khoảng trống nhỏ. Bài cho thấy stack vượt trung bình có trọng số chủ yếu ở mức thứ hạng, không ở mức chênh lớn.
- **Để sau cùng.** Thêm một stacker LR (tuyến tính, ít quá khớp) và dùng ensemble selection trên cửa sổ hiệu chỉnh chỉ khi các bước trên đã xong.

### 8.5 Siêu tham số LightGBM cố định

- 160 cây, 15 lá, độ sâu 5, lr 0,05. Bài cũng dùng mặc định nên đây không phải ưu tiên.
- Khi có Transformer, đầu vào của cây tăng từ 41 lên khoảng 60 cột. Nên kiểm tra lại số cây bằng dừng sớm trên cửa sổ hiệu chỉnh.

## 9. Áp dụng: những gì lấy từ bài

| # | Việc | Cơ sở | Ưu tiên |
|---|---|---|---|
| A1 | Cho phép **nhiều** backend văn bản cùng lúc. Mỗi backend thêm cột có tiền tố riêng | § 5.3, § 8.1 | Cao |
| A2 | Giảm lr theo lớp τ ∈ {0,8; 0,9} và trung bình 3 checkpoint trong `fit_phobert` / `fit_visobert` | § 3.3–3.4 | Cao |
| A3 | Chọn epoch và checkpoint bằng **dev theo thời gian** (10% cuối của mỗi cửa sổ huấn luyện) | § 3.5 | Cao |
| A4 | Permutation importance theo họ đặc trưng trên **holdout** | § 5.5, § 8.2 | **Cao nhất, làm trước** |
| A5 | Báo AP từng lát của mô hình văn bản, chuẩn hóa logit theo lát nếu cần | § 8.3 | Trung bình |
| A6 | Thêm stacker thứ hai và ensemble selection | § 5.3, § 8.4 | Thấp |
| — | **Không** làm: đưa embedding vào cây; Fuse-Early/All-Text; dùng Transformer làm stacker | § 4, § 5.2 | |
