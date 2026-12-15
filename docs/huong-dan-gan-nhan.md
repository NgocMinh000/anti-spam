# Hướng dẫn gán nhãn tin báo · V9 bản 1

Dùng cho người gán nhãn tin thật và để rà soát dữ liệu mô phỏng. Mỗi tin nhận ba nhãn: `is_spam`, `category`, `categories_extra`. Có thể thêm `spam_type` để phân tích lỗi.

Người gán nhãn chỉ đọc `text`. Không xem `userid`, thời gian hay vị trí khi quyết định nhóm vi phạm. Khi quyết định tin rác, được xem các tin trước đó của cùng người gửi, vì tin gửi lặp hàng loạt là rác dù từng câu trông bình thường.

## 1. Tin rác (`is_spam`)

**`is_spam = 1`** khi tin thuộc một trong các loại sau:

| `spam_type` | Dấu hiệu | Ví dụ |
|---|---|---|
| `ADVERTISING` | Quảng cáo, mời vay, cá cược, tuyển dụng, có số điện thoại hay đường link chào mời | "Vay tiền nhanh, giải ngân trong ngày, liên hệ 09…" |
| `NONSENSE` | Không có nội dung, gõ thử, ký tự ngẫu nhiên | "test", "alo alo", "asdfgh" |
| `PRANK` | Báo đùa, chi tiết phi lý, cố ý trêu | "Nhà nghỉ chứa cả đàn khủng long không khai báo" |
| `FLOOD` | Cùng một nội dung hoặc gần giống gửi hàng loạt trong thời gian ngắn, kể cả khi nội dung trông như phản ánh thật | 15 tin giống nhau trong 1 phút |
| `HARASSMENT` | Nhắm vào cá nhân, xúc phạm, tố cáo không có hành vi vi phạm cụ thể của cơ sở | "Mụ X bán hàng láo, công an xử nó đi" |

**`is_spam = 0`** gồm:
- Phản ánh ngắn, không dấu, sai chính tả nhưng có nội dung: "karaoke số 5 hát to quá".
- Phản ánh trùng với tin của **người khác** về cùng một vụ. Nhiều người cùng báo một quán ồn lúc 23h là bình thường.
- Một người báo lặp một cơ sở vào **nhiều ngày khác nhau** vì vi phạm kéo dài.
- Phản ánh thiếu địa chỉ hoặc mơ hồ, nhưng có ý báo vi phạm thật. Gắn nhóm 9 nếu không rõ nhóm.

**Ca biên chưa chốt:** tin hợp lệ nhưng nằm ngoài 9 nhóm, ví dụ hỏi thủ tục hoặc báo tai nạn giao thông. Bản 1 chưa đưa loại tin này vào dữ liệu. Nếu gặp ở dữ liệu thật, gắn `is_spam = 0`, `category = 9`, và ghi chú `OUT_OF_SCOPE` để quyết định sau.

## 2. Nhóm vi phạm (`category`, `categories_extra`)

- `category`: **một** nhóm chính, mã 1–9. Bắt buộc với mọi tin `is_spam = 0`. Với tin rác, chỉ điền khi tin giả dạng một phản ánh cụ thể (PRANK, hoặc FLOOD chép phản ánh). Để trống với quảng cáo, vô nghĩa, xúc phạm.
- `categories_extra`: các nhóm phụ, cách nhau bởi dấu `;`, chỉ khi tin nêu rõ hành vi thứ hai. Không đoán thêm.
- **Chọn nhóm chính** theo hành vi được nêu đầu tiên hoặc được nhấn mạnh nhất. Nếu ngang nhau, chọn nhóm có mã nhỏ hơn, trừ nhóm 9 luôn xếp sau cùng.

| Mã | Nhóm | Gắn khi tin nêu | Dễ nhầm với |
|---|---|---|---|
| 1 | Kinh doanh không phép | Không có giấy phép, hoạt động chui, bị đình chỉ vẫn mở | 2: đã có phép nhưng làm sai thì là 2 |
| 2 | Kinh doanh sai phép | Sai địa điểm, sai ngành nghề, thuê hoặc mượn giấy phép, không duy trì điều kiện ANTT | 1 |
| 3 | Quá giờ quy định | Mở quá giờ, hoạt động thâu đêm, kéo rèm hoạt động tiếp | 7: chỉ nói "ồn lúc 23h" mà không nói quá giờ thì là 7 |
| 4 | Không khai báo cư trú | Không khai báo lưu trú, khách không giấy tờ, lưu trú quá hạn | 5: nhà nghỉ có mại dâm thì 5 là chính, 4 là phụ nếu có nêu |
| 5 | Tệ nạn xã hội | Mại dâm, đánh bạc, ma túy, bay lắc, bóng cười, lô đề, cá độ | 4, 3 |
| 6 | Vi phạm cầm đồ | Cầm tài sản không rõ nguồn gốc, không hợp đồng, lãi nặng, siết nợ | 9 |
| 7 | Tiếng ồn trật tự | Ồn, nhạc to, la hét, đánh nhau, mất trật tự | 3 |
| 8 | Vi phạm an toàn PCCC | Lối thoát nạn, thiết bị chữa cháy, điện, vật liệu dễ cháy, cơi nới | 1 |
| 9 | Vi phạm pháp luật | Hàng giả, hàng cấm, đe dọa, vi phạm khác của cơ sở; tin vi phạm nhưng không rõ nhóm | Mọi nhóm: chỉ dùng khi không nhóm nào khớp |

## 3. Quy trình

1. Đọc hết mục 1 và 2, gán thử 50 tin mẫu, đối chiếu với người phụ trách.
2. Ít nhất 10% tin do hai người gán độc lập. Tính Cohen's kappa riêng cho `is_spam` và `category`. Dưới 0,6 thì họp thống nhất và sửa hướng dẫn trước khi gán tiếp.
3. Ghi lại các tin khó vào bảng ca biên. Tin vẫn không thống nhất được thì đánh dấu và loại khỏi tập kiểm thử.
4. Tập kiểm thử cuối gồm tin thật, có thời gian **sau** mọi tin dùng để học.

## 4. Định dạng tệp

```
inputs.csv   text,timestamp,longitude,latitude,userid
labels.csv   is_spam,category,categories_extra,spam_type
```

Hai tệp cùng số dòng, cùng thứ tự. `timestamp` là giây Unix hoặc giờ ISO 8601. Tọa độ để trống cả hai nếu thiếu.
