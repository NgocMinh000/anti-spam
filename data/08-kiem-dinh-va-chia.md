# 08 · Kiểm định, nghiệm thu và cách chia dữ liệu

Không lô nào được đưa vào `dataset.csv` trước khi qua các phép kiểm ở đây. Bộ dữ liệu chỉ được đóng băng khi qua **toàn bộ** tiêu chí nghiệm thu ở mục 7. Mọi phép kiểm phải chạy bằng script, không kiểm bằng mắt.

Các phép kiểm chia làm ba tầng:

| Tầng | Chạy khi | Mục |
|---|---|---|
| Từng tin | Mỗi lô, ngay sau khi sinh | 1 |
| Phân bố, luật tắt, đa dạng | Trên bảng kế hoạch (trước khi viết), rồi sau mỗi 3.000 tin, và lúc đóng băng | 2, 3, 4 |
| Nhãn | Sau khi gán lại nhãn mù | 5 |

## 1. Kiểm tra từng tin

Tin nào trượt một phép thì sửa hoặc viết lại, không được giữ.

| Phép kiểm | Điều kiện đạt |
|---|---|
| Đủ 5 trường | `text`, `timestamp`, `longitude`, `latitude`, `userid` đều khác rỗng |
| Định dạng | `timestamp` dạng ISO 8601 có `+07:00`; tọa độ là số, 6 chữ số thập phân; `userid` là 20 ký tự hex thường |
| Miền giá trị | Tọa độ nằm trong vùng của `region` (tâm, bán kính ở [05](05-sinh-truong-thong-tin.md)), không rơi xuống nước; `timestamp` nằm trong khoảng 180 ngày |
| Nhãn hợp lệ | Đúng ràng buộc ở [01 mục 2](01-luoc-do.md#2-bốn-cột-nhãn): `is_spam = 0` thì có `category`, không có `spam_type`; `is_spam = 1` thì có `spam_type`; `categories_extra` không chứa `category` |
| Hành vi khớp nhóm | Mọi mã trong `behaviours` thuộc `category` hoặc `categories_extra` |
| Địa danh đúng vùng | Tên đường, địa danh trong `text` (nếu có) thuộc danh sách của `region` |
| Bề mặt khớp kế hoạch | Tính lại từ `text`: `has_phone`, `has_link`, `has_emoji`, `length_bucket`, `style_diacritics`, `style_case`. Sai lệch với kế hoạch thì viết lại. |
| Không chép mô tả hành vi | Không có đoạn ≥ 6 từ liên tiếp (sau khi bỏ dấu, viết thường) trùng với mô tả trong bảng hành vi của [03](03-ma-tran-kich-ban.md) |
| Không chép ví dụ | Không có đoạn ≥ 8 từ liên tiếp trùng với một tin trong [07](07-vi-du-mau.md) |
| Không có thông tin thật | Số điện thoại thuộc dải đã sinh; link dùng tên miền hư cấu; không có họ tên đầy đủ kèm địa chỉ của người thật |
| Không trùng gần | Jaccard trigram ký tự với mọi tin khác đợt < 0,7 (trừ FLOOD, `CIT_DUPSUBMIT`, `HN07`) |

## 2. Kiểm tra phân bố

So với hạn ngạch ở [04](04-phan-bo-va-chong-thien-kien.md). Báo cáo dạng bảng: mục tiêu, thực tế, chênh lệch, đạt hay không.

| Nhóm phép kiểm | Dung sai |
|---|---|
| Tỷ lệ rác, tỷ lệ từng loại và kiểu con | ± 2 điểm %; mỗi kiểu con đủ số tối thiểu |
| 9 nhóm, đa nhãn, cặp nhóm | ± 1,5 điểm % cho mỗi nhóm; đủ số tối thiểu; ≥ 30 cặp |
| 150 hành vi con | Mỗi hành vi ≥ 40 tin; hành vi lớn nhất ≤ 2% |
| Loại cơ sở | ≥ 60 loại có ≥ 50 tin; nhóm phổ biến nhất của mỗi loại ≤ 80% |
| Giọng văn (mục 2.4 của 04) | Mỗi giá trị ± 4 điểm % ở **cả hai lớp** |
| Giờ | Mỗi giờ: tỷ lệ rác trong khoảng 0,6–1,6 lần tỷ lệ chung; mỗi lớp có ≥ 0,8% số tin của lớp trong mỗi giờ |
| Ngày trong tuần, vùng, tác giả | Tỷ lệ rác trong khoảng 0,8–1,25 lần tỷ lệ chung (tác giả: ± 3 điểm %) |
| Theo tháng | Mỗi loại, mỗi nhóm: ± 20% (tương đối) so với toàn bộ |
| Vị trí người gửi | Theo bảng `location_relation` ± 4 điểm % |
| Hồ sơ người gửi | Theo [04 mục 2.9](04-phan-bo-va-chong-thien-kien.md#29-vai-người-gửi-và-hồ-sơ-hành-vi) |
| Ca khó | Mỗi mã đủ số tối thiểu |

## 3. Kiểm tra luật tắt

Đây là phép kiểm quan trọng nhất. Mục tiêu là chứng minh **không có đường tắt rẻ tiền nào** dự đoán được nhãn.

### 3.1 Luật một dòng

Tính recall, báo nhầm và precision trên toàn bộ dữ liệu. Ngưỡng lấy từ [04 mục 4](04-phan-bo-va-chong-thien-kien.md#4-những-luật-tắt-bị-cấm).

| Luật | Đạt khi |
|---|---|
| Không có từ chỉ loại cơ sở thì là rác | Báo nhầm ≥ 10% hoặc recall ≤ 35% |
| Gửi lúc 3–6 giờ thì là rác | Tỷ lệ rác trong khung ≤ 1,6 lần tỷ lệ chung |
| Có số điện thoại thì là rác | Precision ≤ 65% |
| Có link thì là rác | Precision ≤ 65% |
| Văn bản có dấu chuẩn thì là rác | Chênh tỷ lệ dấu giữa hai lớp ≤ 4 điểm % |
| Viết hoa chuẩn thì là rác | Chênh ≤ 4 điểm % |
| Có từ "karaoke" thì là nhóm 3 hoặc 7 | ≤ 60% trong các tin hợp lệ có từ đó |

### 3.2 Một đặc trưng bề mặt

Với mỗi cột bề mặt (giờ, thứ, kinh độ, vĩ độ, `region`, `location_relation`, `style_*`, `length_bucket`, `has_*`, `mentions_*`, `address_precision`, `author`), tính AUC của riêng cột đó cho `is_spam` (cột phân loại thì mã hóa theo tỷ lệ rác của từng giá trị, tính bằng kiểm chứng chéo 5 phần).

| Cột | AUC tối đa |
|---|---:|
| `length_bucket`, `mentions_establishment`, `address_precision`, `has_phone`, `mentions_time` | 0,70 |
| Mọi cột khác | 0,58 |

### 3.3 Cây nông trên toàn bộ cột bề mặt

Học một cây quyết định độ sâu 3 (hoặc LightGBM 20 cây, 4 lá) **chỉ trên các cột bề mặt** ở mục 3.2, kiểm chứng chéo 5 phần chia theo `episode_id`.

| Đích | Đạt khi |
|---|---|
| `is_spam` | AP ≤ 0,45 (tỷ lệ rác 20%; V9 trên các cột tương ứng vượt xa mức này) |
| `category` (tin hợp lệ) | Độ đúng ≤ 30% (đoán theo lớp đông nhất được 14%) |

### 3.4 Từ khóa đơn lẻ

| Phép kiểm | Đạt khi |
|---|---|
| Với mọi từ, kể cả từ một ký tự (bỏ dấu, viết thường, bỏ số điện thoại và link), có mặt ở ≥ 0,15% tổng số tin (≥ 200 tin khi có 120.000 tin) | Precision cho `is_spam = 1` ≤ 97% và precision cho `is_spam = 0` ≤ 99,5% |
| Với mọi từ có mặt ở ≥ 1% số tin hợp lệ | Precision cho một nhóm bất kỳ ≤ 95% |

Từ trượt phép kiểm thì xem lại: có thể cần thêm tin rác chứa từ đó (ví dụ báo đùa có chữ "karaoke"), hoặc thêm cách diễn đạt khác cho nhóm.

### 3.5 Mô hình văn bản qua tác giả

Học TF-IDF + hồi quy logistic trên tin của **mọi tác giả trừ một**, rồi đo trên tác giả bị giữ lại. Làm lần lượt cho từng tác giả.

| Đạt khi | Ý nghĩa |
|---|---|
| AP `is_spam` trên tác giả bị giữ lại ≥ 0,85 × AP khi kiểm chứng chéo thường | Mô hình học nội dung, không học văn phong |
| Độ đúng nhóm trên tác giả bị giữ lại ≥ 0,9 × độ đúng khi kiểm chứng chéo thường | |

Nếu một tác giả rơi mạnh, văn phong của tác giả đó quá riêng, hoặc tác giả đó viết sai thẻ.

## 4. Kiểm tra đa dạng

| Chỉ số | Cách tính | Mục tiêu (30.000 tin) | V9 (để so) |
|---|---|---|---|
| Số từ khác nhau | Bỏ dấu, viết thường, bỏ số | ≥ 8.000 | 2.510 trên 120.006 tin |
| Khung câu khác nhau của tin rác | Bỏ số, tên đường, tên cơ sở | ≥ 90% số tin rác không thuộc FLOOD | 1.154 khung trên 19.333 tin |
| Tin hợp lệ có đoạn ≥ 6 từ trùng với tin hợp lệ khác đợt | | ≤ 5% | |
| Cùng 3 từ mở đầu | Cụm phổ biến nhất | ≤ 3% số tin | |
| Cùng 3 từ kết thúc | Cụm phổ biến nhất | ≤ 4% số tin | |
| Cách diễn đạt mỗi hành vi con | Số tin có tập trigram từ khác nhau đôi một (Jaccard < 0,5) | ≥ 25 | Khoảng 1 (câu cố định) |
| Tỷ lệ từ của một nửa thời gian chưa gặp ở nửa kia | Chia theo thời gian 50/50 | ≥ 5% | 1,0% |

## 5. Kiểm tra nhãn

| Phép kiểm | Đạt khi |
|---|---|
| Gán lại mù bởi tác giả khác họ (100% tin) | `is_spam` khớp ≥ 95%; `category` khớp ≥ 88% |
| Người gán độc lập trên mẫu 10% (≥ 2 người, phân tầng theo loại và ca khó) | Cohen's kappa `is_spam` ≥ 0,80; `category` ≥ 0,70 |
| Tin `DISPUTED` | ≤ 3%, loại khỏi tệp học, đưa vào bảng ca biên |
| Bất đồng theo tác giả | Không tác giả nào có tỷ lệ khác `is_spam` > 5% |
| Ca khó | Bất đồng ở `HN`, `HP` được người duyệt xem 100% |

Bảng ca biên (`data/review/edge_cases.md`) ghi mọi tình huống mới không có trong [02](02-dinh-nghia-nhan.md) cùng quyết định cuối. Định kỳ đưa các quyết định vào 02.

## 6. Báo cáo lúc đóng băng

`data/v1/report.md` gồm:
1. Quy mô, khoảng thời gian, số người gửi, số đợt, số tác giả.
2. Bảng phân bố của mục 2, mỗi dòng có mục tiêu, thực tế, đạt hay không.
3. Kết quả mục 3: luật một dòng, AUC từng cột, cây nông, từ khóa, giữ lại tác giả.
4. Chỉ số đa dạng ở mục 4, so với V9.
5. Kết quả gán lại nhãn và kappa ở mục 5.
6. Danh sách các ràng buộc phải nới, kèm lý do. Mặc định là không có.
7. Mã băm SHA-256 của `dataset.csv`, `inputs.csv`, `labels.csv`.

## 7. Tiêu chí nghiệm thu

Bộ dữ liệu được đóng băng khi:

- [ ] 100% tin qua mục 1.
- [ ] Mọi phép kiểm phân bố ở mục 2 đạt.
- [ ] Mọi phép kiểm luật tắt ở mục 3 đạt.
- [ ] Mọi chỉ số đa dạng ở mục 4 đạt.
- [ ] Mọi phép kiểm nhãn ở mục 5 đạt.
- [ ] Có `report.md` và mã băm.
- [ ] Đã chạy thử `python -m antispam train` trên `inputs.csv` và `labels.csv` không lỗi.

## 8. Trộn và chia

Bộ dữ liệu là **một tệp duy nhất**. Việc chia được làm sau, nhưng **không được chia ngẫu nhiên từng dòng**, vì:
- Các tin cùng một đợt (FLOOD, hàng xóm cùng báo, báo bổ sung) giống nhau. Tách chúng ra hai phần là để lộ đáp án.
- Hai tin viết từ cùng một thẻ kịch bản, hoặc cùng một vụ việc, có nội dung gần nhau.
- Kho hành vi cần dòng tin liên tục theo thời gian: tách ngẫu nhiên làm hỏng các đặc trưng đếm theo người gửi, theo văn bản trùng, theo vị trí.

### 8.1 Đơn vị chia

Gộp các tin thành **cụm không được tách**:
1. Mọi tin cùng `episode_id` vào một cụm.
2. Hai cụm có chung `scenario_id` hoặc chung `incident_id` thì gộp thành một (dùng union-find).
3. Kiểm tra: không cụm nào lớn hơn 1% tổng số tin. Cụm quá lớn (một vụ việc kéo dài, bị báo hàng trăm lần) thì chia theo khoảng thời gian, mỗi khoảng là một cụm.

### 8.2 Hai cách chia

**Cách 1 · Chia theo thời gian.** Cách này khớp với `antispam/training.py` hiện tại.

`python -m antispam train` tự cắt dòng tin theo thời gian: 25% khởi động, 45% học cây, 10% hiệu chỉnh, 10% chọn ngưỡng, 10% kiểm thử. Vì mọi loại tin được rải đều theo thời gian ([04 mục 2.10](04-phan-bo-va-chong-thien-kien.md#210-phân-bố-theo-thời-gian)), mỗi đoạn đều có đủ loại. Trước khi học, kiểm tra:
- Số cụm vắt qua mốc cắt: báo cáo số tin của các cụm này. Nếu vượt 3% số tin của đoạn kiểm thử thì dời mốc hoặc loại các cụm đó khỏi đoạn kiểm thử khi đo.
- Phân bố nhãn của từng đoạn: ± 1,5 điểm % so với toàn bộ.

**Cách 2 · Chia theo cụm**, để đo khả năng tổng quát.

Gán mỗi cụm vào một phần theo mã băm của khóa cụm, ví dụ 70 / 10 / 10 / 10. Trong mỗi phần, giữ thứ tự thời gian và phát lại riêng qua kho hành vi. Cách này cần sửa `training.py` để nhận phần chia có sẵn. Đây là việc làm sau, chưa có trong mã.

### 8.3 Các tập kiểm thử đặc biệt

Ngoài phần kiểm thử thường, giữ riêng các tập sau ngay từ đầu. Không đưa chúng vào học, không dùng để chọn ngưỡng:

| Tập | Cách lấy | Đo cái gì |
|---|---|---|
| Tác giả chưa gặp | Toàn bộ tin của một họ LLM và một nửa số người viết | Mô hình có học văn phong không |
| Vùng chưa gặp | Toàn bộ tin vùng `CT` | Phụ thuộc địa danh, tọa độ |
| Cách diễn đạt chưa gặp | Với mỗi nhóm, 1/3 số hành vi con | Hiểu nghĩa hay học thuộc (giống phép đo B của V9) |
| Ca khó | Toàn bộ `HN`, `HP`, `HC` thuộc phần kiểm thử | Báo riêng, không gộp vào số chung |
| Tin thật | Khi có: tin thật được gán theo [02](02-dinh-nghia-nhan.md), thời gian sau mọi tin dùng để học | Số đo cuối cùng để ra quyết định |

### 8.4 Kiểm tra sau khi chia

| Phép kiểm | Đạt khi |
|---|---|
| Không cụm nào nằm ở hai phần | 0 cụm |
| Tỷ lệ rác, từng loại rác, từng nhóm ở mỗi phần | ± 1,5 điểm % so với toàn bộ |
| Mỗi kiểu rác con, mỗi mã ca khó có mặt ở mỗi phần | Có ít nhất 10 tin, hoặc ghi rõ vắng mặt |
| Văn bản trùng giữa các phần (ngoài cụm) | 0 tin y hệt; ≤ 1% trùng gần (Jaccard ≥ 0,7) |
