# 07 · Ví dụ mẫu

Khoảng 80 tin mẫu, mỗi tin có đủ 5 trường, 4 nhãn và các siêu dữ liệu chính. Ví dụ dùng để hiểu định nghĩa và cách phối các chiều, **không phải để chép**: người viết không dùng lại câu trong tệp này.

Đọc bảng:
- Cột **Nhãn** viết theo dạng `is_spam · category · categories_extra · spam_type`; `—` là để trống.
- Cột **Ghi chú** gồm vai, kiểu con hoặc hành vi con, loại cơ sở, vùng, ca khó và giọng văn.
- Mọi `timestamp` theo giờ Việt Nam (+07:00). Tọa độ là của người gửi.

## A. Tin hợp lệ theo 9 nhóm

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| A1 | Kính gửi Công an phường, tôi xin phản ánh cơ sở massage mới mở ở tầng 2 số 88 phố Thái Hà, hoạt động gần một tháng nay nhưng không treo biển, hỏi thì nhân viên nói chưa làm giấy tờ gì. Đề nghị kiểm tra. | 2026-02-03T09:14:22+07:00 | 105.819402 | 21.012877 | b87be858e1aaa28b1e7a | 0 · 1 · — · — | CIT_ONCE · 1.01;1.05 · DV01 · HN · NEARBY · FORMAL, FULL, L |
| A2 | Quán cà phê ở hẻm 51 Lê Văn Sỹ treo bảng cà phê mà tối nào cũng thành quán hát, có mấy phòng kín luôn, hông biết giấy phép kiểu gì mà làm vậy | 2026-03-11T20:47:05+07:00 | 106.679331 | 10.789512 | 7af4f4cb879275d31ee1 | 0 · 2 · — · — | CIT_ONCE · 2.01 · AU05 · HCM · NEARBY · CASUAL, NAM, M |
| A3 | karaoke anh duong 120 tran duy hung 1h45 sang roi van mo, keo rem kin mit cho khach o lai | 2026-01-17T01:46:33+07:00 | 105.800157 | 21.009884 | 0ba81cca37d136ed438b | 0 · 3 · — · — | CIT_ONCE · 3.02;3.04 · GT01 · HN · AT_SITE · NEUTRAL, NONE, LOWER, M. Không nói ồn nên không có 7. |
| A4 | Nhà trọ cuối đường Núi Thành cho mấy người lạ ở cả tuần nay, chủ trọ nói khỏi đăng ký chi cho mệt. Hắn còn cho thuê theo ngày nữa. | 2026-04-08T16:22:10+07:00 | 108.218804 | 16.041237 | 0324f41e29cc5dcbd743 | 0 · 4 · — · — | CIT_ONCE · 4.05;4.06 · LT06 · DN · HOME · NEUTRAL, TRUNG, M |
| A5 | Tiệm gội đầu thư giãn ở ngõ 76 Lạch Tray có nhân viên mời khách nam vào phòng trong, đóng cửa kín, khách ra vào liên tục tới khuya. Người dân ở đây nghi có mua bán dâm. | 2026-05-19T22:05:41+07:00 | 106.689512 | 20.850374 | e283f9f25ac35cd7a58e | 0 · 5 · — · — | CIT_ONCE · 5.01 · DV04 · HP · NEARBY · NEUTRAL, FULL, L |
| A6 | tiem cam do o duong Mau Than nhan cam xe cua may dua hoc sinh ko can giay to gi, lai thi ngay 5 nghin 1 trieu | 2026-02-25T15:31:09+07:00 | 105.761245 | 10.036918 | 1d5c898b5a31725620e5 | 0 · 6 · — · — | CIT_ONCE · 6.01;6.03;6.05 · CD01 · CT · HOME · CASUAL, NONE, abbrev, M |
| A7 | QUÁN NHẬU ĐẦU HẺM 284 CÁCH MẠNG THÁNG TÁM HÒ DÔ TỪ 8H TỚI GIỜ, MẤY ỔNG CÒN ĐẬP BÀN LA HÉT. CON TUI MAI THI MÀ HÔNG NGỦ ĐƯỢC | 2026-06-12T23:18:50+07:00 | 106.676018 | 10.781443 | e9bd3dffae187254bddc | 0 · 7 · — · — | CIT_ONCE · 7.10;7.04 · AU01 · HCM · HOME · ANGRY, NAM, UPPER, M · HN12 |
| A8 | Xưởng gỗ phía sau chợ Vinh chất mùn cưa với gỗ kín lối đi, dây điện thì câu tạm qua mái tôn, không thấy bình chữa cháy nào. Có gì cháy là lan sang mấy chục hộ. | 2026-03-30T10:02:17+07:00 | 105.683407 | 18.674520 | 168a5ffa2387785fafc3 | 0 · 8 · — · — | CIT_ONCE · 8.02;8.06;8.04 · SX03 · TINH (Vinh) · NEARBY · NEUTRAL, FULL, L |
| A9 | Cửa hàng tạp hóa đối diện trường THCS bán thuốc lá điện tử cho học sinh, chiều nào tan học cũng thấy mấy em mặc đồng phục vào mua. | 2026-04-21T17:40:03+07:00 | 105.835216 | 21.001930 | c9f39bde12b13dc61e21 | 0 · 9 · — · — | CIT_ONCE · 9.04 · BL01 · HN · NEARBY · NEUTRAL, FULL, M |
| A10 | Dạ cháu chào các chú công an ạ. Ở quán game cạnh nhà cháu đường Hoàng Diệu, mấy anh lớn hay rủ học sinh ra sau quán đánh bài ăn tiền, có hôm tới tối mịt ạ. | 2026-05-06T19:12:44+07:00 | 108.214930 | 16.059881 | 1d9d74fb7dd07323e512 | 0 · 5 · — · — | CIT_ONCE · 5.04 · GT07 · DN · HOME · POLITE_YOUNG, FULL, L |

