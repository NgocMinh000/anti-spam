# 09 · Sửa bộ dữ liệu v1 thành v2

Tệp này liệt kê mọi điểm cần sửa trong `data/v1` để có bộ v2. Mỗi điểm ghi: số đo trên v1, mục tiêu cho v2, chỗ gây ra trong `data/scripts/`, và cách kiểm tra. Các số đo lấy từ phân tích ngày 16/12/2026 trên `data/v1/dataset.csv` (120.000 tin). Để có số đo, pipeline V9 (TF-IDF) đã được học trên v1 và chấm trên `v9/holdout/sonnet_1000.csv`.

Ngoài tệp này, các hướng dẫn 01–08 vẫn giữ nguyên hiệu lực. Ở chỗ nào hai bên khác nhau, theo tệp này.

## 0. Quyết định đã chốt

**FLOOD giữ ngưỡng 5 tin.** Một mã gửi từ 5 tin trở lên, cùng nội dung hoặc gần giống, trong tối đa 30 phút, thì mọi tin của đợt là rác, `spam_type = FLOOD`. Từ 2 đến 4 tin như vậy thì **không** phải FLOOD. Nếu nội dung là một phản ánh, tin vẫn hợp lệ; hệ thống chỉ cảnh báo người gửi. Chi tiết ở [mục A1](#a1-ngưỡng-flood-5-tin-và-vùng-biên-4--5).

## 1. Bảng tổng hợp

Mức: **P0** làm hỏng nhãn hoặc số đo, phải sửa trước. **P1** tạo lối tắt hoặc làm mô hình hụt trên dữ liệu ngoài. **P2** chất lượng và quy trình.

| Mã | Vấn đề | Mức | v1 | Mục tiêu v2 |
|---|---|---|---|---|
| A1 | Không có tin nào ở vùng biên 4 / 5 tin; FLOOD quá đồng dạng | P0 | Đợt FLOOD 6–18 tin, trung vị 12 tin trong 80 giây; gửi lặp hợp lệ chỉ 2–3 tin | Có nhiều đợt đúng 4 tin (hợp lệ) và đúng 5 tin (FLOOD) |
| A2 | Tin mất bằng chứng của nhãn do bị cắt | P0 | 14,7% tin hợp lệ, 88% tin loại S | 0 tin dở dang; ≥ 98% tin có bằng chứng |
| A3 | Bộ kiểm tra độc lập dùng ngưỡng FLOOD khác | P0 | 17 tin FLOOD trong các đợt 3–4 tin | Gán lại theo ngưỡng 5 tin |
| B1 | Ghép mảnh theo thứ tự cố định, câu sai ngữ pháp | P0 | 13.625 tin "từ 8h tối tới {giờ}h giờ vẫn" | Câu tự nhiên; ≥ 95% đạt khi đọc mẫu |
| B2 | Kho câu gốc quá nhỏ | P1 | 3 câu mỗi hành vi; 100% câu ở tập kiểm tra đã gặp khi học | ≥ 20 cách nói mỗi hành vi; ≤ 80% đã gặp |
| B3 | Tin rác lắp vào khung tin báo | P1 | 24,1% tin quảng cáo | 0%; mỗi tin rác viết liền một mạch |
| B4 | Lối tắt từ vựng | P1 | "k", "j", "s", "d" chỉ có ở tin rác; từ nối có trong 100% tin đa nhãn | Dùng chung cho cả hai lớp |
| B5 | Tin ngoài phạm vi có khuôn riêng | P1 | 1.693 / 2.400 tin có "(khu vực đường …)" | Không có khuôn riêng |
| B6 | Số điện thoại, link, emoji luôn đứng cuối câu | P1 | 100% | ≥ 50% nằm giữa hoặc đầu câu |
| B7 | Nhiễu chữ không giống lỗi gõ thật | P2 | "cchiếu", "tiiêu", "c cu" | Lỗi telex/VNI, bỏ dấu theo thói quen từng người |
| C1 | Các cột bề mặt ghép lại đoán được rác | P1 | Cây nông: AP 0,52, AUC 0,76 | AP ≤ 0,40, AUC ≤ 0,68 |
| D1 | Quá nhiều người gửi có cả tin rác lẫn tin thật | P1 | 33% người gửi nhiều tin | 5–10% |
| D2 | Đặc trưng hành vi gần như không có tác dụng | P1 | Bỏ nhóm người gửi: bắt rác 90,3% → 89,1% | Bỏ nhóm người gửi hoặc độ giống: bắt rác giảm ≥ 3 điểm |
| E1 | Cột tác giả và trạng thái duyệt không đúng thực tế | P0 | 8 tác giả ghi tên, nhưng mọi tin do một script sinh; `RELABELED_AGREE` 100% | Ghi đúng nguồn; gán lại nhãn thật trên một mẫu |
| E2 | `report.md` bỏ sót phép kiểm của 08 | P1 | Thiếu mục 3.3, 3.5, 5 | Đủ mọi phép kiểm ở [mục G](#g-phép-kiểm-bắt-buộc-trong-reportmd-của-v2) |
| E3 | Đường dẫn tuyệt đối trong script | P2 | `/home/thienvt2/...` | Đường dẫn tương đối theo repo |

## A. Nhãn và định nghĩa

### A1. Ngưỡng FLOOD 5 tin và vùng biên 4 / 5

**Quy tắc gán nhãn** (thay bảng 1.3 của [02](02-dinh-nghia-nhan.md#13-ngưỡng-phân-biệt-gửi-lặp)):

| Tình huống trong tối đa 30 phút, cùng một mã | Nhãn |
|---|---|
| ≥ 5 tin cùng nội dung hoặc gần giống | `is_spam = 1`, `FLOOD`, **mọi tin** của đợt, kể cả tin đầu |
| 2–4 tin cùng nội dung hoặc gần giống, nội dung là phản ánh | Hợp lệ, nhóm theo nội dung, ca khó `HN05` |
| 2–4 tin cùng một quảng cáo | `ADVERTISING`, không phải `FLOOD` |
| 2–4 tin vô nghĩa hoặc thử | `NONSENSE`, không phải `FLOOD` |
| ≥ 5 mã khác nhau gửi gần như y hệt trong ≤ 10 phút, cùng nguồn | `FLOOD`, kiểu con `FL_MULTI_ID` |

"Gần giống" nghĩa là Jaccard trigram ký tự ≥ 0,7, hoặc cùng `template_key` (bỏ dấu, số thành `#`). Một mã gửi ≥ 5 tin y hệt nhưng trải **dài hơn 30 phút** là vùng mơ hồ: **không sinh** trong v2.

**Chỗ gây ra trong v1** (`build_plan.py`):
- Đợt FLOOD: `n_m = min(rem, rng.randint(6, 18))`, nên không có đợt 5 tin.
- Bot gửi cách nhau 0–10 giây, `ANGRY_FLOOD` cách nhau 20–90 giây, nên cả đợt nằm gọn trong vài phút.
- `CIT_DUPSUBMIT`: `n_m = rng.choice([2, 2, 3])` cách nhau 5–40 giây, nên không có đợt 4 tin.

**Mục tiêu v2:**

| Loại đợt | Số tin mỗi đợt | Khoảng cách giữa hai tin | Số đợt tối thiểu |
|---|---|---|---|
| FLOOD | 5–6: 35%; 7–10: 35%; 11–30: 30% | Bot 1–15 giây: 50%; người 20 giây – 5 phút: 50%; cả đợt trong ≤ 30 phút | 800 |
| `FL_MULTI_ID` | 5–12 mã, mỗi mã 1–2 tin | Cả đợt trong ≤ 10 phút | 20–30% số đợt FLOOD |
| Gửi lặp hợp lệ (`HN05`) | 2: 50%; 3: 30%; **4: 20%** | 10 giây – 25 phút | 1.500, trong đó ≥ 300 đợt 4 tin |
| Quảng cáo hoặc vô nghĩa lặp 2–4 lần | 2–4 | Như trên | 300 |

Thêm các ca biên để mô hình phải đếm đúng:
- Đợt đúng **4 tin trong 3 phút** (hợp lệ) và đợt đúng **5 tin trong 25 phút** (FLOOD).
- Đợt 4 tin đổi số nhà (hợp lệ) và đợt 5 tin đổi số nhà (FLOOD).

**Biến thể trong đợt FLOOD:** v1 chỉ thêm "số 177", "gấp", "!!!" hoặc dấu chấm vào cuối. Ở v2:
- Với `FL_VARIANT`, ≥ 30% tin khác tin gốc ít nhất 3 từ: đổi trật tự, đổi cách gọi cơ sở, thêm hoặc bớt dấu.
- Với `FL_SHORT_REPEAT`, câu ngắn như "ồn quá", "xử lý đi", "???" phải có ở cả các đợt 2–4 tin hợp lệ (nếu là phản ánh) để mô hình không học thuộc câu.

**Kiểm tra:** đếm số đợt theo kích thước và theo khoảng thời gian. Đếm trực tiếp trên dữ liệu: mọi tin FLOOD thuộc một nhóm ≥ 5 tin gần giống của cùng mã trong ≤ 30 phút, hoặc ≥ 5 mã cùng khuôn trong ≤ 10 phút; không tin hợp lệ nào thuộc nhóm như vậy.

### A2. Mỗi tin hợp lệ phải có bằng chứng cho nhãn

**v1:** `enforce_length()` chạy **sau** khi đã ghép mở đầu, cơ sở, địa chỉ và thời gian, rồi cắt tin S còn 6–10 từ và tin M còn 18–28 từ. Cụm hành vi bị cắt mất.
- 11.353 / 12.866 tin S (88%) và 14,7% tin hợp lệ không phải ca khó không còn mảnh nào của cụm hành vi.
- 9,8% tin hợp lệ kết thúc bằng từ dở dang: "quán ăn nhậu bình dân tại ngõ 81 đường" (nhãn 9), "tiem xong hoi dem qua toi" (nhãn 8).
- Trên tập kiểm tra của v1: đúng nhóm 96,6% khi còn cụm hành vi, 38,4% khi đã mất.

**v2:**
1. Sinh **lõi hành vi trước**, chọn độ dài lõi theo `length_bucket`. Chỉ thêm mở đầu, địa chỉ, thời gian khi còn chỗ.
2. **Không cắt theo số từ.** Nếu tin dài hơn bucket, sinh lại hoặc đổi bucket rồi ghi lại `length_bucket` theo văn bản cuối.
3. Tin XS và S chỉ gồm lõi và tối đa một chi tiết. Ví dụ: "karaoke hát to 1h", "nhà nghỉ ko khai báo khách", "cầm đồ nhận xe ko giấy".
4. Mỗi nhóm phụ trong `categories_extra` cũng phải có bằng chứng trong văn bản.
5. Ca khó gián tiếp (như `HC07`, `HC11`) vẫn phải suy ra được nhóm khi đọc. Ghi lý do vào `notes`.

**Kiểm tra:** xem [G1, G2](#g-phép-kiểm-bắt-buộc-trong-reportmd-của-v2).

### A3. Gán lại bộ kiểm tra độc lập theo ngưỡng 5 tin

Trong `v9/holdout/sonnet_1000.csv` có 7 người gửi với 27 tin FLOOD:

| userid (đầu) | Số tin | Trong | Nội dung tin đầu | Theo ngưỡng 5 tin |
|---|---:|---:|---|---|
| `b27cbb97` | 4 | 327 giây | bar o pho Dinh Cong Thuong mo qua gio | Hợp lệ, nhóm 3 |
| `29ee3f08` | 3 | 40 giây | Có mại dâm ở đây | Hợp lệ, nhóm 5 |
| `c1a5a227` | 4 | 384 giây | Quán karaoke số 5 ngõ 23 Cầu Giấy hát quá giờ | Hợp lệ, nhóm 3 |
| `7e142114` | 3 | 65 giây | Cầm đồ lãi cao!!! | **Cần người quyết**: phản ánh nhóm 6 hay quảng cáo |
| `f0674144` | 3 | 147 giây | Nhà nghỉ Hạnh Phúc ngõ 11 Tôn Thất Tùng không khai báo | Hợp lệ, nhóm 4 |
| `864fa2db` | 5 | 410 giây | Karaoke Thiên Hương ồn ào, quá giờ, ko phép | Giữ FLOOD |
| `094f5a05` | 5 | 309 giây | ồn quá | Giữ FLOOD |

Nhóm ở cột cuối là đề xuất theo nội dung. Hãy xác nhận khi gán lại. **Không ghi đè tệp gốc**: tạo `v9/holdout/sonnet_1000_flood5.csv` và ghi lại lý do, để vẫn so được với các số đo cũ.

## B. Văn bản

### B1. Bỏ ghép mảnh theo thứ tự cố định

**v1:** mọi tin đi theo một khuôn: mở đầu → cơ sở → địa chỉ → thời gian → hành vi → phương ngữ → kết. Mảnh thời gian được chèn bất kể có hợp câu hay không:
- "từ 8h tối tới {giờ}h giờ vẫn" có trong 13.625 tin. Chữ "giờ" bị lặp sau "h" ở 13.435 tin. Có câu tự mâu thuẫn như "từ 8h tối tới 18h h vẫn".
- Câu không có nghĩa: "bây giờ 0h sáng rồi mà vẫn hành lang tối om", "bây giờ 1h sáng rồi mà vẫn sau 2h khuya vẫn thấy mở cửa".

**v2, làm theo [06](06-sinh-van-ban.md):** script sinh thẻ kịch bản và 5 trường; câu chữ do LLM (≥ 3 họ) hoặc người viết theo thẻ. Nếu vẫn dùng script cho một phần:
- Mỗi mảnh là **một câu hoặc mệnh đề hoàn chỉnh**. Mảnh thời gian khớp với giờ gửi: tin gửi lúc 18h không được nói "tới 18h", và không lặp "h giờ".
- Thứ tự mảnh thay đổi được, ít nhất 6 khuôn câu. Vị trí của lõi hành vi rải đều ở đầu, giữa, cuối.
- Phần script chiếm tối đa 30% số tin hợp lệ. Mỗi tin ghi nguồn ở `author` (xem E1).

**Kiểm tra:** đọc mẫu 300 tin phân tầng theo nguồn, loại, độ dài; ≥ 95% tin "người thật có thể viết như vậy". Chạy regex tìm "h giờ", "h h", "tới \d+h giờ".

### B2. Mở rộng kho câu gốc

| Kho | v1 | v2 |
|---|---:|---:|
| Cách nói cho mỗi hành vi (`BEHAVIOUR_PHRASES`) | 3 | ≥ 20, từ ≥ 3 nguồn viết |
| Mẫu tin rác (`SPAM_TEMPLATES`) | 83 | ≥ 400, mỗi kiểu con ≥ 12 |
| Tình huống ngoài phạm vi | 10 | ≥ 100 |
| Câu bối cảnh, mở đầu, kết | 15 / 38 / 16 | ≥ 60 / 80 / 50, hoặc để LLM viết |

Thêm cột `phrase_id` vào `dataset.csv` cho tin sinh từ kho. Giữ 20–30% số cách nói của mỗi hành vi **chỉ dùng trong 20% thời gian cuối**, để tập kiểm tra có cách nói chưa gặp.

**Kiểm tra:** tỷ lệ tin hợp lệ ở 10% cuối dùng cách nói đã gặp trong 90% đầu ≤ 80% (v1: 100%). Các chỉ số đa dạng ở [08 mục 4](08-kiem-dinh-va-chia.md#4-kiểm-tra-đa-dạng).

### B3. Tin rác viết liền một mạch

**v1:** tin rác đi qua cùng khung với tin báo. 24,1% tin quảng cáo có địa chỉ hoặc giờ kiểu tin báo đứng trước lời rao, như "quán đó tại ngõ 18 đường Phạm vaynhanh247.example/…". Tin PRANK có "bây giờ 0h sáng rồi mà vẫn phát hiện cơ sở này nuôi khủng long".

**v2:** sinh tin rác theo nhánh riêng trong `generate_text.py`, không đi qua bước 2–4 (cơ sở, địa chỉ, thời gian) của tin báo.
- Quảng cáo có thể nhắc cơ sở và địa chỉ của chính nó ("karaoke Hồng Hạc 12 Lê Lợi giảm 30%…").
- PRANK và `FL_REPORT_COPY` giả dạng phản ánh, nhưng phải là một câu liền mạch.
- Thêm quảng cáo ngắn, tự nhiên, gắn với chính các loại cơ sở: combo karaoke, massage giảm giá, phòng trà bán vé, cầm đồ lãi thấp. Bộ độc lập bỏ lọt đúng những tin này.

### B4. Lối tắt từ vựng

| Hiện tượng trên v1 | Mục tiêu v2 |
|---|---|
| "k" 293, "j" 355, "s" 340, "d" 259 lần ở tin rác; 0–1 lần ở tin hợp lệ | Một bảng viết tắt dùng chung cho cả hai lớp (k, ko, j, dc, r, z, e, a, mk, ng, vs…). Tỷ lệ tin có từng dạng chênh ≤ 3 điểm % giữa hai lớp |
| "ngoài ra còn", "kèm theo đó là", "chưa hết, bên trong còn" có trong 5.284 tin, 100% là đa nhãn | ≥ 15 cách nối; cũng dùng trong tin một nhãn (nói thêm chi tiết của cùng hành vi). Precision "có từ nối → đa nhãn" ≤ 70% |
| "tuyệt", "phút", "xấu", "chút", "alo", "duyên" gần như chỉ có ở tin rác | Các từ thường gặp phải có ở cả hai lớp. Từ đặc trưng thật của rác (cccd, nhà cái, vay…) thì giữ |

### B5. Tin ngoài phạm vi

Giữ chính sách của [02](02-dinh-nghia-nhan.md): `is_spam = 0`, `category = 9`, `out_of_scope = 1`, tối đa 2–3%. Nhưng:
- Bỏ khuôn "(khu vực đường …, …, số N)". Viết như tin báo thường, địa chỉ đặt tự nhiên trong câu.
- Mở rộng lên ≥ 100 tình huống: giao thông, điện nước, người lạc, cây đổ, rác thải, mất trộm, tranh chấp hàng xóm…
- Một số tin ngoài phạm vi có giờ khuya, có số điện thoại, không dấu, để không khác tin trong phạm vi ở các cột bề mặt.

### B6. Vị trí của số điện thoại, link, emoji

**v1:** `apply_postprocess()` luôn gắn các phần này vào **cuối** tin.

**v2:**
- Đặt ở đầu, giữa hoặc cuối, mỗi vị trí ≥ 20%. Viết theo ngữ cảnh: "sđt chủ quán 09…", "tôi số 09…, cán bộ cần thì gọi", "link bài báo …", "page của quán fb.com/…".
- Tin hợp lệ có số điện thoại thì số đó là của người báo hoặc của cơ sở. Tin rác có số điện thoại thì số đó dùng để liên hệ mua bán.

### B7. Nhiễu chữ giống lỗi gõ thật

**v1:** 27% tin bị đảo, nhân đôi hoặc xóa một ký tự ngẫu nhiên ("cchiếu", "chíhn", "tiiêu", "ường", "Truuong", "àBu Cát"). `ABBREV_MAP` còn biến "công cụ" thành "c cu". Trên 47 tin không dấu của bộ độc lập, đúng nhóm chỉ 63,8% (V9: 74,5%).

**v2:**
- Lỗi đảo hoặc nhân đôi ký tự: ≤ 3% số tin.
- Thêm lỗi telex/VNI sót ("dduwowngf", "khoong"), thiếu một dấu, gõ liền ("nhànghỉ").
- **Gắn kiểu gõ với người gửi**: người gõ không dấu thì gõ không dấu ở mọi tin. Kiểu gõ vẫn phân bố đều giữa hai lớp.
- Chỉ viết tắt cả từ ("không" → "ko"/"k"), không cắt một âm của từ ghép ("công cụ" → "c cu").

## C. Các cột bề mặt

Từng cột riêng lẻ của v1 đều qua ngưỡng, nhưng một cây nông (sâu 3) trên mọi cột cùng lúc đạt AP 0,52 và AUC 0,76 trên 20% tin cuối (mục tiêu 08: AP ≤ 0,45).

| Cột | v1: hợp lệ / rác | v2: hợp lệ / rác |
|---|---|---|
| Có số điện thoại | 4,0% / 17,5% | 8% / 14% |
| Có link | 2,0% / 8,6% | 4% / 7% |
| Không nhắc cơ sở | 14,6% / 29,5% | 20% / 26% |
| Không có địa chỉ | 22,4% / 43,9% | 28% / 34% |
| Có nhắc giờ | 50,3% / 26,0% | 42% / 36% |
| Vị trí `RANDOM` | 3,2% / 10,2% | 5% / 7% |

Chỗ sửa: `draw_style()` trong `build_plan.py` (dòng 209–225 đặt 4%/2% cho tin hợp lệ, 20%/9% cho tin rác), và các trọng số `loc_rel` của nhánh rác.

**Kiểm tra:** cây nông trên toàn bộ cột bề mặt, gồm `hour`, `region`, các cột `style_*`, `has_*`, `mentions_*`, `address_precision`, `length_bucket`, `location_relation`. Đạt khi AP `is_spam` ≤ 0,40, AUC ≤ 0,68, và độ đúng nhóm (không dùng `establishment_type`) ≤ 30%.

## D. Hành vi người gửi

### D1. Người gửi có cả tin rác lẫn tin thật

v1: 7.719 / 23.353 người gửi nhiều tin (33%). Hướng dẫn chỉ đặt mức sàn ≥ 3%, nên script đã vượt rất xa.

**v2:** 5–10%, chủ yếu từ các vai có lý do: người thử ứng dụng rồi báo thật (`TESTER`), người bực tức gửi dồn rồi báo đúng, đối thủ cạnh tranh.

### D2. Kịch bản mà chỉ hành vi mới nhận ra

Trên v1, bỏ nhóm người gửi chỉ làm bắt rác giảm 1,2 điểm; bỏ vị trí và bỏ độ giống gần như không đổi. Thêm vào v2:
- Bot đổi số nhà, đổi tên cơ sở qua các tin (`FL_VARIANT`) và nhiều mã cùng khuôn trong vài phút (`FL_MULTI_ID`), như ở A1.
- Hàng xóm cùng báo một vụ trong 300 m và 1 giờ, mỗi người viết lời của mình (hợp lệ). Đây là dữ liệu để các đặc trưng `near_*` học phía hợp lệ.
- Đợt hợp lệ 2–4 tin (A1), để `user_n_1m` và `exact_n_1h` không tự động có nghĩa là rác.

**Kiểm tra:** sau khi học, bỏ nhóm đặc trưng người gửi hoặc nhóm độ giống làm bắt rác giảm ≥ 3 điểm, và bắt FLOOD trên bộ độc lập ≥ 80%.

## E. Siêu dữ liệu và quy trình

### E1. Ghi đúng nguồn gốc
- `author`: ghi đúng nguồn đã viết ra văn bản. Tin do script ghép thì ghi `script-v2`. Chỉ ghi tên mô hình (vd `claude-sonnet-4`) khi mô hình đó thật sự viết câu. Chỉ ghi `human-01` khi người thật viết.
- `review_status`: để `UNREVIEWED` cho đến khi tin được gán lại thật. `relabel_by` để trống nếu chưa ai gán.
- Phép kiểm theo tác giả ([08 mục 3.5](08-kiem-dinh-va-chia.md#35-mô-hình-văn-bản-qua-tác-giả)) chỉ có nghĩa khi có ≥ 3 nguồn viết thật.

### E2. Gán lại nhãn thật
- Rút 1.000 tin, phân tầng theo loại, nhóm, ca khó và độ dài.
- Hai người hoặc hai họ LLM gán độc lập, không thấy nhãn gốc.
- Đạt: kappa `is_spam` ≥ 0,80; kappa `category` ≥ 0,70. Ghi các tin bất đồng vào `review/` và sửa trước khi đóng băng.

### E3. Script
- Thay `PLAN_DIR`, `OUT_DIR` tuyệt đối bằng đường dẫn tương đối theo vị trí script.
- Ghi seed và phiên bản catalog vào `report.md`.
- Thêm `data/scripts/__pycache__/` vào `.gitignore`.

## F. Thứ tự làm

1. Sửa định nghĩa và kế hoạch: A1, D1, C (`build_plan.py`), rồi chạy các phép kiểm phân bố trên `plan.csv` **trước khi** viết văn bản.
2. Sửa cách sinh văn bản: A2, B1, B3, B6, B7 (`generate_text.py`).
3. Mở rộng kho câu: B2, B4, B5 (`catalogs.py` hoặc lô LLM).
4. Ghi đúng siêu dữ liệu: E1, E3. Sinh `data/v2/`.
5. Chạy đủ mục G, gán lại nhãn (E2), sửa các tin bị loại.
6. Gán lại bộ độc lập (A3). Chạy phép đo mô hình (G10).

## G. Phép kiểm bắt buộc trong `report.md` của v2

Ngoài các phép kiểm đã có của [08](08-kiem-dinh-va-chia.md):

| Mã | Phép kiểm | Đạt khi | v1 |
|---|---|---|---|
| G1 | Tin hợp lệ (không phải ca khó, không ngoài phạm vi) chứa bằng chứng cho nhóm chính: còn cụm hành vi, hoặc người/LLM gán lại đúng nhóm khi chỉ đọc văn bản | ≥ 98% | 85,3% (đối chiếu cụm hành vi) |
| G2 | Tin kết thúc bằng từ dở dang (đường, tại, gần, bị, của, và, mà, tới, từ, số, ngõ, hẻm…) | 0 | 9,8% tin hợp lệ |
| G3 | Câu đọc tự nhiên trên mẫu 300 tin | ≥ 95% | không đo |
| G4 | Cây nông trên toàn bộ cột bề mặt (08 mục 3.3) | AP ≤ 0,40, AUC ≤ 0,68; nhóm ≤ 30% | AP 0,52, AUC 0,76 |
| G5 | Từ có ≥ 200 lần xuất hiện (kể cả từ 1 ký tự) | Precision rác ≤ 97%, trừ danh sách từ rác thật được duyệt | 27 từ ≥ 98% |
| G6 | Có từ nối → đa nhãn | Precision ≤ 70% | 100% |
| G7 | FLOOD: số đợt theo kích thước 5–6 / 7–10 / 11–30; số đợt hợp lệ 4 tin; mọi tin FLOOD thỏa ngưỡng, không tin hợp lệ nào thỏa | Theo bảng A1 | Không có đợt 5 tin hay đợt hợp lệ 4 tin |
| G8 | Tin hợp lệ ở 10% cuối dùng cách nói đã gặp ở 90% đầu | ≤ 80% | 100% |
| G9 | Người gửi nhiều tin có cả hai loại tin | 5–10% | 33% |
| G10 | Phép đo mô hình (xem dưới) | Theo bảng dưới | Xem cột v1 |

**G10. Phép đo mô hình.** Chạy:

```bash
python -m antispam train --csv data/v2/inputs.csv --labels data/v2/labels.csv --out <thư mục mới> --kind synthetic_v10 --ablate
python -m v9.holdout_eval --csv v9/holdout/sonnet_1000_flood5.csv --model v2=<thư mục mới>/model.joblib --out <thư mục kết quả>
```

| Chỉ số | v1 | Mục tiêu v2 |
|---|---:|---:|
| Nội bộ: đúng nhóm | 82,9% | ≥ 92% |
| Nội bộ: bắt rác / báo nhầm | 90,3% / 0,76% | Ghi lại; không đặt mục tiêu vì phụ thuộc độ khó của dữ liệu |
| Độc lập: báo nhầm | 3,2% | ≤ 5% |
| Độc lập: bắt rác | 73,5% | ≥ 85% |
| Độc lập: bắt FLOOD | 7/27 (ngưỡng cũ) | ≥ 80% (sau A3) |
| Độc lập: đúng nhóm | 71,0% | ≥ 78% |

Bộ độc lập chỉ có 1.000 tin do một nguồn viết. Đạt các mục tiêu trên chưa chứng minh mô hình dùng được với tin thật. Khi có tin thật, dù chỉ vài trăm tin, hãy đưa vào làm bộ kiểm tra thứ hai.
