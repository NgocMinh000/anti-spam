# 00 · Tổng hợp và so sánh 7 nghiên cứu: kiến trúc và cách làm cho AntiSpam

Tài liệu này so sánh 7 bài đã đọc toàn văn và rút ra kiến trúc đề xuất cho phiên bản sau V9.

- Danh sách rộng hơn, khoảng 30 bài mới đọc tóm tắt, nằm ở [../nghien-cuu-lien-quan.md](../nghien-cuu-lien-quan.md).
- Phân tích chi tiết từng bài nằm trong các file 01–07 cùng thư mục.
- Ba bài 01–03 được phân tích sâu tới từng tầng của mô hình, kèm kiểm chứng trên dữ liệu v2, trong các file 10–12. Đề xuất cải tiến tầng văn bản và tầng hợp nhất nằm ở [13-de-xuat-tang-van-ban-va-hop-nhat.md](13-de-xuat-tang-van-ban-va-hop-nhat.md).

## 1. Bảy bài và lý do chọn

| # | Bài | Bài toán con | Lý do chọn |
|---|---|---|---|
| [01](01-visobert.md) | ViSoBERT (EMNLP 2023) | Biểu diễn văn bản | Mô hình ngôn ngữ cho văn bản mạng xã hội tiếng Việt; có thí nghiệm bỏ dấu |
| [02](02-vispamreviews-v2-metadata.md) | ViSpamReviews v2 (2024) | Văn bản, loại rác, ghép ngữ cảnh | Bài toán gần nhất: rác tiếng Việt do người dùng viết, có phân loại loại rác |
| [03](03-multimodal-automl-stacking.md) | Multimodal AutoML (NeurIPS 2021) | Ghép văn bản với đặc trưng bảng | Bằng chứng trên 18 bộ dữ liệu thật về cách ghép Transformer với cây |
| [04](04-synchrotrap-coordinated.md) | SynchroTrap (CCS 2014) | FLOOD, nhiều mã | Hệ thống thật ở Facebook phát hiện hành động đồng bộ |
| [05](05-neyman-pearson-umbrella.md) | NP umbrella (Science Advances 2018) | Ngưỡng, REVIEW | Chọn ngưỡng có bảo đảm FPR, nêu đích danh lọc rác |
| [06](06-synthetic-llm-data.md) | Dữ liệu LLM tổng hợp (EMNLP 2023) | Dữ liệu | Khi nào dữ liệu sinh thay được dữ liệu thật |
| [07](07-tesseract-temporal-bias.md) | TESSERACT (USENIX Sec 2019) | Đánh giá, vận hành | Thiên lệch thời gian và nguồn làm kết quả bị thổi phồng |

## 2. So sánh

### 2.1 Mức độ tin cậy của bằng chứng

| | 01 ViSoBERT | 02 ViSpam v2 | 03 AutoML | 04 SynchroTrap | 05 NP | 06 LLM data | 07 TESSERACT |
|---|---|---|---|---|---|---|---|
| Dữ liệu | 5 bộ thật, tiếng Việt | 20k review thật, tiếng Việt | 18 bộ thật, tiếng Anh | Log Facebook thật | Mô phỏng + 2 bộ thật | 10 bộ thật + dữ liệu sinh | 129k app thật |
| Cách chia | Có sẵn (ngẫu nhiên) | Ngẫu nhiên 8:2 | Ngẫu nhiên | Theo thời gian (triển khai) | Ngẫu nhiên, lặp 1.000 lần | Có sẵn hoặc ngẫu nhiên | **Theo thời gian** |
| Lặp/seed | 1, có t-test | **1 seed** | 1 | — | 1.000 mô phỏng | 3 lần | 1 mốc chia |
| Chỉ số chính | Macro-F1 | Macro-F1 | Acc/AUC/R² | **Chỉ precision** | Xác suất vi phạm FPR | Macro-F1 | AUT(F1) |
| Có FPR ở ngưỡng vận hành | Không | Không | Không | Không | **Có, là trọng tâm** | Không | Có (E_max) |
| Mức tin cậy cho dự án | Cao (cùng ngôn ngữ, cùng loại văn bản) | Trung bình (một seed, mức tăng nhỏ) | Cao (rộng, kiểm chứng ngoài) | Trung bình (không có recall, quy mô khác) | Cao (có chứng minh) | Trung bình–cao | Cao |

**Nhận xét**

