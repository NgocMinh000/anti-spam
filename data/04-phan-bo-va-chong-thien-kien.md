# 04 · Phân bố mục tiêu và chống thiên kiến

Tài liệu này đặt **hạn ngạch trước khi tạo dữ liệu**: bao nhiêu tin cho mỗi nhãn, mỗi kiểu, mỗi giọng văn, mỗi khung giờ... Mục tiêu là để mô hình chỉ học được từ **nội dung** và **hành vi gửi**, không học được từ những đặc điểm phụ trùng hợp với nhãn.

Mọi con số tính cho quy mô đề xuất **N = 30.000 tin**. Với quy mô khác, giữ nguyên tỷ lệ phần trăm; các ngưỡng tối thiểu tuyệt đối (ví dụ "ít nhất 40 tin") thì giữ nguyên.

## 1. Nguyên tắc

1. **Bề mặt độc lập với nhãn.** Giọng văn, dấu, viết tắt, chữ hoa, emoji, vùng, giờ gửi, vị trí đứng, tác giả được chọn **trước**, theo cùng một phân bố cho cả hai lớp. Sau đó mới viết nội dung theo nhãn.
2. **Chỉ những phụ thuộc có thật mới được phép**, và chỉ ở mức vừa phải (mục 3). Mọi phụ thuộc khác là thiên kiến và phải bị loại.
3. **Không khung nào thuần một lớp.** Với mọi đặc trưng bề mặt, mỗi giá trị hoặc mỗi khoảng giá trị phải có cả tin rác lẫn tin hợp lệ.
4. **Đa dạng trước, số lượng sau.** Một hành vi viết theo 25 cách tốt hơn 250 tin viết theo 3 cách.
5. **Kiểm bằng số.** Mọi ràng buộc ở đây đều có phép kiểm tương ứng ở [08](08-kiem-dinh-va-chia.md). Lô nào không đạt thì sinh bù hoặc loại, không nới ràng buộc.

## 2. Hạn ngạch

### 2.1 Nhãn rác và hợp lệ

| | Tỷ lệ | Số tin (N = 30.000) | Dung sai |
|---|---:|---:|---|
| Hợp lệ (`is_spam = 0`) | 80% | 24.000 | ± 2 điểm % |
| Rác (`is_spam = 1`) | 20% | 6.000 | ± 2 điểm % |

Tỷ lệ rác thật chưa biết. Mức 20% đủ để mỗi kiểu rác có nhiều ví dụ mà không làm lệch mô hình quá xa thực tế. Khi có tin thật, ngưỡng sẽ được chọn lại trên phân bố thật.

### 2.2 Loại và kiểu rác (6.000 tin)

| `spam_type` | % tin rác | Số tin | Kiểu con: số tin tối thiểu mỗi kiểu | Ghi chú |
|---|---:|---:|---|---|
| `FLOOD` | 28% | 1.680 | `FL_REPORT_COPY` 35%, `FL_AD_COPY` 25%, `FL_SHORT_REPEAT` 15%, `FL_VARIANT` 15%, `FL_MULTI_ID` 10% | Từ ít nhất **90 đợt**, mỗi đợt 5–30 tin; không đợt nào quá 30 tin |
| `ADVERTISING` | 22% | 1.320 | Mỗi kiểu con ≥ 100; `AD_DISGUISED` ≥ 150 | |
| `NONSENSE` | 18% | 1.080 | Mỗi kiểu con ≥ 100; `NS_CHATTER` và `NS_MISDIRECTED` cộng lại ≥ 35% | Hai kiểu này dài và giống câu thường hơn "test", "alo" |
| `PRANK` | 16% | 960 | Mỗi kiểu con ≥ 100 | ≥ 50% có `category` (giả dạng phản ánh) |
| `HARASSMENT` | 16% | 960 | Mỗi kiểu con ≥ 100 | |

### 2.3 Chín nhóm (24.000 tin hợp lệ)

