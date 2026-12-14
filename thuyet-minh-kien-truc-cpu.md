# Phát hiện spam trong tin báo trên CPU

**Lựa chọn để thử nghiệm đầu tiên** là TF-IDF ký tự và từ kết hợp với hồi quy logistic cho văn bản, sau đó dùng LightGBM cho các tín hiệu tổng hợp và hiệu chỉnh xác suất bằng sigmoid. Có thể huấn luyện và suy luận trên CPU. Đây là đề xuất để đối chứng bằng dữ liệu thật. Tốc độ trên tin mô phỏng chưa thể xác định mô hình có chất lượng tốt nhất.

![Kiến trúc phát hiện spam](kien-truc-anti-spam-cpu.png)

[Bản vector có thể phóng to](kien-truc-anti-spam-cpu.svg) · [Mã đo thời gian CPU](benchmark_cpu.py) · [Tổng quan nghiên cứu](nghien-cuu-chong-spam-tin-bao.md)

## 1. Mục tiêu của mô hình

Với một tin mới, dự đoán xác suất người duyệt sẽ gán nhãn spam theo quy ước đã thống nhất. Nếu nhãn hiện có chỉ phản ánh quyết định tiếp nhận, phải kiểm tra mẫu hồ sơ bị từ chối do thiếu chi tiết, ngoài phạm vi và trùng vụ trước khi coi đó là spam. Muốn dự đoán sự việc có xảy ra hay không cần một nhãn xác minh riêng.

Ví dụ xuyên suốt là tin “Có người dán quảng cáo cho vay nhanh trước cổng trường, đề nghị kiểm tra”. Một số từ trong đó thường gặp trong quảng cáo. Bản thân câu lại mô tả hành vi cần phản ánh. Trường hợp đối chứng là “Cho vay nhanh, đăng ký ngay, liên hệ …” được đăng lặp lại. Bộ dữ liệu nên có đủ cả hai kiểu tin.

## 2. Tin mới và lịch sử

Mã người dùng ổn định giúp nối các lần gửi. Chỉ dùng mã để tra lịch sử, không chuyển mã thô thành một con số đầu vào. Người chưa từng gửi tin cần một cờ thiếu lịch sử. Tránh đánh đồng lịch sử trống với lịch sử có rất nhiều lần gửi và chưa lần nào bị gắn spam.

- Chuẩn hóa Unicode NFC, chữ hoa và khoảng trắng. Giữ nguyên dấu, số nhà, địa danh, phủ định và bản gốc. Tạo bản thứ hai có thay chuỗi số bằng một ký hiệu chung để tìm mẫu. Bản thứ hai có thể làm hai địa chỉ trở nên giống nhau nên chỉ dùng để lấy ứng viên.
- Thống nhất múi giờ. Khi có thêm giờ máy chủ nhận, chỉ dùng tin đã thật sự đến trước lúc chấm và lưu riêng giờ gửi. Nếu hai tin trùng thời gian, dùng thứ tự tiếp nhận, hoặc loại cả hai khỏi lịch sử của nhau khi không biết thứ tự.
- Kiểm tra thứ tự kinh độ, vĩ độ và chất lượng GPS. Nếu thiếu GPS, cho phép nhánh còn lại hoạt động và đánh dấu thiếu. Không dùng điểm (0,0) để đại diện vị trí thiếu.
- Lấy lịch sử đã lập chỉ mục theo người dùng, ô địa lý và mẫu văn bản. Tính tín hiệu trước khi đưa tin mới vào các chỉ mục. Tránh so sánh một tin với chính nó.

## 3. Bốn nhóm tín hiệu

### A. Nội dung tiếng Việt

Tách văn bản thành các đoạn 3–5 ký tự liên tiếp và các cụm 1–2 đơn vị cách nhau bằng khoảng trắng. Với cách tách này, “cho vay” là một cặp, “chuyển khoản” cũng là một cặp. Đây là cách tách nhẹ, chưa phân tích đầy đủ từ ghép tiếng Việt. TF-IDF giảm trọng số những mẫu quá phổ biến trong kho huấn luyện. Đặc trưng ký tự có thể giữ lại đoạn giống nhau khi câu bị viết sai một phần. Bản không dấu có thể được thử như một kênh bổ sung.

Hồi quy logistic học trọng số cho từng mẫu từ nhãn. Điểm thô bằng tổng các trọng số nhân với giá trị TF-IDF tương ứng cộng hệ số chặn. Tầng sau nhận điểm thô này cùng độ dài và chỉ số độ đa dạng ký tự. Không ép hàng trăm nghìn cột văn bản thành một mảng đặc cho mỗi tin. Với câu trích dẫn quảng cáo, mô hình có thể vẫn nhầm vì chưa hiểu hết ngữ cảnh. Theo dõi riêng nhóm lỗi này.

