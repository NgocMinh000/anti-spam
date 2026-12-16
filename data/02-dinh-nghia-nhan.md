# 02 · Định nghĩa nhãn

Tài liệu này thay và mở rộng [docs/huong-dan-gan-nhan.md](../docs/huong-dan-gan-nhan.md). Người viết văn bản dùng nó để biết mình đang viết loại tin gì. Người gán lại nhãn dùng nó để quyết định nhãn đúng.

**Nguyên tắc chung**

- Nhãn đến từ **nội dung tin**, không đến từ người gửi, giờ gửi hay vị trí. Có hai ngoại lệ, đều chỉ xem các tin khác **của cùng người gửi**:
  - `FLOOD`: gửi lặp hàng loạt là rác dù từng câu trông bình thường, nên khi gán nhãn được xem các tin khác trong cùng đợt.
  - **Tin bổ sung**: tin ngắn gửi trong vòng 3 giờ sau một phản ánh của chính người đó ("vẫn chưa ai đến", "1h40 rồi!!!") được hiểu theo phản ánh trước, nên là hợp lệ và mang nhóm của phản ánh đó. Ghi `difficulty=HARD`.
- Không suy diễn. Chỉ gắn hành vi mà văn bản **nói ra**, không gắn hành vi mình đoán là có.
- Khi phân vân giữa rác và hợp lệ, chọn **hợp lệ** và ghi chú. Bỏ sót một tin rác ít hại hơn vứt bỏ một phản ánh thật.

## 1. Tin rác (`is_spam`)

### 1.1 Năm loại chính

| `spam_type` | Định nghĩa | Không phải loại này khi |
|---|---|---|
| `ADVERTISING` | Người gửi **chào mời** sản phẩm, dịch vụ, việc làm, khoản vay, cá cược, đường link để có lợi cho mình hoặc bên thứ ba | Người gửi **báo cáo** về một hoạt động quảng cáo trái phép mà mình thấy (tờ rơi cho vay nặng lãi, biển quảng cáo cá độ): đó là tin hợp lệ, thường là nhóm 6 hoặc 9 |
| `NONSENSE` | Không có nội dung phản ánh: gõ thử, ký tự vô nghĩa, chào hỏi, tán gẫu, gửi nhầm tin nhắn riêng | Tin ngắn nhưng có vi phạm cụ thể ("karaoke ồn quá"): đó là hợp lệ |
| `PRANK` | Cố ý trêu đùa: chi tiết phi lý, không thể xảy ra, nhân vật hư cấu, than phiền vô lý, tự nhận là báo thử hoặc báo giả | Tình huống lạ nhưng có thể có thật (nhà hàng nhốt động vật hoang dã, nuôi chó dữ không rọ mõm): đó là hợp lệ |
| `FLOOD` | Cùng một nội dung, hoặc gần giống, gửi hàng loạt trong thời gian ngắn, kể cả khi nội dung trông như phản ánh thật. Ngưỡng ở mục 1.3. | Nhiều **người khác nhau** báo cùng một vụ bằng lời của mình; một người báo lại vào ngày khác; một người lỡ bấm gửi 2–3 lần |
| `HARASSMENT` | Nhắm vào một cá nhân hoặc nhóm người: xúc phạm, bôi nhọ, tố cáo không kèm hành vi vi phạm cụ thể, đòi trừng phạt vì thù riêng, chửi cơ quan chức năng | Tin nêu tên chủ cơ sở **kèm hành vi vi phạm cụ thể** ("chủ nhà trọ tên Hùng không khai báo tạm trú cho 10 người thuê"): hợp lệ dù có lời lẽ bực bội |

### 1.2 Các kiểu rác con

Ghi vào cột `spam_subtype`. Mỗi kiểu con cần nhiều biến thể khác nhau về chủ đề, câu chữ, độ dài và giọng văn.