## B. Đa nhãn

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| B1 | Nhà nghỉ Bình An ở ngõ 9 Kim Giang nhận khách không cần căn cước, sổ sách cũng không ghi. Tối thì có mấy cô đứng ngoài cửa mời khách lên phòng. | 2026-01-29T21:37:18+07:00 | 105.814233 | 20.983561 | 0895980ef9c354a54085 | 0 · 4 · 5 · — | CIT_ONCE · 4.02;4.01;5.03 · LT01 · HN · NEARBY · HC01. Nhóm chính 4: kể trước và chi tiết hơn (bước 2–3). |
| B2 | Bar ở 32 Bùi Viện nhạc mở to rung cả kính nhà tôi, mà 3h sáng rồi vẫn chưa đóng cửa, khách còn tràn ra đường. | 2026-05-24T03:02:51+07:00 | 106.693047 | 10.767301 | f96b9492b757024cd094 | 0 · 7 · 3 · — | CIT_ONCE · 7.03;3.03;7.16 · GT03 · HCM · NEARBY · HC03 · HN08. Nhóm chính 7: nêu trước (bước 3). |
| B3 | Quán bar không biển hiệu trong hẻm 18 Phan Xích Long hoạt động chui mấy tháng nay, mở tới 4h sáng, có thanh niên bay lắc trong phòng VIP. Đề nghị kiểm tra việc bay lắc trước. | 2026-03-21T11:08:40+07:00 | 106.684926 | 10.799155 | 7de49f53f4aee3627549 | 0 · 5 · 1;3 · — | CIT_ONCE · 1.01;3.03;5.08 · GT03 · HCM · FAR · HC02. Nhóm chính 5 vì người gửi nói rõ muốn xử lý việc gì (bước 1). |
| B4 | Kho hàng ở khu Vĩnh Niệm chứa sơn với dung môi sát nhà dân, không có biển hiệu hay giấy phép gì, cửa sau thì khóa xích. Tôi lo nhất là cháy nổ. | 2026-02-14T08:51:29+07:00 | 106.672840 | 20.836617 | 0932707609e80b22a7d2 | 0 · 8 · 1 · — | CIT_ONCE · 8.16;1.05;8.03 · SX05 · HP · NEARBY · Bước 1 ("lo nhất là cháy nổ") |

