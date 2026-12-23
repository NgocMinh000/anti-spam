# 13 · Đề xuất cải tiến tầng văn bản và tầng hợp nhất của V9

Tổng hợp từ ba bài phân tích sâu:

- [10 · ViSoBERT](10-visobert-chuyen-sau.md): biểu diễn văn bản, bộ tách token;
- [11 · ViSpamReviews v2](11-vispamreviews-v2-chuyen-sau.md): ghép ngữ cảnh, loại rác;
- [12 · Multimodal AutoML](12-multimodal-automl-chuyen-sau.md): stack ensemble, mẹo tinh chỉnh.

Phạm vi là khối **[C] mô hình nền văn bản** và **[D] stacker** trong sơ đồ V10 ở [00-tong-hop.md](00-tong-hop.md). Các phần khác thuộc file riêng, không nhắc lại ở đây: ngưỡng ([05](05-neyman-pearson-umbrella.md)), dữ liệu ([06](06-synthetic-llm-data.md), [07](07-tesseract-temporal-bias.md)) và bộ phát hiện đợt ([04](04-synchrotrap-coordinated.md)).

## 0. Tóm tắt đề xuất

1. **Giữ bộ khung V9.** Mô hình nền văn bản cho dự đoán ngoài mẫu theo lát thời gian, LightGBM làm stacker, Platt hiệu chỉnh. Bộ khung này trùng với thiết kế thắng trong benchmark 18 bộ dữ liệu ([12 § 7](12-multimodal-automl-chuyen-sau.md)).
2. **Chạy song song hai mô hình nền văn bản** thay vì chọn một:
   - **B1 · TF-IDF + LR**, giữ nguyên, thêm đầu loại rác;
   - **B2 · Transformer tinh chỉnh đa nhiệm**: ViSoBERT cho nghiên cứu, PhoBERT-v2 hoặc XLM-R cho sản phẩm.
3. **Thêm 4 đặc trưng ngữ cảnh ngữ nghĩa (B3)**, lấy từ bộ mã hóa câu **không dùng nhãn**, đưa vào cây dưới dạng số vô hướng.
4. **Sửa ngay các lỗi kỹ thuật** đã kiểm chứng:
   - `max_length=96` cắt cụt tin không dấu gấp 9 lần tin có dấu;
   - `transformers` 5.x làm hỏng bộ tách của ViSoBERT;
   - `fit_phobert` không có dev để chọn epoch;
   - một lr chung cho mọi lớp.
5. **Làm chẩn đoán holdout trước khi thêm gì** (permutation importance theo họ đặc trưng).
   - Trên holdout, stack làm FPR tăng từ 2–8% (chỉ văn bản) lên 20–29%.
   - Mô hình văn bản lai (TF-IDF + bkai) có AP cao nhất (0,829), nhưng stack của nó cũng có FPR cao nhất (29%).
   - Thêm mô hình nền tốt hơn sẽ vô ích nếu stacker vẫn tin vào đặc trưng sai.

## 1. Chẩn đoán: V9 so với bằng chứng

| Thành phần V9 | Hiện trạng | Bằng chứng | Vấn đề | Mục sửa |
|---|---|---|---|---|
| Chuẩn hóa `data.normalize` | Chữ thường, NFC, giữ dấu và emoji | 10 § 6: không tiền xử lý là tốt nhất | Mất chữ hoa cho nhánh thần kinh (hại nhẹ, chỉ với dữ liệu thật) | § 2.1 |
| B1 TF-IDF + LR | Ký tự 3–5 + từ 1–2, margin rác và 9 nhóm | 12 § 5.1: N-gram mạnh với rác dạng chữ (fake 0,968) | Không có đầu loại rác | § 2.2 |
| Backend thần kinh | Chọn **một** trong tfidf/setfit/phobert | 12 § 5.3: stack nhiều mô hình nền thắng | Không cộng dồn được | § 3.1 |
| `fit_phobert` | 2 epoch, lr 3e-5 chung, max_len 96, không dev | 10 § 4, 12 § 3.3–3.5 | Không chọn epoch, không giảm lr theo lớp, cắt cụt tin không dấu | § 2.3, § 3.2 |
| Bộ tách token | pyvi + BPE PhoBERT | 10 § 5: PhoBERT phình 45% khi mất dấu | ViSoBERT ổn định, nhưng hỏng với transformers 5.x | § 3.4 |
| Gần trùng | Trigram Jaccard, khóa khuôn mẫu, chỉ về chữ | 11 § 6.1 | FLOOD diễn đạt lại sẽ lọt | § 2.4 |
| Stacker | LightGBM 41 cột, cố định 160 cây | 12 § 8 | Lệch độ mạnh giữa các lát. Chưa chẩn đoán holdout | § 2.6, § 3.5 |

## 2. Kiến trúc đề xuất

```
                         tin báo (text gốc, timestamp, GPS, userid)
                                         │
             ┌───────────────────────────┼─────────────────────────────────────┐
             │ view_norm = normalize()   │ view_raw = NFC + gộp khoảng trắng   │
             │ (chữ thường, như V9)      │ (giữ hoa, emoji, dấu như người gõ)  │
             ▼                           ▼                                     │
 ┌───────────────────────┐   ┌───────────────────────────────────────────┐    │
 │ B1 TF-IDF             │   │ B2 Transformer đa nhiệm                   │    │
 │ char 3–5 (120k)       │   │ SentencePiece/BPE → ≤128 token            │    │
 │ + word 1–2 (80k)      │   │ 12 lớp × 768 (≈85M tham số thân)          │    │
 │ → LR rác      1 cột   │   │ masked mean pooling → dropout 0,1         │    │
 │ → OvR LR nhóm 9 cột   │   │ ├ Linear 768→1   logit rác                │    │
 │ → LR đa thức          │   │ ├ Linear 768→5   logit loại rác           │    │
 │   loại rác  5 cột NEW │   │ └ Linear 768→9   logit nhóm               │    │
 └──────────┬────────────┘   └─────────────────┬─────────────────────────┘    │
            │ tfidf_* 16 cột                   │ nn_* 17 cột                  │
            │                                  │                              ▼
            │                                  │        ┌──────────────────────────────────┐
            │                                  │        │ B3 ngữ cảnh ngữ nghĩa (KHÔNG nhãn)│
            │                                  │        │ bi-encoder cố định → 128 chiều    │
            │                                  │        │ cos với tin cũ cùng người / ô     │
            │                                  │        │ → sem_* 4 cột                     │
            │                                  │        └────────────────┬─────────────────┘
            ▼                                  ▼                         ▼
 ┌──────────────────────────────────────────────────────────────────────────────────────┐
 │ D  LightGBM stacker                                                                   │
 │ [tfidf_* 16 | nn_* 17 | sem_* 4 | chữ: length, char_diversity, digit_ratio,           │
 │  upper_ratio NEW, accent_ratio NEW | giờ: sin, cos | hành vi BehaviorStore: 25]       │
 │ ≈ 69 cột · số cây chọn bằng dừng sớm trên cửa sổ hiệu chỉnh                           │
 └──────────────────────────────────────────┬───────────────────────────────────────────┘
                                            ▼
                          Platt → ngưỡng (05: NP umbrella) → SUSPECTED_SPAM / REVIEW / ACCEPT
```

### 2.1 Hai dạng văn bản đầu vào

| Dạng | Dùng cho | Xử lý |
|---|---|---|
| `view_norm` | B1, `BehaviorStore` (khóa khuôn mẫu, trigram) | Như `data.normalize` hiện tại. **Không đổi**, để giữ nguyên ý nghĩa các đặc trưng hành vi |
| `view_raw` | B2, B3, `upper_ratio` | NFC + gộp khoảng trắng, **giữ chữ hoa** |

**Thay đổi trong code.**

- `data.parse_row` lưu thêm `row["text_raw"]`.
- `TextModel.transform` nhận cả hai dạng, hoặc nhận cả hàng.
- Mô hình đã lưu (`model.joblib`) cần tăng phiên bản đặc trưng. `Session.score` đã kiểm tra `names`, nên sẽ báo lỗi rõ ràng nếu nạp mô hình cũ.

**Hai đặc trưng chữ mới:**

- `upper_ratio`: tỉ lệ chữ hoa trên số chữ cái, tính trên `view_raw`.
- `accent_ratio`: tỉ lệ âm tiết có dấu. Không để đoán rác, mà để stacker **biết khi nào nên tin B2 hơn B1**: tin không dấu thì B1 yếu hơn.

