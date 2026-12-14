# V6 · Bộ dữ liệu mô phỏng dùng cho V7 và V8

## 1. Phạm vi và ranh giới dữ liệu

100.000 lượt do máy sinh từ ngân hàng câu tiếng Việt. Người gửi, sự kiện và tọa độ đều mô phỏng. Không có xác nhận thực địa. Mỗi lượt được gán **một** đáp án spam / không spam. Không suy ra tính xác thực của sự kiện, ý định của cá nhân hay độ uy tín của một tài khoản từ kết quả này.

| Tệp | Nội dung và mục đích |
|---|---|
| [inputs.csv](../artifacts/v6/inputs.csv) | Chỉ có `text, longtitude, latitude, timestamp, userid`. Đúng tên trường đã thống nhất. |
| [target.csv](../artifacts/v6/target.csv) | Đáp án `spam` 0 hoặc 1, dùng ngoại tuyến. |
| [audit.csv](../artifacts/v6/audit.csv) | Lĩnh vực, mã sự việc, họ mẫu, thứ tự trong sự việc, kịch bản, cờ rất khẩn mô phỏng, bản sao đáp án và tập chia. Chỉ dùng kiểm tra, lập bảng. |
| [dataset.json](../artifacts/v6/dataset.json) | SHA-256 của hai chuỗi bản ghi chuẩn hóa và thống kê các phân vùng. |

Ba CSV cùng thứ tự, số thứ tự dòng dữ liệu bắt đầu từ 1. Không sắp xếp từng tệp riêng. Nhập userid dưới dạng chuỗi. Kinh và vĩ độ thập phân là vị trí thiết bị, thiếu theo cặp, không mặc định là vị trí vụ việc. Timestamp là giây Unix. Mã người gửi là phần đầu SHA-256 của chuỗi giả lập, chỉ dùng để liên kết các lượt trước. Không đưa mã vào cây hay tokenizer.

## 2. Phân bổ có kiểm soát

| Lĩnh vực | Hợp lệ | Spam | Tổng | Spam kiểm thử |
|---|---:|---:|---:|---:|
| 1 · Gây rối trật tự công cộng | 10.000 | 5.000 | 15.000 | 500 |
| 2 · Vi phạm điều kiện ANTT của cơ sở | 10.000 | 5.000 | 15.000 | 500 |
| 3 · Tệ nạn xã hội | 10.000 | 5.000 | 15.000 | 500 |
| 4 · Nghi chứa chấp tội phạm, đối tượng truy nã | 7.000 | 3.000 | 10.000 | 300 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 7.000 | 3.000 | 10.000 | 300 |
| 6 · Lừa đảo, ép giá du khách | 10.000 | 5.000 | 15.000 | 500 |
| 7 · Khác / ngoài phạm vi | 8.000 | 12.000 | 20.000 | 1.200 |
| **Toàn bộ** | **62.000** | **38.000** | **100.000** | **3.800** |

Tỷ lệ 38% được ấn định cho nghiên cứu, chưa đo được trên lưu lượng thật. Từng khối 5.000 lượt bảo toàn phân bổ. Không so trực tiếp điểm trên V3/V5 cũ với điểm trên V6 rồi quy thay đổi cho thuật toán.

| Tập | Dòng | Spam | Chuỗi khác nhau | Nhóm sự việc | Người gửi | Thiếu GPS | Rất khẩn hợp lệ |
|---|---|---:|---:|---:|---:|---:|---:|
| Học | 1–70.000 | 26.600 | 43.740 | 35.557 | 17.357 | 12.413 | 4.346 |
| Hiệu chỉnh | 70.001–80.000 | 3.800 | 6.472 | 5.138 | 4.820 | 1.771 | 613 |
| Chọn ngưỡng | 80.001–90.000 | 3.800 | 6.400 | 5.059 | 4.813 | 1.719 | 628 |
| Kiểm thử | 90.001–100.000 | 3.800 | 6.401 | 4.988 | 4.680 | 1.745 | 580 |

Toàn tập có 63.013 chuỗi, 19.934 mã người gửi, 50.742 nhóm sự việc, 631 khóa họ mẫu và 17.648 lượt thiếu GPS. Mã người gửi có thể xuất hiện ở nhiều tập. Mô phỏng 100 ngày, mỗi người có một vùng thường trú giả định, đôi khi báo ở nơi khác. Ngày đầu chưa có đủ cửa sổ 30 ngày. Hệ thống không biết tuổi tài khoản thực.

## 3. Định nghĩa nhãn và các trường hợp biên