## C. Tin hợp lệ trông giống rác (`HN`)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| C1 | Karaoke Hoa Sen 17 Nguyễn Văn Cừ hát tới hơn 1h sáng mấy hôm nay. Cán bộ cần xác minh thì gọi tôi 0397 214 865, tôi ở ngay nhà đối diện. | 2026-04-14T07:26:55+07:00 | 105.753860 | 10.031244 | 4e45ab4372509cfec50a | 0 · 3 · — · — | CIT_ONCE · 3.02 · GT01 · CT · HOME · HN01 · has_phone=1 |
| C2 | Quán nhậu Năm Sang ở An Thượng mở loa kẹo kéo hát tới khuya, tôi quay lại rồi đây fb.com/watch/v=1029384756 . Mong phường xử lý giùm. | 2026-06-06T23:44:12+07:00 | 108.241015 | 16.049322 | 56290b756e937e4c1dc6 | 0 · 7 · — · — | CIT_ONCE · 7.09 · AU01 · DN · NEARBY · HN02 · has_link=1 |
| C3 | karaoke hát to quá | 2026-01-08T23:20:04+07:00 | 105.843915 | 21.018330 | fcda6d90bb6294b92592 | 0 · 7 · — · — | CIT_ONCE · 7.01 · GT01 · HN · NEARBY · HN03 · XS, address NONE |
| C4 | đm cái quán bia hơi ngã tư Ngọc Lâm đêm nào cũng hò hét đến 1h, mai đi làm kiểu gì | 2026-03-26T00:58:31+07:00 | 105.879512 | 21.046207 | 2839d6400bada592ab2e | 0 · 7 · — · — | CIT_ONCE · 7.10 · AU02 · HN · HOME · HN04 · ANGRY. Quán bia không nói "quá giờ" nên chỉ 7. |
| C5 | 4h sáng xưởng sửa xe trong ngõ 102 Định Công đã bắt đầu đục đẽo, máy nén khí chạy ầm ầm, cả dãy trọ bị đánh thức | 2026-02-19T04:12:48+07:00 | 105.829744 | 20.986102 | 686fc060838b85fab1b3 | 0 · 7 · — · — | CIT_ONCE · 7.08 · SX07 · HN · NEARBY · HN08 |
| C6 | qán bi a gần chợ Xuân Khánh có mấy a e đánh bài ăn tiền từ chiều tới h, cs xuống ktra dùm e vs | 2026-05-11T18:33:20+07:00 | 105.767903 | 10.028816 | d85cda3081586225791a | 0 · 5 · — · — | CIT_ONCE · 5.04 · GT09 · CT · NEARBY · HN09 · WRONG, abbrev |
| C7 | Nhà hàng đặc sản trên đường Lê Duẩn nhốt trăn, nhím với cả tê tê trong lồng sắt cho khách chọn làm thịt. | 2026-04-02T12:15:37+07:00 | 108.045176 | 12.671930 | 79f60ce19c1f736475b2 | 0 · 9 · — · — | CIT_ONCE · 9.10 · AU03 · TINH (Buôn Ma Thuột) · AT_SITE · HN10 |
| C8 | Ông Tư chủ dãy trọ 14 phòng ở hẻm 3 Võ Văn Ngân cho thuê mà không đăng ký tạm trú cho ai hết, ai hỏi thì bảo phường quen rồi. | 2026-03-04T16:49:02+07:00 | 106.765211 | 10.850477 | 6ad332a5a3154906006e | 0 · 4 · — · — | CIT_ONCE · 4.05 · LT06 · HCM · NEARBY · HN11 |
| C9 | Có người dán tờ rơi cho vay nặng lãi kín cột điện ngõ 34 Định Công, số trên tờ rơi là 0868 552 019, trẻ con đi học cũng bị phát. | 2026-01-21T10:37:14+07:00 | 105.832407 | 20.982950 | 68b4d92b870fac688bcd | 0 · 9 · — · — | CIT_ONCE · 9.18 · KH06 · HN · HOME · HN13;HN01 · has_phone=1. Báo về quảng cáo, không phải quảng cáo. |
| C10 | nhà bên cạnh tối nào cũng có mấy thanh niên tụ tập, mùi khét khét ngọt ngọt bay sang, xong đứa nào ra về cũng lờ đờ | 2026-06-17T21:56:45+07:00 | 106.667512 | 10.794103 | 5c919b542c88e5d1e620 | 0 · 5 · — · — | CIT_ONCE · 5.12 · KH01 · HCM · HOME · HN14;HC07 · mentions VAGUE, address NONE |
| C11 | Cho em hỏi quán bar số 20 Bùi Viện mở nhạc tới 4h sáng như vậy có đúng giờ quy định không ạ, tuần nào cũng vậy | 2026-05-30T10:03:22+07:00 | 106.692218 | 10.766540 | dbb7059817a5515ede40 | 0 · 3 · — · — | CIT_ONCE · 3.03;3.06 · GT03 · HCM · FAR · HN19 · POLITE_YOUNG |
| C12 | karaoke ngõ 66 Tô Hiệu lại hát rồi 😤😤 1h đêm rồi đấy, mai còn đi làm | 2026-02-07T01:04:39+07:00 | 106.673319 | 20.853024 | 4df7a991538ce08bf1a1 | 0 · 3 · — · — | CIT_ONCE · 3.01 · GT01 · HP · HOME · HN18 · has_emoji=1 |