### 2.2 B1 · TF-IDF: thêm đầu loại rác

- Thêm `LogisticRegression(multi_class="multinomial")` 5 lớp, học **chỉ trên tin rác** có `spam_type`. Cột vào stacker: `tfidf_type_p{ADVERTISING, NONSENSE, PRANK, FLOOD, HARASSMENT}`.
- **Vì sao:**
  - Bài ViSpamReviews v2 tách hai tác vụ "rác hay không" và "loại rác", và tác vụ sau khó hơn: 73 so với 87 macro-F1.
  - Cho cây biết *kiểu* rác giúp nó kết hợp đúng với hành vi. Ví dụ: FLOOD nên đi với `template_n_*` cao, PRANK nên đi với `near_*` bất thường.
- **Chi phí:** một LR nữa trên cùng ma trận TF-IDF, không đáng kể.

### 2.3 B2 · Transformer đa nhiệm

**Kiến trúc** (giữ `_phobert_net` hiện tại, đổi đầu ra):

```
ids ∈ ℕ^{B×n}, n ≤ 128, đệm động (sắp theo độ dài, như neural._unique)
H = Encoder(ids)                       ∈ ℝ^{B×n×768}       12 lớp post-LN (10 § 2)
p = Σ_t m_t·H_t / Σ_t m_t              ∈ ℝ^{B×768}         trung bình có mặt nạ
p = Dropout_0.1(p)
z_spam  = p·W_s + b_s                  ∈ ℝ^{B×1}           b_s khởi tạo = logit(tỉ lệ rác)  (như V9)
z_type  = p·W_t + b_t                  ∈ ℝ^{B×5}           b_t = log(tỉ lệ từng loại)
z_group = p·W_g + b_g                  ∈ ℝ^{B×9}           b_g = logit(tỉ lệ từng nhóm)    (như V9)
```

**Hàm mất mát:**

```
L = BCE(z_spam, y_spam)
  + λ_t · Σ_i [spam_i]·CE(z_type_i, type_i) / Σ_i [spam_i]
  + λ_g · Σ_i [legit_i ∧ có nhóm]·BCE(z_group_i, Y_group_i) / Σ_i [...]           (như V9)
λ_t = λ_g = 1 để bắt đầu. Thử 0,5 nếu đầu rác kém đi so với chỉ huấn luyện đầu rác.
```

**Công thức huấn luyện** (so với V9 và lý do):

| Tham số | V9 `fit_phobert` | Đề xuất | Cơ sở |
|---|---|---|---|
| Checkpoint | `vinai/phobert-base-v2` | `uitnlp/visobert` (nghiên cứu); `vinai/phobert-base-v2` hoặc `FacebookAI/xlm-roberta-base` (sản phẩm) | 10 § 5, § 7 |
| Tách từ | pyvi | Không với ViSoBERT/XLM-R; pyvi với PhoBERT | 10 § 5 |
| max_length | 96 | **128** | 10 § 5: 96 cắt 11,5% tin không dấu (PhoBERT) |
| lr thân | 3e-5 cho mọi lớp | lr_max 5e-5, **giảm theo lớp τ ∈ {0,8; 0,9}** | 12 § 3.3 |
| lr đầu ra | 1e-3 | Giữ 1e-3 | Đầu ra khởi tạo mới, cần lr lớn |
| Lịch lr | Khởi động 10% + giảm tuyến tính | Giữ (tương đương tam giác xiên) | 12 § 3.5 |
| Weight decay | 0,01 | 0,01 | 10 § 3 |
| Batch | 32 | 32 | |
| Epoch | 2, cố định | **Tối đa 5, đánh giá dev mỗi nửa epoch, dừng sớm với patience 2** | 10 § 4, 12 § 3.5 |
| Dev | Không có | **10% cuối của cửa sổ huấn luyện** (theo thời gian, không trộn) | Không để dev rò từ tương lai |
| Chỉ số chọn checkpoint | — | AP của đầu rác trên dev (+ macro-F1 nhóm nếu λ_g > 0) | Khớp chỉ số vận hành |
| Trung bình checkpoint | Không | **3 checkpoint tốt nhất** | 12 § 3.4 |
| Tăng cường dữ liệu | Không | **Bỏ dấu ngẫu nhiên**: mỗi mẫu với p = 0,3, bỏ dấu 25/50/100% số âm tiết | 10 § 6 (Bảng 8) |
| Seed | 42 | **3 seed** cho mọi so sánh | 11 § 4 |

**Cột đưa vào stacker** (17 cột, tiền tố `nn_`):

- `nn_spam_logit`;
- `nn_type_p` × 5 (softmax);
- `nn_group_p` × 9 (sigmoid);
- `nn_group_max`;
- `nn_group_entropy`: entropy của 9 xác suất nhóm sau khi chuẩn hóa tổng về 1. Tin hợp lệ mà không khớp nhóm nào thường có entropy cao, là tín hiệu cho REVIEW.

### 2.4 B3 · Đặc trưng ngữ cảnh ngữ nghĩa

**Bộ mã hóa.** Một bi-encoder câu **cố định**, không tinh chỉnh trên nhãn, ví dụ `bkai-foundation-models/vietnamese-bi-encoder` đã có trong `neural.py`. Embedding 768 chiều được chiếu xuống 128 chiều bằng PCA học một lần trên văn bản của lát khởi động, rồi lượng tử int8.

**Vì sao cố định.**

- Đặc trưng độ giống nhau không cần nhãn.
- Bộ mã hóa cố định cho cùng một vector ở mọi lát thời gian, nên **không có rò nhãn** (đây là lỗi tiềm ẩn ở [11 § 2.2](11-vispamreviews-v2-chuyen-sau.md)).
- Cache sẵn có (`_FROZEN`, `EmbeddingCache`) dùng lại được.

| Cột | Định nghĩa (chỉ dùng quá khứ, như `BehaviorStore.observe`) |
|---|---|
| `sem_max_cos_user_24h` | max cos(e, e_j) với j trong 6 tin gần nhất của cùng người trong 24 giờ (−1 nếu không có) |
| `sem_max_cos_near_1h` | max cos(e, e_j) với j trong ≤ 8 tin gần nhất trong bán kính 300 m, 1 giờ |
| `sem_para_n_24h` | Số tin trong 24 giờ có cos ≥ 0,92 với tin hiện tại, xét trong các ứng viên trên và các tin cùng khóa khuôn mẫu |
| `sem_para_users_24h` | Số người gửi khác nhau trong nhóm trên |

- **Bổ sung cho cái gì.** Các đặc trưng hiện có (`max_trigram_jaccard`, `template_*`, `exact_*`) chỉ bắt gần trùng **về chữ**. `sem_*` bắt FLOOD diễn đạt lại, và các đợt nhiều tài khoản cùng nội dung nhưng khác chữ (FL_MULTI_ID ở [04](04-synchrotrap-coordinated.md)).
- **Ngưỡng 0,92** là giá trị khởi điểm. Chỉnh bằng cách xem phân phối cos giữa các cặp cùng `episode_id` và khác `episode_id` trong v2. `episode_id` chỉ dùng để chọn ngưỡng, không đưa vào mô hình.

### 2.5 Không đưa vào

| Không làm | Vì sao |
|---|---|
| Đưa embedding 768 chiều vào LightGBM | 12 § 5.2: trên jigsaw, cây đọc embedding đạt đúng bằng cây không có văn bản |
| Đưa đặc trưng hành vi vào Transformer (Fuse-Late/Early) | 12 § 4: lợi ích < 0,6 điểm. Đặc trưng hành vi trong v2 mang dấu vết bộ sinh, đưa vào mạng sẽ làm lối tắt khó thấy hơn |
| Ghép giờ, vùng, ô lưới vào Transformer (customization) | 11 § 3: làm hại mô hình mạnh. Cây làm tốt hơn |
| Chuẩn hóa teencode, bỏ stopword, bỏ emoji | 10 § 6, 11 § 2.1 |
| Huấn luyện lại mô hình ngôn ngữ từ đầu | 10 § 3: 1 GB văn bản và 3 ngày GPU. Không có dữ liệu thật đủ lớn |

### 2.6 Stacker