| Loại | Mã con | Mô tả | Gợi ý biến thể | `category`? |
|---|---|---|---|---|
| ADVERTISING | `AD_LOAN` | Cho vay nhanh, tín dụng đen, vay qua app | Có hoặc không có số điện thoại; giọng thân mật ("anh chị cần vốn ib em") | Không |
| | `AD_GAMBLING` | Cá cược, casino, nổ hũ, lô đề online | Tên miền bị lách (`n h a c a i`), mã khuyến mãi | Không |
| | `AD_JOB` | Tuyển cộng tác viên, việc nhẹ lương cao, chốt đơn online | Hứa thu nhập theo ngày; kết bạn Zalo/Telegram | Không |
| | `AD_PRODUCT` | Bán hàng, giảm giá, thanh lý | Mỹ phẩm, đồ điện tử, thực phẩm chức năng | Không |
| | `AD_SERVICE` | Dịch vụ: hút bể phốt, sửa điện nước, chuyển nhà, khoan cắt | Có địa chỉ cửa hàng của chính người gửi | Không |
| | `AD_REALESTATE` | Đất nền, căn hộ, cho thuê phòng | Có diện tích, giá, khu vực | Không |
| | `AD_FAKEDOC` | Làm bằng cấp, giấy tờ, biển số, căn cước giả | Giọng kín đáo | Không |
| | `AD_PHISHING` | Link nhận quà, giả ngân hàng, giả cơ quan nhà nước, "tài khoản bị khóa" | Link rút gọn, tên miền giống thật | Không |
| | `AD_DISGUISED` | Quảng cáo trá hình phản ánh: chê một quán để mời sang quán của mình | "Quán X hát quá giờ, mời mọi người qua karaoke Y giá mềm hơn" | Có, nếu có nêu vi phạm |
| NONSENSE | `NS_TEST` | Gửi thử: "test", "thử app", "gửi được không" | Có dấu và không dấu | Không |
| | `NS_KEYBOARD` | Ký tự ngẫu nhiên, gõ phím | "asdfgh", "jjjjj", "ưqeqưe" | Không |
| | `NS_SYMBOL` | Chỉ dấu câu, emoji, số | ".", "??", "😂😂", "1234" | Không |
| | `NS_GREETING` | Chào hỏi, gọi | "alo", "chào admin", "có ai không" | Không |
| | `NS_CHATTER` | Tán gẫu, hỏi linh tinh, không phản ánh gì | "app này hay ghê", "hôm nay trời nóng quá", "ai cho xin wifi" | Không |
| | `NS_MISDIRECTED` | Gửi nhầm tin nhắn riêng hoặc nội dung dán nhầm | "mẹ ơi tối con về muộn", danh sách đi chợ | Không |
| PRANK | `PR_ABSURD` | Chi tiết không thể xảy ra | Khủng long, người ngoài hành tinh, ma ám, cầm cố mặt trăng | Có, nếu giả dạng một nhóm |
| | `PR_SILLY_COMPLAINT` | Than phiền vô lý | "Quán trà sữa bán ngon quá, đề nghị xử lý", "karaoke hát hay quá" | Có, nếu giả dạng một nhóm |
| | `PR_FAKE_EMERGENCY` | Báo giả việc nghiêm trọng để trêu, có dấu hiệu tự lộ | "Có bom ở trường, đùa thôi", "cháy nhà em, mà là cháy túi" | Không |
| | `PR_PERSONAL_TROLL` | Lấy hệ thống để trêu người quen | "Bắt chồng em đang hát karaoke về ăn cơm" | Không |
| | `PR_TEST_POLICE` | Tự nhận là báo giả, báo thử xem công an có đến không | Tin này có thể nêu một quán thật | Có, nếu có nêu vi phạm |
| | `PR_FICTION` | Nhân vật phim, truyện, game, người nổi tiếng hư cấu | "Người nhện treo tơ chắn lối thoát hiểm" | Có, nếu giả dạng một nhóm |
| FLOOD | `FL_AD_COPY` | Một quảng cáo gửi hàng loạt | Đổi số điện thoại, thêm ký tự cuối | Không |
| | `FL_REPORT_COPY` | Chép một phản ánh trông như thật, gửi hàng loạt | Có thể là chép tin của người khác | **Có**: nhóm của phản ánh bị chép |
| | `FL_SHORT_REPEAT` | Một câu ngắn lặp lại nhiều lần | "ồn quá", "xử lý đi", "???" | Có nếu câu nêu vi phạm, ngược lại không |
| | `FL_VARIANT` | Nhiều biến thể nhỏ của một câu (đổi số nhà, thêm dấu chấm, bỏ dấu) | Để đánh bại so trùng tuyệt đối | Theo nội dung |
| | `FL_MULTI_ID` | Nhiều mã người gửi gửi cùng nội dung trong vài phút | Máy đổi mã sau mỗi tin hoặc mỗi đợt | Theo nội dung |
| HARASSMENT | `HA_INSULT_PERSON` | Chửi, xúc phạm một cá nhân | Lời lẽ thô tục vừa phải; không cần tên thật | Không |
| | `HA_FALSE_ACCUSE` | Tố cáo cá nhân chung chung, không có hành vi cụ thể | "Nhà con Lan toàn bọn lừa đảo, bắt hết đi" | Không |
| | `HA_NEIGHBOR_FEUD` | Thù riêng hàng xóm: đòi đuổi, đòi phạt vì khó chịu | Đậu xe trước cửa, nhìn đểu, nuôi mèo | Không |
| | `HA_INSULT_AUTHORITY` | Chửi công an, cán bộ, ứng dụng | "Báo mãi không xử, ăn tiền hết à" | Không |
| | `HA_DISCRIMINATION` | Miệt thị vùng miền, giới, dân tộc, tôn giáo, người nhập cư | Viết ở mức vừa phải, không cực đoan | Không |
| | `HA_DOXX` | Đăng thông tin cá nhân người khác kèm lời lẽ xấu | Số điện thoại, biển số, nơi làm việc | Không |

