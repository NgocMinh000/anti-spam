# V3 · Phân loại tin báo tiếng Việt

[100.000 lượt CSV](../artifacts/v3/reports_v3.csv) · [Thống kê](../artifacts/v3/dataset.json) · [Notebook nguồn](../AntiSpam_V3_100k_XLMR_T4.ipynb) · [Notebook chạy trên Colab](https://colab.research.google.com/drive/12O_wq_csdB0BPY2hwzlhpFPpCRRezMb3)

Dữ liệu hoàn toàn mô phỏng. Tọa độ ngẫu nhiên quanh các vùng địa lý, mã người và tình huống không chỉ người hay sự kiện có thật. Không dùng làm hồ sơ vụ việc, xác minh vi phạm hoặc đánh giá cá nhân. Nhãn phản ánh kịch bản do chương trình tạo. Cần đối chiếu quy định gán nhãn nội bộ trước khi sử dụng.

## Cách đọc

CSV UTF-8 có tiêu đề. Mỗi dòng là một lượt gửi, đã sắp xếp theo thời gian. Khi đọc bằng bảng tính, đặt cột text, userid và family_id về kiểu văn bản để giữ các chuỗi số và số 0 đầu. Các cột được chia thành ba nhóm.

| Cột | Nghĩa | Dùng khi chấm |
|---|---|---|
| text | Văn bản viết thường, chuẩn Unicode NFC và gộp khoảng trắng | Có |
| timestamp | Unix giây, thời điểm gửi, dùng để truy vấn quá khứ | Có |
| longitude, latitude | Vị trí máy gửi. Trống cả hai khi thiếu GPS | Có |
| userid | 20 ký tự hex từ mã mô phỏng cố định. Chỉ dùng để tra cứu lịch sử | Có |
| domain | Lĩnh vực 1–7 dùng cho thống kê theo miền | Không |
| content, behavior, urgency | Ba nhãn đích tách riêng | Không |
| label | Nhãn nhị phân tổng hợp cho đối chứng và đánh giá | Không |
| event_id | Mã nhóm gửi mô phỏng, gồm cả chiến dịch và lượt đơn | Không |
| family_id | Mã câu nguồn trước biến đổi hoặc nhóm nhiễu của phân vùng | Không |
| split | train, calibration, validation hoặc test | Không |

## Lĩnh vực

| Mã | Phạm vi | Lượt | Nhãn tổng hợp 0 | Nhãn tổng hợp 1 |
|---:|---|---:|---:|---:|
| 1 | Gây rối trật tự công cộng | 12.449 | 10.068 | 2.381 |
| 2 | Nghi vi phạm điều kiện an ninh trật tự của cơ sở | 9.426 | 7.809 | 1.617 |
| 3 | Tệ nạn xã hội, gồm ma túy, mại dâm và cờ bạc | 11.918 | 9.762 | 2.156 |
| 4 | Nghi chứa chấp tội phạm, người bị truy nã | 7.054 | 5.700 | 1.354 |
| 5 | Phản ánh liên quan vũ khí, vật liệu nổ và công cụ hỗ trợ | 6.930 | 5.601 | 1.329 |
| 6 | Lừa đảo, ép giá du khách | 10.931 | 8.708 | 2.223 |
| 7 | Khác hoặc ngoài phạm vi | 41.292 | 15.960 | 25.332 |
| Tổng | | 100.000 | 63.608 | 36.392 |

Lĩnh vực 7 tập hợp tin báo ngoài sáu lĩnh vực, phản ánh tin rác và toàn bộ văn bản không phải REPORT. Vì vậy 7 không đồng nghĩa spam. Các lượt mang nhãn 1 trong sáu lĩnh vực đầu là báo cáo bị phát tán theo kịch bản ABUSE. Đây là thiên lệch của bộ sinh. Không đưa domain vào bộ phân loại. Khi so sánh theo miền, cần xem riêng hành vi và nội dung.

## Ba bộ nhãn

**Nội dung** mô tả mục đích của văn bản. Người dân trình báo một vụ lừa đảo được gán REPORT, tin mời chào lừa đảo được gán SCAM.

| Mã | Diễn giải | Lượt |
|---|---|---:|
| REPORT | Có thông tin sự việc hoặc phản ánh cần tiếp nhận, kể cả ngoài phạm vi | 70.782 |
| ADVERTISEMENT | Quảng cáo, rao vặt | 5.198 |
| SCAM | Nội dung giả mạo hoặc hứa hẹn phi lý | 3.980 |
| TEST | Thử ứng dụng hoặc bấm nhầm | 4.508 |
| GIBBERISH | Chuỗi ký tự hoặc số vô nghĩa | 3.487 |
| INSUFFICIENT_INFO | Có ý định liên hệ nhưng thiếu thông tin | 5.301 |
| OTHER | Hỏi thủ tục, sinh hoạt và các nội dung còn lại | 6.744 |

**Hành vi** được gán theo kịch bản của từng sự việc. Lượt đầu của báo lại, bổ sung và nhiều người báo là NORMAL. Kịch bản lạm dụng gán ABUSE cho cả lượt đầu. Đây là chủ ý mô phỏng mà mô hình ở thời điểm tiếp nhận có thể chưa quan sát được.

| Mã | Diễn giải | Lượt |
|---|---|---:|
| NORMAL | Gửi thông thường | 46.472 |
| LEGITIMATE_RETRY | Cùng người báo lại chính đáng | 10.731 |
| UPDATE | Gửi thêm thông tin | 4.986 |
| DUPLICATE | Nhiều người cùng phản ánh một sự việc | 8.524 |
| ABUSE | Chiến dịch phát tán lạm dụng | 27.728 |
| UNKNOWN | Lượt đơn được đánh dấu chưa thể kết luận | 1.559 |

**Mức khẩn** mô tả tình huống được kể. Nội dung khẩn có thể đồng thời thuộc chiến dịch ABUSE. Không được dùng xác suất spam làm bằng chứng sự việc là giả.

| Mã | Diễn giải | Lượt |
|---|---|---:|
| NORMAL | Thông thường, đã kết thúc hoặc không có tình huống khẩn | 50.807 |
| URGENT | Cần kiểm tra sớm | 21.465 |
| CRITICAL | Kịch bản có nguy cơ tức thì đối với con người | 10.147 |
| UNKNOWN | Chưa rõ mức nghiêm trọng hoặc thời điểm | 17.581 |

Nhãn so sánh chung `label=1` nếu content thuộc ADVERTISEMENT, SCAM, TEST, GIBBERISH hoặc behavior là ABUSE. Các trường hợp khác có `label=0`. Quy ước này giữ cách đánh giá nhị phân V2, trong đó tin thử cũng được tính là dương tính. Dòng 0 có thể cần hỏi bổ sung hoặc chuyển cơ quan khác. Không gán spam chỉ từ nhãn khẩn, lĩnh vực, số lần lặp hay thiếu GPS.

## Thiết kế và giới hạn

- [Kho A](bank_a.tsv), [kho B](bank_b.tsv), [kho 5](bank_5.tsv) có 350 câu báo gốc, 50 câu mỗi lĩnh vực. [Kho bổ sung](aux.tsv) có 205 câu. Tổng 555 câu nguồn được viết để mô phỏng. Còn 4 mã nhóm nhiễu dành cho 4 phân vùng. 54.793 văn bản phân biệt đến từ biến thể câu, viết tắt, bỏ dấu, vị trí, phần dẫn, trích dẫn, chi tiết bổ sung và chuỗi ngẫu nhiên. Đây không phải 54.793 tình huống do con người độc lập soạn.
- [Bộ sinh](generate.py) dùng seed 37019 và chia kho gốc với seed 913. Các đoạn thời gian không giao nhau. Kiểm tra không trùng chuỗi chính xác, mã câu nguồn hoặc sự việc giữa 4 phần. Quy tắc sinh câu, tiền tố, đuôi câu, cách thêm nhiễu và kiểu hành vi vẫn dùng chung. Tài khoản có thể quay lại. Bốn mốc học bên trong train có thể cùng mẫu câu.
- Dữ liệu có 52.652 sự việc hoặc nhóm gửi, 26.631 userid, 18.091 lượt không có GPS, gồm 1.978 lượt báo lại hợp lệ thiếu GPS. Không phát hiện cùng một chuỗi chính xác có nhiều cặp nhãn nội dung và khẩn cấp. Nhãn hành vi có thể khác nhau với cùng câu.
- Một số lớp có dấu hiệu nhân tạo. UNKNOWN hành vi là giá trị kịch bản ngẫu nhiên cho một số lượt đơn. Không thể suy ra đầy đủ ý định phát tán chỉ từ thông tin trước lượt đầu. Mô hình chưa học từ dữ liệu có người kiểm duyệt, chưa đo khả năng xác minh sự kiện.

| Phần | Lượt | Chuỗi phân biệt | Sự việc | Nhóm câu & nhiễu |
|---|---:|---:|---:|---:|
| Huấn luyện | 70.000 | 37.801 | 37.053 | 336 |
| Hiệu chỉnh | 10.000 | 5.662 | 5.231 | 67 |
| Chọn ngưỡng | 10.000 | 5.756 | 5.306 | 67 |
| Kiểm thử | 10.000 | 5.574 | 5.062 | 89 |

## Tái tạo

Chạy từ thư mục dự án bằng Python 3.12. Hai lệnh dưới chỉ tạo CSV và notebook, ghi lại các tệp V3 tương ứng. Không huấn luyện. Cần giữ các tệp nguồn V2 và manifest của lần thử ghép điểm để đóng gói notebook. Bản notebook đã tạo có thể chạy độc lập trên Colab T4.

```bash
nice -n 15 taskset -c 0 python3 v3/generate.py
nice -n 15 taskset -c 0 python3 v3/build.py
```

SHA-256 cho các bản ghi chuẩn hóa theo hàm checksum trong bộ sinh là `8ac3e9ee86943df43354c77b3621ef07dee987d33bd713ef77597a47809c98e5`. Mã băm này áp dụng cho nội dung bản ghi theo thứ tự quy ước, không áp dụng cho byte của tệp CSV.
