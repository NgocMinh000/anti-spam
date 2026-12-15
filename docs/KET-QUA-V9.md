# Kết quả V9 trên dữ liệu mô phỏng

**Các số dưới đây chỉ chứng minh hệ thống chạy đúng cơ chế, không phải độ chính xác trên tin thật.** Dữ liệu do [bộ sinh V9](../v9/data) tạo từ một ngân hàng câu có giới hạn, nên mô hình gặp lại nhiều mẫu câu quen thuộc. Cần một tập kiểm thử tin thật do người gán theo [hướng dẫn](huong-dan-gan-nhan.md) trước khi dùng các con số này để ra quyết định.

Tái lập: `uv run --frozen python -m v9.data.prepare && uv run --frozen python -m v9.evaluate`. Số liệu gốc nằm trong `artifacts/v9/run/metrics.json` và `evaluation.json` (không có trong Git).

## Dữ liệu

- 120.006 tin trong 90 ngày, 40.975 mã người gửi, 19.333 tin rác (16,1%).
- 7 vai người gửi: người dân báo một lần, nhóm cùng báo một vụ, người báo lặp một quán nhiều đêm, người gửi thử, người quảng cáo, người gửi rác thủ công, máy gửi hàng loạt.
- Chia theo thời gian: 30.001 tin khởi động, 54.003 tin học cây, 12.000 hiệu chỉnh, 12.001 chọn ngưỡng, 12.001 kiểm thử. 2.501 họ câu; 46 họ nằm vắt qua hai phần, đều do một đợt gửi hàng loạt cắt ngang ranh giới hoặc do thiếu họ câu dự phòng.

## Tin rác (12.001 tin kiểm thử)

Ngưỡng được chọn trên tập chọn ngưỡng với trần báo nhầm 1%.

| Mô hình | Bắt đúng | Báo nhầm | Bỏ sót | Recall | Precision | FPR | AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ văn bản | 1.600 | 93 | 398 | 80,1% | 94,5% | 0,93% | 0,884 |
| **Kết hợp (dùng khi chạy)** | **1.983** | **58** | **15** | **99,2%** | **97,2%** | **0,58%** | **0,997** |
| Bỏ đặc trưng người gửi | 1.982 | 65 | 16 | 99,2% | 96,8% | 0,65% | 0,997 |
| Bỏ vị trí | 1.980 | 82 | 18 | 99,1% | 96,0% | 0,82% | 0,996 |
| Bỏ văn bản trùng | 1.939 | 7 | 59 | 97,1% | 99,6% | 0,07% | 0,989 |
| Bỏ điểm văn bản | 1.887 | 150 | 111 | 94,4% | 92,6% | 1,50% | 0,979 |
| Bỏ giờ trong ngày | 1.966 | 11 | 32 | 98,4% | 99,4% | 0,11% | 0,993 |

- Tín hiệu hành vi kéo recall từ 80% lên 99%. Lấy điểm văn bản bằng 0 làm mốc, 407 trên 412 tin rác kiểm thử mà riêng văn bản bỏ sót là tin gửi hàng loạt, phần lớn chép nội dung phản ánh thật. Loại này chỉ lộ ra qua tần suất và độ trùng.
- Bỏ văn bản trùng hoặc giờ trong ngày làm giảm AP nhưng lại giảm báo nhầm ở ngưỡng đã chốt. Ngưỡng của từng biến thể được chọn riêng trên tập chọn ngưỡng, nên số báo nhầm phụ thuộc vào ngưỡng. So sánh xếp hạng nên dựa vào AP.
- Recall theo loại rác: quảng cáo, vô nghĩa, báo đùa, xúc phạm đều 100%; gửi hàng loạt 98,2% (813/828).
- Phát lại toàn bộ dòng tin qua `Session`, đúng như khi chạy thật, cho cùng TP, FP, TN, FN với bảng trên.
- Báo nhầm theo nhóm: nhiều nhất ở nhóm 5 (16/990) và nhóm 3 (14/1.984); nhóm 1 và 8 không có.

## 9 nhóm vi phạm (10.003 tin hợp lệ kiểm thử)

| Chỉ số | Giá trị |
|---|---:|
| Nhóm chính đúng | 95,97% |
| Macro-F1 | 0,9645 |
| Nhóm dự đoán nằm trong tập nhãn (chính hoặc phụ) | 100% |
| Đúng trong 2 nhóm cao nhất | 100% |
| Tỷ lệ `confidence = HIGH` (ngưỡng 0,49 chọn cho độ chính xác ≥ 90%) | 99,98% |

