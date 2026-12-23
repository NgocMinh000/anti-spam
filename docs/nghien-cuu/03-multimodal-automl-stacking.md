# 03 · Học máy trên bảng có cột văn bản: so sánh các cách ghép Transformer với mô hình cây

| | |
|---|---|
| Tác giả | Xingjian Shi, Jonas Mueller, Nick Erickson, Mu Li, Alexander J. Smola (Amazon Web Services) |
| Nơi công bố | NeurIPS 2021, nhánh Datasets & Benchmarks · [arXiv 2111.02705](https://arxiv.org/abs/2111.02705) |
| Mã nguồn | [benchmark](https://github.com/sxjscience/automl_multimodal_benchmark); [AutoGluon](https://github.com/autogluon/autogluon) |
| Bài toán con của dự án | 5. Kết hợp văn bản và hành vi |
| Đã đọc | Toàn văn, gồm phụ lục A.3–A.4. Phân tích sâu: [12-multimodal-automl-chuyen-sau.md](12-multimodal-automl-chuyen-sau.md) |

## 1. Bài báo giải quyết gì

Dữ liệu thật thường là một bảng gồm cả cột số, cột phân loại và cột văn bản tự do. Khi bài báo ra đời, chưa ai so sánh có hệ thống các cách mô hình hóa loại dữ liệu này. Trước đó người ta thường tin rằng "chỉ cần biến văn bản thành vector rồi đưa vào mô hình bảng là đủ".

Bài báo xây **18 bộ dữ liệu thật**: 5k đến 100k dòng, 1 đến 28 cột văn bản, gồm phân loại và hồi quy. Trong đó có `jigsaw` (bình luận độc hại) và `fake` (tin tuyển dụng giả), là hai bài toán gần với lọc rác. Trên 18 bộ này, bài báo so sánh các chiến lược theo ba giai đoạn.

## 2. Các chiến lược được so sánh

**Giai đoạn 1: mô hình văn bản đơn (Text-Net)**

- So RoBERTa-base với ELECTRA-base. ELECTRA tốt hơn.
- Hai thủ thuật tinh chỉnh:
  - **Giảm learning rate theo độ sâu lớp**: lớp càng gần đầu vào thì lr càng nhỏ, hệ số τ = 0,8 mỗi lớp.
  - **Lấy trung bình trọng số của 3 checkpoint tốt nhất** trên tập kiểm định.
- Phần lớn mức tăng đến từ việc giảm lr theo lớp. Điểm trung bình tăng từ 0,605 lên 0,635.

**Giai đoạn 2: một mạng nơ-ron nhận cả văn bản và bảng**

- **All-Text**: đổi mọi cột thành chuỗi rồi nối lại.
- **Fuse-Early**: nhúng cột bảng vào cùng không gian với token.
- **Fuse-Late**: một nhánh Transformer cho văn bản, một nhánh MLP cho cột bảng, nối ở gần đầu ra.

Fuse-Late tốt nhất nhưng chênh lệch nhỏ (0,664 so với 0,662 và 0,658).

**Giai đoạn 3: ghép mạng nơ-ron với mô hình bảng** (AutoGluon gồm GBDT, ExtraTrees, MLP)

| Chiến lược | Cách làm | Điểm TB | MRR |
|---|---|---|---|
| Pre-Embedding | Embedding của Transformer **chưa tinh chỉnh** làm cột đặc trưng cho cây | 0,593 | 0,11 |
| Text-Embedding | Embedding của Transformer **đã tinh chỉnh** trên nhãn | 0,638 | 0,17 |
| Multimodal-Embedding | Embedding của mạng Fuse-Late | 0,644 | 0,25 |
| Weighted-Ensemble | Trung bình có trọng số các dự đoán; trọng số chọn bằng ensemble selection | 0,676 | 0,25 |
| **Stack-Ensemble** | Một mô hình "stacker" (cây) nhận **dự đoán** của mọi mô hình nền **cùng các cột bảng gốc** | **0,684** | **0,69** |
| AG-Stack, bỏ văn bản | Chỉ dùng cột bảng | 0,407 | 0,09 |
| **AG-Stack + N-Gram** | Văn bản thành **n-gram** đưa vào cây, không dùng Transformer | 0,663 | 0,43 |
| H2O + Pre-Embedding | | 0,572 | 0,09 |

- MRR (mean reciprocal rank, thứ hạng nghịch đảo trung bình) cho biết một phương pháp thường đứng đầu đến mức nào.
- Stack-Ensemble có MRR 0,69, bỏ xa mọi chiến lược khác.

**Kiểm chứng ngoài benchmark.** Chiến lược Stack-Ensemble chạy tự động, không chỉnh tay:

- hạng 1 ở hai cuộc thi MachineHack;
- hạng 2 trên 2.380 đội ở Kaggle Mercari.

## 3. Những phát hiện đi ngược niềm tin phổ biến

1. **Embedding Transformer chưa tinh chỉnh đưa vào cây là cách kém.** N-gram, thậm chí word2vec, còn tốt hơn.
   - Trên `jigsaw`: Pre-Embedding đạt AUC 0,586, N-gram 0,915, Stack-Ensemble 0,967.
   - Nên đưa **dự đoán** của mạng văn bản vào cây, không đưa vector embedding.
2. **Ghép sớm (attention xuyên phương thức) không hơn ghép muộn** kiểu nhiều nhánh.
3. **Mạng nơ-ron đầu-cuối thua xếp chồng.** Xếp chồng là mạng nơ-ron cộng mô hình cây huấn luyện riêng, rồi một stacker gộp lại.
   - Phân tích permutation importance cho thấy mạng nơ-ron **coi nhẹ cột số và cột phân loại**.
   - Cây khai thác các cột đó tốt hơn.
4. Tỉ trọng tín hiệu giữa văn bản và bảng **khác nhau rất nhiều** giữa các bộ dữ liệu. Stack-Ensemble là cách duy nhất tốt đều ở mọi tỉ trọng.

## 4. Đánh giá

**Điểm mạnh**

- 18 bộ dữ liệu thật, mã nguồn công khai, có kiểm chứng ngoài bằng các cuộc thi.
- Thiết kế theo giai đoạn rõ ràng.

**Hạn chế**

- Chia ngẫu nhiên IID, không theo thời gian.
- Không có độ lệch qua nhiều seed.
- Chọn theo từng giai đoạn tuần tự, nên có thể bỏ sót tổ hợp tốt hơn.
- Chỉ có văn bản tiếng Anh.
- Không xét độ trễ suy luận. Stack-Ensemble gồm nhiều mô hình nên chậm hơn.

## 5. Ứng dụng cho AntiSpam

**Kiến trúc V9 đúng mẫu thắng của bài báo**

V9 đưa margin của mô hình văn bản cùng 25 đặc trưng hành vi gốc vào một stacker LightGBM. Đây đúng là Stack-Ensemble: stacker nhận *dự đoán* của mô hình văn bản kèm *cột bảng gốc*. Do đó **không cần đổi kiến trúc tổng thể**, chỉ cần nâng cấp từng thành phần.

**Nâng cấp cụ thể**

| # | Việc | Cơ sở trong bài |
|---|---|---|
| 1 | Thêm **mô hình ngôn ngữ đã tinh chỉnh** (ViSoBERT hoặc PhoBERT, xem [01](01-visobert.md)) làm **mô hình nền thứ hai**. Đưa logit rác và 9 logit nhóm của nó vào LightGBM, **giữ nguyên** margin TF-IDF. | Stack-Ensemble hơn hẳn từng mô hình đơn. N-gram vẫn đóng góp tín hiệu khác Transformer. |
| 2 | **Không** đưa vector embedding 768 chiều vào LightGBM. | Pre-Embedding là cách kém nhất. Embedding tinh chỉnh cũng thua dùng dự đoán. |
| 3 | Khi tinh chỉnh mô hình ngôn ngữ: dùng **lr giảm theo lớp** (τ ≈ 0,8) và **trung bình 3 checkpoint tốt nhất**. | Tăng khoảng 3 điểm trung bình, gần như miễn phí. |
| 4 | **Dự đoán của mô hình nền đưa vào stacker phải là dự đoán ngoài mẫu.** AutoGluon dùng k-fold bagging. V9 dùng fit trên tiền tố thời gian; quy tắc này phải giữ khi thêm mô hình ngôn ngữ: mỗi lát fit lại, hoặc k-fold trong lát. | Nếu stacker thấy dự đoán trong mẫu, nó sẽ tin mô hình văn bản quá mức. |
| 5 | (Tùy chọn) Thử một mạng **Fuse-Late** nhỏ: nhánh văn bản cộng nhánh MLP cho 25 đặc trưng hành vi. Dùng làm thêm một mô hình nền, không thay LightGBM. | Fuse-Late là mạng đơn tốt nhất, nhưng vẫn thua khi đứng một mình. |
| 6 | Báo **permutation importance theo khối**: TF-IDF, mô hình ngôn ngữ, người gửi, nội dung lặp, vị trí, thời gian. | Cho biết tín hiệu nằm ở đâu và phát hiện stacker lệ thuộc một khối. Nối tiếp phân tích ablation của V9. |

**Điểm khác cần lưu ý**

- Bài báo chia dữ liệu IID. Dự án có ràng buộc thời gian và hành vi chỉ nhìn quá khứ.
- Vì vậy mọi so sánh "có hay không có mô hình nền X" phải chạy trên **khung chia theo thời gian** của V9, rồi báo trên holdout độc lập (xem [07](07-tesseract-temporal-bias.md)).
- Độ trễ: thêm mô hình ngôn ngữ làm thời gian xử lý mỗi tin tăng từ khoảng 3 ms lên khoảng 15–30 ms trên CPU. Cần đo trước khi chốt.
