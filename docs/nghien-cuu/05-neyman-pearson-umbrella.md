# 05 · Phân loại Neyman–Pearson: chọn ngưỡng có bảo đảm báo nhầm

| | |
|---|---|
| Tác giả | Xin Tong (USC), Yang Feng (Columbia), Jingyi Jessica Li (UCLA) |
| Nơi công bố | Science Advances 4(2), eaao1659, 2018 · [arXiv 1608.03109](https://arxiv.org/abs/1608.03109) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623) |
| Phần mềm | Gói R [`nproc`](https://CRAN.R-project.org/package=nproc) |
| Mở rộng | Nhãn nhiễu: Yao, Rava, Tong, James, *Asymmetric error control under imperfect supervision*, JASA 2022 (chưa đọc); bản lý thuyết đầy đủ: Tong, Xia, Wang, Feng, JMLR 2020 |
| Bài toán con của dự án | 6. Ngưỡng và vùng REVIEW |
| Đã đọc | Toàn văn, gồm chứng minh Mệnh đề 1 ở phụ lục |

## 1. Bài báo giải quyết gì

Nhiều ứng dụng, **trong đó bài báo nêu đích danh lọc rác**, có một loại lỗi quan trọng hơn loại kia. Với AntiSpam, đó là **gắn rác cho một phản ánh thật (FPR)**. Cách quen dùng là chọn ngưỡng sao cho FPR *thực nghiệm* trên tập kiểm định ≤ α. Bài báo chỉ ra cách này **không** bảo đảm FPR thật ≤ α:

> Mô phỏng 1: hai phân phối Gauss, n = 1.000, α = 5%, lặp 1.000 lần. Chọn ngưỡng nhỏ nhất có FPR thực nghiệm ≤ α thì chỉ **khoảng một nửa** số lần có FPR thật ≤ α. Dùng kiểm định chéo 5 phần cũng vậy, vẫn khoảng một nửa.

Lý do: ngưỡng chọn vừa đúng α trên một mẫu hữu hạn sẽ dao động quanh α, nên khoảng 50% số lần nằm phía trên.

V9 hiện dùng đúng cách "thực nghiệm" này: tối đa recall khi FPR kiểm định ≤ 1%.

## 2. Cách làm: thuật toán "umbrella"

**Mục tiêu** là xác suất FPR thật vượt α không quá δ:

  `P[ FPR(ŷ) > α ] ≤ δ`  (mặc định α = 0,05; δ = 0,05)

**Các bước**

1. Chia các mẫu lớp 0 (với dự án là **tin hợp lệ**) làm hai nửa. Huấn luyện bộ chấm điểm f trên nửa đầu cộng toàn bộ lớp 1. Nửa sau, gồm n tin, **không dùng để huấn luyện**.
2. Chấm điểm n tin để riêng, sắp tăng dần: t(1) ≤ … ≤ t(n).
3. Với mỗi hạng k, cận trên của xác suất vi phạm là

   `v(k) = Σ_{j=k..n} C(n,j) (1−α)^j α^(n−j)`

   (Mệnh đề 1, **không cần giả định gì về phân phối hay về bộ phân loại**).
4. Chọn `k* = min{k : v(k) ≤ δ}` và đặt ngưỡng `τ = t(k*)`.
5. (Tùy chọn) Lặp B lần chia ngẫu nhiên rồi bỏ phiếu đa số. Mô phỏng cho thấy cách này vẫn giữ bảo đảm và giảm độ dao động của FNR.

**Cỡ mẫu tối thiểu** là `n ≥ log δ / log(1−α)`.

- α = δ = 0,05 → 59 tin.
- α = 0,05, δ = 0,1 → 29 tin.

**NP-ROC band.** Trục ngang là *cận trên có xác suất cao* của FPR, trục dọc là khoảng tin cậy của recall. Dùng để:

- chọn α dựa trên dữ liệu;
- so sánh hai mô hình: mô hình A thắng ở α nếu cận dưới của A cao hơn cận trên của B.

**Mở rộng cho nhiều lớp.** Đặt ngưỡng theo thứ tự ưu tiên lớp, mỗi lớp có α riêng.

## 3. Kết quả

- **Mô phỏng.** Bộ phân loại NP có FPR ≤ α với xác suất ≥ 1 − δ. Hai cách thực nghiệm và kiểm định chéo chỉ đạt khoảng 50%.
- **Dữ liệu cảnh báo diệt chủng** (6.365 quan sát, chỉ 60 thuộc lớp quan trọng). NP-ROC so sánh RF, penLR, SVM. RF trội, và band gợi ý chọn α khoảng 0,2.
- **Dữ liệu u nguyên bào thần kinh** (498 mẫu, 43k gen). Chia ngẫu nhiên 100 lần: FPR thực nghiệm trên test nằm dưới α với xác suất cao. Đổi lại FNR lớn hơn.

## 4. Đánh giá

**Điểm mạnh**

- Bảo đảm không cần giả định phân phối, áp dụng cho mọi bộ chấm điểm (LR, cây, mạng nơ-ron, LightGBM).
- Cách làm đơn giản: chỉ cần thống kê thứ tự.

**Hạn chế mà tác giả tự nêu**

- **Cần dữ liệu i.i.d. và đồng nhất.** Bảo đảm mất nếu phân phối tin hợp lệ lúc vận hành khác với tập để riêng.
- Không có bảo đảm tối ưu cho FNR.
- Tốn một nửa dữ liệu lớp 0 cho việc chọn ngưỡng.

**Hạn chế khác**

- Bảo đảm dựa trên *nhãn đúng*. Nếu tập để riêng có tin hợp lệ bị gán nhầm là rác, hoặc ngược lại, bảo đảm sai lệch. Đó là lý do có bài mở rộng cho nhãn nhiễu (Yao và cs., 2022).

## 5. Ứng dụng cho AntiSpam

**Con số cụ thể** cho α = 1%, δ = 5%:

| Số tin hợp lệ để riêng (n) | Hạng k* | FPR thực nghiệm tại ngưỡng chọn |
|---|---|---|
| 299 | (tối thiểu) | 0% (phải lấy điểm cao nhất) |
| 1.000 | 996 | 0,4% |
| 2.000 | 1.988 | 0,6% |
| 5.000 | 4.962 | 0,76% |
| 10.000 | 9.917 | 0,83% |

Nghĩa là để *bảo đảm* FPR ≤ 1% với độ tin 95%, ngưỡng phải đặt sao cho FPR trên tập hiệu chỉnh chỉ khoảng **0,4–0,8%**. Recall sẽ giảm một chút: đó là cái giá của bảo đảm. Tập hiệu chỉnh càng lớn, cái giá càng nhỏ.

**Việc cần làm**

1. **Thay `choose_threshold`** trong `antispam/evaluation.py` (hoặc nơi đang chọn ngưỡng) bằng umbrella:
   - Đầu vào: điểm của tin hợp lệ trong lát kiểm định cuối (V9 đang có lát 80–90%), α, δ.
   - Đầu ra: ngưỡng `t(k*)`.
   - Khoảng 15 dòng Python với `scipy.stats.binom.sf`.
   - Báo kèm `α`, `δ` và n để người vận hành hiểu bảo đảm.
2. **Dùng NP-ROC band** thay đường ROC khi so sánh mô hình (TF-IDF, ViSoBERT, xếp chồng). Chỉ nói "mô hình A hơn B" ở mức α vận hành nếu band không chồng lên nhau.
3. **Vùng REVIEW cũng có thể chọn bằng cùng cơ chế:**
   - ngưỡng trên `τ_spam` có α₁ = 1%, tức hiếm khi gắn rác cho tin thật;
   - ngưỡng dưới `τ_review` có α₂ lớn hơn, ví dụ 5%, tức tối đa 5% tin hợp lệ bị đưa vào hàng chờ người duyệt.

   Hai ngưỡng có ý nghĩa vận hành rõ ràng, thay cho công thức `ngưỡng/2` hiện tại.
4. **Đa lớp.** Dùng cách mở rộng của bài cho thứ tự ưu tiên *hợp lệ > REVIEW > rác*, không cần tách thành nhiều bài toán nhị phân.

**Giới hạn khi áp dụng: chỗ quan trọng nhất**

- **Bảo đảm chỉ đúng nếu tập hiệu chỉnh giống dữ liệu vận hành.** Với V9, FPR trên holdout độc lập là 23,9%. Lý do không phải ngưỡng chọn kém, mà **phân phối dữ liệu sinh khác phân phối tin viết độc lập**: giả định i.i.d. bị vi phạm nặng. Umbrella **không sửa được** chuyện này.
- Vì vậy:
  - Tập hiệu chỉnh nên lấy từ dữ liệu **gần với vận hành nhất**: tin thật khi đã có, hoặc holdout viết độc lập, không lấy từ dữ liệu sinh.
  - Khi chạy thật, **hiệu chỉnh lại định kỳ** (ví dụ mỗi tháng) trên tin hợp lệ đã được cán bộ xác nhận. Mẫu tối thiểu chỉ khoảng 300 tin, dễ đạt.
  - Theo dõi FPR thực tế theo tuần. Nếu FPR vượt α liên tục, đó là tín hiệu dữ liệu đã trôi (xem [07](07-tesseract-temporal-bias.md)).
- **Nhãn nhiễu.** Tin hợp lệ trong tập hiệu chỉnh nên được người kiểm tra. Nếu dùng nhãn tự động, xem bài mở rộng của Yao và cs. (2022).