F1 từng nhóm: 1: 0,968 · 2: 0,969 · 3: 0,932 · 4: 0,957 · 5: 0,955 · 6: 0,989 · 7: 0,961 · 8: 0,955 · 9: 0,993.

Các nhầm lẫn chính đều là cặp đã ghi trong hướng dẫn gán nhãn: 7 → 3 (157 tin), 3 → 7 (64), 5 → 3 (57), 2 → 4 (34), 8 → 1 (33). Tất cả là tin có hai hành vi, mô hình chọn hành vi phụ làm nhóm chính.

## Hồ sơ người gửi và cảnh báo (tin kiểm thử)

| Vai | Số tin | NONE | WATCH | WARN | BLOCK_SUGGESTED |
|---|---:|---:|---:|---:|---:|
| Người dân báo một lần | 5.210 | 5.210 | 0 | 0 | 0 |
| Nhóm cùng báo một vụ | 2.187 | 2.187 | 0 | 0 | 0 |
| Người báo lặp nhiều đêm | 1.983 | 1.983 | 0 | 0 | 0 |
| Người gửi thử | 146 | 145 | 1 | 0 | 0 |
| Người quảng cáo (một tin) | 93 | 93 | 0 | 0 | 0 |
| Người gửi rác thủ công | 1.554 | 726 | 450 | 368 | 10 |
| Máy gửi hàng loạt | 828 | 214 | 57 | 314 | 243 |

- Không có người gửi hợp lệ nào bị cảnh báo, kể cả người báo lặp một quán nhiều đêm và nhóm nhiều người cùng báo trong 1 giờ.
- Tin `NONE` của người gửi rác chủ yếu là tin đầu tiên của họ, và tin của các máy đổi mã người gửi sau mỗi tin. Với loại máy này, hồ sơ người gửi không giúp được; bộ lọc dựa vào văn bản trùng và vị trí.

## P4 · SetFit và PhoBERT

Mã ở [antispam/neural.py](../antispam/neural.py). Hai bộ mã hóa thay TF-IDF ở phần văn bản. Mỗi bộ trả 1 điểm rác và 9 xác suất nhóm, nên hành vi, cây, hiệu chỉnh, ngưỡng và cảnh báo giữ nguyên. Lần chạy đầy đủ trên 120.000 tin cần GPU: [AntiSpam_V9_P4_T4.ipynb](../AntiSpam_V9_P4_T4.ipynb) (Colab T4) chạy cả ba cách và xuất bảng so sánh `p4_comparison.json`.

### Chạy thử trên CPU (4 lõi, không GPU)

**Đây là lần chạy thử cơ chế, không phải phép so sánh chất lượng.** Dữ liệu chỉ có 6.000 tin trong 45 ngày. Tập kiểm thử có 600 tin, trong đó 97 tin rác, nên một tin rác chênh 1 điểm recall. Mạng nơ-ron được học với ngân sách rất nhỏ để vừa CPU. Lệnh: `python -m v9.data.prepare --n 6000 --days 45 --out artifacts/v9-small`, rồi `python -m v9.evaluate --data artifacts/v9-small --text …`.

| Văn bản | Cấu hình | Học 4 lần | Văn bản: AP | Kết hợp: bắt / nhầm / sót | Kết hợp: AP | 9 nhóm: accuracy | macro-F1 | top-2 | ms/tin |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF | mặc định | 4 giây | 0,756 | 67 / 0 / 30 | 0,987 | **97,4%** | **0,973** | 100% | 2,5 |
| SetFit | MiniLM-L12 đa ngữ, 16 tin/đích, 4 vòng ghép cặp | 17 phút | 0,694 | 91 / 3 / 6 | 0,976 | 81,9% | 0,795 | 92,8% | 41 |
| PhoBERT | bản mở của bkai, 2 khối trên, 1 epoch, 2.000 tin gần nhất, 63 bước | 15 phút | 0,674 | 86 / 1 / 11 | 0,976 | 25,8% | 0,046 | 46,1% | 85 |
| PhoBERT, đầu khởi tạo theo tỷ lệ nhãn | như trên | 14 phút | 0,674 | 87 / 4 / 10 | 0,972 | 39,2% | 0,251 | 65,0% | 106 |