| Nhóm | % nhóm chính | Số tin | Tối thiểu |
|---|---:|---:|---:|
| 1 · Kinh doanh không phép | 11% | 2.640 | 1.500 |
| 2 · Kinh doanh sai phép | 10% | 2.400 | 1.500 |
| 3 · Quá giờ quy định | 13% | 3.120 | 1.500 |
| 4 · Không khai báo cư trú | 11% | 2.640 | 1.500 |
| 5 · Tệ nạn xã hội | 13% | 3.120 | 1.500 |
| 6 · Vi phạm cầm đồ | 9% | 2.160 | 1.500 |
| 7 · Tiếng ồn trật tự | 14% | 3.360 | 1.500 |
| 8 · Vi phạm an toàn PCCC | 9% | 2.160 | 1.500 |
| 9 · Vi phạm pháp luật khác | 10% | 2.400 | 1.500 |

Nhóm 9 gồm khoảng 1.800 tin vi phạm khác và **tối đa 600 tin ngoài phạm vi** (`out_of_scope = 1`, tức 2% tổng).

Nhóm lớn nhất không quá **1,6 lần** nhóm nhỏ nhất. Bộ V9 lệch tới 4,8 lần.

**Đa nhãn**

| Chỉ số | Mục tiêu |
|---|---|
| Tin hợp lệ có ≥ 1 nhóm phụ | 18% (khoảng 4.300 tin) |
| Tin có 2 nhóm phụ (ba nhóm) | ≥ 2% tin hợp lệ (khoảng 480 tin) |
| Số cặp (chính, phụ) khác nhau, mỗi cặp ≥ 20 tin | ≥ 30 cặp |
| Cặp lớn nhất | ≤ 15% số tin đa nhãn |
| Mỗi nhóm làm nhóm phụ | ≥ 150 tin |
| Tin chỉ quyết định nhóm chính ở bước 4 của [02 mục 2.1](02-dinh-nghia-nhan.md#21-chọn-nhóm-chính) | ≤ 2% số tin đa nhãn |

**Hành vi con và loại cơ sở**

| Chỉ số | Mục tiêu |
|---|---|
| Mỗi hành vi con trong 150 hành vi | ≥ 40 tin, viết theo ≥ 25 cách khác nhau |
| Hành vi con phổ biến nhất | ≤ 2% số tin hợp lệ |
| Loại cơ sở có ≥ 50 tin | ≥ 60 loại |
| Mỗi loại có ≥ 200 tin: nhóm phổ biến nhất | ≤ 80% tin của loại đó |
| Tin hợp lệ không nhắm vào cơ sở kinh doanh | khoảng 8% |

### 2.4 Giọng văn và hình thức: chung cho cả hai lớp

Mỗi giá trị dưới đây có cùng tỷ lệ ở tin rác và tin hợp lệ, **dung sai ± 4 điểm %**, trừ các dòng có ghi chú.

| Chiều | Phân bố mục tiêu |
|---|---|
| `style_register` | FORMAL 12% · NEUTRAL 38% · ANGRY 22% · CASUAL 22% · POLITE_YOUNG 6% |
| `style_diacritics` | FULL 60% · NONE 25% · MIXED 10% · WRONG 5% |
| `style_abbrev = 1` | 30% |
| `style_case` | NORMAL 68% · LOWER 28% · UPPER 4% |
| `has_emoji = 1` | 8% |
| Lỗi gõ (có ít nhất một) | 15% |
| Không có dấu câu | 20% |
| `style_dialect` | Theo vùng, mục 2.6 |

Riêng `NONSENSE` kiểu `NS_KEYBOARD` và `NS_SYMBOL` không có giọng văn: không tính vào phép kiểm dòng này.

**Độ dài:** đây là phụ thuộc được phép (tin vô nghĩa vốn ngắn), nhưng hai lớp phải chồng lấn nhiều.

| `length_bucket` | Hợp lệ | Rác |
|---|---:|---:|
| XS (1–3 từ) | 4% | 12% |
| S (4–10) | 16% | 24% |
| M (11–30) | 52% | 44% |
| L (31–60) | 22% | 16% |
| XL (> 60) | 6% | 4% |

**Số điện thoại, đường link, nhắc cơ sở, địa chỉ:** đây là các phụ thuộc có thật, nhưng phải có đủ tin ngược chiều.

| Chỉ số | Hợp lệ | Rác | Ràng buộc |
|---|---:|---:|---|
| `has_phone = 1` | 4% (960) | 18% (1.080) | Trong các tin có số điện thoại, tin hợp lệ ≥ 35% |
| `has_link = 1` | 2% (480) | 8% (480) | Trong các tin có link, tin hợp lệ ≥ 35% |
| `mentions_establishment` NAMED / TYPE / VAGUE / NONE | 15 / 55 / 18 / 12% | 12 / 38 / 15 / 35% | Tin hợp lệ VAGUE + NONE ≥ 28%; tin rác (trừ NONSENSE) có NAMED hoặc TYPE ≥ 50% |
| `address_precision` EXACT / STREET / LANDMARK / AREA / NONE | 28 / 24 / 16 / 10 / 22% | 18 / 14 / 10 / 10 / 48% | Tin hợp lệ NONE ≥ 20% |
| `mentions_time = 1` | 50% | 25% | Tin rác có giờ ≥ 20% (báo đùa, quảng cáo "mở cửa đến 22h") |

### 2.5 Giờ gửi

Cả hai lớp dùng chung **ba hồ sơ giờ**. Mỗi vai hoặc nhóm trộn ba hồ sơ theo tỷ lệ khác nhau, nhưng **không vai nào chỉ dùng một hồ sơ**.

Tỷ lệ % tin gửi trong mỗi giờ (giờ Việt Nam), mỗi hồ sơ cộng lại 100:

| Giờ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** ngày | 0,5 | 0,3 | 0,2 | 0,2 | 0,3 | 0,9 | 2,1 | 4,3 | 6,4 | 7,5 | 7,5 | 7,0 | 5,3 | 5,3 | 6,4 | 7,0 | 7,0 | 6,4 | 5,9 | 5,9 | 5,3 | 4,3 | 2,7 | 1,3 |
| **B** tối–đêm | 8,1 | 5,8 | 4,1 | 2,3 | 1,2 | 0,7 | 0,7 | 0,9 | 1,2 | 1,4 | 1,6 | 1,7 | 1,7 | 1,7 | 1,9 | 2,1 | 2,3 | 2,9 | 4,1 | 5,8 | 8,1 | 11,6 | 15,3 | 12,8 |
| **C** đều | 2,5 | 2,5 | 2,5 | 2,5 | 2,5 | 2,5 | 4,72 | 4,72 | 4,72 | … | | | | | | | | | | | | | | 4,72 |

| Vai hoặc nhóm | A | B | C |
|---|---:|---:|---:|
| Hợp lệ nhóm 3, 7 | 25% | 55% | 20% |
| Hợp lệ nhóm 1, 2, 4, 5, 6, 8, 9 | 65% | 15% | 20% |
| Hợp lệ ngoài phạm vi | 80% | 0% | 20% |
| ADVERTISING | 60% | 20% | 20% |
| NONSENSE | 50% | 30% | 20% |
| PRANK | 35% | 45% | 20% |
| HARASSMENT | 50% | 30% | 20% |
| FLOOD (mốc bắt đầu đợt) | 40% | 30% | 30% |

Mô phỏng với hạn ngạch ở trên cho kết quả:
- Tỷ lệ rác trong mọi giờ nằm trong khoảng **0,94–1,12 lần** tỷ lệ chung.
- Lúc 4 giờ sáng (giờ vắng nhất) vẫn có khoảng 230 tin hợp lệ và 64 tin rác.

Ràng buộc kiểm ở [08](08-kiem-dinh-va-chia.md): với mọi giờ, tỷ lệ rác phải nằm trong 0,6–1,6 lần tỷ lệ chung, và mỗi lớp có ít nhất 0,8% số tin của lớp đó trong mỗi giờ.

Thêm hai điều:
- Nội dung phải **khớp với giờ gửi**. Tin gửi lúc 9 giờ sáng có thể kể "đêm qua karaoke hát tới 2h"; tin gửi lúc 1 giờ sáng có thể nói "giờ vẫn đang hát".
- **Ngày trong tuần:** tin hợp lệ nhóm 3 và 7 tăng 30% vào tối thứ Sáu, thứ Bảy. Các loại khác đều trong tuần. Mỗi ngày trong tuần phải có tỷ lệ rác trong khoảng 0,8–1,25 lần tỷ lệ chung.

### 2.6 Vùng và vị trí

| `region` | % tin | Phương ngữ hay gặp |
|---|---:|---|
| `HN` Hà Nội | 30% | BAC 75%, TRUNGTINH 20%, khác 5% |
| `HCM` TP. Hồ Chí Minh | 30% | NAM 75%, TRUNGTINH 15%, BAC/TRUNG 10% |
| `DN` Đà Nẵng | 12% | TRUNG 60%, TRUNGTINH 25%, khác 15% |
| `HP` Hải Phòng | 8% | BAC 75%, TRUNGTINH 25% |
| `CT` Cần Thơ | 8% | NAM 80%, TRUNGTINH 20% |
| `TINH` thị xã, thị trấn ở tỉnh | 12% | Theo tỉnh được chọn |

Tỷ lệ rác ở mỗi vùng nằm trong 0,8–1,25 lần tỷ lệ chung. Cách sinh tọa độ ở [05](05-sinh-truong-thong-tin.md).

**Vị trí người gửi so với cơ sở** (`location_relation`):

| Giá trị | Hợp lệ | Rác | Ý nghĩa |
|---|---:|---:|---|
| `AT_SITE` (≤ 60 m) | 30% | 15% | Đứng trước cửa; quảng cáo trước quán của mình |
| `NEARBY` (60–500 m) | 35% | 25% | Hàng xóm |
| `HOME` (nhà riêng, cơ sở ở xa hơn) | 20% | 30% | |
| `FAR` (> 3 km) | 15% | 15% | Kể lại sau khi về |
| `RANDOM` | 0% | 15% | Máy gửi, tọa độ ngẫu nhiên trong vùng |

### 2.7 Tác giả

| Chỉ số | Mục tiêu |
|---|---|
| Số họ LLM khác nhau | ≥ 3 (ví dụ Claude, GPT, Gemini, một mô hình mở tiếng Việt) |
| Tin do người viết | ≥ 10% |
| Mỗi tác giả | ≤ 35% tổng số tin |
| Tỷ lệ rác của mỗi tác giả | Bằng tỷ lệ chung ± 3 điểm % |
| Mỗi tác giả viết đủ 5 loại rác và 9 nhóm | Bắt buộc |

Tác giả không được là một tín hiệu: nếu một LLM chỉ viết tin rác, mô hình sẽ học văn phong của LLM đó thay vì học rác.

### 2.8 Ca khó

| Loại | Tối thiểu |
|---|---|
| `HN` (hợp lệ trông giống rác) | ≥ 2.400 tin (10% tin hợp lệ); mỗi mã ≥ 80 tin |
| `HP` (rác trông giống hợp lệ) | ≥ 1.500 tin (25% tin rác); mỗi mã ≥ 60 tin |
| `HC` (nhóm khó) | ≥ 1.500 tin; mỗi mã ≥ 80 tin |

Một tin có thể mang nhiều mã ca khó.

### 2.9 Vai người gửi và hồ sơ hành vi

| Chỉ số | Mục tiêu |
|---|---|
| Người gửi chỉ có 1 tin | 35–45% số `userid` |
| Người gửi có ≥ 10 tin | 1–3% số `userid` |
| `userid` có cả tin rác và tin hợp lệ | ≥ 3% số `userid` có từ 2 tin trở lên |
| Tin hợp lệ của người gửi có ≥ 5 tin trong 24 giờ trước đó | ≥ 2% tin hợp lệ (`CIT_MULTI`, `CIT_FOLLOWUP`, `CIT_GROUP`) |
| Tin rác của người gửi chưa từng gửi trước đó | ≥ 40% tin rác (rác không phải lúc nào cũng có lịch sử) |
| Tin hợp lệ trùng văn bản với tin khác | ≤ 3% tin hợp lệ (chỉ từ `CIT_DUPSUBMIT`, `HN07`) |

### 2.10 Phân bố theo thời gian

- Bộ dữ liệu trải trong **180 ngày**, ví dụ 01/01/2026 – 29/06/2026.
- Mọi loại tin, kiểu rác, nhóm, vùng, tác giả phân bố đều theo thời gian: trong mỗi tháng, tỷ lệ của từng loại nằm trong ± 20% (tương đối) so với tỷ lệ toàn bộ. Nhờ vậy cắt theo thời gian ở bất kỳ mốc nào cũng giữ được phân bố.
- Không xếp lô sinh theo thời gian: lô 1 không được chỉ chứa tháng 1.

## 3. Những phụ thuộc được phép

Những tín hiệu dưới đây có thật ngoài đời nên được giữ, ở mức đã nêu:

| Tín hiệu | Mức |
|---|---|
| FLOOD: nhiều tin trùng, gần trùng trong thời gian ngắn | Đây là định nghĩa của FLOOD |
| Tin vô nghĩa ngắn | Theo bảng độ dài |
| Quảng cáo hay có số điện thoại, link | Theo bảng ở mục 2.4 |
| Tin hợp lệ hay có địa chỉ, giờ giấc, hành vi cụ thể | Theo bảng ở mục 2.4 |
| Nhóm 3 và 7 hay xảy ra ban đêm | Theo bảng giờ |
| Loại cơ sở gắn với một số nhóm | ≤ 80% |
| Phương ngữ gắn với vùng | Theo bảng vùng |

## 4. Những luật tắt bị cấm

Đây là các luật một dòng mà một mô hình lười có thể học được. Mỗi luật được kiểm ở [08](08-kiem-dinh-va-chia.md); nếu luật vượt ngưỡng thì bộ dữ liệu không đạt.

| Luật tắt | Ở V9 | Ngưỡng tối đa ở bộ mới |
|---|---|---|
| "Không có tên cơ sở thì là rác" | Recall 61%, báo nhầm 1% | Báo nhầm ≥ 10%, hoặc recall ≤ 35% |
| "Gửi lúc 3–6 giờ sáng thì là rác" | Báo nhầm 0,4% | Tỷ lệ rác trong khung 3–6h ≤ 1,6 lần tỷ lệ chung |
| "Có số điện thoại thì là rác" | Precision 100% | Precision ≤ 65% |
| "Có link thì là rác" | Precision 100% | Precision ≤ 65% |
| "Có dấu chuẩn và viết hoa chuẩn thì là rác" (FLOOD không bị thêm nhiễu) | Tin FLOOD: 0% không dấu | Phân bố dấu của từng loại rác khớp mục 2.4 ± 4 điểm % |
| "Thiếu tọa độ thì là rác" | Thiếu 24% ở rác, 15% ở hợp lệ | Không áp dụng: mọi tin có tọa độ |
| "Tác giả X thì là rác" | Không có | Tỷ lệ rác mỗi tác giả ± 3 điểm % |
| "Vùng X thì là rác" | Không có | Theo mục 2.6 |
| "Người gửi lần đầu thì là hợp lệ" | Vai gắn cứng với nhãn | Mục 2.9 |
| "Có từ karaoke, ban đêm, hát thì là nhóm 3/7" | Nhóm theo từ khóa bề mặt | Trong các tin hợp lệ có từ "karaoke", nhóm 3 và 7 cộng lại ≤ 60% |

Ngoài các luật trên, [08](08-kiem-dinh-va-chia.md) còn có phép kiểm tổng quát: một cây quyết định độ sâu 3, học **chỉ trên các cột bề mặt**, không được đạt AP vượt quá mức cho phép.