- Giữ LightGBM, `objective="binary"`, `num_leaves=15`, `max_depth=5`, `lr=0.05`.
- **Số cây:** thay 160 cố định bằng dừng sớm (patience 30, tối đa 600) trên cửa sổ hiệu chỉnh `[d:e]`. Nếu làm vậy thì Platt phải học trên một phần khác của cửa sổ đó, để không dùng một tập cho hai việc.
- **Dấu vết của B1 trong `BehaviorStore`:** `text_flag` (dùng cho `user_text_flag_*`, `template_text_flag_24h`, `near_text_flag_1h`) **vẫn lấy từ B1**. Đổi nguồn sẽ đổi ý nghĩa của 5 đặc trưng hành vi.

## 3. Thuật toán và mã phác thảo

Mã dưới đây là phác thảo để trao đổi thiết kế, chưa chạy. Tên hàm bám theo code hiện tại.

### 3.1 Nhiều mô hình nền văn bản trong `prepare_training`

```python
# training.py, phác thảo
def prepare_training(rows, fits):            # fits: {"tfidf": fit_text, "nn": neural.backend("visobert", ...)}
    a, b, c, d, e, f = boundaries(rows)
    outputs = {name: None for name in fits}  # name -> ma trận (n, k_name) cột có tên
    models, folds = {}, []
    for left, right in [(a, b), (b, c), (c, d), (d, len(rows))]:
        past = rows[:left]
        for name, fit in fits.items():
            m = fit(past)                    # backend nhận hàng (cần text_raw, spam_type)
            cols = m.outputs(rows[left:right])          # dict tên_cột -> mảng (right-left,)
            if outputs[name] is None:
                outputs[name] = {k: np.zeros(len(rows)) for k in cols}
            for k, v in cols.items():
                outputs[name][k][left:right] = v
            folds.append(dict(backend=name, fit_n=left, score_n=right - left,
                              text_ap=ap(y[left:right], cols[f"{name}_spam_logit"])))  # A5: báo AP theo lát
            models[name] = m                 # mô hình lát cuối dùng khi vận hành
    text_flag = outputs["tfidf"]["tfidf_spam_logit"] > 0        # giữ nguồn của text_flag
    names, X, _, _ = build_matrix(rows, outputs, text_flag, BehaviorStore())
    return (a, b, c, d, e, f), y, outputs, folds, names, X, models
```

`TextModel.transform → (margin, groups)` đổi thành `outputs(rows) → dict[str, ndarray]`. Giữ một lớp bọc tương thích để `evaluate("text_only", …)` vẫn chạy.

### 3.2 Tinh chỉnh với giảm lr theo lớp, dev theo thời gian, trung bình checkpoint

```python
def param_groups(net, lr_max, tau, head_lr, wd=0.01):
    enc = net.encoder
    L = len(enc.encoder.layer)
    groups = [dict(params=list(enc.embeddings.parameters()), lr=lr_max * tau ** L, weight_decay=wd)]
    for i, layer in enumerate(enc.encoder.layer):              # i = 0 ở dưới cùng
        groups.append(dict(params=list(layer.parameters()), lr=lr_max * tau ** (L - 1 - i), weight_decay=wd))
    groups.append(dict(params=list(net.heads.parameters()), lr=head_lr, weight_decay=0.0))
    return groups      # (thực tế nên tách bias/LayerNorm sang weight_decay=0)

def fit_transformer(rows, model_name, tau=0.8, lr_max=5e-5, head_lr=1e-3, max_epochs=5,
                    patience=2, dev_frac=0.10, top_k=3, strip_p=0.3, seed=42):
    cut = int(len(rows) * (1 - dev_frac))
    train_rows, dev_rows = rows[:cut], rows[cut:]               # dev là đoạn MỚI NHẤT, không trộn
    net, tok = build(model_name)                                 # tokenizer đã qua kiểm thử § 3.4
    opt = torch.optim.AdamW(param_groups(net, lr_max, tau, head_lr))
    sched = linear_warmup(opt, warmup=0.1, total=max_epochs * steps_per_epoch(train_rows))
    best = []                                                     # [(ap, state_dict_cpu)]
    bad = 0
    for epoch_half in range(2 * max_epochs):
        train_half_epoch(net, opt, sched, train_rows, augment=lambda t: strip_random(t, strip_p))
        ap_dev = average_precision(dev_y, spam_logit(net, dev_rows))
        if not best or ap_dev > max(s for s, _ in best):
            bad = 0
        else:
            bad += 1
        best = sorted(best + [(ap_dev, cpu_state(net))], key=lambda x: -x[0])[:top_k]
        if bad >= 2 * patience:
            break
    net.load_state_dict(average_states([s for _, s in best]))   # trung bình từng tensor
    return net
```

Ghi chú:

- Dev lấy 10% cuối **của cửa sổ đang huấn luyện**, không lấy từ cửa sổ sau. Mỗi lát vì vậy vẫn "chỉ nhìn quá khứ".
- Sau khi chọn số bước, **không** huấn luyện lại trên cả cửa sổ. Tiết kiệm thời gian, và bỏ đi 10% dữ liệu là cái giá chấp nhận được.

### 3.3 Tăng cường bằng bỏ dấu

```python
import random, unicodedata
_D = str.maketrans("đĐ", "dD")
def strip_accents(word):
    s = unicodedata.normalize("NFD", word.translate(_D))
    return unicodedata.normalize("NFC", "".join(c for c in s if not unicodedata.combining(c)))

def strip_random(text, p=0.3, levels=(0.25, 0.5, 1.0), rng=random):
    if rng.random() >= p:
        return text
    q = rng.choice(levels)
    return " ".join(strip_accents(w) if rng.random() < q else w for w in text.split(" "))
```

- Chỉ áp dụng khi huấn luyện, không áp dụng trên dev hay khi dự đoán.
- Ba mức 25/50/100% bám theo Bảng 8 của ViSoBERT.
- v2 đã có 25% tin NONE, nên p = 0,3 là đủ. Nếu holdout thật có nhiều tin không dấu hơn v2 thì tăng p.

### 3.4 Kiểm thử bộ tách token

```python
# tests/test_tokenizers.py
import pytest
CASES = {
    "uitnlp/visobert": ("quán karaoke hát tới 2h sáng", ["▁quán", "▁karaoke", "▁hát", "▁tới", "▁2", "h", "▁sáng"]),
}
@pytest.mark.parametrize("name", CASES)
def test_tokenizer_matches_sentencepiece(name):
    from transformers import AutoTokenizer
    text, expected = CASES[name]
    assert AutoTokenizer.from_pretrained(name).tokenize(text) == expected
```

Kèm theo ghim phiên bản trong `pyproject.toml`: `neural = [..., "transformers>=4.40,<5", ...]`. Đã kiểm chứng: 4.46.3 tách đúng, 5.27.1 tách sai.

### 3.5 Chuẩn hóa logit theo lát (chỉ khi § 3.1 báo lệch)

```python
# Chỉ dùng nếu AP hoặc phân phối logit giữa các lát khác nhau rõ.
# Đặt cho cột logit của B2; B1 thường không cần.
def standardize_per_fold(z, slices):
    out = np.empty_like(z)
    for lo, hi in slices:
        med = np.median(z[lo:hi])
        iqr = np.subtract(*np.percentile(z[lo:hi], [75, 25])) or 1.0
        out[lo:hi] = (z[lo:hi] - med) / iqr
    return out
```

- Khi vận hành, dùng trung vị và IQR của **cửa sổ hiệu chỉnh**, đã được chấm bằng mô hình lát cuối.
- Cách này làm mất thông tin về độ lớn tuyệt đối, nên chỉ dùng khi lệch giữa các lát thực sự gây hại. Kiểm bằng AP trên test, có và không có chuẩn hóa.

### 3.6 Emoji ngoài từ vựng

- ⚡ ⚠ 📢 💰 thành `<unk>` trong ViSoBERT ([10 § 5](10-visobert-chuyen-sau.md)). Hai cách:
  1. **Thêm token**: `tok.add_tokens([...])`, `model.resize_token_embeddings(len(tok))`, khởi tạo hàng mới bằng trung bình embedding. Học được trong tinh chỉnh.
  2. **Đổi sang từ giữ chỗ** trước khi tách: "📢" thành " loa ", "💰" thành " tiền ". Đơn giản, nhưng ViSoBERT mất 0,8 điểm khi đổi emoji thành chữ.
- Khuyến nghị cách 1, chỉ cho các emoji có tần suất ≥ 50 trong dữ liệu huấn luyện mà bị `<unk>`.
- Trên v2 việc này không đổi kết quả, vì emoji được rải độc lập với nhãn. Nó có ý nghĩa với dữ liệu thật.