- Cả ba cách đều chạy trọn vẹn: học ngoài mẫu theo thời gian, cây, hiệu chỉnh, phát lại toàn luồng, đo độ trễ. Mô hình lưu vào `model.joblib` rồi nạp lại cho điểm giống hệt (sai khác 0).
- Ở quy mô này TF-IDF tốt hơn cả hai mạng, đúng như dự đoán: câu mô phỏng lặp lại nhiều, còn mạng chưa được học đủ. Số tin rác bắt được của bản kết hợp chênh nhau giữa các dòng chủ yếu do ngưỡng chọn trên tập chọn ngưỡng nhỏ (không có báo nhầm với TF-IDF thì ngưỡng rất chặt). Nên so AP thay vì số bắt được.
- PhoBERT với 63 bước gần như chưa học được 9 nhóm. Khởi tạo độ lệch của đầu ra theo tỷ lệ nhãn (đã đưa vào mã) nâng accuracy từ 25,8% lên 39,2% với cùng ngân sách. Trên T4, notebook học toàn bộ mạng 2 epoch trên mọi tin trước mỗi mốc, tức là hàng nghìn bước.
- Độ trễ trên CPU gồm cả tách từ pyvi và một lượt mạng cho từng tin: 41–106 ms so với 2,5 ms của TF-IDF. Muốn chạy CPU khi triển khai, cần chưng cất hoặc lượng tử hóa.
- `vinai/phobert-base-v2` hiện bị khóa trên Hugging Face. Bản chạy thử dùng `bkai-foundation-models/vietnamese-bi-encoder`, cũng là PhoBERT-base-v2 (đã tinh chỉnh cho truy hồi), cùng bộ tách từ. Notebook dùng bản gốc nếu có `HF_TOKEN` đã được chấp thuận.

### Nghiên cứu SetFit (CPU, 20.000 tin)

Tái lập: `python -m v9.data.prepare --n 20000 --days 60 --out artifacts/v9-mid`, rồi `python -m v9.setfit_study --data artifacts/v9-mid` (khoảng 1 giờ trên 4 lõi). Kết quả gốc nằm ở `artifacts/v9-mid/study/study.json`. Các cấu hình được so:

- **Thân đóng băng:** MiniLM đa ngữ, hoặc PhoBERT-base-v2 bản bkai (tách từ pyvi). Chỉ học đầu logistic.
- **SetFit tinh chỉnh:** MiniLM, 32 tin mỗi đích, 5 vòng ghép cặp. Đây là ngân sách CPU; bản GPU nằm trong notebook.
- **Lai:** cả hai loại trên, đầu logistic đọc vector ghép [TF-IDF | embedding].

Độ mạnh điều chuẩn C được chọn trên phần 70–80% của dòng tin, không chọn trên tập kiểm thử.

**A. Văn bản thuần, học trên 70% đầu, đo trên 20% cuối (4.001 tin, trong đó 3.426 tin hợp lệ có nhóm; C ghi trong ngoặc là giá trị được chọn trên tập kiểm định)**

| Văn bản | AP rác | AP bỏ tin gửi hàng loạt | Đúng nhóm | Đúng nhóm, tin không dấu | Mã hóa 20k tin |
|---|---:|---:|---:|---:|---:|
| TF-IDF | 0,838 | 0,998 | 95,8% | 96,1% | 5 giây (học) |
| MiniLM đóng băng (C=10) | 0,786 | 0,923 | 87,9% | 67,5% | 3,3 phút |
| MiniLM SetFit tinh chỉnh (C=10) | 0,782 | 0,916 | 88,0% | 66,5% | 11,5 phút |
| bkai đóng băng (C=100) | 0,815 | 0,931 | 94,3% | 89,9% | 10,6 phút |
| Lai TF-IDF + MiniLM đóng băng (C=1) | 0,836 | 0,996 | 96,0% | 95,5% | 3,3 phút |
| Lai TF-IDF + MiniLM SetFit (C=1) | 0,841 | 0,996 | 95,9% | 96,1% | 11,5 phút |
| **Lai TF-IDF + bkai đóng băng (C=1)** | **0,849** | 0,997 | **96,5%** | 96,1% | 10,6 phút |

**B. Diễn đạt chưa gặp:** mỗi nhóm giấu 1/3 cách mô tả hành vi khỏi tập học. Đo đúng nhóm trên 1.556 tin viết bằng các cách đã giấu, so với 3.476 tin viết bằng cách đã gặp.