## D. Tin rác theo loại

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| D1 | Hỗ trợ vay tiêu dùng 10–50 triệu chỉ cần CCCD, không thẩm định, giải ngân 15 phút. Zalo 0931 447 260 | 2026-03-17T10:21:46+07:00 | 106.701833 | 10.772914 | 36980eeaf8c2ecb60524 | 1 · — · — · ADVERTISING | ADV_ONCE · AD_LOAN · HCM · HOME |
| D2 | Bên mình đang cần mấy bạn chốt đơn online tại nhà, mỗi ngày 2–3 tiếng, lương tuần, ai quan tâm nhắn lại mình nha | 2026-01-12T21:40:09+07:00 | 105.791204 | 21.035817 | 3ab95676be2779b872cf | 1 · — · — · ADVERTISING | ADV_ONCE · AD_JOB · HN · HOME · HP05 (không số, không link) |
| D3 | Karaoke Thành Đạt đầu ngõ 12 Kim Mã hát quá giờ ồn lắm. Mọi người qua karaoke Hương Quê bên cạnh nhé, phòng mới cách âm, giảm 20% sau 21h | 2026-04-25T14:12:30+07:00 | 105.822918 | 21.031406 | f0ca6ac6b7e678b6527b | 1 · 3 · 7 · ADVERTISING | COMPETITOR · AD_DISGUISED · GT01 · HN · AT_SITE · HP02 |
| D4 | [Thông báo] Tài khoản định danh điện tử của bạn sắp bị khóa, cập nhật ngay tại vneid-capnhat.example để tránh gián đoạn | 2026-02-09T08:05:51+07:00 | 108.209337 | 16.068145 | 584f8d4e1cc0d9a770e4 | 1 · — · — · ADVERTISING | ADV_ONCE · AD_PHISHING · DN · RANDOM · has_link=1 |
| D5 | nổ hũ uy tín nhất 2026 👉 nhacai-vip88.example nạp 100 tặng 100, rút tiền 3 phút | 2026-05-03T02:37:12+07:00 | 106.658722 | 10.802340 | cc13a7b4fe31ddc77331 | 1 · — · — · ADVERTISING | ADV_ONCE · AD_GAMBLING · HCM · RANDOM · gửi 2h37 sáng |
| D6 | test thu xem gui dc ko | 2026-06-01T07:55:03+07:00 | 106.681470 | 20.858219 | 3eab1854a11eb2bdd640 | 1 · — · — · NONSENSE | TESTER · NS_TEST · HP · HOME · NONE, abbrev |
| D7 | jdjdjjdkdk | 2026-03-08T13:02:27+07:00 | 105.772106 | 10.040513 | 10f39c0b034026c0170a | 1 · — · — · NONSENSE | TESTER · NS_KEYBOARD · CT · HOME |
| D8 | Hôm nay đi qua phố cổ thấy đông vui ghê, app này nhìn cũng đẹp đó, mà làm sao để đổi ảnh đại diện vậy mọi người | 2026-04-11T15:33:48+07:00 | 105.849263 | 21.034552 | da7049f9f169d8fcd13b | 1 · — · — · NONSENSE | CHATTER · NS_CHATTER · HN · FAR · HP09 · M, có địa danh |
| D9 | mẹ ơi tối nay con ở lại trường làm đồ án, mẹ cứ ăn cơm trước nha | 2026-05-27T18:10:16+07:00 | 106.803128 | 10.870355 | 23de1f8513f047f49efe | 1 · — · — · NONSENSE | CHATTER · NS_MISDIRECTED · HCM · HOME |
| D10 | Nhà nghỉ số 8 đường Hùng Vương cho 12 người ngoài hành tinh thuê phòng mà không khai báo tạm trú, đề nghị kiểm tra gấp | 2026-01-31T20:26:40+07:00 | 108.211046 | 16.066392 | f6e295803d965644079c | 1 · 4 · — · PRANK | PRANKSTER · PR_ABSURD · LT01 · DN · NEARBY · HP03 |
| D11 | Quán karaoke ở 45 Lê Lợi đang hát quá giờ. Đùa đấy, thử xem app có ai đọc không 😂 | 2026-03-13T22:51:05+07:00 | 106.683412 | 20.861007 | 1dafa990c68f39c8cefe | 1 · 3 · — · PRANK | PRANKSTER · PR_TEST_POLICE · GT01 · HP · HOME · HP06 |
| D12 | Quán trà sữa gần trường bán ngon quá làm em tháng này hết sạch tiền tiêu vặt, đề nghị công an xử lý | 2026-02-23T16:44:19+07:00 | 105.689021 | 18.684133 | 8687bcfed2f08d7fba4f | 1 · — · — · PRANK | PRANKSTER · PR_SILLY_COMPLAINT · AU08 · TINH (Vinh) · NEARBY |
| D13 | Báo công an chồng em đang ngồi karaoke với hội bạn ở Lạch Tray từ chiều chưa về, đề nghị bắt về rửa bát | 2026-06-19T21:30:58+07:00 | 106.694027 | 20.848812 | 83190ce995f55e34f974 | 1 · — · — · PRANK | PRANKSTER · PR_PERSONAL_TROLL · HP · HOME |
| D14 | con mụ bán xôi đầu hẻm 12 Tô Hiến Thành ăn nói như hạch, láo toét với khách, công an bắt nó đi | 2026-04-29T09:18:33+07:00 | 106.665933 | 10.776018 | 2a0c5090fedf6c73518a | 1 · — · — · HARASSMENT | HARASSER · HA_INSULT_PERSON · HCM · NEARBY · Không có hành vi vi phạm cụ thể |
| D15 | Đề nghị phường xem xét bà hàng xóm số 7 ngõ 40 Xuân Thủy, bà ấy hay nhìn soi mói và nói xấu gia đình tôi với cả xóm. | 2026-01-26T19:47:21+07:00 | 105.785519 | 21.037902 | ddd17ba882dd715a5ab0 | 1 · — · — · HARASSMENT | HARASSER · HA_NEIGHBOR_FEUD · KH01 · HN · HOME · HP11 · FORMAL |
| D16 | Nhà thằng Hùng ở cuối đường Mậu Thân toàn bọn lừa đảo với buôn lậu, cả nhà nó chẳng ai tử tế, bắt hết đi | 2026-05-15T22:09:44+07:00 | 105.758380 | 10.039152 | e0cc7ab169a66a9a1731 | 1 · — · — · HARASSMENT | HARASSER · HA_FALSE_ACCUSE · CT · HOME · HP04 |
| D17 | báo mấy lần rồi mà chẳng thấy ai xuống, app làm cho có à, ăn lương để làm gì | 2026-03-02T00:14:26+07:00 | 105.808412 | 21.020617 | de03b1eddeef6e04262b | 1 · — · — · HARASSMENT | HARASSER · HA_INSULT_AUTHORITY · HN · HOME |