### 3.7 B3 trong `BehaviorStore`

```python
@dataclass(slots=True, eq=False)
class Event:
    ...
    sem: np.ndarray | None = None          # int8[128], đã chuẩn hóa L2 trước khi lượng tử

def _cos(a, b):                             # a, b int8 đã chuẩn hóa ⇒ tích vô hướng / 127²
    return float(a.astype(np.int32) @ b.astype(np.int32)) / (127 * 127)

# trong observe(row, text_flag, sem):
cands = dict.fromkeys(past[:6] + near[:8] + same[:6])
cos_user = max((_cos(sem, e.sem) for e in past[:6] if e.sem is not None), default=-1.0)
cos_near = max((_cos(sem, e.sem) for e in near[:8] if e.sem is not None), default=-1.0)
para = [e for e in cands if e.sem is not None and _cos(sem, e.sem) >= 0.92]
f |= {"sem_max_cos_user_24h": cos_user, "sem_max_cos_near_1h": cos_near,
      "sem_para_n_24h": len(para), "sem_para_users_24h": len({e.uid for e in para})}
```

- `sem` được tính theo lô trước khi gọi `build_matrix`. Cache theo văn bản giúp FLOOD lặp văn bản không phải mã hóa lại.
- `sem_para_n_24h` ở phác thảo này chỉ đếm trong tối đa 20 ứng viên. Đây là cận dưới, giống cách `history_limited` báo các bộ đếm khác.

## 4. Chi phí tính toán (ước lượng bậc độ lớn, cần đo)

**Giả định.**

- Thân 85M tham số. Độ dài trung bình khoảng 45 token (ViSoBERT: 1,15 token/từ, trung vị 32 từ, đuôi dài tới 87 từ ở p95). Đệm động.
- Huấn luyện khoảng 6 × 85M × 45 ≈ 23 GFLOP mỗi mẫu. Dự đoán khoảng 8 GFLOP mỗi mẫu.

| Việc | Khối lượng | Ước lượng |
|---|---|---|
| Tinh chỉnh B2, 4 lát | Lát huấn luyện 30k + 48k + 66k + 84k = 228k mẫu mỗi epoch × ≤ 5 epoch | Máy này có **1 × V100 32 GB**. Khoảng 15–45 phút mỗi seed, tùy dừng sớm. 3 seed: khoảng 1–2 giờ |
| Chấm B2 khi vận hành | 1 tin | GPU: < 5 ms. CPU 8 nhân: khoảng 20–50 ms (một tin), vài trăm tin/giây khi theo lô |
| B3 bi-encoder | 1 tin | Như trên. Cache theo văn bản giảm mạnh với FLOOD |
| B3 bộ nhớ | 200k sự kiện × 128 byte | 25 MB |
| Kích thước `model.joblib` | ViSoBERT 98M / PhoBERT 135M tham số | khoảng 390 MB / 540 MB (fp32), một nửa nếu lưu fp16 |

- So với V9 thuần TF-IDF, độ trễ tăng từ dưới 1 ms lên vài chục ms trên CPU. Vẫn phù hợp với luồng tin báo, vốn không yêu cầu thời gian thực cứng.
- Nếu cần nhanh hơn: chưng cất B2 sang mô hình 6 lớp, hoặc chỉ chạy B2 khi B1 rơi vào vùng không chắc chắn (cascade).

## 5. Kế hoạch thí nghiệm

**Quy ước cho mọi bước:**

- Dữ liệu `data/v2` với `boundaries` mặc định.
- 3 seed, báo trung bình ± độ lệch.
- Chỉ số trên **test nội bộ** (12k tin cuối) **và holdout** (1.000 tin):
  - AP;
  - recall ở FPR kiểm định 1%;
  - **FPR thật trên holdout** ở ngưỡng đã chọn;
  - recall từng `spam_type`;
  - macro-F1 nhóm;
  - lát không dấu.
- Khoảng tin cậy 95% trên holdout bằng bootstrap (1.000 lần lấy mẫu lại).

| Bước | Thay đổi | Câu hỏi | Tiêu chí giữ lại |
|---|---|---|---|
| **T0** | Không. Chạy lại V9 TF-IDF với 3 seed | Mốc và độ dao động | — |
| **T1** | Permutation importance theo họ đặc trưng (`user_`, `gps_/near_`, `exact_/template_/max_trigram`, chữ, giờ, `text_margin/group_`) trên holdout, ở ngưỡng V9 | Họ nào đẩy FPR holdout lên 24%? | Chỉ chẩn đoán. Kết quả quyết định có cần sửa dữ liệu ([06](06-synthetic-llm-data.md), [07](07-tesseract-temporal-bias.md)) trước không |
| T2 | Sửa `fit_phobert`: max_len 128, dev theo thời gian, dừng sớm | Lỗi kỹ thuật ảnh hưởng bao nhiêu? | AP chỉ văn bản tăng, không giảm ở lát không dấu |
| T3 | + giảm lr theo lớp τ = 0,8 và 0,9 + trung bình 3 checkpoint | 12 § 3.3 có lặp lại được không? | AP chỉ văn bản tăng ≥ 1 độ lệch chuẩn |
| T4 | Backend `visobert` với công thức T3, so với PhoBERT-v2 và XLM-R base | Bộ tách token ổn định có giúp không? | So nhóm và lát không dấu. Nếu ViSoBERT thắng, cần quyết định giấy phép (§ 6) |
| T5 | + bỏ dấu ngẫu nhiên p = 0,3 | 10 § 6 | Lát không dấu tăng, lát có dấu không giảm |
| T6 | + đầu loại rác (B1 và B2) | Giám sát phụ có giúp đầu rác không? | AP rác không giảm. Recall PRANK và HARASSMENT tăng |
| **T7** | Stack **B1 + B2** (§ 3.1) | Cộng dồn hay thay thế? | Stack (B1 + B2) > max(stack B1, stack B2) trên test và holdout |
| T8 | + B3 `sem_*` | Gần trùng theo nghĩa có thêm thông tin không? | Recall FLOOD tăng. FPR holdout không tăng |
| T9 | Chuẩn hóa logit theo lát; dừng sớm số cây | 12 § 8.3, § 8.5 | Chỉ giữ nếu cải thiện holdout |

**Thứ tự.** T0 và T1 trước tiên, rẻ và quyết định hướng đi. Sau đó T2 → T3 → T4 → T5 → T6 cho riêng mô hình văn bản: đo bằng `text_only`, chưa qua stack. Cuối cùng là T7, T8 cho tầng hợp nhất.

**Diễn giải.** Nếu T1 cho thấy FPR holdout do đặc trưng hành vi và lối tắt của bộ sinh, thì T7 có thể cải thiện test nội bộ nhưng **không** cải thiện holdout. Khi đó ưu tiên sửa dữ liệu (v2 → v3) trước khi tiếp tục kiến trúc.

## 6. Chọn checkpoint theo giấy phép

| Checkpoint | Thân | Bộ tách token | Không dấu | Giấy phép | Dùng cho |
|---|---|---|---|---|---|
| `uitnlp/visobert` | 85M + 11,5M | SentencePiece 15k, miền mạng xã hội | Ổn định nhất (10 § 5) | **Chỉ nghiên cứu** | Đo trần hiệu năng. Xin phép tác giả nếu muốn dùng thật |
| `vinai/phobert-base-v2` | 85M + 49M | BPE 64k + pyvi | Phình 45% | Gated, xem điều khoản trên Hugging Face | Ứng viên sản phẩm. Cần max_len 128 |
| `bkai-foundation-models/vietnamese-bi-encoder` | Như PhoBERT-v2 | Như PhoBERT-v2 | Như PhoBERT-v2 | Mở | Đang dùng. Hợp cho B3 |
| `FacebookAI/xlm-roberta-base` | 85M + 192M | SentencePiece 250k | Phình 19% (1,20 → 1,43) | MIT | Ứng viên sản phẩm nếu PhoBERT vướng điều khoản |

(Thông tin giấy phép cần kiểm tra lại trên model card trước khi quyết định.)

## 7. Rủi ro

