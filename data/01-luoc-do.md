# 01 · Lược đồ bộ dữ liệu

Bộ dữ liệu là **một tệp CSV duy nhất**, `data/v1/dataset.csv`. Mỗi dòng là một tin báo. Tệp có ba khối cột:

1. **5 trường đầu vào**: đúng những gì hệ thống nhận khi chạy thật. Luôn có đủ, không bao giờ để trống.
2. **4 cột nhãn**: những gì mô hình phải học.
3. **Cột siêu dữ liệu**: mô tả tin được tạo thế nào. Mô hình không bao giờ được đọc các cột này. Chúng dùng để kiểm tra phân bố, tìm luật tắt và chia dữ liệu không rò rỉ.

## 1. Năm trường đầu vào (bắt buộc, không được rỗng)

| Cột | Kiểu | Định dạng | Ràng buộc | Ví dụ |
|---|---|---|---|---|
| `text` | chuỗi | UTF-8, chuẩn hóa NFC | Từ 1 đến 1.000 ký tự. Được có xuống dòng (trong dấu nháy kép), emoji, ký tự đặc biệt. Không có khoảng trắng đầu/cuối. | `Quán karaoke ở 45 Trần Duy Hưng hát tới 1h sáng` |
| `timestamp` | chuỗi | ISO 8601 **có múi giờ**: `YYYY-MM-DDTHH:MM:SS+07:00` | Thời điểm hệ thống nhận tin. Toàn tệp dùng một định dạng. Không có hai tin cùng `userid` trùng đến từng giây, trừ đợt gửi máy (xem [05](05-sinh-truong-thong-tin.md)). | `2026-03-14T23:41:07+07:00` |
| `longitude` | số thực | 6 chữ số thập phân | Kinh độ nơi người gửi đứng khi gửi, trong lãnh thổ Việt Nam: 102,10 – 109,50 | `105.812344` |
| `latitude` | số thực | 6 chữ số thập phân | Vĩ độ, trong lãnh thổ Việt Nam: 8,50 – 23,40. Điểm phải rơi trên đất liền, trong vùng đã chọn. | `21.004512` |
| `userid` | chuỗi | 20 ký tự hex thường (mã băm) | Một người gửi giữ một mã trong suốt bộ dữ liệu, trừ máy cố ý đổi mã. Không chứa thông tin cá nhân. | `3f9a0c71be52d48e06a1` |

Tọa độ là của **người gửi**, không phải của cơ sở bị phản ánh. Người gửi có thể đứng trước cửa quán, ở nhà cách đó vài trăm mét, hoặc ở một nơi xa. Xem cách sinh ở [05](05-sinh-truong-thong-tin.md).

## 2. Bốn cột nhãn

Định nghĩa đầy đủ ở [02-dinh-nghia-nhan.md](02-dinh-nghia-nhan.md).

| Cột | Giá trị | Khi nào điền |
|---|---|---|
| `is_spam` | `0` hoặc `1` | Mọi tin |
| `category` | `1`–`9` | **Bắt buộc** khi `is_spam = 0`. Khi `is_spam = 1`, chỉ điền nếu tin giả dạng một phản ánh cụ thể (một số kiểu PRANK, FLOOD chép phản ánh, quảng cáo trá hình phản ánh); để trống với các kiểu còn lại. |
| `categories_extra` | Danh sách mã 1–9, cách nhau bằng `;`, không trùng `category`, xếp tăng dần | Chỉ khi tin nêu rõ thêm hành vi thứ hai, thứ ba. Để trống nếu không có. |
| `spam_type` | `ADVERTISING`, `NONSENSE`, `PRANK`, `FLOOD`, `HARASSMENT` | Bắt buộc khi `is_spam = 1`; để trống khi `is_spam = 0` |

Đây đúng là lược đồ mà `antispam/data.py` kiểm tra. Đừng thêm giá trị mới vào `spam_type`: kiểu con nằm ở cột siêu dữ liệu `spam_subtype`.