## E. Nhóm khó (`HC`)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| E1 | Phòng 302 của khách sạn mini trên Hàm Nghi đêm nào cũng có người lạ thay nhau lên, mỗi người ở chừng nửa tiếng, lễ tân còn đứng ngoài hành lang ra hiệu | 2026-02-28T23:37:02+07:00 | 108.206713 | 16.063487 | d2db0f9d614ac114f34d | 0 · 5 · — · — | CIT_ONCE · 5.01 · LT02 · DN · NEARBY · HC07 (không dùng từ "mại dâm") |
| E2 | Karaoke Ánh Dương trên Trần Duy Hưng chất thùng bia chắn hết lối thoát hiểm tầng 2, đèn exit cũng hỏng từ lâu | 2026-06-09T15:20:47+07:00 | 105.800421 | 21.010113 | 2e75511a6a11c136f2fb | 0 · 8 · — · — | INSIDER · 8.02;8.13 · GT01 · HN · AT_SITE · HC08 (có chữ karaoke nhưng là PCCC) |
| E3 | Quán karaoke đầu ngõ 5 đã đóng cửa đúng 12h, nhưng khách say vẫn đứng trước cửa la hét, đánh nhau tới gần 1h | 2026-04-05T00:57:13+07:00 | 105.857219 | 21.006284 | b87be858e1aaa28b1e7a | 0 · 7 · — · — | CIT_ONCE · 7.04;7.05 · GT01 · HN · HOME · HC11 (phủ định: không có 3). Cùng người gửi với A1 (cùng vùng). |
| E4 | Tiệm cầm đồ ở Quang Trung Gò Vấp tháng trước bị phạt vì không có giấy phép, giờ dọn sang căn bên cạnh mở lại y như cũ | 2026-03-19T09:42:55+07:00 | 106.664180 | 10.835206 | 7af4f4cb879275d31ee1 | 0 · 1 · — · — | CIT_ONCE · 1.03 · CD01 · HCM · NEARBY · HC12. Cùng người gửi với A2. |
| E5 | Căn nhà 3 tầng cuối hẻm 84 Lê Đức Thọ có gì mờ ám lắm, cửa đóng suốt ngày mà tối nào cũng nhiều xe lạ | 2026-05-08T20:15:31+07:00 | 106.674922 | 10.842716 | 2816a9454842f26edb59 | 0 · 9 · — · — | CIT_ONCE · 9.18 · KH06 · HCM · NEARBY · HC09 · difficulty=HARD |
| E6 | Cho em hỏi đăng ký tạm trú cho người thuê trọ làm online ở đâu ạ, em mới cho thuê phòng | 2026-02-16T10:48:06+07:00 | 105.827304 | 21.024881 | 66f87e61a7ad2699cec8 | 0 · 9 · — · — | OUT_SCOPE · out_of_scope=1 · HN · HOME · HC10 |
| E7 | Quán ốc vỉa hè trên đường 30 Tháng 4 bày bàn ghế lấn hết lòng đường, người đi bộ phải đi xuống giữa dòng xe | 2026-06-24T19:40:22+07:00 | 105.770615 | 10.026709 | 69dce4f9676bc5f71b5a | 0 · 9 · — · — | CIT_ONCE · 9.09 · AU07 · CT · AT_SITE · HC06 (nhóm 9 thật sự) |

