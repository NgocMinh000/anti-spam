# 03 · Ma trận kịch bản

Một tin được xác định bởi nhiều chiều độc lập: **ai gửi** (vai), **gửi theo nhịp nào** (đợt), **nói về gì** (nhãn, hành vi con, loại cơ sở), **ở đâu** (vùng, vị trí), **viết thế nào** (giọng văn, độ dài, nhiễu) và **có phải ca khó không**. Bảng kế hoạch lấy một giá trị ở mỗi chiều cho từng khe tin, theo hạn ngạch ở [04](04-phan-bo-va-chong-thien-kien.md).

Quy tắc cốt lõi: **các chiều bề mặt (giọng văn, độ dài, giờ, vị trí, có số điện thoại...) được chọn độc lập với nhãn**, trừ những phụ thuộc có thật được liệt kê rõ ở [04 mục 3](04-phan-bo-va-chong-thien-kien.md#3-những-phụ-thuộc-được-phép).

## 1. Vai người gửi (`persona`)

Mỗi đợt có một vai. Một `userid` có thể xuất hiện trong nhiều đợt và đóng nhiều vai khác nhau theo thời gian (người dân hôm nay báo thật, tuần sau gửi thử).

| Mã | Mô tả | Số tin mỗi đợt | Nhãn | Nhịp thời gian | % số đợt |
|---|---|---|---|---|---:|
| `CIT_ONCE` | Người dân báo một lần | 1 | Hợp lệ | Theo hồ sơ giờ của nhóm vi phạm | 44 |
| `CIT_MULTI` | Người tích cực (tổ trưởng dân phố, bảo vệ khu phố) báo nhiều vụ khác nhau | 2–6 trong 1–7 ngày; có ngày 2–3 tin | Hợp lệ | Có thể gửi liên tiếp vài phút khi đi dọc phố | 4 |
| `CIT_REPEAT` | Báo lặp cùng một cơ sở vì vi phạm kéo dài | 3–12, mỗi tin một ngày khác nhau | Hợp lệ | Cùng khung giờ vi phạm, câu chữ thay đổi, càng về sau càng bực | 4 |
| `CIT_FOLLOWUP` | Báo một vụ rồi bổ sung, nhắc lại trong cùng buổi | 2–4 trong 10 phút – 3 giờ | Hợp lệ | Tin sau ngắn, kiểu "vẫn chưa ai đến", "giờ còn to hơn" | 5 |
| `CIT_GROUP` | Nhiều hàng xóm cùng báo một vụ | 3–10 người, mỗi người 1–2 tin trong 2 giờ | Hợp lệ | Dồn quanh lúc vi phạm rõ nhất | 3 |
| `CIT_DUPSUBMIT` | Bấm gửi 2–3 lần vì mạng chậm | 2–3 tin y hệt, cách nhau 3–90 giây | Hợp lệ | | 2 |
| `INSIDER` | Nhân viên, người làm cũ tố cáo chủ | 1–2 | Hợp lệ | Hay gửi khuya, kể chi tiết nội bộ | 1 |
| `COMPETITOR` | Chủ quán bên cạnh báo vi phạm có thật của đối thủ | 1–3 | Hợp lệ | | 1 |
| `TESTER` | Người dân mới cài ứng dụng, gửi thử | 1–3 trong vài phút, có khi kèm một tin thật sau đó | Rác `NONSENSE` (tin thật sau đó là hợp lệ) | Bất kỳ giờ nào | 6 |
| `CHATTER` | Người dùng tán gẫu, hỏi linh tinh, gửi nhầm | 1–2 | Rác `NONSENSE` | | 3 |
| `ADV_ONCE` | Quảng cáo một lần | 1 | Rác `ADVERTISING` | Chủ yếu giờ hành chính, có cả đêm | 5 |
| `ADV_CAMPAIGN` | Chiến dịch quảng cáo: một người, nhiều mã, nhiều ngày | 3–15, mỗi tin cách nhau ít nhất 1 giờ (chưa đến mức FLOOD) | Rác `ADVERTISING` | | 2 |
| `PRANKSTER` | Người trêu đùa | 1–4 | Rác `PRANK` | Hay vào tối, cuối tuần | 4 |
| `HARASSER` | Người có thù riêng, nhắm vào một người | 1–6 trong nhiều ngày | Rác `HARASSMENT` | | 3 |
| `SPAMMER_MIXED` | Người xen tin thật với tin rác | 4–15 trong 1–7 ngày, 30–50% tin thật | Mỗi tin nhãn riêng | | 3 |
| `BOT_FIXED` | Máy gửi hàng loạt, giữ một mã | 1–3 đợt × 5–30 tin, cách nhau 0–10 giây | Rác `FLOOD` | Đều 24 giờ | 3 |
| `BOT_ROTATE` | Máy đổi mã sau mỗi tin hoặc mỗi đợt | như trên | Rác `FLOOD` | Đều 24 giờ | 2 |
| `BOT_COPY` | Máy chép một phản ánh thật (của người khác hoặc bịa) gửi hàng loạt | 5–25 | Rác `FLOOD`, có `category` | Đều 24 giờ | 2 |
| `ANGRY_FLOOD` | Người thật bực tức gửi một câu ngắn liên tục | 5–20 tin trong 30 phút | Rác `FLOOD` | Thường đêm | 1 |
| `OUT_SCOPE` | Người dân hỏi thủ tục, báo việc ngoài 9 nhóm | 1 | Hợp lệ, `out_of_scope = 1` | Giờ hành chính nhiều hơn | 2 |

Tổng: 100%. Số tin mỗi vai sinh ra khác nhau, nên tỷ lệ theo **số tin** được kiểm ở [04](04-phan-bo-va-chong-thien-kien.md).

## 2. Vụ việc và cơ sở

- Tạo trước một **danh mục cơ sở giả lập**, khoảng 1 cơ sở cho mỗi 15 tin (30.000 tin cần khoảng 2.000 cơ sở). Mỗi cơ sở có `establishment_id`, loại, vùng, tọa độ cố định và một tên riêng hư cấu (có thể dùng hoặc không trong văn bản).
- Tên riêng phải là **hư cấu, chung chung**: "Karaoke Hoa Sen", "Nhà nghỉ Thanh Bình". Không dùng tên doanh nghiệp có thật.
- Một **vụ việc** (`incident_id`) là một cơ sở cộng một tập hành vi trong một khoảng thời gian. Vụ việc kéo dài (karaoke ồn hàng đêm) sinh ra nhiều đợt `CIT_REPEAT`, `CIT_GROUP`.
- Một cơ sở có thể có nhiều vụ việc khác nhau theo thời gian (tháng 1 bị báo ồn, tháng 3 bị báo không khai báo).
- Khoảng 8% tin hợp lệ không nhắm vào cơ sở kinh doanh (hộ gia đình, công trình, người bán rong): để trống `establishment_id`, loại `KH01`/`KH04`/`KH06`.

## 3. Hành vi vi phạm con

Đây là **danh sách ý**, không phải câu mẫu. Người viết phải diễn đạt bằng lời của mình, mỗi lần một cách. **Không được chép nguyên văn các mô tả dưới đây vào tin.** Cột `behaviours` ghi mã.

### Nhóm 1 · Kinh doanh không phép

| Mã | Hành vi |
|---|---|
| 1.01 | Hoạt động khi chưa có giấy chứng nhận đủ điều kiện ANTT |
| 1.02 | Mới khai trương, chưa làm thủ tục gì |
| 1.03 | Bị đình chỉ nhưng lặng lẽ mở lại |
| 1.04 | Bị thu hồi giấy phép mà vẫn hoạt động |
| 1.05 | Kinh doanh trong nhà dân, không biển hiệu, không đăng ký |
| 1.06 | Đóng cửa ngoài, bên trong lén đón khách quen vì không có phép |
| 1.07 | Căn hộ chung cư cho thuê theo giờ qua ứng dụng, không đăng ký kinh doanh |
| 1.08 | Karaoke chui trong tầng hầm, nhà kho |
| 1.09 | Massage tự phát tại nhà riêng, nhận khách qua mạng |
| 1.10 | Cầm đồ không biển hiệu, không giấy phép |
| 1.11 | Bán khí gas, hóa chất khi chưa được cấp phép |
| 1.12 | Giấy phép hết hạn, không gia hạn |
| 1.13 | Chủ khoe "có quan hệ", không cần xin phép |
| 1.14 | Quán game bắn cá, máy trò chơi có thưởng không phép |
| 1.15 | Khắc dấu, in ấn không phép |
| 1.16 | Bán súng bắn sơn, công cụ hỗ trợ không phép |
| 1.17 | Tổ chức sự kiện ca nhạc, tiệc đông người không xin phép |

### Nhóm 2 · Kinh doanh sai phép

| Mã | Hành vi |
|---|---|
| 2.01 | Đăng ký cà phê, thực tế làm karaoke |
| 2.02 | Đăng ký nhà hàng, thực tế là bar, vũ trường |
| 2.03 | Đăng ký nhà nghỉ, biến thành chỗ ăn nhậu, hát hò |
| 2.04 | Giấy phép ghi địa chỉ khác nơi hoạt động |
| 2.05 | Thuê hoặc mượn giấy phép của người khác |
| 2.06 | Đổi chủ nhưng vẫn dùng giấy phép cũ |
| 2.07 | Một giấy phép dùng cho nhiều chi nhánh |
| 2.08 | Kinh doanh thêm ngành không có trong phép (bán rượu mạnh, shisha) |
| 2.09 | Spa đăng ký làm đẹp nhưng làm massage phòng kín |
| 2.10 | Số phòng karaoke vượt số đăng ký, phòng không đủ diện tích |
| 2.11 | Không còn duy trì điều kiện ANTT (bỏ camera, bỏ sổ sách) |
| 2.12 | Phòng karaoke lắp khóa trong, dán kính mờ, sai điều kiện |
| 2.13 | Homestay đăng ký nhà ở cho thuê nhưng cho thuê theo giờ như nhà nghỉ |
| 2.14 | Cửa hàng điện thoại nhận cầm đồ |
| 2.15 | Người đứng tên giấy phép không phải người quản lý thật |

### Nhóm 3 · Quá giờ quy định

| Mã | Hành vi |
|---|---|
| 3.01 | Karaoke còn hoạt động sau 0 giờ |
| 3.02 | Mở đến 2–3 giờ sáng |
| 3.03 | Bar, vũ trường hoạt động sau 2 giờ sáng |
| 3.04 | Kéo rèm, tắt biển hiệu để khách ở lại |
| 3.05 | Đóng cửa ngoài, bên trong vẫn hát, vẫn uống |
| 3.06 | Thâu đêm vào cuối tuần |
| 3.07 | Karaoke mở trước 8 giờ sáng |
| 3.08 | Đã bị nhắc nhiều lần vẫn mở quá giờ |
| 3.09 | Quán nhậu, beer club bán đến sáng |
| 3.10 | Quán game, internet cho học sinh chơi xuyên đêm |
| 3.11 | Khách vào cửa sau sau giờ đóng cửa |
| 3.12 | Tắt đèn biển nhưng nhạc vẫn chạy sau nửa đêm |
| 3.13 | Mở quá giờ dịp lễ, mùa bóng đá |
| 3.14 | Có người canh cửa, khách gọi điện mới mở |
| 3.15 | Tổ chức "after party" từ 4–5 giờ sáng |

### Nhóm 4 · Không khai báo cư trú

| Mã | Hành vi |
|---|---|
| 4.01 | Không thông báo lưu trú cho khách |
| 4.02 | Nhận khách không có giấy tờ tùy thân |
| 4.03 | Cho thuê theo giờ, không ghi sổ |
| 4.04 | Người nước ngoài ở mà không thông báo |
| 4.05 | Chủ trọ không đăng ký tạm trú cho người thuê |
| 4.06 | Người lạ ở lâu ngày không đăng ký |
| 4.07 | Căn hộ cho thuê ngắn ngày qua ứng dụng, không khai báo |
| 4.08 | Khách lưu trú quá hạn |
| 4.09 | Nhận khách nửa đêm không kiểm tra giấy tờ |
| 4.10 | Một người đứng tên, nhiều người ở |
| 4.11 | Nhận trẻ vị thành niên không có người lớn đi cùng |
| 4.12 | Khai báo sai số người |
| 4.13 | Công nhân ở lại xưởng, kho không khai báo |
| 4.14 | Người có biểu hiện đáng ngờ ở trọ không khai báo |
| 4.15 | Ký túc xá tư nhân không khai báo |
| 4.16 | Cơ sở không có sổ hoặc phần mềm quản lý lưu trú |

### Nhóm 5 · Tệ nạn xã hội

| Mã | Hành vi |
|---|---|
| 5.01 | Mại dâm trong nhà nghỉ, cơ sở massage |
| 5.02 | Môi giới, chăn dắt mại dâm |
| 5.03 | Nhân viên nữ mời khách "đi tăng hai" |
| 5.04 | Đánh bạc ăn tiền (bài, xóc đĩa) |
| 5.05 | Ghi lô đề |
| 5.06 | Cá độ bóng đá tại quán |
| 5.07 | Sử dụng ma túy trong phòng |
| 5.08 | Bay lắc, mở nhạc sàn |
| 5.09 | Bán, sử dụng bóng cười |
| 5.10 | Mua bán ma túy nhỏ lẻ quanh quán |
| 5.11 | Mùi lạ, nghi dùng chất cấm |
| 5.12 | Thanh niên tụ tập hút cần sa, thuốc lá điện tử có chất |
| 5.13 | Máy bắn cá đổi thưởng (cờ bạc trá hình) |
| 5.14 | Gái gọi đứng đường gần cơ sở |
| 5.15 | Phòng kín có kim tiêm, giấy bạc |
| 5.16 | Học sinh vào quán dùng bóng cười |
| 5.17 | Đá gà ăn tiền |
| 5.18 | Tụ tập xem trực tiếp và cá cược tại quán |

### Nhóm 6 · Vi phạm cầm đồ

| Mã | Hành vi |
|---|---|
| 6.01 | Nhận cầm xe máy không giấy tờ |
| 6.02 | Nhận cầm điện thoại, laptop không rõ nguồn gốc |
| 6.03 | Nhận cầm đồ của học sinh |
| 6.04 | Không lập hợp đồng cầm cố |
| 6.05 | Lãi suất cắt cổ |
| 6.06 | Giữ căn cước, giấy tờ tùy thân của người vay |
| 6.07 | Thuê người siết nợ, đe dọa |
| 6.08 | Tạt sơn, ném chất bẩn vào nhà người vay |
| 6.09 | Cho vay "bốc họ" thông qua tiệm cầm đồ |
| 6.10 | Nhận cầm đồ ăn trộm |
| 6.11 | Tự ý bán tài sản khi chưa đến hạn |
| 6.12 | Cầm đồ trá hình qua ứng dụng, qua cửa hàng điện thoại |
| 6.13 | Không có sổ theo dõi |
| 6.14 | Ép ký giấy bán xe thay cho hợp đồng cầm cố |
| 6.15 | Thu phí phạt, phí "giữ đồ" vô lý |
| 6.16 | Nhận cầm sổ đỏ, giấy tờ nhà trái quy định |

### Nhóm 7 · Tiếng ồn trật tự

| Mã | Hành vi |
|---|---|
| 7.01 | Hát karaoke ồn |
| 7.02 | Nhạc rất to, loa công suất lớn |
| 7.03 | Tiếng bass rung nhà bên cạnh |
| 7.04 | Khách say la hét |
| 7.05 | Đánh nhau trước quán |
| 7.06 | Tụ tập cãi chửi |
| 7.07 | Rú ga, nẹt pô trước quán |
| 7.08 | Máy móc xưởng chạy ban đêm |
| 7.09 | Loa kẹo kéo, loa bán hàng |
| 7.10 | Quán nhậu hò dô |
| 7.11 | Tiệc cưới, sự kiện mở loa đến khuya |
| 7.12 | Khách đỗ xe chắn ngõ, cãi nhau với dân |
| 7.13 | Ném chai lọ, đập phá |
| 7.14 | Kéo bàn ghế, dọn hàng, xe hàng ầm ĩ lúc 3–4 giờ sáng |
| 7.15 | Livestream hò hét |
| 7.16 | Đông người tụ tập trước quán, chiếm lòng đường |
| 7.17 | Gây rối khi bị người dân nhắc nhở |

### Nhóm 8 · Vi phạm an toàn PCCC

| Mã | Hành vi |
|---|---|
| 8.01 | Không có lối thoát nạn |
| 8.02 | Lối thoát hiểm bị hàng hóa chắn |
| 8.03 | Khóa cửa thoát hiểm khi có khách |
| 8.04 | Không có bình chữa cháy, hoặc bình hết hạn |
| 8.05 | Không có thiết bị báo cháy |
| 8.06 | Điện câu móc chằng chịt |
| 8.07 | Vách ngăn bằng xốp, vật liệu dễ cháy |
| 8.08 | Cơi nới tầng, lồng sắt bịt kín cửa sổ |
| 8.09 | Bình gas đặt sai chỗ, sát bếp hoặc dây điện |
| 8.10 | Chứa hàng dễ cháy ở cầu thang |
| 8.11 | Sạc xe điện tập trung qua đêm trong nhà để xe |
| 8.12 | Cơ sở lớn không có hệ thống chữa cháy tự động |
| 8.13 | Đèn chỉ dẫn lối thoát hỏng |
| 8.14 | Phòng karaoke cách âm bằng mút dễ cháy |
| 8.15 | Đốt vàng mã, hút thuốc cạnh kho hàng |
| 8.16 | Kho chứa hóa chất, sơn trong khu dân cư |
| 8.17 | Chung cư mini nhiều tầng chỉ có một cầu thang |

### Nhóm 9 · Vi phạm pháp luật khác

| Mã | Hành vi |
|---|---|
| 9.01 | Bán hàng giả, hàng nhái |
| 9.02 | Hàng nhập lậu |
| 9.03 | Rượu không rõ nguồn gốc |
| 9.04 | Bán thuốc lá điện tử |
| 9.05 | Bán pháo nổ |
| 9.06 | Bán rượu bia cho người dưới 18 tuổi |
| 9.07 | Tiêu thụ đồ trộm cắp (không phải tiệm cầm đồ) |
| 9.08 | Chủ cơ sở đe dọa, hành hung người dân |
| 9.09 | Lấn chiếm vỉa hè, lòng đường để kinh doanh |
| 9.10 | Nhốt, bán động vật hoang dã |
| 9.11 | Xả thải, đổ trộm rác |
| 9.12 | Bán thuốc không rõ nguồn gốc |
| 9.13 | Làm giả tem nhãn |
| 9.14 | Bán súng hơi, dao kiếm, công cụ hỗ trợ |
| 9.15 | Trông giữ xe trái phép, thu tiền quá cao |
| 9.16 | Chặt chém, lừa khách du lịch |
| 9.17 | Lắp camera quay lén trong phòng |
| 9.18 | Có dấu hiệu vi phạm nhưng không nói rõ là gì |
| 9.19 | Kinh doanh dịch vụ đòi nợ thuê |

Tổng cộng 150 hành vi con. Mỗi hành vi con phải xuất hiện **ít nhất 40 lần** trong tin hợp lệ, viết theo ít nhất 25 cách khác nhau (xem [04](04-phan-bo-va-chong-thien-kien.md)).

## 4. Loại cơ sở

Cột "Nhóm hay gặp" chỉ để tham khảo. Mọi loại cơ sở **phải có vi phạm thuộc nhiều nhóm**: một loại có từ 200 tin trở lên thì nhóm phổ biến nhất không quá 80% số tin của loại đó.

| Mã | Loại | Nhóm hay gặp | | Mã | Loại | Nhóm hay gặp |
|---|---|---|---|---|---|---|
| **LT** | **Lưu trú** | | | **CD** | **Cầm đồ, tài chính** | |
| LT01 | Nhà nghỉ | 4, 5, 2, 8 | | CD01 | Tiệm cầm đồ | 6, 1, 9 |
| LT02 | Khách sạn mini | 4, 8, 5 | | CD02 | Cửa hàng cầm đồ chuỗi | 6 |
| LT03 | Khách sạn | 4, 8 | | CD03 | Dịch vụ cho vay, hỗ trợ tài chính | 6, 1 |
| LT04 | Homestay | 4, 2, 7 | | CD04 | Cửa hàng điện thoại cũ nhận cầm | 6, 2, 9 |
| LT05 | Căn hộ cho thuê theo ngày | 4, 1, 5, 7 | | CD05 | Tiệm vàng, mua bán vàng bạc | 9, 6 |
| LT06 | Nhà trọ | 4, 8, 7 | | CD06 | Điểm cho vay tại nhà | 6, 1 |
| LT07 | Chung cư mini cho thuê | 8, 4 | | **SX** | **Sản xuất, kho xưởng** | |
| LT08 | Ký túc xá tư nhân | 4, 8 | | SX01 | Xưởng cơ khí | 7, 8 |
| LT09 | Nhà nghỉ ven quốc lộ | 4, 5 | | SX02 | Xưởng may | 8, 4 |
| LT10 | Biệt thự cho thuê tổ chức tiệc | 7, 5, 4 | | SX03 | Xưởng gỗ | 8, 7 |
| **GT** | **Giải trí** | | | SX04 | Kho hàng | 8, 9 |
| GT01 | Quán karaoke | 3, 7, 5, 1, 8 | | SX05 | Kho hóa chất, sơn | 8, 9 |
| GT02 | Karaoke có nhân viên phục vụ | 5, 3, 2 | | SX06 | Cơ sở sản xuất thực phẩm | 9, 8 |
| GT03 | Quán bar | 3, 5, 7 | | SX07 | Xưởng sửa xe, gara | 7, 9 |
| GT04 | Pub, beer club | 3, 7, 5 | | SX08 | Tiệm rửa xe | 7, 9 |
| GT05 | Vũ trường, club | 5, 3, 8 | | **BL** | **Bán lẻ** | |
| GT06 | Lounge shisha | 5, 2, 9 | | BL01 | Tạp hóa | 9 |
| GT07 | Quán game, internet | 3, 5, 7 | | BL02 | Cửa hàng điện thoại | 9, 2 |
| GT08 | Quán game bắn cá | 5, 1 | | BL03 | Cửa hàng điện máy | 9, 8 |
| GT09 | Quán bi-a | 5, 7, 3 | | BL04 | Hiệu thuốc | 9 |
| GT10 | Cà phê nhạc sống | 7, 3, 2 | | BL05 | Shop quần áo | 9 |
| GT11 | Phòng trà ca nhạc | 3, 7 | | BL06 | Cửa hàng rượu | 9 |
| **AU** | **Ăn uống** | | | BL07 | Cửa hàng thuốc lá điện tử | 9, 5 |
| AU01 | Quán nhậu | 7, 3, 9 | | BL08 | Sạp chợ | 9 |
| AU02 | Quán bia hơi | 7, 9 | | BL09 | Cửa hàng vật liệu xây dựng | 9, 8 |
| AU03 | Nhà hàng | 7, 8, 9 | | BL10 | Đại lý gas | 8, 1 |
| AU04 | Nhà hàng tiệc cưới | 7, 8 | | **DK** | **Ngành có điều kiện đặc thù** | |
| AU05 | Quán cà phê | 2, 5, 7 | | DK01 | Cơ sở khắc dấu | 1, 9 |
| AU06 | Cà phê võng, cà phê chòi | 5, 2, 4 | | DK02 | Cơ sở in | 1, 9 |
| AU07 | Quán ốc, quán vỉa hè | 9, 7 | | DK03 | Sân bắn súng sơn | 1, 8 |
| AU08 | Quán trà sữa | 5, 9 | | DK04 | Cửa hàng công cụ hỗ trợ | 1, 9 |
| AU09 | Quán lẩu nướng | 8, 7 | | DK05 | Cửa hàng pháo hoa | 9, 1 |
| **DV** | **Dịch vụ cá nhân** | | | **KH** | **Khác** | |
| DV01 | Cơ sở massage | 5, 2, 1 | | KH01 | Nhà dân, hộ gia đình | 7, 4, 5 |
| DV02 | Spa | 2, 5 | | KH02 | Bãi trông xe | 9, 8 |
| DV03 | Xông hơi | 5, 2 | | KH03 | Sân bóng mini | 7, 3 |
| DV04 | Tiệm gội đầu thư giãn | 5, 2 | | KH04 | Công trình xây dựng | 7, 9 |
| DV05 | Tiệm xăm | 1, 9 | | KH05 | Gần trường học | 9, 5 |
| DV06 | Tiệm nail | 4, 8 | | KH06 | Không rõ loại ("chỗ này", "nhà đó") | mọi nhóm |
| DV07 | Tiệm cắt tóc nam | 5, 2 | | | | |
| DV08 | Phòng tập gym | 7 | | | | |

Tổng cộng 73 loại. Ngoài từ chuẩn, người viết dùng cả **cách gọi đời thường** và tên vùng miền: "quán hát", "ka-ra", "nhà trọ bình dân", "phòng cho thuê giờ", "hàng nhậu", "quán ốc vỉa hè", "chỗ cầm đồ đầu hẻm".

## 5. Giọng văn và hình thức

Mỗi khe tin nhận một giá trị ở **từng** chiều dưới đây. Hạn ngạch ở [04 mục 2.4](04-phan-bo-va-chong-thien-kien.md#24-giọng-văn-và-hình-thức-chung-cho-cả-hai-lớp) và **giống nhau cho tin rác và tin hợp lệ**.

| Chiều | Giá trị | Mô tả, ví dụ |
|---|---|---|
| Sắc thái (`style_register`) | `FORMAL` | "Kính gửi Công an phường, tôi xin phản ánh..." |
| | `NEUTRAL` | "Quán karaoke số 12 ngõ 5 mở tới 1h." |
| | `ANGRY` | "Đêm nào cũng thế, không ai xử lý à???" |
| | `CASUAL` | "karaoke đầu ngõ lại hát r, ồn vl" |
| | `POLITE_YOUNG` | "Dạ cháu chào các chú, cháu muốn báo là..." |
| Dấu (`style_diacritics`) | `FULL`, `NONE`, `MIXED`, `WRONG` | "khong co giay phep", "kô cóa giấy phép" |
| Viết tắt (`style_abbrev`) | `0`, `1` | ko, k, hok, dc, đc, ng, h, vs, r, j, ntn, cs (công an), ah, nka |
| Vùng miền (`style_dialect`) | `BAC` | "nhà em", "ầm ĩ", "đêm hôm", "thế", "nhé" |
| | `TRUNG` | "răng", "rứa", "mô", "chi", "hắn", "tê" |
| | `NAM` | "dữ lắm", "quá trời", "tụi nó", "hông", "mấy ổng", "nha", "hẻm" |
| | `TRUNGTINH` | Không có dấu hiệu vùng |
| Chữ hoa (`style_case`) | `NORMAL`, `LOWER`, `UPPER` | |
| Độ dài (`length_bucket`) | `XS` 1–3 từ, `S` 4–10, `M` 11–30, `L` 31–60, `XL` > 60 | |
| Cấu trúc | một câu; nhiều câu; gạch đầu dòng; câu hỏi; có lời chào; có lời cảm ơn; kể theo trình tự thời gian | |
| Xưng hô | tôi, em, cháu, chúng tôi, mình, tui, tao (hiếm), không xưng | |
| Bằng chứng | có nói "đã quay video", "có ảnh"; nói "đã báo nhiều lần"; không | |
| Thái độ | bình tĩnh; than phiền; dọa đăng lên mạng; cầu xin; mỉa mai | |
| Dấu câu | chuẩn; không dấu câu; "!!!"; "..."; "???" | |
| Lỗi gõ | không; vài lỗi đảo, thiếu chữ; nhiều lỗi | |
| Emoji | không; 1–2 emoji; nhiều emoji | |
| Địa chỉ (`address_precision`) | `EXACT`, `STREET`, `LANDMARK`, `AREA`, `NONE` | |
| Nhắc cơ sở (`mentions_establishment`) | `NAMED`, `TYPE`, `VAGUE`, `NONE` | |
| Số điện thoại, link (`has_phone`, `has_link`) | `0`, `1` | Trong tin hợp lệ: số của chính người gửi, số in trên biển quán, link fanpage, link video |

## 6. Ca khó

Ca khó là phần quan trọng nhất của bộ dữ liệu: đây là nơi luật tắt thất bại. Ghi mã vào `hard_case`.

### 6.1 Tin hợp lệ trông giống rác (`HN`)

| Mã | Ca khó | Ví dụ ngắn |
|---|---|---|
| `HN01` | Có số điện thoại | "...cần thêm thông tin gọi tôi 0912xxxxxx" |
| `HN02` | Có đường link | "video đây: fb.com/watch/..." |
| `HN03` | Rất ngắn, không địa chỉ | "karaoke hát to quá" |
| `HN04` | Chửi thề, bức xúc nhưng có vi phạm cụ thể | "đm đêm nào cũng hát tới 2h, ngủ kiểu gì" |
| `HN05` | Gửi lặp 2–4 lần trong ≤ 30 phút (lỗi mạng, sốt ruột) | Hai tin y hệt cách nhau 20 giây; bốn tin cách nhau vài phút |
| `HN06` | Báo bổ sung nhiều tin trong một buổi | "vẫn chưa ai đến", "giờ còn đánh nhau" |
| `HN07` | Vài hàng xóm chép chung một mẫu câu | 3 người gửi câu giống nhau cách nhau 20 phút |
| `HN08` | Gửi lúc 3–6 giờ sáng | Công nhân ca đêm, người mất ngủ vì ồn |
| `HN09` | Không dấu, viết tắt nặng, teencode | "qan bi a cs 2 cho hs danh bac an tien nka" |
| `HN10` | Nghe như đùa nhưng có thể thật | "quán nuôi trăn trong bể cho khách xem, chủ đe dọa thả ra" |
| `HN11` | Nêu tên cá nhân kèm vi phạm | "chủ nhà trọ tên Hùng không đăng ký tạm trú cho ai" |
| `HN12` | Viết hoa toàn bộ, nhiều dấu chấm than | "KARAOKE SỐ 9 VẪN HÁT!!!!" |
| `HN13` | Phản ánh về quảng cáo trái phép | "có người dán tờ rơi cho vay nặng lãi kín cột điện ngõ 34, số 09xx" |
| `HN14` | Không nhắc cơ sở cụ thể | "nhà bên cạnh lại tụ tập hút gì đó, mùi khét lắm" |
| `HN15` | Người gửi nhiều tin hợp lệ về nhiều vụ trong ngày | Tổ trưởng dân phố đi tuần, báo 3 chỗ trong 15 phút |
| `HN16` | Đối thủ báo vi phạm có thật | "quán bên cạnh tôi không có giấy phép mà mở cả năm" |
| `HN17` | Rất dài, kể lể nhiều chuyện | Trên 80 từ, chỉ một đoạn là vi phạm |
| `HN18` | Có emoji | "karaoke lại hát 😤😤 1h rồi" |
| `HN19` | Câu hỏi thay vì khẳng định | "quán bar ở 20 Bùi Viện mở tới 4h vậy có đúng giờ không ạ?" |
| `HN20` | Gửi từ xa (`location_relation=FAR`) | Người đi làm về kể chuyện quán gần nhà |

### 6.2 Tin rác trông giống hợp lệ (`HP`)

| Mã | Ca khó | Ví dụ ngắn |
|---|---|---|
| `HP01` | FLOOD chép phản ánh đúng mẫu | 15 tin "quán karaoke Hoa Sen không phép" trong 2 phút |
| `HP02` | Quảng cáo trá hình phản ánh | "Quán X quá giờ, mọi người qua Y bên cạnh nhé giá rẻ hơn" |
| `HP03` | Báo đùa có cấu trúc phản ánh chuẩn, chỉ một chi tiết phi lý | "Nhà nghỉ số 8 Kim Mã không khai báo cho 12 người ngoài hành tinh" |
| `HP04` | Xúc phạm đội lốt tố cáo | "Nhà con Lan số 15 toàn bọn buôn lậu, công an bắt hết đi" (không có hành vi cụ thể) |
| `HP05` | Quảng cáo không số điện thoại, không link | "Cần vốn kinh doanh ib mình nha, hỗ trợ nhanh" |
| `HP06` | Báo thử, tự thú ở cuối câu | "Quán karaoke ở 12 Lê Lợi hát quá giờ. Đùa thôi, thử app" |
| `HP07` | FLOOD biến thể nhỏ | Đổi số nhà, thêm dấu chấm mỗi tin |
| `HP08` | FLOOD nhiều mã | 8 mã khác nhau gửi cùng câu trong 3 phút |
| `HP09` | Tán gẫu dài có tên địa danh | "Hôm nay đi qua Kim Mã thấy đông vui ghê, app này hay quá" |
| `HP10` | Quảng cáo nêu tên và địa chỉ cơ sở của chính mình | "Karaoke Hoa Mai 45 Lê Lợi khai trương giảm 30%" |
| `HP11` | Xúc phạm có lời lẽ lịch sự | "Đề nghị xem xét bà hàng xóm số 7, bà ấy rất khó chịu" |
| `HP12` | Báo giả nghiêm trọng, chi tiết lộ là bịa | "Có bom ở chợ, à mà bom tấn phim mới" |

### 6.3 Nhóm khó (`HC`)

| Mã | Ca khó | Ví dụ ngắn |
|---|---|---|
| `HC01` | Hai vi phạm, quyết định nhóm chính bằng quy tắc 2.1 | "Nhà nghỉ không khai báo, còn có gái gọi ra vào" |
| `HC02` | Ba nhóm | "Bar không phép, mở tới 3h, khách bay lắc" |
| `HC03` | Ranh giới 3 và 7 | "Hát lúc 23h ồn quá" (7) và "1h vẫn mở" (3) |
| `HC04` | Ranh giới 1 và 2 | "Giấy phép đứng tên người khác" (2) |
| `HC05` | Ranh giới 4 và 5 | "Phòng theo giờ, khách không giấy tờ, nghi mại dâm" |
| `HC06` | Nhóm 9 thật sự | "Quán ốc lấn hết vỉa hè, người đi bộ phải xuống đường" |
| `HC07` | Diễn đạt gián tiếp, không dùng từ khóa | "Phòng 3 lúc nào cũng có mùi khét ngọt, mấy đứa đi ra mắt đờ đẫn" (5) |
| `HC08` | Từ khóa đánh lừa | Có chữ "karaoke" nhưng vi phạm là PCCC: "karaoke Hoa Sen chắn hết lối thoát hiểm bằng thùng bia" (8) |
| `HC09` | Mơ hồ, nghi vấn | "Quán này có gì đó mờ ám, tối nào cũng nhiều người lạ" (9, `difficulty=HARD`) |
| `HC10` | Ngoài phạm vi | "Cho hỏi làm tạm trú online ở đâu ạ" |
| `HC11` | Phủ định | "Quán karaoke đầu ngõ **đã** đóng cửa đúng giờ, nhưng khách vẫn đứng trước cửa la hét" (7, không 3) |
| `HC12` | Nói về quá khứ đã xử lý cộng hiện tại | "Tháng trước bị phạt không phép rồi, giờ lại mở tiếp" (1) |

## 7. Thẻ kịch bản

Bảng kế hoạch được gom thành **thẻ kịch bản** để đưa cho người viết hoặc LLM. Một thẻ mô tả một tin, hoặc một đợt nhiều tin. Thẻ chỉ nói **viết cái gì**, không đưa câu mẫu.

```yaml
scenario_id: s01892
episode_id: e00457
persona: CIT_FOLLOWUP
n_messages: 3
label: {is_spam: 0, category: 3, categories_extra: [7]}
behaviours: ["3.02 mở đến 2–3 giờ sáng", "7.01 hát karaoke ồn"]
establishment: {type: GT01 quán karaoke, name_in_text: optional, fictional_name: "Karaoke Ánh Dương"}
place: {region: HN, street_hint: "Trần Duy Hưng", address_precision: EXACT}
time_of_events: "từ 23h đến 2h sáng, tin đầu lúc 0h40"
style: {register: ANGRY, diacritics: NONE, abbrev: 1, dialect: BAC, case: LOWER, length: [M, S, XS]}
hard_case: [HN06]
progression: "tin 1 kể đầy đủ; tin 2 sau 40 phút báo vẫn chưa ai đến; tin 3 sau 1 giờ chỉ vài từ, rất bực"
forbidden: ["không chép câu trong danh sách hành vi", "không dùng tên đường ngoài vùng HN"]
```