| Rủi ro | Cách nhận ra | Cách giảm |
|---|---|---|
| Transformer học thuộc khuôn mẫu của bộ sinh dữ liệu còn mạnh hơn TF-IDF (dung lượng lớn hơn) | Test nội bộ tăng mà holdout không tăng | Luôn quyết định bằng holdout. Ưu tiên sửa dữ liệu (07) |
| Holdout 1.000 tin quá nhỏ để thấy khác biệt 1–2 điểm | Khoảng bootstrap chồng lên nhau | Mở rộng holdout viết tay. Tập trung vào FPR, vì 815 tin hợp lệ cho sai số khoảng ±0,7 điểm % ở mức FPR 1% |
| Lệch độ mạnh giữa các lát lớn với B2 | AP lát đầu thấp hơn hẳn lát cuối | § 3.5, hoặc bỏ lát đầu khỏi dữ liệu stacker |
| Nâng cấp thư viện làm hỏng tokenizer mà không báo lỗi | Kiểm thử § 3.4 đỏ | Ghim phiên bản |
| Độ trễ CPU khi vận hành | Đo p95 | Cascade theo B1, chưng cất, ONNX |

## 8. Trạng thái triển khai (16/12/2026)

### 8.1 Đã làm theo từng mục

| Mục | Ở đâu trong mã | Ghi chú |
|---|---|---|
| § 2.1 hai dạng văn bản | [data.py](../../antispam/data.py) `raw_view`, `text_raw`; [vn.py](../../antispam/vn.py) | `row["text_raw"]` giữ chữ hoa. `upper_ratio`, `accent_ratio` có nhưng **tắt mặc định** (xem § 8.2) |
| § 2.2 đầu loại rác B1 | [text.py](../../antispam/text.py) `TypeHead` | 16 cột `tfidf_*` |
| § 2.3 B2 đa nhiệm | [neural.py](../../antispam/neural.py) `fit_transformer`, `TransformerText` | Backend `visobert`, `phobert`, `xlmr`; 17 cột `nn_*`. LLRD τ 0,8, dev 10% mới nhất, chấm giữa và cuối epoch, dừng sau 2 epoch, trung bình 3 checkpoint |
| § 2.4, § 3.7 B3 | `SemanticEncoder`, `fit_semantic`; [behavior.py](../../antispam/behavior.py) `_semantic` | PCA 128 học trên lát khởi động, int8. 4 cột `sem_*` |
| § 2.6 stacker | [model.py](../../antispam/model.py) `fit_tree`; [training.py](../../antispam/training.py) | Dừng sớm trên `[d:mid]`, Platt trên `[mid:e]`. `text_flag` lấy từ B1 |
| § 3.1 nhiều mô hình nền | `prepare_training(rows, fits, ...)` | Báo AP, trung vị và IQR logit từng lát, từng bộ. Chọn nguồn nhóm (một bộ hay trung bình) và nguồn loại rác trên lát kiểm định |
| § 3.3 bỏ dấu ngẫu nhiên | `vn.strip_random`, `strip_p=0.3` | |
| § 3.4 kiểm thử tách token | [tests/test_tokenizers.py](../../tests/test_tokenizers.py) | Chạy với `ANTISPAM_NEURAL_TESTS=1` |
| § 3.5 chuẩn hóa theo lát | `--standardize` | Tắt mặc định |
| § 3.6 emoji ngoài từ vựng | `emoji_min_count=50` | Lượt v2 thêm ⚠ ⚡ 💰 📢 |
| § 5 T1 | [diagnose.py](../../antispam/diagnose.py), lệnh `diagnose` | Hoán vị theo họ, 20 lần; bootstrap 1.000 lần |

### 8.2 Khác với đề xuất

- **Bộ tách token ViSoBERT.** transformers 5.27 (bản mà sentence-transformers và setfit trong `uv.lock` cần) tách sai: `quán` → `▁qu` `án`. Thay vì ghim transformers < 5, mã dựng mã số token trực tiếp từ mô hình SentencePiece: `<s>`=0, `<pad>`=1, `</s>`=2, `<unk>`=3, mảnh = id SentencePiece + 1. Đã so khớp với transformers 4.46 trên 3.005 tin, không lệch tin nào.
- **`upper_ratio`, `accent_ratio` tắt mặc định** (`--style-stats` để bật). Chỉ với B1, hai cột này làm AP holdout giảm từ 0,816 xuống 0,758. Bỏ một trong hai cột là đã gần như hồi phục (0,811 và 0,815). Nguyên nhân là lệch phân phối: trong v2 hai cột gần như độc lập với nhãn, còn holdout có 93% tin hợp lệ chứa chữ hoa và chỉ 6% tin hợp lệ không dấu. Vai trò dự kiến (cho cây biết khi nào tin B2) cần đo lại khi có B2.
- **Kernel từ Hugging Face Hub bị tắt** (`USE_HUB_KERNELS=NO`, `use_kernels=False`). transformers 5 tải mã kernel từ Hub khi gọi `model.train()`. Đó là mã từ xa, và bản hiện tại từ chối GPU V100.
- **GPU V100 (sm_70)** cần torch từ index cu126. Bản PyPI CUDA 13 không còn hỗ trợ sm_70.
- **Thiết bị.** Huấn luyện dùng GPU nếu có. Mô hình nạp từ `model.joblib` (`predict`, `diagnose`) chạy trên CPU, trừ khi đặt `--device` hoặc `ANTISPAM_DEVICE`.
- **Chưa làm 3 seed.** `fit_transformer` có tham số `seed`, nhưng chưa có lệnh chạy cả thang T0–T9 với 3 seed. Hạt giống của LightGBM vẫn cố định 42.
- `model.joblib` cũ (cột `text_margin`, `group_p*`) không nạp được, cần học lại.

### 8.3 Số đo đầu tiên (v2, 120.000 tin; holdout `sonnet_1000`, 185 rác / 815 hợp lệ)

Test nội bộ đã bão hòa với mọi cấu hình (AP ≥ 0,9996, FPR 0%), nên chỉ holdout phân biệt được các cấu hình. Trong ngoặc là khoảng tin cậy 95% bootstrap.

| Cấu hình | AP stack | Recall | FPR | AP chỉ văn bản |
|---|---|---|---|---|
| Mã V9 cũ (commit 67e3934), học trên v2 | 0,805 | 0,708 | 4,7% | 0,687 |
| B1 mặc định mới (dừng sớm, 171 cây) | 0,816 (0,764–0,865) | 0,681 (0,61–0,74) | 4,4% (3,0–5,9%) | 0,687 |
| B1 + `upper_ratio` + `accent_ratio` | 0,758 | 0,687 | 4,3% | 0,687 |
| B1 + B2 ViSoBERT + B3, lượt `b1b2b3` (có style stats, mã trước khi sửa lỗi chấm dev) | **0,862** (0,816–0,898) | **0,746** | 4,5% | 0,687 / B2: 0,782 |
| B1 + B2 ViSoBERT + B3, lượt `b1b2b3-default` (mã hiện tại) | 0,813 (0,750–0,865) | 0,746 | 5,4% | 0,687 / B2: 0,776 |

Bootstrap ghép cặp, 2.000 lần, cho chênh lệch AP:

- `b1b2b3` − B1 = **+0,046** (khoảng +0,019 đến +0,076).
- `b1b2b3-default` − B1 = −0,003 (khoảng −0,042 đến +0,035).
- `b1b2b3-default` − `b1b2b3` = **−0,049** (khoảng −0,076 đến −0,025).

Recall ở cùng FPR holdout, không phụ thuộc ngưỡng:

| Cấu hình | FPR 1% | FPR 2% | FPR 5% |
|---|---|---|---|
| B1 | 0,48 | 0,48 | 0,76 |
| `b1b2b3` | 0,54 | 0,67 | 0,75 |
| `b1b2b3-default` | 0,01 | 0,62 | 0,74 |

Cách đọc:

- Với V9 học trên v1, FPR holdout là 20–29%. Phần lớn mức giảm đến từ dữ liệu v2, không phải từ thay đổi kiến trúc: mã V9 cũ học trên v2 cũng chỉ còn 4,7%.
- Hoán vị theo họ (T1, B1 mặc định): chỉ họ `text_tfidf` có ảnh hưởng lớn (FPR +11,3 điểm, AP −0,63 khi bị xáo). Họ `user` khi bị xáo lại làm FPR **giảm** 0,23 điểm, nghĩa là đặc trưng người gửi đẩy một ít báo nhầm. `duplicate` giúp recall 2 điểm. `place`, `time`, `surface` gần như không ảnh hưởng.
- FPR holdout rất nhạy với ngưỡng. Kiểm định nội bộ gần như tách hẳn hai lớp, nên ngưỡng nằm ở vùng 0,90–0,99 và đổi theo từng chi tiết nhỏ. Hai mô hình gần như giống nhau có thể cho FPR holdout 4,7% và 7,7%. AP ổn định hơn để so sánh.
- Recall theo loại trên holdout, B1 → `b1b2b3`: ADVERTISING 0,91 → 0,96; NONSENSE 0,86 → 0,88; HARASSMENT 0,64 → 0,86; PRANK 0,38 → 0,56; FLOOD 0,33 → 0,19. Nhóm vi phạm: độ chính xác 0,747 → 0,787, macro-F1 0,741 → 0,780 (nguồn `tfidf+nn`).