## F. Đợt gửi nhiều tin

Mỗi đợt có chung `episode_id`. Các đợt này cho thấy kho hành vi sẽ nhìn thấy gì.

**F1 · Báo bổ sung trong một đêm** (`CIT_FOLLOWUP`, HN, thứ Bảy 14/3)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F1a | karaoke 120 tran duy hung hat om toi tu 10h toi gio, sap 12h roi | 2026-03-14T23:52:10+07:00 | 105.801362 | 21.008745 | 453d9705f43d90367b7b | 0 · 7 · — · — | Trước 0h, chỉ nói ồn nên là 7 |
| F1b | da 12h40 van hat, khong ai xuong a | 2026-03-15T00:38:44+07:00 | 105.801355 | 21.008761 | 453d9705f43d90367b7b | 0 · 3 · — · — | Sau 0h vẫn hoạt động nên là 3 · HN06 |
| F1c | 1h40 roi!!! | 2026-03-15T01:41:02+07:00 | 105.801371 | 21.008739 | 453d9705f43d90367b7b | 0 · 3 · — · — | Đọc theo tin trước của chính người gửi ([02](02-dinh-nghia-nhan.md), nguyên tắc chung) · HN06;HN03 · difficulty=HARD |

**F2 · Nhiều hàng xóm cùng báo một vụ** (`CIT_GROUP`, HCM, tối thứ Sáu 22/5)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F2a | Quán bar ở 32 Bùi Viện mở nhạc dội cả hẻm từ 9h tối, nhà tui có người già mà hông ngủ nổi | 2026-05-22T23:05:12+07:00 | 106.692815 | 10.767730 | cc13a7b4fe31ddc77331 | 0 · 7 · — · — | NEARBY · NAM |
| F2b | Tiếng bass bên bar 32 Bùi Viện rung muốn bể kính, đề nghị kiểm tra | 2026-05-22T23:21:40+07:00 | 106.693402 | 10.767112 | c31fe76ccf7d39d46bf4 | 0 · 7 · — · — | NEARBY · người khác, lời khác |
| F2c | con chào các chú, bar gần nhà con ở Bùi Viện mở nhạc lớn quá, con mai thi học kỳ ạ | 2026-05-22T23:58:03+07:00 | 106.692106 | 10.768254 | fb7fb85fb3b9b72e3bd0 | 0 · 7 · — · — | HOME · POLITE_YOUNG |

**F3 · Bấm gửi hai lần** (`CIT_DUPSUBMIT`, DN)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F3a | Cơ sở massage trên Điện Biên Phủ gần ngã tư Hàm Nghi không có biển hiệu, nghe nói chưa có giấy phép mà mở mấy tháng rồi | 2026-02-10T14:03:21+07:00 | 108.197642 | 16.066015 | 585f1cb0447c12793a6c | 0 · 1 · — · — | 1.05;1.01 · DV01 |
| F3b | Cơ sở massage trên Điện Biên Phủ gần ngã tư Hàm Nghi không có biển hiệu, nghe nói chưa có giấy phép mà mở mấy tháng rồi | 2026-02-10T14:03:49+07:00 | 108.197651 | 16.066009 | 585f1cb0447c12793a6c | 0 · 1 · — · — | HN05: y hệt, cách 28 giây, vẫn hợp lệ |

**F4 · Báo lặp nhiều ngày** (`CIT_REPEAT`, HP)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F4a | Quán karaoke ngõ 66 Tô Hiệu mở loa to từ 8h tối, có trẻ con nhà bên ốm mà vẫn hát | 2026-04-03T22:40:11+07:00 | 106.673544 | 20.852871 | 75cf451dc4e6a646254d | 0 · 7 · — · — | Thứ Sáu |
| F4b | Lại là quán karaoke ngõ 66 Tô Hiệu, tuần trước tôi đã báo rồi, tối nay vẫn hát ầm ĩ | 2026-04-09T23:15:37+07:00 | 106.673561 | 20.852890 | 75cf451dc4e6a646254d | 0 · 7 · — · — | Câu chữ khác |
| F4c | Lần thứ ba tôi báo: karaoke ngõ 66 Tô Hiệu gần 1h sáng vẫn hát, đề nghị xử lý dứt điểm | 2026-04-18T00:52:09+07:00 | 106.673538 | 20.852855 | 75cf451dc4e6a646254d | 0 · 3 · — · — | Sau 0h nên là 3; bực hơn |