| Văn bản | Đã gặp | **Chưa gặp** | Chưa gặp, không dấu |
|---|---:|---:|---:|
| TF-IDF | 96,4% | 86,1% | 82,8% |
| MiniLM đóng băng (C=10) | 88,4% | 69,5% | 39,5% |
| MiniLM SetFit tinh chỉnh (C=10) | 88,5% | 73,1% | 51,1% |
| bkai đóng băng (C=10) | 94,9% | 80,5% | 61,2% |
| Lai TF-IDF + MiniLM đóng băng (C=10) | 95,9% | 88,5% | 84,5% |
| Lai TF-IDF + MiniLM SetFit (C=10) | 96,4% | 89,3% | 86,4% |
| **Lai TF-IDF + bkai đóng băng (C=10)** | 96,2% | **89,7%** | **86,1%** |

Bản lai với C=1 (giá trị phần A chọn) đạt 88,3% và với C=100 đạt 90,4% ở cột "chưa gặp". Lợi ích của bản lai so với TF-IDF vì vậy nằm trong khoảng +2 đến +4 điểm, tùy C.

**C. Toàn hệ thống trên 20.000 tin (2.001 tin kiểm thử, 299 tin rác)**

| Văn bản | Văn bản thuần: AP / báo nhầm | Kết hợp: bắt / nhầm / sót | Kết hợp: AP | Đúng nhóm | Học 4 lần | model.joblib |
|---|---:|---:|---:|---:|---:|---:|
| TF-IDF | 0,874 / 1,29% | 295 / 4 / 4 | 0,994 | 96,4% | 13 giây | 1,8 MB |
| Lai TF-IDF + bkai đóng băng | 0,884 / 0,71% | 296 / 12 / 3 | 0,992 | 96,5% | 15,7 phút | 483 MB |

**Phân tích**

1. **Embedding dùng riêng thua TF-IDF ở mọi phép đo.** Chênh lệch lớn nhất là ở tin gõ không dấu. Ở cột chưa gặp, MiniLM chỉ đúng nhóm 40–51% với loại tin này, bkai đúng 61%, còn n-gram ký tự của TF-IDF đúng 83%. Các mô hình câu được học trên văn bản có dấu. Tin báo thật có nhiều tin gõ không dấu, nên không nên dùng embedding thay hẳn TF-IDF.
2. **Bản lai luôn bằng hoặc hơn TF-IDF, và lợi ích nằm đúng chỗ cần: cách diễn đạt mới.** Ở cách viết đã gặp, bản lai ngang TF-IDF (chênh trong khoảng ±1 điểm). Ở cách viết chưa gặp, bản lai hơn 2–4 điểm. Dữ liệu thật đa dạng hơn ngân hàng câu mô phỏng rất nhiều, nên đây là phép đo gần thực tế nhất trong ba phép.
3. **Thân tiếng Việt quan trọng hơn học tương phản.** Ở cột chưa gặp, đóng băng bkai cho 80,5%, MiniLM có tinh chỉnh tương phản chỉ 73,1%. Học tương phản với ngân sách CPU giúp MiniLM thêm 3,7 điểm khi dùng riêng, nhưng chỉ thêm 0,8 điểm trong bản lai. Ngân sách GPU (64 tin mỗi đích, 20 vòng, có cả bkai) sẽ được đo trong notebook.
4. **Ở toàn hệ thống, tín hiệu hành vi che gần hết khác biệt.** Bản lai giảm báo nhầm của riêng văn bản từ 1,29% xuống 0,71%, nhưng AP kết hợp ngang nhau (0,992 so với 0,994). Bản lai báo nhầm 12 tin so với 4, vì ngưỡng được chọn trên tập chọn ngưỡng nhỏ (một tin rác ở đó bằng 0,3 điểm recall); nên đọc AP. Trên dữ liệu mô phỏng, hệ thống đã gần chạm trần.
5. **Tin gửi hàng loạt không thể bắt bằng văn bản.** Recall của riêng văn bản với loại này là 44% ở mọi bộ mã hóa, vì đó là bản chép tin thật. Bỏ loại này ra, AP của TF-IDF là 0,998. Đây là việc của kho hành vi, không phải của bộ mã hóa.
6. **Chi phí.** Bản lai bkai làm model nặng gấp 270 lần (483 MB so với 1,8 MB). Mỗi văn bản **mới** mất thêm khoảng 20–45 ms mã hóa trên CPU; văn bản trùng được nhớ đệm, nên tin gửi hàng loạt hầu như không tốn thêm. Phép đo độ trễ trong `evaluation.json` (3,2 ms) trúng bộ nhớ đệm vì các tin đã được mã hóa khi phát lại, nên không phản ánh chi phí này.