- Không bài nào đủ một mình. Hai bài tiếng Việt (01, 02) cho biết **mô hình nào** dùng được nhưng đánh giá theo kiểu IID và macro-F1.
- Ba bài 05, 06, 07 cho biết **cách đánh giá và dùng dữ liệu** sao cho con số có ý nghĩa vận hành.
- Hai bài 03 và 04 cho biết **cách ghép** các phần lại với nhau.

### 2.2 Kiến trúc và cách làm: đối chiếu với V9

| Thành phần | V9 | Nghiên cứu nói gì | Kết luận |
|---|---|---|---|
| Bộ mã hóa văn bản | TF-IDF ký tự 3–5 và từ 1–2 + LR | 01: ViSoBERT hơn PhoBERT 2–3 điểm macro-F1 và **mất ít hơn nhiều khi bỏ dấu**. 03: n-gram vẫn đóng góp; embedding đông cứng thua n-gram. Ghi chú trong repo khớp: embedding thua TF-IDF ở tin không dấu. | **Giữ TF-IDF, thêm** mô hình ngôn ngữ tinh chỉnh đầy đủ làm mô hình nền thứ hai |
| Tiền xử lý | Viết thường, NFC, giữ dấu câu và emoji | 01: không tiền xử lý tốt nhất; chuẩn hóa teencode làm **giảm** ở review rác. 02: có tách từ và bỏ stopword (với PhoBERT). | Giữ văn bản thô. Không thêm chuẩn hóa teencode. |
| Ghép văn bản + hành vi | Margin văn bản + 25 đặc trưng vào LightGBM | 03: Stack-Ensemble (dự đoán của mô hình nền + cột gốc → stacker) đứng đầu với MRR 0,69. 02: biến phân loại ghép vào BERT thường giảm. | **Kiến trúc đúng.** Chỉ đưa *dự đoán* của mô hình ngôn ngữ vào cây, không đưa embedding |
| Ngữ cảnh tin trước | Không có (chỉ đếm) | 02: cặp `[u; v; \|u−v\|]` giữa review và mô tả giúp đúng loại rác khó nhất (SPAM-2) | Thêm đặc trưng **cặp tin hiện tại – tin trước** (cùng người gửi, cùng ô lưới) |
| FLOOD | Cây học từ đặc trưng đếm | 04: phát hiện bằng gom cụm, tham số đơn điệu, hậu xử lý thận trọng. 02: tác giả đề xuất luật cho rác hiển nhiên. | **Bộ phát hiện luật + gần trùng** chạy trước, cộng tầng gom cụm theo lô |
| Ngưỡng | Tối đa recall khi FPR kiểm định ≤ 1% | 05: cách này chỉ đạt FPR ≤ α khoảng 50% số lần | **NP umbrella** (α = 1%, δ = 5%) |
| Vùng REVIEW | `min(0,2; ngưỡng/2)` | 05: ngưỡng thứ hai với α₂. 07: rút về cách ly giúp chống suy giảm. | Hai ngưỡng NP có ý nghĩa vận hành |
| Dữ liệu | Sinh bằng mẫu và LLM, nhánh rác riêng | 06: few-shot với mẫu thật +10 điểm; nhãn chủ quan mất 20–40 điểm. 07: hai lớp khác nguồn → học nhầm nguồn. | Sinh few-shot có tin thật làm mẫu, **cùng nguồn cho cả hai lớp**, người viết tay phần chủ quan |
| Đánh giá | Test nội bộ + holdout 1.000 tin | 07: thứ hạng mô hình có thể đảo ngược khi bỏ thiên lệch; dùng AUT. 06: tách theo độ đồng thuận. | Holdout độc lập là thước đo chính; AUT theo lát; nhiều seed |
| Sau triển khai | Chưa có | 07: học chủ động 1% thu phần lớn lợi ích. 04: kẻ tấn công thích nghi sau khoảng 1 tháng. 05: hiệu chỉnh lại ngưỡng. | Vòng lặp hằng tuần: REVIEW → gán nhãn → huấn luyện lại hằng tháng |

### 2.3 Chỗ các bài không đồng thuận, cần tự kiểm chứng

1. **Mô hình học sâu có bền theo thời gian hơn không?**
   - 07: DL bền hơn SVM và RF trong *một* thiết lập, tác giả nói rõ không khái quát.
   - 03: cây khai thác cột số tốt hơn mạng nơ-ron.
   - Cách hiểu: hai kết quả không mâu thuẫn. Mạng nơ-ron giúp phần **văn bản**, cây giữ phần **hành vi**.
   - Cần kiểm chứng bằng AUT trên dữ liệu của dự án.