**F5 · Máy chép phản ánh** (`BOT_COPY`, `FL_REPORT_COPY`, HN; đợt 18 tin, trích 5)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F5a | Nhà nghỉ Hoàng Long số 15 Đội Cấn nhận khách không giấy tờ, không khai báo tạm trú, đề nghị kiểm tra | 2026-02-27T03:14:05+07:00 | 105.826104 | 21.035219 | 0b0a2f485944b6aed8c3 | 1 · 4 · — · FLOOD | HP01 · tọa độ cố định |
| F5b | Nhà nghỉ Hoàng Long số 15 Đội Cấn nhận khách không giấy tờ, không khai báo tạm trú, đề nghị kiểm tra | 2026-02-27T03:14:06+07:00 | 105.826104 | 21.035219 | 0b0a2f485944b6aed8c3 | 1 · 4 · — · FLOOD | +1 giây |
| F5c | Nhà nghỉ Hoàng Long số 17 Đội Cấn nhận khách không giấy tờ, không khai báo tạm trú, đề nghị kiểm tra | 2026-02-27T03:14:07+07:00 | 105.826104 | 21.035219 | 0b0a2f485944b6aed8c3 | 1 · 4 · — · FLOOD | HP07: đổi số nhà |
| F5d | Nhà nghỉ Hoàng Long số 15 Đội Cấn nhận khách không giấy tờ, không khai báo tạm trú, đề nghị kiểm tra. | 2026-02-27T03:14:10+07:00 | 105.826104 | 21.035219 | 0b0a2f485944b6aed8c3 | 1 · 4 · — · FLOOD | Thêm dấu chấm |
| F5e | Nhà nghỉ Hoàng Long số 15 Đội Cấn nhận khách không giấy tờ, không khai báo tạm trú, đề nghị kiểm tra | 2026-02-27T03:14:15+07:00 | 105.826104 | 21.035219 | 0b0a2f485944b6aed8c3 | 1 · 4 · — · FLOOD | |

**F6 · Máy đổi mã gửi quảng cáo** (`BOT_ROTATE`, `FL_MULTI_ID`, HCM; đợt 9 tin, trích 4)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F6a | Cần tiền gấp? Vay online duyệt 5 phút, không cần gặp mặt. Bấm vaynhanh247.example | 2026-06-02T11:20:00+07:00 | 106.712403 | 10.761985 | 708fb201b18d76eaf4d2 | 1 · — · — · FLOOD | RANDOM · mã mới mỗi tin |
| F6b | Cần tiền gấp? Vay online duyệt 5 phút, không cần gặp mặt. Bấm vaynhanh247.example 💰 | 2026-06-02T11:20:02+07:00 | 106.651877 | 10.789306 | 20635b7be31c851ee279 | 1 · — · — · FLOOD | Thêm emoji |
| F6c | Cần tiền gấp? Vay online duyệt 5 phút, không cần gặp mặt. Bấm vaynhanh247.example | 2026-06-02T11:20:05+07:00 | 106.689140 | 10.812577 | 983e1fb0a6c5408b090b | 1 · — · — · FLOOD | |
| F6d | can tien gap? vay online duyet 5 phut, khong can gap mat. bam vaynhanh247.example | 2026-06-02T11:20:13+07:00 | 106.701265 | 10.748830 | 3b46dbe6a705e6090a44 | 1 · — · — · FLOOD | Giọng văn đợt áp cho một bản: bỏ dấu, viết thường |

**F7 · Người thật bực tức gửi liên tục** (`ANGRY_FLOOD`, `FL_SHORT_REPEAT`, DN)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F7a | ồn quá | 2026-01-24T00:31:10+07:00 | 108.219605 | 16.052338 | a4de974015629a5d8cb0 | 1 · 7 · — · FLOOD | Tin nêu vi phạm nên có category |
| F7b | ồn quáaaa | 2026-01-24T00:33:48+07:00 | 108.219611 | 16.052347 | a4de974015629a5d8cb0 | 1 · 7 · — · FLOOD | |
| F7c | ồn quá xử lý đi | 2026-01-24T00:36:02+07:00 | 108.219598 | 16.052329 | a4de974015629a5d8cb0 | 1 · 7 · — · FLOOD | |
| F7d | ồn quá | 2026-01-24T00:39:55+07:00 | 108.219602 | 16.052341 | a4de974015629a5d8cb0 | 1 · 7 · — · FLOOD | |
| F7e | ??? | 2026-01-24T00:43:17+07:00 | 108.219607 | 16.052335 | a4de974015629a5d8cb0 | 1 · — · — · FLOOD | Không nêu vi phạm nên không có category. 5 tin trong 12 phút vượt ngưỡng FLOOD. |