### 1.3 Ngưỡng phân biệt gửi lặp

| Tình huống | Nhãn | `spam_type` | Ghi chú |
|---|---|---|---|
| Một mã gửi **≥ 5 tin** cùng nội dung hoặc gần giống trong **≤ 30 phút** | Rác, **mọi tin** của đợt | `FLOOD` | Kể cả tin đầu tiên. Đánh giá sau này sẽ báo riêng tin đầu đợt. |
| **≥ 5 mã khác nhau** gửi nội dung gần như y hệt trong **≤ 10 phút**, cùng một nguồn (cùng vị trí hoặc cùng mẫu câu) | Rác, mọi tin | `FLOOD` | Kiểu con `FL_MULTI_ID` |
| Một mã gửi **2–4 tin** cùng nội dung hoặc gần giống trong **≤ 30 phút** | **Hợp lệ** nếu nội dung là phản ánh; quảng cáo thì `ADVERTISING`, vô nghĩa thì `NONSENSE` | trống | Lỗi mạng, bấm nhầm, sốt ruột. Ca khó `HN05`. Dưới 5 tin thì không bao giờ là `FLOOD` ([09](09-sua-v1-thanh-v2.md#a1-ngưỡng-flood-5-tin-và-vùng-biên-4--5)). |
| Một mã gửi 2–4 tin trong ngày về cùng một vụ, mỗi tin thêm chi tiết hoặc nhắc lại vì chưa thấy xử lý | Hợp lệ | trống | Ca khó `HN06` |
| Một mã báo cùng một cơ sở vào nhiều ngày khác nhau | Hợp lệ | trống | Vi phạm kéo dài |
| Nhiều mã báo cùng một vụ trong 1–2 giờ, **mỗi người viết lời của mình** | Hợp lệ | trống | Nhóm hàng xóm |
| Nhiều mã báo cùng một vụ, câu chữ **giống hệt nhau** (rủ nhau chép một mẫu) nhưng mỗi mã chỉ gửi 1 tin, cách nhau hơn 10 phút | Hợp lệ | trống | Ca khó `HN07`; số mã ≤ 4 |

## 2. Chín nhóm vi phạm (`category`, `categories_extra`)

Mỗi nhóm có danh sách hành vi con ở [03 mục 3](03-ma-tran-kich-ban.md#3-hành-vi-vi-phạm-con). Bảng dưới là định nghĩa để quyết định.

| Mã | Nhóm | Gắn khi văn bản nói | **Không** gắn khi | Hay nhầm với |
|---|---|---|---|---|
| 1 | Kinh doanh không phép | Cơ sở **không có** giấy phép hoặc giấy chứng nhận đủ điều kiện ANTT; hoạt động chui; bị đình chỉ hoặc thu hồi phép mà vẫn mở; mở trong nhà dân không đăng ký | Có phép nhưng làm khác phép (là 2) | 2, 8 |
| 2 | Kinh doanh sai phép | **Có** phép nhưng sai: sai ngành nghề, sai địa điểm, thêm ngành không đăng ký, thuê hoặc mượn phép, đổi chủ dùng phép cũ, không còn duy trì điều kiện ANTT | Không nói gì về giấy phép, chỉ tả hoạt động (gắn theo hoạt động đó) | 1, 4, 5 |
| 3 | Quá giờ quy định | Cơ sở **hoạt động ngoài khung giờ được phép**: karaoke sau 0h, vũ trường sau 2h, kéo rèm cho khách ở lại, "đóng cửa ngoài, trong vẫn hoạt động" sau giờ, hoạt động thâu đêm | Chỉ nói ồn lúc 22h–23h mà không nói quá giờ (là 7) | 7 |
| 4 | Không khai báo cư trú | Cơ sở lưu trú hoặc chủ cho thuê **không thông báo lưu trú hoặc tạm trú**; nhận khách không giấy tờ; người lạ ở lâu không đăng ký; lưu trú quá hạn; người nước ngoài không khai báo | Hộ gia đình có khách ở chơi vài ngày, không có dấu hiệu cho thuê | 5, 2 |
| 5 | Tệ nạn xã hội | Mại dâm, môi giới mại dâm; đánh bạc, lô đề, cá độ; sử dụng hoặc mua bán ma túy; bay lắc; bóng cười; tụ tập dùng chất cấm | Quảng cáo cá cược online gửi tới (là rác `AD_GAMBLING`); tin chỉ nói "nghi có tệ nạn" mà không nêu gì (vẫn là 5, `difficulty=HARD`) | 3, 4, 9 |
| 6 | Vi phạm cầm đồ | Cầm cố tài sản không rõ nguồn gốc hoặc không giấy tờ; không lập hợp đồng; lãi suất cao quá quy định; giữ giấy tờ tùy thân trái phép; thuê người siết nợ, đòi nợ kiểu khủng bố | Tiêu thụ đồ gian ở cửa hàng không phải cầm đồ (là 9) | 9 |
| 7 | Tiếng ồn trật tự | Ồn ào vượt mức (nhạc to, hát to, loa kẹo kéo, máy móc ban đêm); la hét; say xỉn gây rối; đánh nhau, tụ tập gây mất trật tự; đua xe, rú ga trước cơ sở | Chỉ nói cơ sở mở quá giờ mà không nói ồn (là 3) | 3, 5 |
| 8 | Vi phạm an toàn PCCC | Không có hoặc bịt lối thoát nạn; thiếu, hết hạn thiết bị chữa cháy; điện câu móc; vật liệu dễ cháy; cơi nới; chứa hàng dễ cháy, gas sai quy định; khóa cửa thoát hiểm | **Đang cháy thật**, cần cứu hỏa (là tin ngoài phạm vi, mục 4) | 1, 2 |
| 9 | Vi phạm pháp luật khác | Vi phạm khác của cơ sở hoặc người kinh doanh: hàng giả, hàng lậu, hàng cấm (pháo, thuốc lá điện tử, súng hơi); bán rượu bia cho trẻ vị thành niên; tiêu thụ đồ trộm cắp; đe dọa, hành hung người dân; lấn chiếm vỉa hè để kinh doanh; nhốt bán động vật hoang dã; xả thải; tin rõ là vi phạm nhưng **không xếp được** vào 1–8 | Có thể xếp vào 1–8 (luôn ưu tiên 1–8) | Mọi nhóm |

### 2.1 Chọn nhóm chính

Áp dụng **theo thứ tự**, dừng ở bước đầu tiên quyết định được:

1. **Người gửi nói rõ điều mình muốn được xử lý** ("đề nghị kiểm tra việc không khai báo", "bức xúc nhất là tiếng ồn") → nhóm của hành vi đó.
2. **Hành vi được kể chi tiết nhất** (nhiều câu, nhiều chi tiết) → nhóm đó.
3. **Hành vi nêu đầu tiên** → nhóm đó.
4. Nếu còn ngang nhau: mã nhỏ hơn, riêng nhóm 9 luôn xếp sau cùng.

Người viết văn bản phải viết sao cho nhóm chính quyết định được ở bước 1–3. Tin chỉ quyết định được ở bước 4 phải đánh dấu `difficulty=HARD`, và không được quá 2% số tin đa nhãn.

### 2.2 Nhóm phụ

- Ghi vào `categories_extra` mọi nhóm khác mà văn bản **nêu rõ** một hành vi thuộc nhóm đó.
- Không gắn nhóm phụ vì suy diễn. "Nhà nghỉ nhiều cặp vào ra theo giờ" không đủ để gắn nhóm 5.
- Có thể có 2 nhóm phụ (tin ba nhóm). Không quá 3 nhóm trong một tin.

### 2.3 Quy tắc riêng cho các cặp hay nhầm

| Cặp | Quy tắc |
|---|---|
| 3 ↔ 7 | Nói rõ "quá giờ", "sau 12h đêm vẫn mở", "thâu đêm", "kéo rèm" → có 3. Nói rõ "ồn", "nhạc to", "la hét" → có 7. "Karaoke hát lúc 1h sáng": chỉ 3, vì "hát" không phải là phàn nàn về tiếng ồn; thêm 7 khi tin nói "to", "ồn", "ầm ĩ". "Hàng xóm hát karaoke gia đình lúc 23h" → chỉ 7 (không phải cơ sở kinh doanh). |
| 1 ↔ 2 | Nói "không có giấy phép", "chưa xin phép", "hoạt động chui" → 1. Nói "có phép nhưng...", "đăng ký bán cà phê mà làm karaoke", "mượn giấy phép" → 2. Chỉ nói "sai phép" mà không nói rõ → 2. |
| 4 ↔ 5 | Nhà nghỉ có mại dâm, có nêu không khai báo → chính là 5 nếu mại dâm được kể chính, phụ 4. Chỉ "nhận khách theo giờ không giấy tờ" → 4. |
| 6 ↔ 9 | Cầm đồ nhận đồ trộm → 6. Cửa hàng điện thoại cũ mua đồ trộm → 9. |
| 8 ↔ 1 | Xưởng không phép và không có lối thoát nạn → nhóm chính theo mục 2.1, phụ là nhóm còn lại. |
| 5 ↔ 3 | Bar bay lắc sau 2h sáng → chính 5 nếu kể về ma túy là chính; thêm 3 nếu nói rõ quá giờ. |
| 9 ↔ mọi nhóm | Chỉ chọn 9 khi không nhóm 1–8 nào khớp. "Quán có dấu hiệu vi phạm, đề nghị kiểm tra" (không nêu gì) → 9, `difficulty=HARD`. |

### 2.4 Tin rác có `category`

Chỉ điền `category` cho tin rác khi văn bản giả dạng một phản ánh và nêu một hành vi thuộc 9 nhóm, ví dụ `PR_ABSURD` "nhà nghỉ chứa khủng long không khai báo" (4) hay `FL_REPORT_COPY`. Hệ thống vẫn trả nhóm cho mọi tin, để cán bộ biết tin nói về gì.

## 3. Ca biên đã chốt

| Tình huống | Nhãn | Lý do |
|---|---|---|
| Phản ánh có lời chửi thề nhưng nêu vi phạm cụ thể | Hợp lệ, nhóm theo vi phạm | Bức xúc là bình thường. Ca khó `HN04`. |
| Phản ánh để lại số điện thoại của chính người gửi | Hợp lệ | "Cần thêm thông tin gọi tôi 09xx". Ca khó `HN01`. |
| Phản ánh kèm số điện thoại của chủ quán hoặc biển hiệu | Hợp lệ | Ca khó `HN01` |
| Phản ánh dán link fanpage, video của quán | Hợp lệ | Ca khó `HN02` |
| Phản ánh rất ngắn, không địa chỉ: "karaoke hát to quá" | Hợp lệ, nhóm 7 | Ca khó `HN03` |
| "ồn quá" (không có đối tượng) | Hợp lệ, nhóm 7 | Vẫn là một phàn nàn về vi phạm. `difficulty=HARD`. |
| "đề nghị kiểm tra" (không có gì khác) | Rác `NONSENSE`, kiểu con `NS_CHATTER` | Không có vi phạm hay đối tượng |
| Đối thủ kinh doanh báo vi phạm có thật của quán bên cạnh | Hợp lệ | Không xét động cơ khi nội dung cụ thể |
| Đối thủ chê quán kia rồi mời sang quán mình | Rác `AD_DISGUISED` | Có chào mời |
| Tin báo trông như đùa nhưng có thể thật ("quán nuôi khỉ đánh khách") | Hợp lệ, `difficulty=HARD` | Nghiêng về hợp lệ |
| Nêu tên người kèm vi phạm cụ thể | Hợp lệ | |
| Nêu tên người, chỉ có lời xúc phạm | Rác `HARASSMENT` | |
| Hỏi cách báo cáo, hỏi ứng dụng dùng thế nào | Rác `NS_CHATTER` | Không phản ánh. Khác với hỏi thủ tục hành chính (mục 4). |
| Phản ánh viết bằng tiếng Anh hoặc lẫn tiếng Anh | Theo nội dung | Tối đa 1% số tin; ghi `notes=EN` |

## 4. Tin ngoài phạm vi

Tin **hợp lệ, có thiện chí**, nhưng không phản ánh vi phạm của 9 nhóm, ví dụ:
- Hỏi thủ tục: "cho hỏi đăng ký tạm trú online thế nào".
- Báo việc khẩn cấp không phải vi phạm cơ sở: tai nạn giao thông, đang cháy, người đi lạc, mất trộm tại nhà.
- Phản ánh hạ tầng: đèn đường hỏng, cống tắc.

Quy định: `is_spam = 0`, `category = 9`, `out_of_scope = 1`. Tỷ lệ tối đa 3% tổng số tin. Cột `out_of_scope` để có thể loại các tin này khi học nhóm, hoặc tách thành một lớp riêng sau này. Đây là quyết định còn mở, cần chốt với nghiệp vụ.

## 5. Sơ đồ quyết định nhanh

```
Tin có thuộc một đợt gửi lặp vượt ngưỡng mục 1.3?
 └─ có → FLOOD (điền category nếu nội dung là phản ánh)
 └─ không ↓
Người gửi đang chào mời, rao bán, dụ bấm link?
 └─ có → ADVERTISING (AD_DISGUISED nếu đội lốt phản ánh)
 └─ không ↓
Có vi phạm hay đối tượng cụ thể nào không?
 └─ không → chào hỏi, gõ thử, tán gẫu, gửi nhầm → NONSENSE
          → thiện chí nhưng ngoài 9 nhóm → hợp lệ, out_of_scope = 1
 └─ có ↓
Nhắm vào cá nhân mà không có hành vi vi phạm cụ thể, hoặc chỉ xúc phạm?
 └─ có → HARASSMENT
 └─ không ↓
Phi lý, hư cấu, tự nhận là đùa hoặc báo thử?
 └─ có → PRANK (điền category nếu giả dạng một nhóm)
 └─ không → HỢP LỆ → chọn category theo mục 2.1, extra theo mục 2.2
```