Lượt B1 + B2 + B3 (ViSoBERT 4 lần tinh chỉnh, 53 phút trên V100):

- Tinh chỉnh chạy đủ 5 epoch ở lát cuối, chưa dừng sớm. 1,2% tin bị cắt ở 128 token.
- AP B2 theo lát là 0,9999 / 0,9999 / 0,9994 / 0,9999. Logit B2 có trung vị từ −12 đến −15,5, IQR từ 4,8 đến 5,8. B1 có trung vị khoảng −4,5, IQR khoảng 2,7.
- Nguồn nhóm được chọn là trung bình `tfidf+nn`. Nguồn loại rác là `nn` (độ chính xác kiểm định 0,997 so với 0,992 của B1).
- Lượt này học bằng mã trước khi tắt style stats và trước khi sửa lỗi chấm dev hai lần ở cuối epoch. Lượt `b1b2b3-default` học lại với mã hiện tại.

### 8.4 Phân tích holdout

**B2 có ích, nhưng chưa ổn định giữa hai lượt.**

- Lượt `b1b2b3` hơn B1 rõ ràng: AP +0,046, recall thêm 6,5 điểm ở ngưỡng gần như cùng FPR. Phần lớn lợi ích nằm ở PRANK và HARASSMENT.
- Lượt `b1b2b3-default` không hơn B1. Hai lượt khác nhau ở hai chỗ: có hay không `upper_ratio`/`accent_ratio`, và bản sửa lỗi trung bình checkpoint. AP chỉ văn bản của B2 gần như bằng nhau (0,782 và 0,776), nên chênh lệch nằm ở cây.
- Ở `b1b2b3-default`, khoảng 9 tin hợp lệ rơi cùng lá cao nhất với gần hết tin rác. Vì vậy recall ở FPR 1% gần bằng 0.
- Với một seed cho mỗi lượt, chưa thể nói `upper_ratio`/`accent_ratio` giúp khi có B2. Với riêng B1, đã đo có đối chứng là chúng làm hại. Cần chạy lại có đối chứng: cùng cột ngoài mẫu, cây có và không có hai cột này, 3 seed.

**Hai lối tắt của dữ liệu v2 giải thích phần lớn lỗi holdout.** Kết quả này sửa lại nhận định trước, rằng FLOOD thấp là do holdout ít tin lặp. Nhận định đó sai: 22/27 tin FLOOD trong holdout có bản trùng y hệt, và cả 27 đến từ người gửi nhiều tin.

1. **FLOOD trong v2 nhận ra được từ chữ.**
   - TF-IDF ngoài mẫu bắt 95% tin FLOOD của v2, kể cả 96% tin đầu tiên của đợt, khi chưa có bản trùng nào.
   - Văn bản FLOOD v2 là quảng cáo hoặc tố giác giả bị lặp lại. Không văn bản FLOOD nào trùng với một tin hợp lệ.
   - FLOOD trong holdout lại là tin than phiền thật bị gửi lặp, vd "bar o pho dinh cong thuong mo qua gio" × 4.
   - Đặc trưng lặp có mặt đầy đủ ở holdout: 56% tin FLOOD có bản trùng, so với 53% ở v2; tin hợp lệ thì 0%. Nhưng cây chưa từng phải dùng chúng, vì trong v2 chữ đã đủ. B2 tự tin vào chữ hơn B1, nên FLOOD còn giảm thêm, từ 9/27 xuống 5/27.
2. **"Đề nghị … kiểm tra" là dấu hiệu rác trong v2.**
   - 81% tin v2 chứa "đề nghị (phường | công an | cơ quan | kiểm tra)" là FLOOD (2.196/2.698).
   - Trong holdout, cả 10 tin có cụm này đều hợp lệ.
   - Các tin hợp lệ bị chấm cao nhất ở cả ba mô hình đều có dạng "đề nghị kiểm tra …" hoặc than phiền ngắn ("ồn quá, không chịu nổi nữa"). Logit B1 của chúng từ 2 đến 7, của B2 từ 14 đến 29. Đặc trưng hành vi của chúng bằng 0.

**B3 không thêm thông tin.**

- Hoán vị họ `semantic` không đổi gì trên holdout. Bỏ nó trên test nội bộ cũng vậy.
- Kiểm tra ngưỡng bằng `episode_id` trên 20.000 cặp mỗi loại. Cặp cùng episode chia làm hai cụm:
  - 34% có cos ≥ 0,92, gần như sao chép nguyên văn. Đặc trưng `exact_`/`template_` đã bắt được.
  - Phần còn lại có cos < 0,5: cùng một sự việc nhưng mô tả khác hẳn.
- Cặp khác episode: phân vị 99,9% là 0,54 (ngẫu nhiên) và 0,76 (cùng nhóm, cùng loại cơ sở).
- Mọi ngưỡng từ 0,80 đến 0,95 cho cùng kết quả: bắt 33–36% cặp cùng episode, sai ≤ 0,05%. Ngưỡng 0,92 không cần đổi. Trên dữ liệu này B3 không có vùng "diễn đạt lại" để bắt. Giữ B3 ở dạng tùy chọn.

**Ngưỡng.** Mọi cấu hình đều có FPR holdout 4,4–5,4%, trong khi mục tiêu là 1%. Lý do: tập kiểm định nội bộ tách gần hoàn toàn hai lớp, nên ngưỡng không được chọn trên điều kiện giống thật.

**Hướng tiếp theo, theo mục "Diễn giải" ở § 5.**

1. **Sửa dữ liệu trước (v2 → v3):**
   - FLOOD gồm các tin trông hợp lệ bị lặp, để chỉ hành vi phân biệt được.
   - Cân bằng cách mở đầu trang trọng ("đề nghị kiểm tra", "tôi nghi") giữa tin hợp lệ và tin rác.
   - Thêm tin hợp lệ ngắn, mang cảm xúc.
2. **Thí nghiệm có đối chứng cho style stats khi có B2, với 3 seed.** Lưu cột ngoài mẫu một lần, rồi học lại cây.
3. **Chọn ngưỡng trên tập viết tay riêng**, không dùng lát 80–90% của dữ liệu sinh.
4. **Giữ B2** (ViSoBERT hoặc ứng viên có giấy phép phù hợp). Giữ B3 tắt.

## 9. Tách kết luận nội dung khỏi hành vi (16/12/2026)

### 9.1 Thiết kế

Bản V10 đầu đưa mọi đặc trưng vào một cây, nên `is_spam` phụ thuộc lịch sử người gửi. Bản này tách thành hai mô hình học trên cùng các lát thời gian:

| | Mô hình nội dung | Mô hình hành vi |
|---|---|---|
| Đầu vào | cột của mọi bộ văn bản (`tfidf_*`, `nn_*`), độ dài, đa dạng ký tự, chữ số, giờ gửi (sin, cos) | 21 đặc trưng kho hành vi (người gửi, trùng nguyên văn, khuôn mẫu, 300 m), thêm 4 `sem_*` khi có B3 |
| Đầu ra | `is_spam`, `spam_probability`, `decision` | `behavior.risk`, `behavior.suspicious`, `signals` |
| Ngưỡng | `--max-fpr` (1%) trên lát 80–90% | `--behavior-fpr` (1%) trên lát 80–90%, tính trên mọi tin hợp lệ |

`advisory.level` ghép hai kết luận: `NONE`, `CONTENT_SPAM`, `CONTENT_AND_BEHAVIOR`, `BEHAVIOR_SUSPECT`. Mức `BEHAVIOR_SUSPECT` dành cho tin có nội dung không giống rác nhưng hành vi người gửi đáng ngờ. Đây chỉ là khuyến cáo kiểm tra, không đổi `is_spam`. Lý do được lấy từ đóng góp dương lớn nhất của cây hành vi rồi viết thành câu, vd "5 tin trước đó của người gửi trong 1 giờ". `combined_probability` là hồi quy logistic trên điểm thô của hai cây, chỉ dùng để xếp hàng kiểm tra.

