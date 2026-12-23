# 04 · SynchroTrap: phát hiện nhóm tài khoản hành động đồng bộ lỏng

| | |
|---|---|
| Tác giả | Qiang Cao, Xiaowei Yang (Duke), Jieqi Yu, Christopher Palow (Facebook) |
| Nơi công bố | ACM CCS 2014 · [PDF](https://cse.sc.edu/~huangct/CSCE813F15/SynchroTrap-ccs14.pdf) · DOI 10.1145/2660267.2660269 |
| Bài liên quan | CopyCatch (Beutel và cs., WWW 2013): phiên bản trước, chỉ xét hành động một lần như "like" |
| Bài toán con của dự án | 3. Gửi lặp (FLOOD, `FL_MULTI_ID`) và hành vi người gửi |
| Đã đọc | Toàn văn |

## 1. Bài báo giải quyết gì

Bộ phân loại theo đặc trưng từng tài khoản bắt được loại tấn công đã biết, nhưng bỏ sót tài khoản mới hoặc tài khoản bị chiếm. Nhóm tác giả quan sát thấy tài khoản độc hại **hành động cùng nhau, gần cùng lúc, trên cùng đối tượng, kéo dài nhiều ngày**. Người dùng thật thì hành động phân tán. Hai ví dụ trong bài:

- 450 tài khoản đăng ảnh quảng cáo thuốc giảm cân từ vài địa chỉ IP;
- 7.000 tài khoản Instagram theo dõi cùng một nhóm người theo từng đợt.

**Lý do kinh tế.** Kẻ tấn công bị hai ràng buộc:

- **tài nguyên**: số máy và số IP có hạn;
- **nhiệm vụ**: phải đạt X lượt trước hạn Y.

Hai ràng buộc này buộc chúng hành động đồng bộ. Đây là điểm yếu để khai thác.

## 2. Cách làm

**Biểu diễn hành động** bằng bộ ba ⟨U, T, C⟩: người dùng, thời điểm, **đối tượng ràng buộc** C. C có thể là IP nguồn (ràng buộc tài nguyên) hoặc ID mục tiêu như trang, app, người được theo dõi (ràng buộc nhiệm vụ). Phát hiện **riêng theo từng ứng dụng** (đăng ảnh, đăng nhập, like…) để tránh nhiễu từ hành động không liên quan.

**Khớp hành động.** Hai hành động của hai người khác nhau khớp nếu cùng C và lệch thời gian không quá T_sim (ví dụ 1 giờ).

**Độ giống giữa hai người dùng** đo bằng Jaccard trên tập hành động, với phép giao là "khớp":

- theo từng đối tượng: `Sim(Ui, Uj, Ck)`;
- tổng thể: tổng giao chia tổng hợp qua mọi Ck. Dùng khi mỗi người chỉ làm một lần trên mỗi đối tượng.

**Gom cụm**

- Dùng gom cụm phân cấp liên kết đơn (single-linkage).
- Bài báo chứng minh nó tương đương: **lọc các cặp có độ giống vượt ngưỡng → tìm thành phần liên thông** trên đồ thị cặp. Cách này song song hóa dễ.
- Hai luật lọc: F1 (có một đối tượng với độ giống vượt ngưỡng), F2 (độ giống tổng thể vượt ngưỡng).

**Xử lý tăng dần**

- So sánh theo ngày, lưu số khớp, rồi cộng dồn theo tuần. Công thức Jaccard tách được theo ngày.
- Cửa sổ trượt dài 2·T_sim, chồng nhau T_sim, chỉ đếm khớp ở nửa đầu, nên mỗi cặp được đếm đúng một lần.
- Chi phí O(r·m² + n), với m là số người trên **một** đối tượng, nhỏ hơn rất nhiều so với tổng số người dùng.

**Giảm báo nhầm**

- Ba tham số có tác động **đơn điệu**: T_sim, ngưỡng độ giống, kích thước cụm tối thiểu. Người vận hành chỉnh dễ.
- Hậu xử lý:
  - chỉ giữ cụm có **≥ 200 tài khoản**;
  - chỉ hủy những hành động **khớp với hành động của thành viên khác** trong cụm, không hủy toàn bộ hoạt động của tài khoản, vì tài khoản có thể là tài khoản thật bị chiếm.

**Phân tích né tránh**

- Nếu kẻ tấn công rải hành động ra nhiều cửa sổ để né, theo định lý Sperner, số tài khoản có thể cùng hoạt động trên một đối tượng bị chặn trên bởi C(w, ⌊w/2⌋).
- Hệ thống **không bắt được** tấn công dồn dập trong thời gian rất ngắn. Loại đó để cho các bộ phát hiện "đột biến" khác xử lý. Đây là thiết kế **bổ sung lẫn nhau**.

## 3. Kết quả

Triển khai hơn 10 tháng ở 5 ứng dụng của Facebook và Instagram. Số liệu tháng 8/2013:

| Ứng dụng | Chiến dịch | Tài khoản | Precision (lấy mẫu, chuyên gia kiểm tra) |
|---|---|---|---|
| Like trang | 201 | 730k | 99,0% |
| Theo dõi Instagram | 531 | 589k | 99,7% |
| Cài app | 74 | 164k | 100% |
| Đăng ảnh | 29 | 120k | 100% |
| Đăng nhập | 321 | 564k | 100% |

- **Ít nhất 70% tài khoản bắt được là mới**: các hệ thống hiện có trước đó chưa phát hiện (1,9 triệu trên 2,2 triệu).
- Khoảng 40% tài khoản bị bắt (ở đăng nhập) có liên kết xã hội thấp. Số còn lại có liên kết bình thường hoặc cao, tức là bộ phát hiện dựa trên đồ thị xã hội sẽ bỏ sót.
- Sau tháng đầu, số tài khoản bị bắt mỗi tuần giảm rồi ổn định quanh 100k. Kẻ tấn công đã thích nghi.
- 5–15% tài khoản bị bắt lại lần hai.
- Cụm phát hiện được dùng làm **dữ liệu huấn luyện chất lượng cao** và **chữ ký tấn công** (IP, trang, app) cho các bộ phân loại thời gian thực.

## 4. Đánh giá

**Điểm mạnh**

- Hệ thống thật, quy mô lớn, có lý do kinh tế rõ ràng.
- Tham số đơn điệu, dễ vận hành.
- Có phân tích né tránh.
- Hậu xử lý thận trọng để bảo vệ người dùng thật.

**Hạn chế**

- **Không có recall**, chỉ có precision trên mẫu.
- Không công bố tham số.
- Chạy theo lô (hàng giờ đến hàng ngày), không theo thời gian thực.
- Cần nhiều tài khoản mới có tín hiệu: ngưỡng cụm 200 rất lớn so với quy mô của dự án.

## 5. Ứng dụng cho AntiSpam

**Ánh xạ khái niệm**

| SynchroTrap | AntiSpam |
|---|---|
| Ứng dụng (like, đăng ảnh…) | Một kênh duy nhất: gửi phản ánh |
| Đối tượng ràng buộc C, tài nguyên | Thiết bị, IP (nếu có), **ô lưới 300 m** |
| Đối tượng ràng buộc C, nhiệm vụ | **Nội dung**: `template_key`, nhóm MinHash hoặc LSH của văn bản, **số điện thoại hoặc link trong tin** |
| T_sim | 10 phút (định nghĩa `FL_MULTI_ID`) |
| Cụm ≥ 200 tài khoản | Cụm **≥ 5 mã** (định nghĩa ở 02 mục 1.3) |

**Thiết kế đề xuất: hai tầng, đúng tinh thần "bổ sung lẫn nhau" của bài**

1. **Tầng trực tuyến, từng tin, chỉ nhìn quá khứ.**
   - Bộ phát hiện đợt theo người gửi: ≥ 5 tin gần trùng trong 30 phút.
   - Thêm "cụm đồng bộ" theo khóa C:
     - Mỗi tin sinh ra vài khóa C: nhóm LSH của văn bản, số điện thoại hoặc link chuẩn hóa, ô lưới.
     - Với mỗi khóa, giữ danh sách *(mã người gửi, thời điểm)* trong cửa sổ trượt 10 phút.
     - Số mã khác nhau trên khóa ≥ 5 thì gắn cờ `FL_MULTI_ID`.
     - Chi phí O(m) mỗi tin, với m là số tin trên khóa, như phân tích O(r·m²) của bài.
   - Thay đặc trưng cứng hiện tại (`exact_*`, `template_*`) bằng **số mã khác nhau trên mỗi khóa C ở ba cửa sổ** 10 phút, 1 giờ, 24 giờ. Dùng ba cửa sổ vì bài báo cho thấy kẻ tấn công sẽ giãn thời gian để né.
2. **Tầng theo lô, mỗi ngày.**
   - Chạy đúng thuật toán của bài trên log 1–7 ngày: Jaccard giữa các mã trên các khóa C, lọc theo ngưỡng, tìm thành phần liên thông.
   - Mục đích là bắt **chiến dịch kéo dài**: nhiều mã, mỗi mã gửi ít, rải ra nhiều giờ. Đây chính là vùng mờ mà định nghĩa FLOOD không gắn nhãn.
   - Kết quả dùng cho ba việc:
     - đưa cụm vào **REVIEW** cho cán bộ;
     - xuất **chữ ký** (số điện thoại, link, mẫu câu) vào danh sách chặn mà tầng trực tuyến tra cứu;
     - làm **nhãn yếu** cho lần huấn luyện sau.

**Bài học về vận hành**

- **Giữ tham số có tác động đơn điệu** (cửa sổ, ngưỡng số mã, ngưỡng giống) và cho vận hành chỉnh. Đừng để quyết định FLOOD nằm trong cây LightGBM, nơi không chỉnh được.
- **Hủy theo tin, không theo người.** Với cụm FLOOD, chỉ gắn rác những tin **khớp với tin của mã khác trong cụm**, không gắn mọi tin của mã đó. Cách này bảo vệ người dùng có tài khoản bị dùng chung hoặc lỡ chép mẫu, tức ca HN07 ở 02.
- **Phải đo cả recall.** Bài báo không có recall. Dự án có holdout gán nhãn nên làm được: báo recall FLOOD và FL_MULTI_ID riêng.
- **Kẻ tấn công thích nghi.** Số bị bắt giảm sau tháng đầu. Cần theo dõi chỉ số theo tuần sau khi triển khai (xem [07](07-tesseract-temporal-bias.md)).

**Không nên làm**

- Không chép ngưỡng cụm 200: quy mô dự án nhỏ hơn nhiều.
- Không dựa vào IP hoặc email: hệ thống chỉ có mã người dùng đã băm và GPS.
- GPS có thể giả, nên ô lưới chỉ là **một** trong các khóa C, không phải khóa chính.