**Cấu hình SetFit đã chốt** (mặc định của `--text setfit`): thân `bkai-foundation-models/vietnamese-bi-encoder` đóng băng, lai với TF-IDF, C = 1, chạy được trên CPU. Trên GPU, thêm `--text-option num_iterations=20` để bật học tương phản. **Khuyến nghị:** giữ TF-IDF làm mặc định của hệ thống. Bật bản lai khi tập kiểm thử tin thật cho thấy nhiều cách diễn đạt mà TF-IDF chưa gặp, và AP trên tin thật tăng rõ.

### Khi nào nên dùng

- **SetFit lai với TF-IDF** khi tin thật có nhiều cách diễn đạt mới, hoặc khi mới gán tay được ít tin cho 9 nhóm. Luôn dùng thân tiếng Việt (bkai) và giữ TF-IDF trong vector ghép; không dùng embedding đơn.
- **PhoBERT** khi có vài nghìn tin thật đã gán nhãn trở lên, và cần hiểu cách diễn đạt mới mà TF-IDF chưa gặp.
- Giữ TF-IDF làm mốc so sánh. Chỉ đổi khi AP trên **tin thật** của tập kiểm thử tăng rõ.


## Kiểm thử độc lập: 1.000 tin do một mô hình khác tự viết

Để kiểm tra nghi ngờ quá khớp, một tác tử Sonnet tự viết 1.000 tin (`v9/holdout/sonnet_1000.csv`). Tác tử này chỉ được biết bối cảnh, tên 9 nhóm và 5 loại rác. Nó không được đọc mã hay ngân hàng câu của bộ sinh dữ liệu.

- 185 tin rác: quảng cáo 56, vô nghĩa 42, báo đùa 32, xúc phạm 28, gửi hàng loạt 27.
- 815 tin hợp lệ, trong đó 34 tin có nhóm phụ.
- 318 người gửi, thời gian 01–14/03/2026, địa bàn Hà Nội, khoảng 17% tin không có tọa độ.

Mô hình giữ nguyên như khi học, chỉ chấm lại các tin theo thứ tự thời gian (`python -m v9.holdout_eval`).

| | Tập kiểm thử mô phỏng (120k) | TF-IDF 120k | TF-IDF 20k | Lai bkai 20k |
|---|---:|---:|---:|---:|
| Kết hợp: recall | 99,2% | 84,9% | 87,0% | 93,5% |
| Kết hợp: báo nhầm | **0,58%** | **23,9%** | **20,0%** | **29,0%** |
| Kết hợp: precision | 97,2% | 44,6% | 49,7% | 42,3% |
| Kết hợp: AP | 0,997 | 0,778 | 0,839 | 0,897 |
| Kết hợp: recall khi báo nhầm 1% | — | 43,2% | 61,1% | 71,9% |
| Văn bản thuần: AP | 0,884 | 0,681 | 0,734 | 0,829 |
| Đúng nhóm | 96,0% | 70,9% | 71,4% | 75,8% |
| Macro-F1 nhóm | 0,964 | 0,691 | 0,694 | 0,736 |
| Đúng nhóm ở tin tin cậy cao (mục tiêu 90%) | ≥ 90% | 80,8% | 81,4% | 80,5% |
| Báo đùa bị bắt | 100% | 20/32 | 16/32 | 25/32 |

**Kết luận: các con số trên dữ liệu mô phỏng là quá lạc quan.** Nguyên nhân là dữ liệu học, không phải tầng văn bản thiếu sức chứa:

1. **Giờ trong ngày học theo lịch của bộ sinh.** Mọi tin hợp lệ gửi lúc 4, 5, 6 giờ sáng bị gắn rác (19/19, 12/12, 7/7), và 20–60% tin gửi từ 22h đến 3h cũng vậy. Trong 195 tin bị báo nhầm (TF-IDF 120k), `cos_hour` là đóng góp dương ở 83 tin và `sin_hour` ở 63 tin.
2. **Điểm văn bản tự tin quá mức.** Trên dữ liệu mô phỏng, tin hợp lệ có điểm rất âm vì câu chữ lặp lại từ ngân hàng câu. Một câu hợp lệ chưa gặp có điểm gần 0, nên cây coi nó là đáng ngờ: `text_margin` là đóng góp dương ở 135/195 tin báo nhầm. Ngưỡng 0,048 được chọn khi hai lớp gần như tách hẳn, nên với dữ liệu khác thì quá thấp.
3. **Hành vi gửi.** Bản lai còn gắn rác cho người gửi nhiều tin hợp lệ trong ngày: `user_n_24h` là đóng góp dương ở 67/236 tin báo nhầm.
4. **Văn bản chỉ nhận diện được những dạng rác đã thấy.** Báo đùa hoang đường (ma ám, Ironman, bom), quảng cáo kiểu mới (combo karaoke, văn phòng ảo), câu chửi mới và câu tán gẫu ngắn đều có điểm rác dưới 0,05.
5. **Nhóm bị gán theo từ khóa bề mặt.** Cứ có "karaoke", "ban đêm", "hát" là thành nhóm 3 hoặc 7; nhóm 9 (khác) có F1 chỉ 0,36–0,39. Trong một mẫu 25 lỗi nhóm, khoảng 10 dự đoán cũng chấp nhận được, vì tin nêu hai vi phạm và nhãn chỉ ghi một (ví dụ "vượt phép, hát quá giờ đến 2h"). Độ đúng nhóm thực chất ước khoảng 80–83%.

**Học trên chính dữ liệu thật hơn thì sao?** Kiểm chứng chéo 5 phần trên 1.000 tin, chia theo người gửi (`python -m v9.holdout_cv`), chỉ tầng văn bản:

| Học trên | Bộ mã hóa | AP rác | Recall khi báo nhầm 5% | Đúng nhóm |
|---|---|---:|---:|---:|
| 5.000 tin mô phỏng | TF-IDF | 0,723 | 58,4% | 69,1% |
| 5.000 tin mô phỏng | bkai | 0,750 | 64,3% | 70,6% |
| 5.000 tin mô phỏng | Lai | 0,820 | 74,1% | 73,6% |
| ~800 tin Sonnet | TF-IDF | 0,889 | 75,7% | 78,5% |
| ~800 tin Sonnet | bkai | 0,880 | 82,7% | 81,3% |
| ~800 tin Sonnet | **Lai** | **0,916** | **84,9%** | **84,2%** |
| ~800 tin Sonnet + 5.000 mô phỏng | Lai | 0,896 | 80,5% | 83,4% |

- **800 tin đa dạng tốt hơn 5.000 tin mô phỏng ở mọi bộ mã hóa.** Trộn thêm dữ liệu mô phỏng còn làm giảm kết quả.
- **Bản lai là kiến trúc văn bản tốt nhất ở mọi cách học.** Khi học trên tin đa dạng, embedding dùng riêng đã vượt TF-IDF về nhóm. Kiến trúc tầng văn bản vì thế không phải điểm nghẽn chính.
- Con số kiểm chứng chéo vẫn lạc quan, vì 1.000 tin cùng do một tác giả viết.

**Việc cần làm:**
1. Bỏ `sin_hour`/`cos_hour` khỏi cây, hoặc chỉ giữ khi có tin thật.
2. Khi học cây, dùng điểm văn bản từ một mô hình chưa thấy họ câu đó, để cây không quen với điểm quá tự tin.
3. Chọn ngưỡng trên tập có tin đa dạng.
4. Đổi bộ sinh dữ liệu sang tin do LLM viết theo nhiều phong cách, bỏ ngân hàng câu cố định.
5. Gán nhãn đa nhóm cho tin nêu nhiều vi phạm, và định nghĩa rõ nhóm 9.
6. Ưu tiên có vài trăm tin thật được gán nhãn. Đây là chỗ SetFit hoặc bản lai có lợi thế.

## Vận hành

- Chấm một tin trong phiên đã có lịch sử: khoảng 3,2 ms trên một lõi CPU.
- Phát lại 120.006 tin: 33 giây. Học và chạy 5 phép bỏ đặc trưng: khoảng 3 phút.

## Việc tiếp theo

1. Gán nhãn một tập tin thật làm tập kiểm thử cuối. Đây là việc quan trọng nhất.
2. Chỉnh ngưỡng cảnh báo và trần báo nhầm theo năng lực duyệt của cán bộ.
3. Chạy notebook P4 trên T4, rồi chạy lại trên tin thật khi có; chỉ thay TF-IDF nếu AP tăng rõ.
4. Bản Redis của kho hành vi nếu chạy nhiều máy.