| Kịch bản | 0 trên test | 1 trên test | Giải thích |
|---|---:|---:|---|
| report | 1.431 | 0 | Lượt báo đơn theo câu nghiệp vụ |
| brief | 494 | 0 | Câu ngắn, hỏi cách gửi, thiếu thông tin hoặc ngoài phạm vi |
| quoted | 539 | 0 | Phản ánh có trích dẫn lời rao, dễ nhầm với chính quảng cáo |
| retry | 1.349 | 0 | Gửi lại hợp lệ, gồm cả lượt đầu. Có 1.011 lượt từ lần thứ hai |
| update | 850 | 0 | Chuỗi bổ sung thông tin, 644 lượt bổ sung |
| crowd | 873 | 0 | Nhiều mã cùng báo, 650 lượt sau lượt đầu |
| burst | 664 | 1.420 | Hai lượt đầu của mỗi chuỗi gán 0, từ lượt thứ ba gán 1 |
| ad | 0 | 1.549 | Quảng bá, mời chào, tin thử hoặc lừa đảo mô phỏng |
| disguise | 0 | 751 | Ghép mô tả báo cáo với lời mời chào hoặc tin thử |
| noise | 0 | 80 | Chuỗi ngẫu nhiên thuộc nhóm 7 |

**Quy ước cần lưu ý.** Hai lượt đầu của burst được coi là chưa đủ bằng chứng và giữ ở phía tiếp nhận. Đây không phải xác nhận tin đúng. Bộ sinh biết chuỗi nào do kịch bản burst tạo, còn mô hình không được biết. Ba lượt trở lên vẫn có thể là retry hợp lệ. Hai chuỗi có thể không phân biệt được từ dữ liệu sẵn có. Không suy ra quy tắc vận hành “gửi ba lần là spam”. Nếu gặp thông tin nguy cấp, ưu tiên tiếp nhận và rà soát, không dùng điểm spam để trì hoãn.

Chỉ dùng cờ rất khẩn để kiểm tra sau chấm. Không lấy mẫu gốc rất khẩn cho hai chế độ burst và disguise nhằm tránh mặc định gán 1 cho tin nguy cấp lặp lại. Do đó lát cắt rất khẩn chỉ đo cảnh báo nhầm theo kịch bản, không kiểm chứng khả năng nhận biết mọi báo cáo khẩn. Trong test có 115 lượt gửi lại rất khẩn sau lần đầu.

## 4. Chống rò rỉ và hạn chế độ đa dạng

- [Bộ sinh](generate.py) nhận [ngân hàng câu](bank.tsv) cùng [chủ đề](topics.tsv) và [mẫu mới](frames.tsv). Seed 602137. Phân vùng nguồn cũ theo [phép chia theo họ câu](families.py), đồng thời tách nhóm lời mời, khung trích dẫn và mẫu tin thiếu thông tin mới.
- Kiểm tra các mốc thời gian, đúng định mức từng miền/lớp, không chung sự việc, khóa họ hoặc chuỗi chuẩn hóa giữa bốn phần. Chuẩn hóa để so giao nhau gồm chữ thường, bỏ dấu, gộp số và dấu câu. Phần kiểm thử V6 không trùng chuỗi chuẩn hóa với 70.000 lượt V3 dùng học XLM-R V5.
- Tái sử dụng một số câu nguồn từ phân vùng tương ứng V3. Phần kiểm thử là lượt và sự việc mới nhưng không hoàn toàn mới về ngôn ngữ với người thiết kế. Khóa họ của tin ghép theo lời mời, không phải mọi thành phần của câu. Các mẫu phụ, từ khóa chủ đề và quy luật trang trí có thể giống nhau. Không bảo đảm tách mọi diễn đạt gần nghĩa.
- Tập test có 352 chuỗi chính xác xuất hiện với cả hai đáp án ở các lượt khác nhau. Các nhóm có nhiều lượt liên quan. 100.000 lượt không phải 100.000 quan sát độc lập. Cần thêm tin thật, tỷ lệ thực tế, chuỗi dài hơn và người duyệt độc lập trước quyết định áp dụng.
- Luồng đặc trưng chỉ dùng thời gian nhỏ hơn t. Nhóm cùng giây được chấm hết trước khi cập nhật lịch sử. Kiểm tra [đặc trưng V7](../tests/test_features.py) bao gồm đổi tên mã, loại nhãn lạ và các mốc thời gian tới 24 giờ.

## 5. Tái tạo dữ liệu

Chạy `python v6/prepare.py` từ thư mục gốc để tạo lại ba tệp CSV, thống kê và V6_100k.zip trong `artifacts/v6/`. Lệnh ghi đè các tệp cùng tên. Không cần checkpoint. Các tệp dữ liệu sinh ra chỉ nằm trên máy cục bộ. Notebook V7 và V8 đã nhúng ngân hàng câu và tự kiểm tra mã SHA-256.