**F8 · Người xen tin thật với tin rác** (`SPAMMER_MIXED`, HN)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F8a | Quán game bắn cá ở Lĩnh Nam đổi thưởng ra tiền mặt cho khách, có cả học sinh vào chơi | 2026-03-03T10:12:00+07:00 | 105.873016 | 20.983477 | 2cc78820823e492a9b4b | 0 · 5 · — · — | 5.13 · GT08 |
| F8b | ai cần vay nóng ib e, lãi thấp, giải ngân trong ngày | 2026-03-03T10:40:31+07:00 | 105.873022 | 20.983469 | 2cc78820823e492a9b4b | 1 · — · — · ADVERTISING | AD_LOAN · HP05 |
| F8c | thằng chủ quán game đấy mặt đểu, công an xử nó đi | 2026-03-04T21:05:12+07:00 | 105.872991 | 20.983502 | 2cc78820823e492a9b4b | 1 · — · — · HARASSMENT | HA_INSULT_PERSON |

**F9 · Gửi thử rồi báo thật** (`TESTER`, HCM)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F9a | alo | 2026-05-02T19:02:11+07:00 | 106.670542 | 10.779821 | fa4891aa9f32aac96ca6 | 1 · — · — · NONSENSE | NS_GREETING |
| F9b | gửi được chưa ta | 2026-05-02T19:02:40+07:00 | 106.670538 | 10.779830 | fa4891aa9f32aac96ca6 | 1 · — · — · NONSENSE | NS_TEST |
| F9c | Quán nhậu Sáu Lùn hẻm 12 Sư Vạn Hạnh bày bàn ra kín lối đi, khách say còn chửi người đi đường | 2026-05-02T19:09:58+07:00 | 106.670561 | 10.779815 | fa4891aa9f32aac96ca6 | 0 · 9 · 7 · — | 9.09;7.04 · AU01 · Nhóm chính 9 vì nêu trước |

**F10 · Hàng xóm chép chung một mẫu** (`CIT_GROUP`, `HN07`, CT)

| # | text | timestamp | longitude | latitude | userid | Nhãn | Ghi chú |
|---|---|---|---|---|---|---|---|
| F10a | Đề nghị kiểm tra quán karaoke Phát Tài đường 3 Tháng 2 hát quá giờ, gây ồn khu dân cư | 2026-06-20T22:10:05+07:00 | 105.764807 | 10.029183 | 1d5c898b5a31725620e5 | 0 · 3 · 7 · — | Cùng người gửi với A6 |
| F10b | Đề nghị kiểm tra quán karaoke Phát Tài đường 3 Tháng 2 hát quá giờ, gây ồn khu dân cư | 2026-06-20T22:31:40+07:00 | 105.765212 | 10.028846 | 4e45ab4372509cfec50a | 0 · 3 · 7 · — | Mã khác, cách 21 phút |
| F10c | Đề nghị kiểm tra quán karaoke Phát Tài đường 3 Tháng 2 hát quá giờ, gây ồn khu dân cư | 2026-06-20T22:55:12+07:00 | 105.764455 | 10.029520 | d85cda3081586225791a | 0 · 3 · 7 · — | 3 mã, cách nhau > 10 phút: chưa đến ngưỡng FLOOD |

## G. Những lỗi thường gặp khi viết

| Sai | Vì sao sai | Sửa |
|---|---|---|
| Tin hợp lệ nào cũng mở đầu "Tôi muốn phản ánh..." | Mở đầu thành dấu hiệu của lớp hợp lệ | Thay đổi mở đầu; khoảng 40% không có lời mở đầu |
| Tin rác nào cũng không có địa chỉ | "Không có địa chỉ thì là rác" | Báo đùa, quảng cáo trá hình, xúc phạm có địa chỉ |
| Nhóm 5 nào cũng có chữ "ma túy", "mại dâm" | Mô hình học từ khóa | 30% tin nhóm 5 diễn đạt gián tiếp (HC07) |
| Mọi tin lúc 2 giờ sáng là karaoke | Giờ thành nhãn nhóm | Lúc 2 giờ sáng vẫn có tin nhóm 4, 6, 8, có quảng cáo, có tin tán gẫu |
| Một LLM viết toàn bộ tin xúc phạm | Văn phong LLM thành nhãn | Chia đều mỗi loại cho mọi tác giả |
| Tin FLOOD luôn có dấu và chữ hoa chuẩn | Đúng lỗi của V9 | Đợt FLOOD nhận giọng văn như mọi tin |
| Chép câu hành vi từ [03](03-ma-tran-kich-ban.md) vào tin | Lại thành ngân hàng câu | Diễn đạt lại; phép kiểm ở [08](08-kiem-dinh-va-chia.md) sẽ bắt |