## 3. Cột siêu dữ liệu

Các cột này bắt buộc có trong `dataset.csv`, nhưng **không được xuất** sang tệp học.

### 3.1 Định danh và khóa chia

| Cột | Ý nghĩa | Ví dụ |
|---|---|---|
| `record_id` | Mã duy nhất của dòng, không bao giờ đổi kể cả khi sửa | `r000123` |
| `episode_id` | Mã đợt gửi: mọi tin sinh ra từ cùng một tình huống (một người báo một lần, 5 hàng xóm cùng báo một quán, một máy gửi 20 tin...) có chung mã. **Khóa chia chính.** | `e00457` |
| `scenario_id` | Mã thẻ kịch bản dùng để viết văn bản. Hai tin viết từ cùng một thẻ thì có chung mã, kể cả khác đợt. | `s01892` |
| `incident_id` | Mã vụ việc thật ngoài đời: một quán cụ thể với một vi phạm cụ thể. Nhiều đợt có thể cùng nói về một vụ (báo nhiều đêm, nhiều người báo). | `i00211` |
| `establishment_id` | Mã cơ sở giả lập (quán, nhà nghỉ...), cố định vị trí. Để trống nếu tin không nhắm vào cơ sở nào. | `est0384` |
| `author` | Ai viết văn bản: tên mô hình và phiên bản, hoặc mã người viết | `gpt-x-2026-05`, `human-03` |
| `batch_id` | Mã lô sinh | `b017` |

### 3.2 Mô tả nội dung