### B. Hành vi người gửi

Đếm tin đã gửi trong 1 phút, 10 phút, 1 giờ và 24 giờ. Tính thời gian từ tin trước, số mẫu khác nhau, số lần gửi nguyên văn và mức lặp. Khi biết chính xác thời điểm duyệt nhãn cũ, có thể thử thêm tỷ lệ spam đã xác nhận có làm trơn. Ví dụ lấy (số spam đã duyệt + k × tỷ lệ spam nền) / (số tin đã duyệt + k), với k chọn trên tập kiểm định. Tránh để một lần sai quyết định toàn bộ lịch sử người gửi.

Một người bấm lại ba lần vì mất kết nối và một người phát cùng mẫu hàng loạt có thể đều gửi dày. Tín hiệu về nhịp gửi cần kết hợp nội dung và độ lặp. So sánh mô hình có và không có lịch sử để phát hiện xu hướng phạt người dùng cũ quá mức.

### C. Khu vực và giờ gửi

Tìm tin trong ô chứa vị trí thiết bị và các ô lân cận rồi lọc lại theo khoảng cách. Bán kính 300 m và khoảng 1 giờ là ví dụ để đo thử. Cần mở đủ số ô theo bán kính và vĩ độ. Đếm riêng số tin và số mã người dùng, vì 20 tin từ một mã khác với 20 mã cùng báo. Với nhiều lĩnh vực, có thể bổ sung các cửa sổ khác nhau cho sự cố diễn ra nhanh và phản ánh kéo dài nhiều ngày.

Mật độ cao không tự chứng minh sự việc đúng hay spam. Nên so sánh với mức thường thấy ở từng khu vực trong cùng khung giờ khi có đủ mẫu. Tránh hạ độ tin cậy chỉ vì vùng ít dân hoặc người gửi đứng xa địa điểm được mô tả.

### D. Nội dung lặp

Dùng mã băm của bản chuẩn hóa để nhận biết bản giống hệt, mã băm của mẫu để tìm bản thay vài con số. Từ các tin của cùng người, cùng mẫu hoặc gần về không gian và thời gian, chọn một số hữu hạn ứng viên để so sánh sâu hơn.

Mỗi câu có thể biểu diễn bằng tập bộ ba ký tự. Độ tương đồng Jaccard bằng số phần tử chung chia cho số phần tử của hợp hai tập. Điểm cao thể hiện hình thức gần giống nhau, vẫn có thể khác địa chỉ, thời điểm hoặc mức độ nghiêm trọng. Cần quy tắc riêng cho câu dưới ba ký tự. Nếu cần tìm cách diễn đạt khác hẳn nhau, thử thêm mô hình ngữ nghĩa trên các ca khó và đo tác động lên CPU.

## 4. LightGBM và hiệu chỉnh xác suất

LightGBM học các cây quyết định nhỏ để kết hợp bốn nhóm tín hiệu. Ví dụ, cùng có cụm “cho vay”, một bản tin kể lại vụ dán quảng cáo có lịch sử khác với hàng loạt lời mời liên hệ phát đi liên tục. Các cây có thể học tương tác giữa điểm nội dung, tần suất và độ giống, không cần đặt sẵn tỷ lệ đóng góp cho từng nhóm.

Cấu hình chạy thử gồm 160 cây, tối đa 15 lá mỗi cây, độ sâu tối đa 5 và 1 luồng suy luận. Khi nghiên cứu chính thức, chọn số cây theo kiểm định thời gian. Dùng điểm thô của tầng cây trên một tập riêng để học ánh xạ sigmoid sang xác suất. Kiểm tra xem trong những tin dự đoán quanh mức 0,8 có thực sự khoảng 80% bị gán spam hay không. Việc hiệu chỉnh phải dùng tỷ lệ spam tự nhiên.

## 5. Ra quyết định

Hai ngưỡng chia điểm thành ba luồng. Mức thấp đi tiếp, mức giữa đưa người duyệt, mức cao gom riêng có thể khôi phục. Chọn ngưỡng từ số tin hợp lệ có thể chấp nhận giữ nhầm và năng lực duyệt theo ca. Cần duyệt thử cả một phần ngẫu nhiên những tin đã cho qua để phát hiện spam bỏ lọt.

Cờ khẩn hoạt động ngay từ lúc tiếp nhận và độc lập với điểm spam. Đánh dấu trùng cũng là một quyết định riêng. Ví dụ “nước đang ngập đường” và “nước đã tràn vào nhà” có thể cùng vụ nhưng câu sau làm thay đổi mức độ. Phải giữ cả hai bản tin. Phần đo tốc độ chỉ kiểm tra tính điểm spam, chưa triển khai các quyết định nghiệp vụ này.