2. **Tiền xử lý.**
   - 02 tách từ và bỏ stopword cho PhoBERT. 01 cho thấy không tiền xử lý thì tốt hơn với ViSoBERT.
   - Hai bài dùng mô hình khác nhau, nên đây không phải mâu thuẫn thật. Với ViSoBERT: không tiền xử lý.
3. **Bảo đảm của NP và lệch phân phối.**
   - 05 bảo đảm FPR dưới giả định i.i.d. Còn 07 cho thấy dữ liệu bảo mật *luôn* trôi.
   - Hệ quả: NP là điều kiện cần, không đủ. Phải hiệu chỉnh lại định kỳ trên tin thật đã xác nhận.
4. **Mức tăng thực của siêu dữ liệu.**
   - 02 báo +1,6 điểm với một seed. 03 báo lợi ích rõ khi tín hiệu bảng mạnh.
   - Với dự án, ablation V9 cho thấy thời gian và vị trí gần như không đóng góp. Cần đo lại trên v2, nhiều seed, trước khi đầu tư thêm đặc trưng không gian.

## 3. Bài học xuyên suốt

1. **Dữ liệu và cách đánh giá quyết định trước mô hình** (06, 07).
   - Một mô hình tốt hơn trên test nội bộ có thể tệ hơn trên dữ liệu thật.
   - FPR 23,9% của V9 trên holdout là triệu chứng của vi phạm C2 kiểu "nguồn sinh" (07) và dữ liệu sinh kém đa dạng (06). Ngưỡng tốt hơn (05) hay mô hình mạnh hơn (01) đều không sửa được.
2. **Thứ gì định nghĩa bằng luật thì phát hiện bằng luật, có tham số đơn điệu** (02, 04).
   - Gồm FLOOD, gõ bừa, ký tự vô nghĩa.
   - Mô hình học máy dành cho phần chủ quan.
3. **Xếp chồng là kiến trúc đúng; nâng cấp từng mô hình nền thay vì thay kiến trúc** (03).
4. **Bảo đảm thống kê cho lỗi quan trọng nhất** (05). Ngưỡng là quyết định vận hành, phải đi kèm α, δ và cỡ mẫu.
5. **Hệ thống phải có vòng đời** (04, 07): phát hiện → cách ly hoặc REVIEW → gán nhãn ít nhưng đúng chỗ → huấn luyện và hiệu chỉnh lại → theo dõi AUT.

## 4. Kiến trúc đề xuất (V10)

```
Tin mới (văn bản, mã người gửi, thời điểm, GPS)
 │
 ├─[A] Tiền lọc bằng luật ················· (02: luật cho SPAM-3; 04: tham số đơn điệu)
 │     • gõ bừa / chỉ ký hiệu  → NONSENSE (chắc chắn)
 │     • số điện thoại / link trong danh sách chặn (từ tầng E) → ADVERTISING
 │
 ├─[B] Bộ phát hiện đợt (trực tuyến, chỉ nhìn quá khứ) ··· (04)
 │     • khóa C: MinHash-LSH văn bản bỏ dấu, SĐT/link chuẩn hóa, ô lưới
 │     • theo người: ≥5 tin gần trùng / 30' → FLOOD
 │     • theo khóa: ≥5 mã / 10' → FL_MULTI_ID
 │     • đặc trưng: số mã khác nhau trên khóa ở 10'/1h/24h; vị trí tin trong đợt
 │
 ├─[C] Mô hình nền văn bản ················· (01, 03)
 │     • C1 TF-IDF ký tự+từ → LR: margin rác, 9 xác suất nhóm   (giữ nguyên)
 │     • C2 ViSoBERT/PhoBERT tinh chỉnh đa nhiệm, tăng cường bỏ dấu:
 │          logit rác, 5 logit loại rác, 9 logit nhóm
 │          (lr giảm theo lớp τ=0,8; trung bình 3 checkpoint; temperature scaling)
 │     • C3 Bộ mã hóa cặp [u; v; |u−v|] với tin trước cùng người / cùng ô ··· (02)
 │          → cosine, xác suất "tin bổ sung"
 │     (mọi dự đoán đưa vào D là dự đoán ngoài mẫu theo lát thời gian)
 │
 ├─[D] Stacker LightGBM ···················· (03; 07 chỉnh tỉ lệ φ)
 │     đầu vào: đầu ra C1, C2, C3 + đặc trưng B + đặc trưng người gửi
 │     siêu tham số: Optuna trên kiểm định chéo theo thời gian; ràng buộc đơn điệu cho đặc trưng đếm
 │
 ├─[E] Quyết định ··························· (05; 07)
 │     • τ_spam: NP umbrella α₁=1%, δ=5% trên tin hợp lệ gần vận hành nhất
 │     • τ_review: NP α₂ (ví dụ 5%) hoặc theo ngân sách người duyệt
 │     • tin hợp lệ có điểm năng lượng thấp trên 9 nhóm → REVIEW (không đoán nhóm 9)
 │     • nhóm: ngưỡng riêng từng nhóm; nhóm chính theo quy tắc 02 mục 2.1
 │
 └─[F] Vòng đời (theo lô) ··················· (04; 07)
       • hằng ngày: gom cụm SynchroTrap trên log 1–7 ngày → cụm FL_MULTI_ID kéo dài
         → REVIEW + chữ ký (SĐT, link, mẫu câu) về [A]
       • hằng tuần: cán bộ gán 1–2% tin kém chắc nhất (học chủ động)
       • hằng tháng: huấn luyện lại C, D; hiệu chỉnh lại τ bằng NP; báo AUT
```