| Cột | Giá trị | Ý nghĩa |
|---|---|---|
| `persona` | Một mã ở [03 mục 1](03-ma-tran-kich-ban.md#1-vai-người-gửi-persona) | Vai người gửi |
| `spam_subtype` | Một mã ở [02 mục 1.2](02-dinh-nghia-nhan.md#12-các-kiểu-rác-con) | Kiểu rác con; để trống với tin hợp lệ |
| `behaviours` | Mã hành vi con, cách nhau bằng `;`, xếp theo thứ tự xuất hiện trong văn bản | `3.04;7.02` |
| `establishment_type` | Mã loại cơ sở ở [03 mục 4](03-ma-tran-kich-ban.md#4-loại-cơ-sở) | `LT02` |
| `region` | `HN`, `HCM`, `DN`, `HP`, `CT`, `TINH` | Vùng của tọa độ và địa danh trong văn bản |
| `location_relation` | `AT_SITE`, `NEARBY`, `HOME`, `FAR`, `RANDOM` | Người gửi đứng ở đâu so với cơ sở (xem [05](05-sinh-truong-thong-tin.md)) |
| `out_of_scope` | `0` hoặc `1` | Tin hợp lệ nhưng không thuộc 9 nhóm (hỏi thủ tục, báo tai nạn giao thông...). Xem [02 mục 4](02-dinh-nghia-nhan.md#4-tin-ngoài-phạm-vi). |
| `hard_case` | Mã ca khó ở [03 mục 6](03-ma-tran-kich-ban.md#6-ca-khó), có thể nhiều mã cách nhau `;` | `HN03` |
| `difficulty` | `EASY`, `MEDIUM`, `HARD` | Người viết hoặc người duyệt tự đánh giá |

### 3.3 Mô tả bề mặt văn bản

Các cột này dùng để kiểm tra rằng bề mặt văn bản **không** dự đoán được nhãn. Script tính lại từ `text` để đối chiếu với giá trị trong kế hoạch.

| Cột | Giá trị |
|---|---|
| `style_register` | `FORMAL` (trang trọng), `NEUTRAL`, `ANGRY` (bức xúc), `CASUAL` (suồng sã), `POLITE_YOUNG` (lễ phép, xưng em/cháu) |
| `style_diacritics` | `FULL` (có dấu chuẩn), `NONE` (không dấu), `MIXED` (lẫn), `WRONG` (sai dấu nhiều) |
| `style_abbrev` | `0`, `1` (có viết tắt hoặc teencode) |
| `style_dialect` | `BAC`, `TRUNG`, `NAM`, `TRUNGTINH` (không rõ vùng) |
| `style_case` | `NORMAL`, `LOWER`, `UPPER` |
| `length_bucket` | `XS` (1–3 từ), `S` (4–10), `M` (11–30), `L` (31–60), `XL` (> 60) |
| `has_phone` | `0`, `1` |
| `has_link` | `0`, `1` |
| `has_emoji` | `0`, `1` |
| `mentions_establishment` | `NAMED` (có tên riêng), `TYPE` (chỉ loại: "quán karaoke"), `VAGUE` ("quán đó", "chỗ này"), `NONE` |
| `address_precision` | `EXACT` (số nhà, ngõ, ngách), `STREET` (chỉ tên đường), `LANDMARK` ("gần chợ", "đối diện trường"), `AREA` (phường, quận), `NONE` |
| `mentions_time` | `0`, `1` (văn bản nói tới giờ giấc: "tối qua", "2h sáng") |

### 3.4 Quy trình và duyệt

| Cột | Giá trị |
|---|---|
| `review_status` | `DRAFT`, `RELABELED_AGREE`, `RELABELED_FIXED`, `DISPUTED`, `REJECTED` |
| `relabel_by` | Ai gán lại nhãn (mô hình khác, người duyệt) |
| `notes` | Ghi chú tự do, đặc biệt cho ca biên |

## 4. Tệp xuất để huấn luyện

`antispam/data.py` **từ chối cột lạ**, nên không đưa thẳng `dataset.csv` vào lệnh `train` được. Trước khi học, xuất hai tệp cùng thứ tự dòng:

```
inputs.csv   text,timestamp,longitude,latitude,userid
labels.csv   is_spam,category,categories_extra,spam_type
```

Hoặc gộp 9 cột vào một tệp. Chỉ xuất các dòng có `review_status` là `RELABELED_AGREE` hoặc `RELABELED_FIXED`.

## 5. Quy tắc định dạng CSV

- UTF-8 không BOM, xuống dòng `\n`, dấu phân cách `,`, dấu nháy kép `"` (nhân đôi nếu có trong văn bản).
- Dòng đầu là tiêu đề, đúng tên cột ở trên, đúng thứ tự: 5 trường đầu vào → 4 nhãn → siêu dữ liệu.
- Tệp được **sắp theo `timestamp` tăng dần**; tin cùng giây giữ thứ tự nhận.
- Ô trống là chuỗi rỗng, không viết `NULL`, `None` hay `nan`.
- Số thập phân dùng dấu chấm.

## 6. Một dòng mẫu đầy đủ

```csv
text,timestamp,longitude,latitude,userid,is_spam,category,categories_extra,spam_type,record_id,episode_id,scenario_id,incident_id,establishment_id,author,batch_id,persona,spam_subtype,behaviours,establishment_type,region,location_relation,out_of_scope,hard_case,difficulty,style_register,style_diacritics,style_abbrev,style_dialect,style_case,length_bucket,has_phone,has_link,has_emoji,mentions_establishment,address_precision,mentions_time,review_status,relabel_by,notes
"karaoke 45 tran duy hung hat to toi 1h sang van chua tat, nha toi co con nho ko ngu dc",2026-03-14T01:12:40+07:00,105.800913,21.011207,3f9a0c71be52d48e06a1,0,3,7,,r000123,e00457,s01892,i00211,est0384,human-03,b017,CIT_ONCE,,3.02;7.01,GT01,HN,NEARBY,0,,EASY,ANGRY,NONE,1,BAC,LOWER,M,0,0,0,TYPE,EXACT,1,RELABELED_AGREE,claude-review,
```

Có thêm khoảng 80 dòng mẫu ở [07-vi-du-mau.md](07-vi-du-mau.md).