## 6. Quy trình học từ dữ liệu có nhãn

1. Xếp tin theo thời điểm tiếp nhận. Dành phần mới nhất làm tập kiểm thử cuối, tách riêng dữ liệu hiệu chỉnh và chọn ngưỡng.
2. Tạo điểm văn bản ngoài mẫu theo thời gian. Ví dụ, học từ tháng 1–3 để chấm tháng 4, sau đó học từ tháng 1–4 để chấm tháng 5. Từ điển và trọng số IDF cũng chỉ được học từ phần quá khứ. Tập huấn luyện ban đầu dùng để khởi động.
3. Ghép điểm ngoài mẫu với lịch sử đúng thời điểm của từng bản tin để huấn luyện LightGBM. Đặc trưng có nhãn chỉ được dùng sau khi nhãn đã có hiệu lực. Không biết thời điểm duyệt thì loại đặc trưng ấy khỏi thử nghiệm chính.
4. Cố định hai tầng, hiệu chỉnh trên khoảng tiếp theo, chọn ngưỡng trên khoảng khác và kiểm thử lần cuối. Tách thêm nhóm người dùng mới, mẫu spam mới và sự việc chưa từng gặp.
5. So sánh mô hình chỉ có nội dung, mô hình tuyến tính kết hợp toàn bộ đặc trưng và mô hình hai tầng. Lần lượt bỏ từng nhánh. Nếu mô hình đơn giản đạt tương đương ở cùng mức giữ nhầm thì ưu tiên mô hình đơn giản.
6. Đo số spam bắt được ở cùng giới hạn giữ nhầm, precision, recall, PR-AUC, số vụ mất bản tin đầu tiên và số tin khẩn bị chậm. Đo P95/P99 đầu cuối, RAM và số tin mỗi giây ở tải thực.

## 7. Phép đo CPU trên máy hiện tại

Chạy trong Ubuntu-D WSL trên Intel Core i7-13650HX, một luồng tính toán, Python 3.12.3, scikit-learn 1.10.0, LightGBM 4.7.0. Dùng 16.000 tin giả lập học mô hình văn bản, 14.000 tin sau đó học cây, 4.000 tin hiệu chỉnh. Tiếp tục nạp lịch sử đến 200.000 tin. Khởi động với 100 lượt rồi đo 2.000 lượt tuần tự, mỗi lượt một tin.

| Công đoạn | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| Chuẩn hóa, TF-IDF và hồi quy logistic | 0,701 | 0,822 | 1,014 |
| Tra lịch sử trong RAM và so khớp | 0,182 | 0,230 | 0,267 |
| LightGBM và hiệu chỉnh | 0,166 | 0,210 | 0,266 |
| **Tổng thời gian một lượt** | **1,054** | **1,227** | **1,468** |

Phân vị tổng được đo trên từng lượt, không cộng các phân vị thành phần. Lượt lâu nhất mất 4,689 ms. Đây là một lần chạy, chưa phải cam kết độ trễ.

Giới hạn của phép đo gồm 8.104 đặc trưng ký tự và 5.059 đặc trưng từ, câu ngắn sinh từ ít mẫu, 16 đầu vào cho tầng cây. Chỉ mục lưu tối đa 50 tin mỗi người, 32 tin mỗi ô và 24 tin mỗi mẫu, so sánh tối đa 20 ứng viên mỗi lần. Các bộ đếm có thể thấp hơn thực tế ở vùng đông tin. Chương trình dùng khoảng cách xấp xỉ quanh tọa độ giả lập và lấy mẫu theo các ô cố định nên có thể bỏ sót điểm ở rìa. Khi triển khai, nên dùng bộ đếm cửa sổ thời gian riêng cùng truy vấn địa lý đủ phủ bán kính. Chưa đo truy vấn qua mạng, đọc ổ đĩa, khởi động lạnh, tải đồng thời, dịch vụ xử lý khẩn hay thời gian duyệt. Nhãn giả chỉ giúp chạy thử mô hình. Không suy ra accuracy từ dữ liệu này.

Lệnh chạy lại trong thư mục dự án trên Ubuntu-D, với uv và Python 3.12, dùng các phiên bản thư viện đã đo.

```bash
PYTHONHASHSEED=0 uv run --no-project --python 3.12 --with scikit-learn==1.10.0 --with lightgbm==4.7.0 python benchmark_cpu.py
```

### Tài liệu kỹ thuật

- [TF-IDF và lựa chọn đơn vị n-gram](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)
- [Tham số huấn luyện cây và luồng CPU của LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- [Hiệu chỉnh xác suất](https://scikit-learn.org/stable/modules/calibration.html)
- [Đánh giá theo thời gian](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)
