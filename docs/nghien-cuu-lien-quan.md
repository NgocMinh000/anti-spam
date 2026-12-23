# Nghiên cứu liên quan cho từng bài toán con của AntiSpam

Tài liệu này tách hệ thống V9 thành 7 bài toán con. Với mỗi bài toán, tài liệu nêu:

- điểm yếu của V9, dựa trên số liệu đã đo;
- các nghiên cứu liên quan và ý chính của từng bài;
- điều dự án nên học hoặc thử;
- cách kiểm chứng.

Phần cuối là thứ tự thí nghiệm đề xuất.

> **Phân tích sâu.** Bảy bài có tính ứng dụng cao nhất đã được đọc toàn văn và phân tích riêng trong [nghien-cuu/](nghien-cuu/00-tong-hop.md). Thư mục đó có cả bản so sánh và kiến trúc đề xuất.

> **Mức độ kiểm chứng.** Thông tin về các bài báo lấy từ tóm tắt và trang công bố, chưa đọc hết toàn văn. Các con số là số do chính tác giả báo cáo. Trước khi trích dẫn chính thức, cần mở bản PDF.

---

## 0. Tóm tắt

| # | Bài toán con | V9 đang làm | Hướng nên thử (xếp theo ưu tiên) |
|---|---|---|---|
| 1 | Biểu diễn văn bản tiếng Việt ngắn, nhiễu, không dấu | TF-IDF ký tự và từ + hồi quy logistic | Tinh chỉnh đầy đủ PhoBERT hoặc ViSoBERT đa nhiệm trên GPU, kèm tăng cường dữ liệu bỏ dấu. Giữ TF-IDF làm mốc so sánh và làm đặc trưng bổ sung. |
| 2 | Gán 9 nhóm đa nhãn và chọn nhóm chính | 9 bộ LR một-chọi-phần-còn-lại, ngưỡng chung 0,5 | Phân tầng rõ (rác → loại rác; hợp lệ → nhóm), ngưỡng riêng cho từng nhóm, hàm mất mát bất đối xứng |
| 3 | Gửi lặp và hành vi người gửi | 25 đặc trưng đếm, Jaccard trigram | Bộ phát hiện đợt bằng luật và SimHash/MinHash hoặc embedding, chạy trước mô hình; phát hiện nhiều mã theo kiểu "hành động đồng bộ" |
| 4 | Không gian, thời gian, uy tín nguồn | Lưới 300 m, cửa sổ 1 giờ | Uy tín người gửi có làm trơn; không để uy tín quyết định một mình |
| 5 | Kết hợp văn bản và hành vi | LightGBM trên 41 đặc trưng | Giữ kiến trúc xếp chồng (có cơ sở). Tìm siêu tham số bằng kiểm định chéo theo thời gian, báo cáo độ dao động. |
| 6 | Xác suất, ngưỡng, vùng REVIEW | Platt một lần; ngưỡng để FPR kiểm định ≤ 1% | Ngưỡng Neyman–Pearson có bảo đảm xác suất; thiết kế REVIEW theo phân loại có từ chối; điểm phát hiện tin ngoài miền |
| 7 | Dữ liệu tổng hợp, nhãn, cách đánh giá | Sinh bằng mẫu và LLM; chia theo thời gian | Đo "dấu vết sinh dữ liệu" bằng mô hình nhìn một phần; dò nhãn sai bằng confident learning; đánh giá suy giảm theo thời gian |

**Kết luận chung.** Kiến trúc *mô hình văn bản → điểm số → cây tăng cường cùng đặc trưng hành vi* có cơ sở trong nghiên cứu (mục 5). Những chỗ còn thiếu cơ sở là:

- **Mô hình văn bản yếu.** Các bài trên dữ liệu mạng xã hội tiếng Việt đều cho thấy mô hình ngôn ngữ huấn luyện riêng cho tiếng Việt thắng.
- **Ngưỡng không có bảo đảm thống kê.**
- **Siêu tham số chọn tay.**
- **Dữ liệu mang dấu vết của quá trình sinh.** Đây là lỗi nặng nhất, đã nêu trong [09-sua-v1-thanh-v2.md](../data/09-sua-v1-thanh-v2.md).

Mọi so sánh mô hình chỉ có ý nghĩa khi đo trên tập holdout viết độc lập (`v9/holdout`), không đo trên test nội bộ.

---

## 1. Biểu diễn văn bản tiếng Việt ngắn, nhiễu, không dấu

**Điểm yếu của V9**