**Khác biệt chính so với V9**

- [A], [B], [C2], [C3], [F] là mới.
- [D] giữ nguyên kiến trúc, đổi đầu vào và cách chọn siêu tham số.
- [E] đổi cách chọn ngưỡng.

**Độ trễ ước lượng:** C2 trên CPU khoảng 15–30 ms mỗi tin; phần còn lại dưới 5 ms. Cần đo thật.

## 5. Lộ trình thí nghiệm

Mỗi bước so với bước trước trên **holdout độc lập** (`sonnet_1000_flood5.csv`, mở rộng dần), 3 seed. Báo cả AUT theo tuần trên phần test thời gian của v2.

| Bước | Thay đổi | Bài | Chỉ số quyết định | Giữ lại khi |
|---|---|---|---|---|
| E0 | V9 huấn luyện lại trên v2 | — | Mốc: AP, FPR@τ, recall, độ chính xác nhóm, recall FLOOD | — |
| E1 | Cổng dữ liệu: phép thử "đoán nguồn sinh" (C2 mở rộng), Chamfer theo nhãn, kappa 50 tin mỗi nhãn | 06, 07 | AUC đoán nguồn; Chamfer v2 so với holdout | AUC đoán nguồn ≤ 0,6; nhãn có Chamfer thấp được sinh bổ sung |
| E2 | [A] + [B] bộ phát hiện luật và đợt | 02, 04 | Recall FLOOD, FL_MULTI_ID; số tin HN05 bị gắn nhầm | FLOOD ≥ 80%; HN05 nhầm ≤ 2% |
| E3 | [C2] ViSoBERT tinh chỉnh đầy đủ + tăng cường bỏ dấu (so với PhoBERT-v2) | 01, 03 | AP chỉ văn bản; độ chính xác nhóm, tách có dấu và không dấu | Hơn TF-IDF ≥ 3 điểm AP; chênh có dấu/không dấu ≤ 5 điểm |
| E4 | [D] xếp chồng C1 + C2 (+ C3) + B; Optuna theo thời gian | 02, 03 | Recall@FPR ≤ 1%; AUT | Hơn E3, ổn định qua các lát |
| E5 | [E] NP umbrella + REVIEW hai ngưỡng + temperature scaling | 05 | FPR holdout + khoảng tin cậy; tỉ lệ REVIEW | FPR ≤ 5% (09 mục G); REVIEW ≤ ngân sách |
| E6 | Ngưỡng theo nhóm, đầu loại rác, điểm năng lượng | 01, 02 | Macro-F1 nhóm; macro-F1 loại rác | Nhóm ≥ 78% trên holdout |

**Thứ tự:** E1 và E2 trước, vì rẻ và sửa đúng chỗ đang hỏng nhất. E3 cần GPU (T4 đủ), code đã có khung trong `neural.py`.

## 6. Không nên làm

- Không thay LightGBM bằng một mạng đầu-cuối (03).
- Không đưa vector embedding 768 chiều vào cây (03).
- Không chọn mô hình dựa trên test nội bộ của dữ liệu sinh (07).
- Không chuẩn hóa teencode hay ký tự lặp trước mô hình ngôn ngữ (01).
- Không tin một con số từ một seed khi chênh lệch dưới 2 điểm (02).
- Không dùng ViSoBERT trong sản phẩm khi chưa có thỏa thuận giấy phép (01).
- Không để quyết định FLOOD nằm trong cây, nơi người vận hành không chỉnh được (04).