**Bốn cột `*_text_flag_*` không đưa vào cây nào.** Chúng đếm số tin trước đó bị B1 nghi rác. Thử trên holdout cũ với B1:

- Có bốn cột: 30/815 tin hợp lệ bị khuyến cáo (3,7%), dù trần đặt trên tập kiểm định là 0,1%. Cả 30 tin đều có `user_text_flag_24h = 1`: một lần B1 báo nhầm lan sang mọi tin sau của cùng người gửi.
- Bỏ bốn cột: 8/815 (0,98%) ở trần 1%, và vẫn bắt thêm 7 tin FLOOD mà nội dung bỏ sót. FPR holdout khớp với trần chọn trên tập kiểm định. Đây là dấu hiệu hai mô hình đã độc lập.

Kho vẫn tính bốn cột này cho luật cảnh báo trong `alerts.py`.

### 9.2 Kiểm tra lại holdout

| | v2 | `sonnet_1000` |
|---|---|---|
| Thời gian | 01/01–29/06/2026, 667 tin/ngày | 01–14/03/2026 (nằm **trong** giai đoạn v2), 71 tin/ngày |
| Tọa độ | 3 thành phố, 0% thiếu GPS | nội thành Hà Nội, 17,4% thiếu (rác 36%, hợp lệ 14%) |
| Cặp tin liên tiếp của cùng người đi nhanh hơn 120 km/h và xa hơn 2 km | **3,4%** | 0% |
| Tin gửi ban đêm (0–5 giờ): hợp lệ / rác | 11% / 12% | 26% / 8% |

- Tọa độ và thời gian của holdout khả thi về vật lý. Phần không khả thi nằm ở v2.
- **Sai sót lớn hơn nằm ở nhãn.** Các số ở § 8.3–8.4 đo trên `sonnet_1000.csv`. Trong tệp này, 17/27 tin FLOOD thuộc các đợt 3–4 tin. Theo quy tắc v2 (từ 5 tin trong 30 phút), các tin này là hợp lệ. Tệp đã gán lại là `sonnet_1000_flood5.csv`.
- Đã tạo `v9/holdout/sonnet_1000_v2meta.csv` bằng `v9/holdout/remeta.py` (seed 20261216):
  - văn bản và nhãn lấy từ `flood5`;
  - thời gian dời đều 122 ngày, sang 01–14/07/2026, tức sau khi v2 kết thúc. Giờ trong ngày và khoảng cách giữa các tin giữ nguyên;
  - 174 tọa độ thiếu được điền theo trung vị của người gửi (20 tin) hoặc một điểm neo ngẫu nhiên cho mỗi người gửi (154 tin), dao động 20–25 m;
  - kiểm tra: 0 vi phạm tốc độ, FLOOD vẫn đủ 5 tin trong 30 phút.
- Kết quả trên `v2meta` **trùng khớp tuyệt đối** với `flood5`, ở cả cây gộp cũ lẫn mô hình tách. Dời thời gian và điền GPS không đổi điểm của tin nào, vì v2 không có tin thiếu GPS (`gps_missing` luôn bằng 0). Như vậy lệch thời gian và tọa độ không phải nguyên nhân holdout kém.
- Thời gian sau v2 có thêm một ích lợi: có thể phát lại holdout nối tiếp luồng v2, để kho hành vi không bắt đầu trống.

**Bản thứ ba `sonnet_1000_v3meta.csv`** (`v9/holdout/remeta_v3.py`, seed 20261217; ghép người gửi lưu ở `sonnet_1000_v3meta_users.csv`). Mục đích: để holdout thử được cả phần hành vi.

- **Tọa độ** giữ như `v2meta`. Mọi điểm nằm trong vùng Hà Nội của v2. Một nửa cách điểm v2 gần nhất dưới 47 m, nhưng khoảng 10% cách 1,8–3,6 km (giữa các điểm v2 với nhau, 99% dưới 0,11 km). Holdout chỉ trải trong bán kính khoảng 28 km quanh trung tâm, còn v2 Hà Nội tới 73 km.
- **Thời gian** dồn 14 ngày vào 30/06–03/07/2026, ngay sau v2 (6 tin tràn sang 04/07 vì phiên kéo dài qua nửa đêm): 224–279 tin/ngày, gần mật độ Hà Nội của v2 (278 tin/ngày). Mỗi phiên tin của một người (các khoảng cách dưới 6 giờ) giữ nguyên khoảng cách bên trong, và giờ trong ngày của tin đầu phiên không đổi.
- **Người gửi:**
  - 285/318 người gửi holdout được ghép với người gửi v2 ở Hà Nội. Điều kiện: cách dưới 3 km, có tin trong 7 ngày cuối của v2, cùng loại (người gửi rác ghép với người từng gửi rác, người hợp lệ ghép với người chưa từng gửi rác).
  - 93,2% tin holdout thuộc người gửi đã có trong v2.
  - 64 người trong số đó có tin v2 trong 24 giờ trước tin holdout đầu tiên của họ (345 tin).
  - Kiểm tra: 0 cặp di chuyển quá 120 km/h ở chỗ nối v2 → holdout và bên trong holdout; quy tắc FLOOD giữ nguyên, không người hợp lệ nào thành đủ 5 tin trong 30 phút.
  - Đây là kịch bản lạc quan cho phần hành vi: mọi người gửi rác đều là người tái phạm.
- `antispam diagnose --history data/v2/inputs.csv` phát lại 24 giờ cuối của v2 (761 tin) trước holdout.

### 9.3 Số đo B1 (một seed)

| Holdout | Mô hình | Recall | FPR | AP [95%] | Recall có khuyến cáo | Tin hợp lệ bị khuyến cáo |
|---|---|---|---|---|---|---|
| `sonnet_1000` | cây gộp cũ | 0,681 | 4,42% | 0,816 [0,764–0,865] | không áp dụng | không áp dụng |
| `sonnet_1000` | nội dung (tách) | 0,714 | 4,79% | 0,810 [0,759–0,861] | 0,751 (FLOOD 0,37 → 0,63) | 8 (0,98%) |
| `flood5` = `v2meta` | cây gộp cũ | 0,750 | 4,33% | 0,832 | không áp dụng | không áp dụng |
| `flood5` = `v2meta` | nội dung (tách) | **0,786** | 4,69% | 0,831 [0,778–0,882] | 0,786 (FLOOD 10/10 đã bắt bằng nội dung) | 15 (1,8%) |

- Tách ra không làm giảm AP. Recall tăng khoảng 3,5 điểm, FPR tăng khoảng 0,4 điểm, đều nằm trong khoảng tin cậy.
- Trên `flood5`, 15 tin hợp lệ bị khuyến cáo phần lớn là các đợt 3–4 tin vừa được chuyển sang hợp lệ. Khuyến cáo nói đúng sự thật ("4 tin trong vài phút"). Cán bộ quyết định tin đó có phải rác hay không.
- Lỗi còn lại đều nằm ở nội dung: PRANK 0,44, HARASSMENT 0,68, FPR 4,7% từ lối tắt "đề nghị kiểm tra". Hướng sửa vẫn là § 8.4: dữ liệu v3 và tập chọn ngưỡng viết tay.
**B1 trên `v3meta`:**

| Holdout | Nội dung: recall / FPR / AP | AP hành vi | Tin hợp lệ bị khuyến cáo | Khuyến cáo bắt thêm rác |
|---|---|---|---|---|
| `v2meta` | 0,786 / 4,69% / 0,831 | 0,249 | 15/832 | 0/36 |
| `v3meta`, kho trống | 0,786 / 4,69% / 0,831 | 0,322 | 11/832 | 0/36 |
| `v3meta`, phát lại 24 giờ cuối v2 | 0,786 / 4,69% / 0,831 | 0,328 | 11/832 | 0/36 |