- TF-IDF không hiểu từ đồng nghĩa hay cách diễn đạt mới. Trên holdout, độ chính xác nhóm chỉ đạt 71%. Với tin không dấu, con số này còn 63,8% khi huấn luyện trên v1.
- Khi văn bản không nêu bằng chứng, độ chính xác nhóm chỉ còn 38,4%.
- Repo đã có SetFit và PhoBERT trong [neural.py](../antispam/neural.py). Tuy nhiên các lần chạy trong `artifacts/v9-small` và `artifacts/v9-mid` chỉ dùng 2.000 dòng, 1 epoch, CPU, mở 2 lớp, nên **chưa thể kết luận** mô hình nào hơn.
  - PhoBERT đạt AP kiểm định 0,775 và recall 67,9%.
  - SetFit đạt AP 0,792 và recall 70,4%.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **SMTCE** (Nguyen và cs., PACLIC 2022) — [arXiv 2209.10482](https://arxiv.org/abs/2209.10482) | Bộ đánh giá phân loại văn bản mạng xã hội tiếng Việt, gồm 4 tác vụ. So mBERT, XLM-R, DistilmBERT với PhoBERT, viBERT, vELECTRA. | Mô hình đơn ngữ tiếng Việt thắng mô hình đa ngữ trên **mọi** tác vụ. Thân SetFit hiện tại là `paraphrase-multilingual-MiniLM`, tức mô hình đa ngữ, nên là lựa chọn yếu. |
| **ViSoBERT** (Nguyen và cs., EMNLP 2023) — [arXiv 2310.11166](https://arxiv.org/abs/2310.11166) | Huấn luyện trước trên bài viết và bình luận Facebook, TikTok, YouTube. Xử lý teencode, emoji và tin không dấu tốt hơn. Vượt các mô hình trước trên 5 tác vụ, trong đó có phát hiện review rác, dù ít tham số hơn. | Văn bản người dân gửi giống mạng xã hội hơn giống báo chí. **Giấy phép chỉ cho nghiên cứu**: phải hỏi tác giả trước khi triển khai thật. PhoBERT-base-v2 hoặc bản mở của BKAI là phương án dự phòng. |
| **ViSpamReviews** (Van Dinh và cs., ACIIDS 2022) — [arXiv 2207.14636](https://arxiv.org/abs/2207.14636); bản v2 [2405.13292](https://arxiv.org/abs/2405.13292) | Phát hiện review rác trên sàn thương mại điện tử tiếng Việt. Nhị phân: PhoBERT đạt macro-F1 88,9%. Loại rác: 72,2%. Bản v2 thêm siêu dữ liệu (ngành hàng) và tăng khoảng 1,6 điểm. | (a) Bài toán gần nhất với dự án: rác nhị phân dễ, **phân loại loại rác khó hơn nhiều**. (b) Ghép siêu dữ liệu với văn bản giúp, giống cách V9 ghép hành vi. (c) Có thể dùng làm dữ liệu tiền tinh chỉnh cho nhánh quảng cáo. |
| **SetFit** (Tunstall và cs., 2022) — [arXiv 2209.11055](https://arxiv.org/abs/2209.11055) | Tinh chỉnh sentence-transformer bằng cặp câu tương phản, rồi huấn luyện đầu phân loại. Mạnh khi có ít nhãn. | Hợp với **nhóm hiếm và kiểu rác con hiếm** (vài chục mẫu). Với hàng chục nghìn tin, tinh chỉnh đầy đủ thường hơn. Cần đổi thân sang mô hình tiếng Việt. |
| **VN-MTEB** (Pham và cs., EACL Findings 2026) — [arXiv 2507.21500](https://arxiv.org/abs/2507.21500) | 41 bộ dữ liệu, 6 tác vụ, 18 mô hình embedding trên tiếng Việt. | Dùng làm căn cứ chọn mô hình embedding cho phát hiện gần trùng (mục 3) và cho đầu kNN. Nên xem bảng phân loại và gom cụm trước khi chọn. |
| **Độ bền với teencode, lỗi gõ, bỏ dấu** — [arXiv 2610.31422](https://arxiv.org/abs/2610.31422) | Tạo 3 loại nhiễu. Bỏ dấu làm thay đổi 98% câu và 18% ký tự, nặng nhất trong 3 loại. | Bỏ dấu là nhiễu nặng nhất, khớp với kết quả tin không dấu kém nhất của dự án. *Mới đọc phần trích, cần đọc toàn văn.* |
| **Khôi phục dấu tiếng Việt** — [arXiv 1709.07104](https://arxiv.org/abs/1709.07104); [PACLIC 2020](https://aclweb.org/anthology/2020.paclic-1.9.pdf) | Coi khôi phục dấu như dịch máy. Mô hình RNN ký tự kèm mô hình ngôn ngữ đạt khoảng 97,7% độ chính xác. | Có hai cách: khôi phục dấu trước khi phân loại, hoặc huấn luyện trên cả hai dạng. Cách thứ hai đơn giản hơn và tránh lỗi dây chuyền. |

**Đề xuất**

1. **Tinh chỉnh đầy đủ một mô hình đa nhiệm trên GPU (T4).** Mô hình gồm 1 logit rác, 9 logit nhóm và có thể thêm logit cho `spam_type`.
   - Ứng viên: PhoBERT-base-v2 (cần tách từ), ViSoBERT (không cần tách từ, giấy phép nghiên cứu) và `bkai-foundation-models/vietnamese-bi-encoder`.
   - Cấu hình: toàn bộ dữ liệu v2, 3–5 epoch, max_length 128, chọn epoch theo tập kiểm định thời gian.
   - Code đã có trong `neural.py`; chỉ cần chạy đúng quy mô.
2. **Tăng cường bỏ dấu.** Với mỗi tin huấn luyện, thêm một bản bỏ dấu (ví dụ 30–50% số tin). Dữ liệu thật sẽ có nhiều tin không dấu, và bài 2610.31422 cho thấy đây là nhiễu nặng nhất.
3. **Giữ TF-IDF.** Dùng nó làm mốc so sánh và đưa margin TF-IDF thành **một đặc trưng nữa** vào LightGBM. Hai cách biểu diễn bổ sung nhau: ký tự n-gram bắt được tên miền bị lách và số điện thoại.
4. **Kiểm chứng.** Trên holdout, so 4 cấu hình: TF-IDF, mô hình ngôn ngữ, cả hai, và có hoặc không tăng cường. Báo AP, FPR tại ngưỡng, độ chính xác nhóm, và tách riêng tin có dấu với tin không dấu. Chạy 3 seed và báo độ lệch.

---

## 2. Gán 9 nhóm đa nhãn và chọn nhóm chính

**Điểm yếu của V9**

- 9 bộ LR độc lập dùng chung ngưỡng 0,5 cho nhãn phụ.
- Nhóm chính là nhóm có xác suất cao nhất, không theo quy tắc chọn nhóm chính ở [02 mục 2.1](../data/02-dinh-nghia-nhan.md): nói rõ yêu cầu → kể chi tiết nhất → nêu trước.
- Độ tin cậy trung bình trên v1 chỉ 0,279.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Phân loại phân tầng** (Silla & Freitas, DMKD 2011) — [PDF](https://www.cs.kent.ac.uk/people/staff/aaf/pub_papers.dir/DMKD-J-2010-Silla.pdf); thư viện [HiClass](https://github.com/scikit-learn-contrib/hiclass) | Phân loại các cách làm theo tầng. Một cách là "một bộ phân loại cho mỗi nút cha" (LCPN). | Nhãn của dự án vốn là cây: *rác / hợp lệ* → *loại rác* (5) hoặc *nhóm* (9) → kiểu con. Huấn luyện đầu nhóm **chỉ trên tin hợp lệ** (V9 đã có mặt nạ BCE trong PhoBERT) và thêm đầu `spam_type` chỉ trên tin rác. Các cảnh báo nhờ vậy dùng được loại rác, không chỉ nhị phân. |
| **Asymmetric Loss** (Ridnik và cs., ICCV 2021) — [arXiv 2009.14119](https://arxiv.org/abs/2009.14119) | Bài toán đa nhãn có ít nhãn dương và nhiều nhãn âm. Hàm mất mát giảm trọng số cho mẫu âm dễ và bỏ qua nhãn âm có thể bị gán sai. | Nhãn phụ (`categories_extra`) thường bị người gán **bỏ sót**, tức là nhãn âm sai. ASL thay được BCE trong đầu nhóm của mô hình ngôn ngữ. |

**Đề xuất**

1. **Ngưỡng riêng cho từng nhóm.** Chọn ngưỡng trên tập kiểm định thời gian để tối đa F1 cho từng nhóm, thay cho ngưỡng 0,5 chung.
2. **Tách "nhóm chính" và "tập nhóm".** Đầu đa nhãn quyết định *tập nhóm*. Nhóm chính chọn theo quy tắc 2.1. Có thể học quy tắc này bằng một đầu softmax riêng chỉ trên tin có từ 2 nhóm trở lên, khi dữ liệu v2 có đủ tin như vậy.
3. **Báo cáo theo từng nhóm.** Thêm ma trận nhầm lẫn 9×9 và độ chính xác theo nhóm. Các cặp hay nhầm đã ghi trong 02 (1↔2, 5↔7…) là nơi cần thêm dữ liệu đối chứng.

---

## 3. Gửi lặp (FLOOD) và hành vi người gửi

**Điểm yếu của V9**

- Trên holdout, mô hình huấn luyện trên v1 chỉ bắt 7 trong 27 tin FLOOD.
- FLOOD có định nghĩa **tất định**: ≥ 5 tin gần giống trong ≤ 30 phút. Học định nghĩa đó qua cây từ dữ liệu sinh lệch (đợt trung vị 12 tin trong 80 giây) là đi đường vòng.
- Đo gần trùng bằng Jaccard trigram không bắt được tin **cùng ý khác chữ**.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Detecting Spammers on Twitter** (Benevenuto và cs., CEAS 2010) — [PDF](https://homepages.dcc.ufmg.br/~adrianov/titular/anais/63.pdf) | Kết hợp đặc trưng nội dung và hành vi người dùng trong SVM. Bắt được khoảng 70% kẻ gửi rác, giữ đúng khoảng 96% người thường. | Kết hợp nội dung và hành vi là cách làm chuẩn, giống V9. |
| **Yang và cs. (2011/2013), Fighting Twitter spam** — [PDF](https://people.engr.tamu.edu/guofei/paper/FightingTwitterSpam_TIFS13.pdf) | Kẻ gửi rác né đặc trưng cũ bằng cách **đăng nhiều tin cùng ý khác chữ**. Tác giả thêm đặc trưng về thời gian và mức tự động hóa. | Chính là kiểu `FL_VARIANT`. Cần độ đo gần trùng **theo nghĩa** (embedding), không chỉ theo ký tự. |
| **Near-duplicate: SimHash** (Charikar; Manku và cs., WWW 2007) — [PDF](https://www.www2007.cpsc.ucalgary.ca/papers/paper215.pdf); **MinHash** (Broder) — [PDF](https://www.cs.princeton.edu/courses/archive/spr05/cos598E/bib/CPM%202000.pdf) | Dấu vân tay nhỏ cho văn bản; tìm gần trùng bằng khoảng cách Hamming (SimHash) hoặc Jaccard ước lượng (MinHash + LSH) ở quy mô hàng tỉ tài liệu. | Thay vòng so Jaccard trên tối đa 512 tin mỗi khóa bằng chỉ mục MinHash-LSH, nhanh và đủ rộng để tìm gần trùng **xuyên người gửi** (FL_MULTI_ID). |
| **CopyCatch** (Beutel và cs., WWW 2013) — [Meta](https://ai.meta.com/research/publications/copycatch-stopping-group-attacks-by-spotting-lockstep-behavior-in-social-networks/); **SynchroTrap** (Cao và cs., CCS 2014) — [PDF](https://cse.sc.edu/~huangct/CSCE813F15/SynchroTrap-ccs14.pdf) | Tìm nhóm tài khoản hành động **đồng bộ**: cùng thao tác trong cửa sổ thời gian hẹp. SynchroTrap nới lỏng thành "đồng bộ lỏng" và phát hiện hơn 2 triệu tài khoản độc hại trong một tháng. | Mô hình đúng cho `FL_MULTI_ID`: gom cụm theo *(nội dung gần trùng, cửa sổ 10 phút, vị trí)* thay vì đếm theo từng người. Kẻ tấn công sẽ giãn thời gian để né, nên cần đặc trưng nhiều thang thời gian. |
| **Phát hiện đợt bùng nổ** (Kleinberg, KDD 2002) — [trang](https://cs.cmu.edu/~wcohen/10-802/fixed/Kleinberg%2C_KDD_2002.html) | Mô hình dòng sự kiện bằng automaton nhiều mức cường độ; tìm đợt bằng quy hoạch động; đợt lồng nhau. | Mức độ bùng nổ theo người gửi và theo cụm nội dung là đặc trưng tốt hơn "số tin trong 30 phút" cố định. Dùng được làm đặc trưng cho cảnh báo. |

**Đề xuất**

1. **Tách FLOOD thành bộ phát hiện đợt chạy trước mô hình.** Bộ này dùng luật đúng định nghĩa 1.3 và gần trùng bằng MinHash hoặc embedding.
   - Đầu ra là cờ `in_flood_episode`, kích thước đợt và vị trí tin trong đợt.
   - Lý do: nhãn FLOOD được định nghĩa bằng luật, nên luật cho kết quả chính xác và giải thích được. Mô hình chỉ cần học các ca nằm ở ranh giới.
   - Lưu ý: hệ thống chỉ nhìn quá khứ, nên tin thứ 1–4 của đợt chưa biết sẽ có đợt. Cần báo riêng "tin đầu đợt", như 02 đã ghi.
2. **Gần trùng theo hai tầng.** Tầng một: MinHash trên ký tự 3–5-gram đã bỏ dấu, rẻ. Tầng hai: cosine embedding cho cặp ứng viên, bắt `FL_VARIANT`.
3. **Thêm đặc trưng đồng bộ đa người gửi:** số mã khác nhau trong cụm gần trùng ở 10 phút, 1 giờ và 24 giờ; độ tập trung vị trí của cụm.
4. **Kiểm chứng.** Trên holdout đã gán lại `sonnet_1000_flood5.csv`, báo recall FLOOD, recall FL_MULTI_ID và số tin hợp lệ HN05 (2–4 tin) bị gắn nhầm FLOOD.

---

## 4. Không gian, thời gian và uy tín nguồn

**Điểm yếu của V9**

- Ablation trên v1: bỏ đặc trưng thời gian hay vị trí gần như không đổi kết quả. Đặc trưng người gửi chỉ thêm khoảng 1 điểm recall.
- Lý do có thể là dữ liệu sinh không mã hóa tín hiệu không gian thật, hoặc đặc trưng chưa đúng.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Độ tin cậy báo cáo ngập trên Waze** (Praharaj và cs., TRR 2021) — [NSF PAR](https://par.nsf.gov/biblio/10291591) | Hồi quy logistic dùng báo cáo ngập của thành phố làm nhãn thật, cộng đặc trưng địa hình và môi trường, để chấm độ tin cậy báo cáo Waze. Độ chính xác 90,5%. | Tín hiệu vị trí có ích khi gắn với **ngữ cảnh địa điểm**: ở đây là địa hình; với dự án là mật độ cơ sở kinh doanh hoặc lịch sử vi phạm khu vực. Tọa độ thô thì không đủ. |
| **Collective Obfuscation and Crowdsourcing** — [arXiv 2208.06405](https://arxiv.org/abs/2208.06405) | Phân tích nhật ký báo cáo không khẩn cấp: tin rác thường **dài hơn và lan man hơn** về ngữ nghĩa. Tác giả cảnh báo chiến dịch dùng LLM sẽ khiến tin rác giống tin thật hơn. | (a) Đặc trưng "độ phân tán ngữ nghĩa" trong tin có thể giúp với PRANK và HARASSMENT. (b) Holdout nên có tin rác viết bởi LLM giỏi để thử độ bền. |
| **Hệ thống báo cáo qua di động** — [Springer](https://rd.springer.com/chapter/10.1007%252F978-3-030-33582-3_71) | Uy tín người dùng có thể thất bại: người uy tín cao vẫn gửi báo cáo sai có chủ đích. | Không để đặc trưng người gửi quyết định một mình. 09 mục D đã yêu cầu 5–10% người dùng có cả hai nhãn; đây là cơ sở cho yêu cầu đó. |
| **Uy tín nguồn cho sự kiện giao thông** — [Sensors 2019](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6695727/) | Phát hiện sự kiện từ báo cáo cộng đồng đồng thời chấm uy tín nguồn. | Uy tín nên cập nhật dần theo kết quả xử lý (đúng hoặc sai), không chỉ theo số tin đã gửi. |

**Đề xuất**

1. **Uy tín người gửi có làm trơn kiểu Bayes:** `(số tin rác đã xác nhận + a) / (số tin + a + b)`. Người mới nhận giá trị tiên nghiệm, không nhận 0. Điều này cần kết quả xác minh từ cán bộ, nên đây là việc của giai đoạn triển khai.
2. **Giữ đặc trưng vị trí nhưng gắn ngữ cảnh:** số báo cáo hợp lệ trước đó tại ô lưới, và có cơ sở kinh doanh trong bán kính hay không (nếu có dữ liệu). Bỏ các đặc trưng ablation cho thấy vô dụng để mô hình gọn hơn.
3. **Kiểm chứng.** Chỉ đánh giá được trên dữ liệu thật hoặc kịch bản hành vi trong v2 (09 mục D2). Báo ablation theo từng khối đặc trưng trên holdout.

---

## 5. Kết hợp văn bản và hành vi (xếp chồng LightGBM)

**Điểm yếu của V9**

- Siêu tham số (160 cây, 15 lá, độ sâu 5, lr 0,05) đặt tay, không có tìm kiếm hay khoảng tin cậy.
- Chưa có báo cáo độ dao động theo seed hay theo lát thời gian.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Multimodal AutoML cho bảng có cột văn bản** (Shi, Mueller và cs., NeurIPS 2021) — [arXiv 2111.02705](https://arxiv.org/abs/2111.02705) | 18 bộ dữ liệu thật có cả cột văn bản và cột số. Cách tốt nhất là **xếp chồng mô hình bảng với Transformer đa phương thức**. Biểu diễn văn bản đơn giản có khi thắng embedding. | Hướng kiến trúc của V9 đúng. Cải tiến nằm ở **mô hình văn bản mạnh hơn** đưa điểm vào tầng xếp chồng, và ở việc giữ cả TF-IDF lẫn mô hình ngôn ngữ (mục 1). |
| **Cây vẫn thắng học sâu trên dữ liệu bảng** (Grinsztajn và cs., NeurIPS 2022) — [arXiv 2207.08815](https://arxiv.org/abs/2207.08815) | 45 bộ dữ liệu: cây tăng cường thắng mạng nơ-ron trên dữ liệu bảng cỡ vừa. Cây học tốt hàm bất thường, ví dụ ngưỡng đếm. | Đặc trưng hành vi (đếm, khoảng thời gian, ngưỡng 5 tin) hợp với cây. Không cần thay LightGBM bằng mạng nơ-ron. |

**Đề xuất**

1. **Tìm siêu tham số bằng kiểm định chéo theo thời gian (rolling-origin).** Dùng các mốc 40/55/70/80% đã có, cho Optuna tìm khoảng 50 cấu hình, mục tiêu là recall tại FPR ≤ 1%. Báo trung bình và độ lệch qua các lát.
2. **Dự đoán chéo cho tầng xếp chồng.** V9 đã fit mô hình văn bản trên tiền tố thời gian để tránh rò rỉ. Cần giữ nguyên quy tắc này khi thay mô hình văn bản bằng mô hình ngôn ngữ: mỗi lát fit lại, hoặc dùng dự đoán k-fold trong cùng lát.
3. **Ràng buộc đơn điệu** (tùy chọn có sẵn trong LightGBM) cho vài đặc trưng hiển nhiên, như "số tin gần trùng trong 30 phút". Ràng buộc này giúp mô hình ổn định khi dữ liệu thật khác dữ liệu sinh.
4. **Giải thích bằng SHAP** theo từng nhóm tin. Mục đích: kiểm tra mô hình có dựa vào đặc trưng hợp lý hay vào dấu vết sinh dữ liệu.

---

## 6. Xác suất, ngưỡng và vùng REVIEW

**Điểm yếu của V9**

- Ngưỡng được chọn để tối đa recall khi FPR trên tập kiểm định ≤ 1%, nhưng **không có bảo đảm** FPR thật ≤ 1%. Trên holdout, FPR của V9 lên tới 23,9%.
- Vùng REVIEW là `min(0,2; ngưỡng/2)`, đặt theo kinh nghiệm.
- Tin ngoài miền (không phải phản ánh, cũng không phải rác quen thuộc) không có cơ chế riêng.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Phân loại Neyman–Pearson, thuật toán "umbrella"** (Tong, Feng, Li, Science Advances 2018) — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623) | Chọn ngưỡng bằng thống kê thứ tự trên tin hợp lệ để **xác suất FPR vượt α không quá δ**, áp dụng cho mọi bộ chấm điểm. Bản mở rộng cho nhãn nhiễu: Yao và cs., JASA 2022. | Đây đúng là ràng buộc của dự án: không vứt quá 1% phản ánh thật. Thay `choose_threshold` bằng umbrella với α = 1%, δ = 5%. Ngưỡng sẽ thận trọng hơn và có bảo đảm, *trong điều kiện phân phối không đổi*. |
| **Predicting Good Probabilities** (Niculescu-Mizil & Caruana, ICML 2005) — [trang](https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting) | Cây tăng cường đẩy xác suất xa 0 và 1, tạo méo hình chữ S. Platt và isotonic sửa được. | V9 dùng Platt trên margin. Cần so với isotonic khi có từ khoảng 1.000 tin hiệu chỉnh trở lên, và báo đường hiệu chỉnh (reliability) trên holdout. |
| **Temperature scaling** (Guo và cs., ICML 2017) — [arXiv 1706.04599](https://arxiv.org/abs/1706.04599) | Mạng nơ-ron hiện đại hiệu chỉnh kém. Chia logit cho một tham số học trên tập riêng là đủ. | Áp dụng ngay khi chuyển sang PhoBERT hoặc ViSoBERT, cho cả logit rác và logit nhóm. |
| **Selective classification** (Geifman & El-Yaniv, NeurIPS 2017) — [arXiv 1705.08500](https://arxiv.org/abs/1705.08500) | Bộ phân loại kèm hàm từ chối, đánh giá bằng đường *rủi ro – độ phủ*. Chọn vùng từ chối để rủi ro trên phần còn lại ≤ mức mong muốn, có xác suất bảo đảm. | Vùng REVIEW chính là vùng "từ chối, chuyển người". Nên chọn biên REVIEW theo **ngân sách người duyệt** (ví dụ ≤ 5% lưu lượng) và rủi ro mục tiêu, thay cho `ngưỡng/2`. |
| **Phát hiện tin ngoài miền**: MSP (Hendrycks & Gimpel, ICLR 2017) — [arXiv 1610.02136](https://arxiv.org/abs/1610.02136); Energy (Liu và cs., NeurIPS 2020) — [arXiv 2010.03759](https://arxiv.org/abs/2010.03759) | Xác suất softmax lớn nhất là mốc so sánh. Điểm năng lượng (log-sum-exp của logit) ít bị quá tự tin hơn. | Dùng điểm năng lượng trên 9 logit nhóm để đánh dấu tin hợp lệ nhưng không thuộc nhóm nào rõ ràng. Hiện các tin này rơi vào nhóm 9 dự phòng. Hướng xử lý: gửi sang REVIEW thay vì đoán nhóm. |

**Đề xuất**

1. Thay chọn ngưỡng bằng **NP umbrella** (α = 0,01, δ = 0,05). Báo FPR trên holdout và khoảng tin cậy Clopper–Pearson.
2. **Thiết kế REVIEW theo đường rủi ro – độ phủ**, với hai tham số do vận hành chọn: tỉ lệ tin chuyển người và rủi ro chấp nhận.
3. **Temperature scaling hoặc isotonic theo backend.** Kèm biểu đồ hiệu chỉnh trên holdout.
4. **Lưu ý quan trọng.** Mọi bảo đảm trên chỉ đúng khi tập hiệu chỉnh giống dữ liệu thật. FPR holdout 23,9% của V9 chủ yếu do **lệch phân phối** giữa dữ liệu sinh và tin viết độc lập. Ngưỡng tốt không sửa được lỗi đó; mục 7 mới sửa được.

---

## 7. Dữ liệu tổng hợp, chất lượng nhãn và cách đánh giá

**Điểm yếu đã đo trên v1**

- Mỗi hành vi có 3 cụm từ, và 100% cụm từ trong test đã xuất hiện trong train.
- Các chữ viết tắt k/j/s/d chỉ có trong tin rác; từ nối kéo theo 100% đa nhãn.
- Một cây nông chỉ dùng đặc trưng bề mặt đạt AP 0,52.
- Tên tác giả và trạng thái gán lại nhãn do script tự điền.

**Nghiên cứu**

| Nghiên cứu | Ý chính | Điều học được |
|---|---|---|
| **Dữ liệu tổng hợp bằng LLM cho phân loại văn bản** (Li và cs., EMNLP 2023) — [ACL](https://aclanthology.org/2023.emnlp-main.647) | Hiệu quả của dữ liệu LLM sinh ra **không đều** giữa các tác vụ. Tác vụ càng chủ quan thì càng kém, chủ yếu vì dữ liệu sinh **kém đa dạng**. | Ranh giới PRANK/HARASSMENT/hợp lệ là chủ quan. Ở những nhãn này, phải dồn đa dạng hóa và có người thật viết hoặc duyệt. Nhóm 1–9 khách quan hơn nên dữ liệu sinh dùng được. |
| **Annotation Artifacts** (Gururangan và cs., NAACL 2018) — [ACL N18-2017](https://aclanthology.org/N18-2017/); cảnh báo của [Feng và cs. 2019](https://arxiv.org/abs/1905.05778) | Mô hình chỉ nhìn một phần dữ liệu vẫn đoán đúng nhãn 67% trên SNLI vì người viết để lại dấu vết như phủ định và độ dài. Tuy nhiên, mô hình nhìn một phần *thất bại* không chứng minh dữ liệu sạch. | Đây là cơ sở cho phép thử "cây nông trên đặc trưng bề mặt" trong 09 mục C. Nên đưa phép thử này thành cổng kiểm định bắt buộc cho mỗi phiên bản dữ liệu. Thêm phép thử "chỉ nhìn độ dài, dấu câu, số điện thoại" và "chỉ nhìn từ chức năng". Và không coi việc qua phép thử là bằng chứng dữ liệu đã sạch. |
| **Confident Learning / cleanlab** (Northcutt và cs., JAIR 2021) — [arXiv 1911.00068](https://arxiv.org/abs/1911.00068) | Ước lượng phân phối chung giữa nhãn nhiễu và nhãn thật từ xác suất dự đoán chéo, rồi tìm mẫu có khả năng gán sai. | Chạy cleanlab trên v2 với dự đoán chéo theo thời gian để tìm tin bị gán sai nhóm hoặc sai rác/hợp lệ, rồi gửi người duyệt. Rẻ hơn duyệt toàn bộ. |
| **Snorkel** (Ratner và cs., VLDB 2017) — [arXiv 1711.10160](https://arxiv.org/abs/1711.10160) | Chuyên gia viết hàm gán nhãn (luật, được phép bỏ phiếu trắng). Một mô hình sinh gộp các hàm này thành nhãn xác suất để huấn luyện. | Khi có dữ liệu thật chưa gán nhãn, các luật đang nằm rải rác (từ khóa quảng cáo, số điện thoại, luật FLOOD, danh sách tên miền) có thể thành hàm gán nhãn để tạo nhãn yếu cho hàng nghìn tin thật. Cách này tốt hơn tiếp tục sinh tin giả. |
| **LLM làm người gán nhãn** (Gilardi và cs., PNAS 2023) — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10372638) | ChatGPT zero-shot đạt độ chính xác cao hơn người gán trên MTurk khoảng 25 điểm, độ đồng thuận cao hơn và rẻ hơn khoảng 30 lần. Nghiên cứu làm trên tiếng Anh. | Dùng LLM làm **người gán thứ hai** để đo kappa với người, như 09 mục E yêu cầu, không dùng làm nhãn cuối. Cần tự đo trên tiếng Việt bằng tập holdout trước khi tin. |
| **Distilling step-by-step** (Hsieh và cs., ACL Findings 2023) — [arXiv 2305.02301](https://arxiv.org/abs/2305.02301) | Lấy lời giải thích từ LLM làm giám sát phụ. Mô hình nhỏ đa nhiệm (nhãn + lời giải thích) cần ít dữ liệu hơn hơn 50%. | Lời giải thích là *cụm từ bằng chứng* trong tin, ví dụ "hát đến 2h sáng" → nhóm 3. Có thể thêm đầu gắn nhãn chuỗi (span) trong mô hình ngôn ngữ. Mô hình sẽ học dựa vào bằng chứng thay vì dấu vết, khớp với phát hiện "có bằng chứng thì đúng 96,6%". |
| **TESSERACT** (Pendlebury và cs., USENIX Security 2019) — [arXiv 1807.07838](https://arxiv.org/abs/1807.07838) | Kết quả phát hiện mã độc bị thổi phồng vì hai thiên lệch: **thời gian** (dùng dữ liệu tương lai) và **không gian** (tỉ lệ độc hại/sạch không thực tế). Bài đề xuất ràng buộc chia dữ liệu và độ đo suy giảm theo thời gian (AUT). | (a) V9 đã chia theo thời gian, đúng hướng. (b) Tỉ lệ rác trong test phải bằng tỉ lệ thật dự kiến; ngưỡng FPR phụ thuộc vào tỉ lệ này. (c) Báo đường hiệu năng theo từng tháng trong test, không chỉ một con số. |
| **Bộ dữ liệu tiếng Việt có sẵn**: ViHSD (ngôn từ thù ghét, ~33k bình luận) — [arXiv 2103.11528](https://arxiv.org/abs/2103.11528); ViSpamReviews (mục 1); SMS rác tiếng Việt (Pham & Le-Hong 2017, 5.557 tin thường và 1.042 tin rác) — [arXiv 1705.04003](https://arxiv.org/abs/1705.04003) | Dữ liệu **thật**, có nhãn, công khai cho nghiên cứu. | Dùng làm **tập kiểm tra ngoài** cho HARASSMENT (ViHSD) và ADVERTISING (SMS, review rác). Có thể tiền tinh chỉnh trước khi tinh chỉnh trên dữ liệu dự án. Cần kiểm tra giấy phép từng bộ. |

**Đề xuất**

1. **Cổng kiểm định dữ liệu tự động** cho mỗi phiên bản: phép thử bề mặt, độ trùng cụm từ train/test, phân bố độ dài theo nhãn. Ngưỡng đã có trong 09 mục G.
2. **cleanlab trên v2** → danh sách tin nghi gán sai → người duyệt.
3. **Mở rộng holdout độc lập** lên khoảng 3.000 tin, do người hoặc LLM khác người sinh dữ liệu viết. Thêm tập kiểm tra ngoài từ ViHSD và SMS rác. Đây là thước đo **duy nhất** đáng tin để so mô hình.
4. **Khi có dữ liệu thật:** gán nhãn yếu bằng các hàm gán nhãn, dùng học chủ động để chọn tin cần người gán, rồi giảm dần phụ thuộc vào dữ liệu sinh.

---

## 8. Thứ tự thí nghiệm đề xuất

Mỗi thí nghiệm so với V9 trên **cùng tập holdout** (`sonnet_1000_flood5.csv`, mở rộng dần), báo trung bình ± độ lệch qua 3 seed.

| Bước | Thí nghiệm | Chỉ số chính | Đạt khi |
|---|---|---|---|
| E0 | Huấn luyện lại V9 trên v2 làm mốc | AP, FPR, recall, độ chính xác nhóm, recall FLOOD trên holdout | Có số mốc |
| E1 | Cổng dữ liệu (mục 7.1) + cleanlab | AP của phép thử bề mặt; số tin gán sai đã sửa | Phép thử bề mặt AUC ≤ 0,68 (09 mục G) |
| E2 | Bộ phát hiện đợt FLOOD bằng luật + MinHash (mục 3) | Recall FLOOD; số tin HN05 bị gắn nhầm | FLOOD ≥ 80%, HN05 nhầm ≤ 2% |
| E3 | PhoBERT/ViSoBERT đa nhiệm đầy đủ trên GPU + tăng cường bỏ dấu (mục 1) | AP văn bản đơn; độ chính xác nhóm, tách có dấu và không dấu | Hơn TF-IDF ≥ 3 điểm AP; khoảng cách có dấu/không dấu ≤ 5 điểm |
| E4 | Xếp chồng TF-IDF + mô hình ngôn ngữ + hành vi; Optuna theo thời gian (mục 5) | Recall tại FPR ≤ 1% | Hơn E3 và ổn định qua các lát |
| E5 | NP umbrella + REVIEW theo rủi ro – độ phủ + hiệu chỉnh (mục 6) | FPR holdout và khoảng tin cậy; tỉ lệ REVIEW | FPR ≤ 5% (09 mục G); REVIEW ≤ ngân sách |
| E6 | Ngưỡng theo nhóm, phân tầng loại rác, điểm năng lượng (mục 2, 6) | Macro-F1 nhóm; độ chính xác `spam_type` | Nhóm ≥ 78% trên holdout |

**Lý do chọn thứ tự:**

- E1 và E2 rẻ và tác động lớn nhất, vì lỗi hiện tại nằm ở dữ liệu và FLOOD.
- E3 cần GPU nhưng code đã có.
- E4–E6 là tinh chỉnh, chỉ có nghĩa khi đã có mô hình văn bản tốt và holdout đủ lớn.
