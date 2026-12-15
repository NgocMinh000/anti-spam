# Kế hoạch V9 · Lọc tin rác, hồ sơ hành vi người gửi và phân loại 9 nhóm vi phạm

Bản kế hoạch trên nhánh `multi-labels`, lập từ commit `ea785be`.

**Trạng thái:** đã làm P0, P1, P2, P3, P5, phần đánh giá trên dữ liệu mô phỏng của P6, và mã P4 (SetFit, PhoBERT, notebook Colab T4; mới chạy thử nhỏ trên CPU, xem [kết quả](KET-QUA-V9.md#p4--setfit-và-phobert)). Chưa làm kho Redis, trang xem mới. Khi chưa có câu trả lời cho mục 8, mã đi theo các giả định: chưa có tin thật; tin ngoài 9 nhóm chưa đưa vào dữ liệu; có nhóm chính và nhóm phụ; cửa sổ gồm các tin trước có `t − w ≤ ts ≤ t`, có thêm cửa sổ 1 phút; "bị nghi rác" là quyết định của hệ thống; trần báo nhầm 1%; chỉ CPU; bỏ cờ khẩn cấp.

## Tóm tắt

- **Bài toán thật có ba đầu ra trên mỗi tin**, không phải một: (1) tin có phải rác không, (2) người gửi đã gửi bao nhiêu tin và bao nhiêu tin bị nghi là rác trong 1 giây, 1 giờ, 1 ngày trước đó, kèm cảnh báo, (3) tin thuộc nhóm hành vi vi phạm nào trong 9 nhóm. Kiến trúc cũ chỉ giải quyết (1).
- **Đầu vào chỉ có 5 trường:** `text`, `timestamp`, `longitude`, `latitude`, `userid` (đã băm). Mọi tín hiệu khác phải được suy ra từ 5 trường này và từ chính lịch sử các tin đã nhận.
- **Đề xuất: xây mới phần dữ liệu và phần đầu ra, giữ lại lõi đã kiểm chứng.** Giữ khâu đọc dữ liệu, cấu trúc lịch sử chỉ nhìn quá khứ, cách chia theo thời gian, LightGBM, hiệu chỉnh và chọn ngưỡng. Viết mới bộ dữ liệu V9, bộ đếm hành vi người gửi, đầu phân loại 9 nhóm, lớp cảnh báo và định dạng đầu ra. Bỏ dần V6, V7, V8.
- **Làm theo thứ tự:** chốt định nghĩa nhãn → dựng bộ dữ liệu → bộ đếm hành vi (không cần mô hình) → mô hình nền trên CPU → mô hình transformer → lớp cảnh báo và đầu ra → đánh giá.

## 1. Bài toán của bạn và chỗ kiến trúc cũ chưa khớp

### 1.1 Phát biểu bài toán

Một tin báo đến hệ thống gồm:

| Trường | Ý nghĩa | Ghi chú |
|---|---|---|
| `text` | Mô tả của người dân | Tiếng Việt tự do, có thể không dấu, viết tắt, sai chính tả |
| `timestamp` | Thời điểm gửi | Độ phân giải giây |
| `longitude`, `latitude` | Vị trí người gửi | Có thể thiếu. Là vị trí thiết bị, không chắc là vị trí cơ sở bị phản ánh |
| `userid` | Mã người gửi đã băm | Chỉ dùng để nối các tin của cùng một người |

Với mỗi tin, hệ thống cần trả về:

1. **Tin rác hay không:** `is_spam` và xác suất đã hiệu chỉnh.
2. **Hồ sơ hành vi người gửi tại thời điểm đó:**
   - Số tin đã gửi trong 1 giây, 1 giờ, 24 giờ trước đó.
   - Số tin trong đó bị nghi là rác.
   - Mức cảnh báo và lý do, ví dụ "gửi 12 tin trong 1 giờ, 9 tin bị nghi rác".
3. **Nhóm hành vi vi phạm:** luôn trả về một nhóm chính trong 9 nhóm, kèm điểm của các nhóm khác.

9 nhóm (theo bảng bạn gửi, đều thuộc loại "Hành vi vi phạm"):

| Mã | Nhóm | Mô tả rút gọn |
|---|---|---|
| 1 | Kinh doanh không phép | Chưa có giấy chứng nhận đủ điều kiện ANTT, hoạt động "chui" |
| 2 | Kinh doanh sai phép | Sai địa điểm, sai ngành nghề, cho mượn hoặc thuê giấy phép, không duy trì điều kiện ANTT |
| 3 | Quá giờ quy định | Karaoke, vũ trường, quán bar, cơ sở lưu trú hoạt động quá giờ |
| 4 | Không khai báo cư trú | Không thông báo lưu trú, nhận khách không giấy tờ, lưu trú quá hạn |
| 5 | Tệ nạn xã hội | Mại dâm, đánh bạc, ma túy, "bay lắc", bóng cười |
| 6 | Vi phạm cầm đồ | Nhận cầm tài sản không rõ nguồn gốc, không lập hợp đồng, cho vay lãi nặng |
| 7 | Tiếng ồn trật tự | Ồn vượt mức, nhất là sau 22h, gây mất trật tự |
| 8 | Vi phạm an toàn PCCC | Thiếu lối thoát nạn, thiếu thiết bị PCCC, tự ý đổi kết cấu |
| 9 | Vi phạm pháp luật | Vi phạm pháp luật khác của cơ sở kinh doanh, dùng làm nhóm dự phòng |

### 1.2 Những chỗ kiến trúc cũ không khớp

| Vấn đề | Hiện trạng trong repo | Hệ quả |
|---|---|---|
| Nhãn phân loại | Dữ liệu V6 có 7 "lĩnh vực" (gây rối, điều kiện ANTT, tệ nạn, chứa chấp tội phạm, vũ khí, lừa đảo du khách, khác). Trường này chỉ dùng kiểm toán, không học | Không ánh xạ được sang 9 nhóm. Phải dựng lại dữ liệu |
| Dữ liệu có thêm trường ngoài thực tế | `audit.csv` có `domain`, `event`, `family`, `case`, `critical`. Bộ sinh dùng "sự việc", "họ mẫu", "kịch bản" để tạo tin | Hành vi mô phỏng do các biến ẩn này quyết định. Mô hình có thể học quy luật của bộ sinh thay vì quy luật thật |
| Chỉ có một đầu ra | Mọi tầng (`parse_row`, `fit_text`, `fit_tree` với `objective="binary"`, sigmoid, `choose_threshold`, đầu XLM-R 2 logit) giả định nhãn nhị phân | Không có đầu ra nhóm vi phạm |
| Thống kê hành vi người gửi | Có đặc trưng trong 1 phút, 10 phút, 1 giờ, 24 giờ, nhưng chỉ đưa vào cây, không trả cho người dùng | Không có hồ sơ hành vi để cảnh báo |
| Số tin "bị nghi rác" trước đó | README ghi rõ chưa đưa tỷ lệ spam lịch sử vào vì không có thời điểm xác nhận nhãn | Thiếu đúng tín hiệu bạn cần |
| Cửa sổ 1 giây | Tin cùng giây "không thấy nhau" theo thiết kế | Đếm trong 1 giây luôn ra 0. Phải đổi quy tắc |
| Hai bộ đặc trưng | `antispam/context.py` và `v7/features.py` viết riêng, khác tên và cửa sổ | Mô hình notebook không chạy được bằng công cụ CPU |
| Tên cột | V6, V7, V8 dùng `longtitude`, công cụ CPU dùng `longitude` | Dễ sai khi nối dữ liệu |
| Cờ khẩn cấp | Regex cứng về cháy, tai nạn, cấp cứu | Không thuộc 9 nhóm. Nên tách riêng hoặc bỏ |

## 2. Tham khảo từ nghiên cứu và doanh nghiệp

| Nguồn | Điều rút ra cho V9 |
|---|---|
| ViSoBERT ([EMNLP 2023](https://aclanthology.org/2023.emnlp-main.315), [arXiv 2310.11166](https://arxiv.org/abs/2310.11166)) | Mô hình tiền huấn luyện cho văn bản mạng xã hội tiếng Việt: teencode, không dấu, emoji. Tác giả báo cáo vượt PhoBERT trên các tác vụ mạng xã hội, trong đó có phát hiện review rác. Chỉ cho phép dùng nghiên cứu, cần kiểm tra giấy phép trước khi triển khai |
| ViSpamReviews ([arXiv 2207.14636](https://arxiv.org/abs/2207.14636), [bản v2](https://arxiv.org/abs/2405.13292)) | Bộ dữ liệu tiếng Việt khoảng 19.000 review, hai tác vụ: rác/không rác và loại rác. PhoBERT cho macro-F1 cao nhất ở cả hai. Cách đặt hai tác vụ song song giống V9 |
| Phân loại yêu cầu 311 ([Applied AI 2022](https://doaj.org/article/4e031c9aa0c846509a34cb38b941aacc), [BERT Kansas City](https://par.nsf.gov/biblio/10382793), [Amsterdam](https://medium.com/maarten-sukel/how-to-use-machine-learning-for-the-classification-of-citizen-service-requests-b71159a85f36)) | Bài toán gần nhất với 9 nhóm. Độ chính xác trên 83% khi danh mục được chuẩn hóa và đủ ví dụ. Lỗi chủ yếu đến từ mô tả mơ hồ và **nhãn gốc không nhất quán**, nên cần hướng dẫn gán nhãn rõ. Amsterdam dùng TF-IDF với hồi quy logistic để chuyển phản ánh đến đúng phòng ban |
| Phản ánh kiến nghị của công dân Nga ([arXiv 2604.03672](https://arxiv.org/pdf/2604.03672)) | 10.000 phản ánh, 7 chủ đề, so sánh 5 bộ phân loại. Quy mô gần với dữ liệu V9 có thể có |
| iHanoi ([VnBusiness](https://vnbusiness.vn/dia-phuong/ai-da-giup-sieu-ung-dung-ihanoi-phinh-to-nhu-the-nao-sau-17-thang-1110882.html), [VnEconomy](https://vneconomy.vn/techconnect/hon-3-200-phan-anh-kien-nghi-cua-nguoi-dan-duoc-gui-qua-ung-dung-ihanoi.htm), [Quy chế 300/2026](https://datafiles.hanoi.gov.vn/gov-hni/6244/VanBan/2026/1/21/Quy%20che%20QD-300-2026.pdf)) | Hà Nội dùng AI để tiếp nhận, phân loại và chuyển phản ánh theo vị trí, nhưng vẫn giữ cán bộ phân luồng. Cán bộ có quyền từ chối phản ánh thiếu thông tin. V9 nên là công cụ đề xuất, không tự loại tin |
| Tổng 911 Philippines ([DILG](https://calabarzon.dilg.gov.ph/unified-911-now-blocks-ai-and-robo-prank-calls-to-protect-real-emergencies/)) | Theo dõi số máy gọi đùa lặp lại và tự hạ ưu tiên. Họ tự báo cáo giảm 98,3% cuộc gọi đùa. Đây chính là hướng "hồ sơ hành vi người gửi" |
| Tin giả gửi tổng đài khẩn cấp ([WFAE 11/2026](https://www.wfae.org/united-states-world/2026-11-11/ai-hoaxes-are-deceiving-911-dispatchers-and-theyre-only-getting-harder-to-detect)) | Điều phối viên luôn coi cuộc gọi đe dọa tính mạng là thật. V9 không được tự hủy tin, chỉ hạ ưu tiên và cảnh báo |
| Sift, đếm tần suất ([blog](https://sift.com/blog/velocity-detection/)) | "Velocity" đếm số lần một thực thể làm một việc trong khoảng thời gian. Nên đếm theo nhiều khóa: người gửi, vị trí, văn bản trùng |
| Stripe Radar ([How we built it](https://stripe.com/blog/how-we-built-it-stripe-radar), [hướng dẫn](https://stripe.com/en-ie/radar/guide)) | Quyết định dưới 100 ms. Kẻ gian giãn nhịp gửi để lọt dưới ngưỡng đếm, nên phải đếm trên nhiều cửa sổ và nhiều khóa, không dựa vào một luật |
| Redis, cửa sổ trượt ([blog](https://redis.io/blog/real-time-fraud-detection/)) | "Bao nhiêu tin trong 1 giờ qua" cần cửa sổ trượt, không dùng khối giờ cố định. Sorted set theo thời gian là cách cài đặt phổ biến |
| Tổng quan phát hiện spam Twitter ([2011.14754](https://arxiv.org/abs/2011.14754), [2211.05913](https://arxiv.org/abs/2211.05913)) | Phân đặc trưng thành nội dung, người dùng, mạng lưới. Kẻ gửi rác thích nghi với đặc trưng tài khoản, nên cần kết hợp nhiều nhóm tín hiệu |
| SetFit ([arXiv 2209.11055](https://arxiv.org/abs/2209.11055)) | Tinh chỉnh sentence transformer bằng ít nhãn (vài chục mỗi nhóm). Phù hợp khi mới gán tay được ít tin thật cho 9 nhóm |
| Embedding tiếng Việt ([VN-MTEB](https://arxiv.org/abs/2507.21500), [bkai vietnamese-bi-encoder](https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder)) | Bộ đánh giá 41 tập để chọn bộ mã hóa câu tiếng Việt. Mô hình bkai cần tách từ tiếng Việt trước khi mã hóa |
| Dữ liệu sinh bằng LLM ([2310.07849](https://arxiv.org/abs/2310.07849), [2407.12813](https://arxiv.org/abs/2407.12813), [2504.15432](https://arxiv.org/abs/2504.15432)) | Mô hình học trên dữ liệu sinh thường kém hơn trên dữ liệu thật, nhất là tác vụ chủ quan. Nhãn do LLM gán làm giảm độ bền. **Tập kiểm thử cuối phải là tin thật do người gán** |

Các số liệu trên lấy từ tóm tắt và trang giới thiệu, chưa đọc toàn văn. Cần đối chiếu bài gốc trước khi trích dẫn trong báo cáo chính thức.

## 3. Kiến trúc đề xuất

```
                 ┌─────────────────────────────────────────────────────────────┐
 tin báo ──► [1] Kiểm tra, chuẩn hóa, gán số thứ tự nhận                       │
                 │                                                             │
                 ├──► [2] Bộ mã hóa văn bản ──► [3a] đầu rác (1 xác suất)       │
                 │                         └──► [3b] đầu 9 nhóm (9 điểm)        │
                 │                                                             │
                 ├──► [4] Kho hành vi: đọc thống kê trước tin này               │
                 │        theo người gửi, vị trí 300 m, văn bản trùng           │
                 │                                                             │
                 └──► [5] Cây kết hợp: điểm văn bản + thống kê ──► xác suất rác │
                          ──► hiệu chỉnh ──► ngưỡng ──► is_spam                 │
                                                          │                    │
                      [6] Lớp cảnh báo người gửi ◄────────┘                    │
                      [7] Ghi tin và kết quả vào kho hành vi ──────────────────┘
                      [8] Đầu ra JSON
```

### [1] Tiếp nhận

- Dùng lại `antispam/data.py`: chuẩn hóa NFC, chữ thường, khoảng trắng, đọc giờ ISO hoặc Unix, kiểm tra cặp tọa độ. Thống nhất tên `longitude`.
- **Thêm số thứ tự nhận `seq`**, tăng dần theo thứ tự máy chủ nhận tin. Dùng `(timestamp, seq)` làm thứ tự thời gian. Nhờ vậy cửa sổ 1 giây đếm được các tin trước đó trong cùng giây. Thiết kế cũ cấm tin cùng giây thấy nhau, nên đếm 1 giây luôn bằng 0.
- Tạo thêm bản không dấu và bản thay chữ số bằng `#` cho các phép so trùng, như code cũ.

### [2]–[3] Bộ mã hóa văn bản và hai đầu ra

Học đa nhiệm: một bộ mã hóa dùng chung, hai đầu ra.

| Giai đoạn | Bộ mã hóa | Đầu rác | Đầu 9 nhóm | Chạy ở |
|---|---|---|---|---|
| Nền (P3) | TF-IDF ký tự 3–5 và từ 1–2, dùng lại `fit_text` | Hồi quy logistic | Hồi quy logistic một-với-còn-lại, 9 đầu ra | CPU |
| Ít nhãn thật (P4a) | Sentence transformer tiếng Việt (bkai bi-encoder hoặc multilingual-e5) + SetFit | Đầu logistic | Đầu logistic 9 nhóm | CPU suy luận, GPU học |
| Đủ nhãn (P4b) | PhoBERT-base, hoặc ViSoBERT nếu giấy phép cho phép, tinh chỉnh vài khối cuối | 1 logit | 9 logit | GPU học, CPU suy luận được |

Quy tắc cho đầu 9 nhóm:
- **Luôn có nhóm chính:** lấy nhóm có điểm cao nhất. Nếu điểm cao nhất dưới ngưỡng tin cậy (chọn trên tập validation), gắn `category_confidence = "LOW"` và gợi ý nhóm 9.
- **Cho phép nhiều nhóm phụ:** một tin có thể vừa "quá giờ" vừa "tiếng ồn". Học bằng 9 sigmoid độc lập (đa nhãn). Trả nhóm chính và các nhóm phụ có điểm vượt ngưỡng riêng.
- **Tin rác vẫn được phân nhóm** theo yêu cầu "luôn phân loại", nhưng trường `category` của tin rác chỉ để tham khảo.
- Hiệu chỉnh nhiệt độ (temperature scaling) cho 9 điểm trên tập hiệu chỉnh.

### [4] Kho hành vi người gửi

Viết lại từ `antispam/context.py`, giữ ý tưởng chính: chỉ nhìn quá khứ, giới hạn bộ nhớ, ô lưới 300 m.

Với mỗi tin mới, đọc trước khi ghi:

| Khóa | Cửa sổ | Thống kê |
|---|---|---|
| Người gửi | 1 giây, 1 phút, 1 giờ, 24 giờ | Số tin; số tin bị nghi rác; số tin trùng văn bản; khoảng cách tới tin trước; số vị trí khác nhau |
| Người gửi | 7 ngày, 30 ngày (tùy chọn) | Số ngày hoạt động; tỷ lệ rác bị nghi |
| Vị trí 300 m | 1 giờ | Số tin; số người khác nhau; số tin cùng nhóm vi phạm |
| Văn bản trùng hoặc gần trùng | 1 giờ, 24 giờ | Số tin; số người gửi khác nhau |

**"Bị nghi rác" lấy từ đâu?** Không có nhãn thật lúc chạy. Có ba cách:

| Cách | Ưu | Nhược | Đề xuất |
|---|---|---|---|
| A. Dùng quyết định `is_spam` cuối của chính hệ thống cho các tin trước | Đúng nghĩa "bị nghi" mà người dùng thấy | Vòng lặp: đặc trưng phụ thuộc mô hình. Đổi mô hình là đổi đặc trưng | Dùng để **báo cáo và cảnh báo** |
| B. Dùng điểm của riêng mô hình văn bản cho các tin trước | Ổn định, không vòng lặp, tính được ngoài mẫu khi học | Bỏ qua tín hiệu hành vi | Dùng làm **đặc trưng đầu vào** cho cây kết hợp |
| C. Dùng nhãn đã được cán bộ xác nhận | Chính xác | Cần thời điểm xác nhận; chỉ dùng nhãn xác nhận trước thời điểm tin | Thêm khi có dữ liệu xác nhận |

Phương án đề xuất là kết hợp A và B: trả số tin bị nghi theo cách A trong đầu ra, và dùng cách B làm đặc trưng cho mô hình.

Cài đặt:
- Bản đầu dùng bộ nhớ trong tiến trình: deque theo khóa, như code cũ.
- Khi triển khai nhiều máy, chuyển sang Redis sorted set (`ZADD` theo timestamp, `ZCOUNT` theo cửa sổ). Giao diện `BehaviorStore` giữ nguyên, có hai bản cài đặt.
- Cùng một mã cho học, phát lại và suy luận. Bỏ hẳn bản sao trong `v7/features.py`.

### [5] Cây kết hợp

- Dùng lại `fit_tree`, `tree_scores`, cách chia thời gian và điểm văn bản ngoài mẫu trong `antispam/training.py`.
- Đầu vào: điểm rác của văn bản, 9 điểm nhóm, thống kê ở [4], giờ trong ngày (sin/cos theo giờ Việt Nam), chiều dài, thiếu GPS.
- Dùng lại `choose_threshold` (recall cao nhất dưới trần FPR) và hiệu chỉnh sigmoid. Tách ngưỡng cho nhóm có và chưa có lịch sử 24 giờ như V7 nếu dữ liệu đủ.

### [6] Lớp cảnh báo người gửi

Luật minh bạch, cấu hình được, chạy sau [5]:

| Mức | Ví dụ điều kiện (cần chỉnh trên dữ liệu thật) |
|---|---|
| `NONE` | Không có điều kiện nào |
| `WATCH` | ≥ 2 tin trong 1 giây, hoặc ≥ 5 tin trong 1 giờ, hoặc ≥ 2 tin bị nghi rác trong 24 giờ |
| `WARN` | ≥ 10 tin trong 1 giờ, hoặc ≥ 3 tin bị nghi rác trong 1 giờ, hoặc ≥ 50% tin trong 24 giờ bị nghi rác (khi có ≥ 4 tin) |
| `BLOCK_SUGGESTED` | ≥ 20 tin trong 1 giờ, hoặc ≥ 10 tin bị nghi rác trong 24 giờ. Chỉ là đề xuất cho cán bộ |

Mỗi cảnh báo kèm danh sách lý do. Có thể thêm một điểm rủi ro người gửi học bằng mô hình sau khi có đủ nhãn, nhưng luật là bản đầu vì dễ giải thích và dễ chỉnh.

Lưu ý: nhiều người dân cùng báo một vụ ồn lúc 23h là hành vi bình thường. Tin trùng nội dung từ nhiều người khác nhau ở cùng nơi không nên tự động bị coi là rác.

### [8] Đầu ra

```json
{
  "seq": 18452,
  "timestamp": 1765790400,
  "is_spam": false,
  "spam_probability": 0.07,
  "category": {"code": 3, "name": "Quá giờ quy định", "score": 0.81, "confidence": "HIGH"},
  "categories_secondary": [{"code": 7, "name": "Tiếng ồn trật tự", "score": 0.64}],
  "user_stats": {
    "1s":  {"total": 0, "suspected_spam": 0},
    "1h":  {"total": 2, "suspected_spam": 0},
    "24h": {"total": 3, "suspected_spam": 1}
  },
  "user_alert": {"level": "WATCH", "reasons": ["1 tin bị nghi rác trong 24 giờ"]},
  "duplicate_candidate": false,
  "verification_status": "UNVERIFIED"
}
```

`total` đếm các tin **trước** tin hiện tại, không gồm chính nó. Cần thống nhất quy ước này với bên dùng kết quả.

## 4. Dùng lại gì, viết mới gì

| Thành phần | Quyết định | Lý do |
|---|---|---|
| `antispam/data.py` | Giữ, sửa nhỏ | Thêm `seq`; đầu vào huấn luyện nhận `is_spam` và `category` thay cho `label` |
| `antispam/context.py` | Viết lại thành `BehaviorStore` | Thêm cửa sổ 1 giây theo `seq`, đếm tin bị nghi rác, trả thống kê cho đầu ra |
| `antispam/model.py` | Sửa lớn | Hai đầu ra văn bản; `Session` trả `user_stats` và cảnh báo; bỏ hoặc tách regex khẩn cấp |
| `antispam/training.py` | Giữ khung, sửa | Học thêm đầu 9 nhóm; điểm nhóm ngoài mẫu cũng theo 4 lần chia |
| `antispam/evaluation.py` | Giữ, mở rộng | Thêm macro-F1, F1 từng nhóm, ma trận nhầm lẫn, độ chính xác top-2 |
| `antispam/__main__.py` | Sửa | Đầu ra JSON mới; thêm lệnh `stats` để xem hồ sơ một người gửi |
| `tests/` | Giữ, mở rộng | Test chính xác cho từng cửa sổ, nhất là ranh giới 1 giây và cùng giây |
| `v6/` (bộ sinh, ngân hàng câu 7 lĩnh vực) | Thay bằng `v9/data/` | Nhãn không khớp 9 nhóm. Giữ ý tưởng: seed cố định, SHA-256, tách theo họ mẫu để tránh rò rỉ |
| `v7/`, notebook V7 và V8 | Lưu trữ, không phát triển tiếp | Gắn với XLM-R 2 logit và bộ đặc trưng riêng. Kết quả vẫn có giá trị tham khảo |
| `web/`, `AntiSpam.html` | Làm lại ở giai đoạn cuối | Hiển thị số liệu V7, không còn đúng |
| `pretrained/fetch.py` | Thay | Tải mô hình tiếng Việt mới theo phiên bản ghim |

## 5. Bộ dữ liệu V9

### 5.1 Nguyên tắc

- **Đầu vào chỉ có 5 trường.** Nhãn để ở tệp riêng. Mọi trường phụ của bộ sinh (kịch bản, nhân vật) để ở tệp kiểm toán và không bao giờ đưa vào mô hình.
- **Ưu tiên tin thật.** Nếu có tin báo thật, dù chưa gán nhãn, đó là nguồn quý nhất. Dữ liệu sinh chỉ để khởi động và để kiểm thử hành vi người gửi.
- **Tập kiểm thử cuối là tin thật do người gán** (ít nhất 1.000–2.000 tin). Không đánh giá cuối trên dữ liệu sinh.

### 5.2 Lược đồ

```
inputs.csv   text, timestamp, longitude, latitude, userid
labels.csv   is_spam (0/1), category (1–9), categories_extra (vd "7" hoặc ""), spam_type
audit.csv    seq, split, source (real/synthetic), persona, scenario, annotator, ...
```

`spam_type` chỉ để phân tích lỗi, gợi ý: `ADVERTISING` (quảng cáo), `NONSENSE` (vô nghĩa, gõ thử), `PRANK` (báo đùa, bịa), `FLOOD` (gửi lặp hàng loạt), `HARASSMENT` (quấy rối, nhắm vào cá nhân), `OFF_TOPIC` (không phải phản ánh vi phạm; cần chốt có tính là rác không).

### 5.3 Hướng dẫn gán nhãn

Viết `docs/huong-dan-gan-nhan.md`. Theo các nghiên cứu về 311, lỗi lớn nhất đến từ nhãn không nhất quán. Nội dung tối thiểu:

- Định nghĩa "tin rác" bằng ví dụ dương, ví dụ âm và các ca biên. Ví dụ: tin mô tả thật nhưng thiếu địa chỉ có phải rác không? Tin trùng của người khác báo cùng vụ?
- Mỗi nhóm trong 9 nhóm có 5–10 ví dụ điển hình và 3–5 ví dụ dễ nhầm. Các cặp dễ nhầm nhất: 1 với 2 (không phép hay sai phép), 3 với 7 (quá giờ hay tiếng ồn), 4 với 5 (nhà nghỉ không khai báo hay có mại dâm), 6 với 9.
- Quy tắc chọn nhóm chính khi tin nói nhiều vi phạm.
- Ít nhất 10% tin được hai người gán độc lập. Báo cáo Cohen's kappa. Chỉ học trên tập có kappa đạt mức thống nhất trước.

### 5.4 Sinh dữ liệu (khi chưa đủ tin thật)

1. **Ngân hàng câu theo 9 nhóm:** mỗi nhóm 150–300 câu gốc, viết tay hoặc LLM soạn rồi người duyệt. Mỗi câu có loại cơ sở (karaoke, nhà nghỉ, tiệm cầm đồ...), hành vi, thời điểm, địa chỉ giả.
2. **Biến thể ngôn ngữ:** bỏ dấu, viết tắt (`k`, `ko`, `dc`), sai chính tả, teencode, thêm thời gian và số nhà. Giữ họ câu (câu gốc và các biến thể) trong cùng một phần dữ liệu để tránh rò rỉ, như V6.
3. **Tin rác:** quảng cáo vay tiền, cá độ, bán hàng; chuỗi vô nghĩa; báo đùa; nội dung xúc phạm; tin lặp hàng loạt.
4. **Mô phỏng người gửi theo vai:**

| Vai | Tỷ lệ gợi ý | Hành vi |
|---|---|---|
| Người dân thường | 80% | 1–3 tin/tháng, vị trí quanh nơi ở |
| Người báo nhiều, hợp lệ | 8% | Báo lặp một cơ sở ồn nhiều đêm. Không phải rác, là ca khó |
| Nhóm cùng báo một vụ | 5% | Nhiều người khác nhau, cùng nơi, trong 1 giờ |
| Người gửi rác thủ công | 5% | Xen kẽ tin rác và tin thật |
| Máy gửi hàng loạt | 2% | Nhiều tin trong 1 giây hoặc 1 phút, nội dung gần trùng, vị trí cố định hoặc thiếu |

5. **Thời gian:** theo nhịp thật (nhiều tin buổi tối, đặc biệt nhóm 3 và 7 sau 22h). Phủ ít nhất 60–90 ngày để có cửa sổ 30 ngày.
6. **Vị trí:** cụm quanh các "cơ sở" giả trong vài quận, một phần thiếu GPS.
7. **Cỡ gợi ý:** 100.000–150.000 tin, mỗi nhóm ít nhất 5.000 tin hợp lệ. Tỷ lệ rác để là tham số. Đánh giá ở nhiều mức (5%, 15%, 30%), vì chưa biết tỷ lệ thật.

### 5.5 Chia dữ liệu

- Theo thời gian, cùng khung như cũ: 70% học (25% đầu khởi động lịch sử), 10% hiệu chỉnh, 10% chọn ngưỡng, 10% kiểm thử.
- Tách theo họ câu: một câu gốc chỉ nằm trong một phần.
- Báo cáo riêng cho người gửi mới (không có trong phần học) và người gửi cũ.

## 6. Đánh giá

| Đầu ra | Chỉ số chính | Chỉ số phụ |
|---|---|---|
| Tin rác | Recall tại FPR ≤ 0,5% hoặc 1% trên tập kiểm thử | PR-AUC, Brier, FPR theo nhóm vi phạm (tránh dồn báo nhầm vào một nhóm) |
| 9 nhóm | Macro-F1 | F1 từng nhóm, top-2 accuracy, ma trận nhầm lẫn, độ chính xác khi `confidence = HIGH` |
| Thống kê hành vi | Đúng tuyệt đối so với cách đếm thủ công | Test ranh giới: đúng 1 giây, 3.600 giây, 86.400 giây; nhiều tin cùng giây |
| Cảnh báo | Precision của `WARN` và `BLOCK_SUGGESTED` trên người gửi đã gán nhãn | Tỷ lệ người dân thường bị cảnh báo |
| Vận hành | Độ trễ p95 trên CPU mỗi tin | Bộ nhớ của kho hành vi trên 1 triệu tin/ngày |

Đối chứng bắt buộc: mô hình chỉ có văn bản, mô hình chỉ có hành vi, và mô hình kết hợp. Tiếp tục làm phép bỏ từng nhóm tín hiệu như `--ablate` cũ.

## 7. Lộ trình

| Giai đoạn | Việc chính | Kết quả kiểm tra được |
|---|---|---|
| **P0 · Chốt định nghĩa** | Trả lời các câu hỏi ở mục 8; viết hướng dẫn gán nhãn bản 1 | `docs/huong-dan-gan-nhan.md`, danh sách ca biên |
| **P1 · Dữ liệu V9** | Ngân hàng câu 9 nhóm và rác; bộ mô phỏng người gửi; xuất 3 tệp; SHA-256; test kiểm tra lược đồ | `v9/data/`, `python v9/data/prepare.py` tạo lại được bit-by-bit |
| **P2 · Kho hành vi** | `BehaviorStore` với `seq`, cửa sổ 1 giây, 1 giờ, 24 giờ, đếm tin bị nghi rác; bản bộ nhớ trong tiến trình | Test đếm đúng ở mọi ranh giới; đo bộ nhớ và tốc độ |
| **P3 · Nền CPU** | TF-IDF cho rác và 9 nhóm; cây kết hợp; hiệu chỉnh; ngưỡng; đầu ra JSON mới | `bash run.sh train/predict` chạy với dữ liệu V9; báo cáo chỉ số |
| **P4 · Transformer** | SetFit trên ít nhãn thật; PhoBERT hoặc ViSoBERT đa nhiệm khi đủ nhãn; so với P3 | Notebook Colab mới sinh từ mã nguồn; bảng so sánh |
| **P5 · Cảnh báo và tích hợp** | Luật cảnh báo cấu hình được; chế độ luồng; tùy chọn Redis | Ví dụ đầu ra cho từng vai người gửi |
| **P6 · Đánh giá và trang xem** | Đánh giá trên tin thật; cập nhật README và trang xem | Báo cáo V9, trang xem mới |

P2 không phụ thuộc mô hình, có thể làm song song với P1.

## 8. Câu hỏi cần bạn chốt (P0)

1. **Có tin báo thật không?** Bao nhiêu, đã có nhãn rác hoặc nhóm chưa, được phép dùng để học không? Đây là quyết định lớn nhất cho P1.
2. **Định nghĩa tin rác:** tin hợp lệ nhưng không thuộc 9 nhóm (ví dụ hỏi thủ tục, báo tai nạn giao thông) có tính là rác không? Nếu không, có cần thêm nhóm "ngoài phạm vi" thứ 10 không?
3. **Một nhóm hay nhiều nhóm:** chỉ cần một nhóm chính, hay cần cả nhóm phụ khi tin nêu nhiều vi phạm?
4. **Quy ước đếm:** "trong 1 giây" tính các tin trước đó trong cửa sổ [t − 1 giây, t], không gồm tin hiện tại. Có đúng ý bạn không? Có cần thêm 1 phút, 7 ngày, 30 ngày không?
5. **"Bị nghi là rác"** lấy theo quyết định của hệ thống (cách A ở mục 3) có đúng ý không, hay cần nhãn cán bộ xác nhận?
6. **Mức báo nhầm chấp nhận được** cho tin rác: 0,5% hay 1%? Tin bị gắn rác sẽ bị loại hay chỉ hạ ưu tiên?
7. **Môi trường chạy:** chỉ CPU hay có GPU khi suy luận? Lưu lượng dự kiến (tin mỗi ngày, đỉnh mỗi giây)? Cần độ trễ bao nhiêu?
8. **Cờ khẩn cấp** (cháy, tai nạn) cũ có giữ không? Không thuộc 9 nhóm vi phạm.