- Kết luận nội dung không đổi giữa ba bản. Đây là điều mong đợi sau khi tách: thời gian, tọa độ và người gửi không còn ảnh hưởng tới `is_spam`.
- Phần hành vi có cải thiện khi mật độ giống v2: AP 0,25 → 0,32, khuyến cáo nhầm 15 → 11. Nhưng nó không bắt thêm được tin rác nào mà nội dung bỏ sót. 36 tin bị sót chủ yếu là PRANK và HARASSMENT gửi lẻ, không có dấu hiệu hành vi.
- Phát lại lịch sử v2 gần như không đổi gì, dù 93% tin thuộc người gửi cũ. Nguyên nhân nằm ở kiến trúc: **kho hành vi chỉ nhớ 24 giờ**, nên người gửi cũ chỉ có tác dụng khi họ có tin trong ngày trước đó. Hệ thống chưa có điểm uy tín dài hạn của người gửi. Nếu thêm, nên tính từ kết luận đã được cán bộ xác minh, không tính từ cờ của mô hình, để tránh lặp lại lỗi lan báo nhầm ở § 9.1.
### 9.4 B1 + B2 + B3 theo kiến trúc tách (một seed)

Lượt `private/runs/tach-b1b2b3`: ViSoBERT học trên GPU, tổng 3.030 giây. Cây nội dung có 389 cây, cây hành vi 338 cây. Nguồn nhóm là `tfidf+nn`. Test nội bộ đã bão hòa: nội dung đạt recall 0,994, FPR 0%, AP 1,000.

Holdout `v3meta` (168 rác / 832 hợp lệ). Hai mô hình được chấm trên cùng các tin (`private/tools/paired_split.py`, kết quả ở `private/runs/paired_split_v3meta.json`):

| | B1 | B1 + B2 + B3 |
|---|---|---|
| Nội dung: recall / FPR ở ngưỡng đã chọn | 0,786 / 4,69% | **0,833** / 5,65% |
| AP nội dung [95%] | 0,831 [0,776–0,881] | **0,875** [0,821–0,916] |
| Recall ở FPR holdout 1% / 2% / 5% | 0,524 / 0,524 / 0,810 | **0,607 / 0,679 / 0,821** |
| Recall có khuyến cáo | 0,786 | 0,857 (FLOOD 0,5 → 0,9) |
| Tin hợp lệ bị khuyến cáo | 11/832 | 5/832 (0,6%) |
| AP hành vi (kho trống / phát lại 24 giờ) | 0,322 / 0,328 | 0,345 / 0,353 |
| AP `combined_probability` | 0,846 | 0,883 |

- **Bootstrap theo cặp:** AP nội dung của B1 + B2 + B3 trừ B1 = +0,044 [+0,015; +0,076]. B2 giúp thật, khác với lượt gộp `b1b2b3-default` ở § 8.3, nơi chênh lệch là −0,003 [−0,042; +0,035].
- Recall ở FPR 1% là 0,607, trong khi lượt gộp cũ chỉ được 0,005. Sau khi tách, hiện tượng các tin hợp lệ rơi cùng lá cao nhất với tin rác không còn.
- `combined_probability` hơn điểm nội dung một chút: +0,008 [+0,001; +0,020]. Vì vậy nó có ích để xếp hàng kiểm tra, nhưng không đổi kết luận.
- Ở B2, nội dung chỉ bắt 5/10 tin FLOOD. Khuyến cáo hành vi nâng lên 9/10, đúng vai trò dự kiến khi tách.
- Lỗi còn lại vẫn nằm ở nội dung: FPR 5,65% (ngưỡng chọn trên tập bão hòa), PRANK 0,56. Hướng sửa vẫn theo § 8.4: dữ liệu v3 và tập chọn ngưỡng viết tay. Các so sánh đều chỉ một seed.

### 9.5 Rà soát từng trường đầu vào (23/12/2026)

**Câu hỏi.** Các trường vị trí (`near_*`, `gps_missing`) và một số trường thống kê có thật sự giúp nhận dạng không?

**Lý do nghi ngờ từ dữ liệu.** `data/scripts/build_plan.py` (hàm `pick_loc_rel`) sinh vị trí của tin rác và tin hợp lệ gần như cùng phân phối: tại chỗ 23% so với 25%, gần đó 29% so với 31%, nhà 26% so với 24%. Tọa độ tự nó không mang tín hiệu. `near_*` chỉ gián tiếp bắt các đợt dồn tin, việc mà các trường người gửi và bản sao đã làm.

**Cách đo (B1).** Dùng lại ma trận v2 đã lưu. Đo trên tập kiểm tra v2 (12.000 tin) và holdout v3meta có phát lại 24 giờ lịch sử, gồm bốn phép đo:
- AUC đơn biến;
- gain của cây;
- hoán vị từng cột;
- bỏ từng cột rồi huấn luyện lại, 8 seed (bagging 0,8, feature_fraction 0,9), so sánh theo cặp.

| Nhóm | Gain | Bỏ đi thì AP holdout thay đổi (8 seed) |
|---|---|---|
| Hành vi: `near_n_1h`, `near_users_1h`, `near_same_template_1h`, `gps_missing` | 1,9% | −0,002 ± 0,009 |
| Hành vi: `gps_missing`, `history_limited`, `user_n_1s` (không đổi trên v2), `exact_n_24h` (trùng `exact_n_1h`) | 0 | — |
| Hành vi: bỏ cả hai nhóm trên (21 → 14 cột) | — | +0,003 ± 0,013 |
| Hành vi: `max_trigram_jaccard` | 46,5% | **−0,066 ± 0,005**, phải giữ |
| Nội dung: `sin_hour`, `cos_hour` | 0 | +0,006 ± 0,010 |
| Nội dung: thêm `length`, `char_diversity`, `digit_ratio` | ≈ 0 | **+0,016 ± 0,013** |

Trên holdout, `near_*` đảo chiều (AUC ≈ 0,48). Bỏ từng cột chỉ với một seed làm AP holdout dao động ±0,06 ngay cả với cột có gain 0. Đó là nhiễu do huấn luyện lại, nên phải so sánh theo cặp trên nhiều seed.

**Thay đổi.** Thêm `model.UNUSED_FEATURES`, gồm 12 cột: 5 thống kê văn bản, 4 cột vị trí, `history_limited`, `user_n_1s`, `exact_n_24h`.
- Các cột này vẫn được tính trong `build_matrix`, vẫn dùng cho kho, cảnh báo và đầu ra, nhưng không đưa vào cây nào.
- Cây nội dung chỉ còn các cột của bộ mã hóa văn bản (cùng `upper_ratio` / `accent_ratio` khi bật `--style-stats`).
- Việc tra cứu tin trong bán kính 300 m vẫn giữ, vì `max_trigram_jaccard` và `sem_*` lấy ứng viên so sánh từ đó.

**Huấn luyện lại (holdout v3meta, có lịch sử).** Tập kiểm tra v2 không đổi ở mọi lượt.

| | Bộ trường cũ | Bộ trường mới |
|---|---|---|
| B1: AP nội dung | 0,831 | 0,840 (+0,009 [−0,016; +0,032]) |
| B1: AP hành vi / combined | 0,328 / 0,846 | 0,343 / 0,859 (combined +0,013 [+0,003; +0,026]) |
| B1+B2+B3, cùng một B2: AP nội dung | 0,887 | 0,880 (−0,007 [−0,026; +0,005]) |
| B1+B2+B3: AP hành vi | 0,353 | 0,360 |
| B1+B2+B3: recall / FPR nội dung | 0,786 / 3,73% | 0,792 / 3,61% |
| B1+B2+B3: recall có khuyến cáo | 0,816 | 0,827 |

**Kết luận.**
- Bỏ 12 cột không làm thay đổi độ chính xác: mọi chênh lệch đều trong khoảng tin cậy.
- Mô hình gọn hơn: B1 còn 16 + 14 cột thay vì 21 + 21; B1+B2+B3 còn 33 + 18 thay vì 38 + 25.
- Mô hình bớt phụ thuộc vào những trường mà dữ liệu sinh không cho tín hiệu thật.

**Phát hiện phụ: B2 dao động giữa các lần fine-tune.** Ba lần fine-tune ViSoBERT với cùng cấu hình và cùng seed cho AP holdout của riêng `nn_spam_logit` lần lượt là 0,844, 0,788 và 0,842. Nguyên nhân là GPU không tất định, trong khi dev v2 đã bão hòa nên không chọn được checkpoint ổn định. Mức tăng +0,044 của B1+B2+B3 so với B1 ở § 9.4 vì thế có thể nhỏ hơn trong lượt khác. Cần trung bình nhiều lần fine-tune (hoặc ensemble) và một tập dev không bão hòa trước khi khẳng định.
