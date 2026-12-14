# V7 · Tăng số epoch của XLM-R có giúp lọc tin rác?

[Biểu đồ tương tác](artifacts/v7/epochs.html) · [Colab đã chạy](https://colab.research.google.com/drive/15hya1WlLOLrUaJ3kgk2hr0Zu8z0r5yUj) · [Notebook nguồn](AntiSpam_V7_Epochs_T4.ipynb) · [Kết quả gốc](artifacts/v7/run/AntiSpam_V7_T4_20261214_014504.zip) · [Dấu kiểm tra epoch 2](v7/epoch2_reference.json)

## Kết luận

**Có lợi ở một số mốc, nhưng huấn luyện lâu hơn không bảo đảm bắt thêm spam ở cùng mức báo nhầm.** Trong 10.000 lượt kiểm thử mô phỏng, epoch 5 bắt thêm ròng 69 spam và gắn nhầm ít hơn 2 tin hợp lệ so với epoch 2. Epoch 6 bắt thêm 32 và gắn nhầm ít hơn 6. Cả hai đều đáng thử lại trên dữ liệu độc lập. Ưu tiên epoch 5 nếu cần tăng số tin rác phát hiện, epoch 6 nếu cần kiểm tra khả năng giảm báo nhầm.

**Quy tắc chọn trước khi xem test lại chọn epoch 9.** Mốc này dẫn đầu validation cả về AP lẫn recall, nhưng báo nhầm 74/6.200 tin hợp lệ khi kiểm thử, vượt 43 tin so với ngân sách 31 tin tương ứng 0,5%. Epoch 10 cũng vượt mức này. Các nhận xét về epoch 5 và 6 là phân tích sau khi xem test. Chưa có bằng chứng độc lập để thay V6.2 trong vận hành.

## 1. Thiết kế đối chứng

- [Dữ liệu V6](v6/README.md) gồm 100.000 lượt mô phỏng, 63.013 chuỗi khác nhau, 19.934 mã người gửi, 50.742 sự việc. Chỉ dùng `text`, `longtitude`, `latitude`, `timestamp`, `userid`. Mã người gửi là khóa lấy lịch sử trước thời điểm báo. Mục tiêu duy nhất là nhãn spam nhị phân. Lĩnh vực, kịch bản và mức khẩn mô phỏng chỉ để kiểm toán.
- Tách theo thời gian thành 70.000 lượt học, 10.000 hiệu chỉnh xác suất, 10.000 chọn ngưỡng và checkpoint, 10.000 kiểm thử. Mỗi tập 10.000 lượt có 3.800 spam và 6.200 tin hợp lệ. Giữ nguyên SHA-256, checkpoint gốc và cách tạo đặc trưng của V6.2.
- Chạy tuần tự trên Tesla T4. Mỗi mốc 25.000, 40.000, 55.000, 70.000 khởi tạo lại từ cùng trọng số gốc và học 10 epoch liên tiếp. Mỗi epoch, ba mốc đầu chấm 15.000 tin kế tiếp để tạo 45.000 dự đoán ngoài mẫu cho cây. Mốc cuối chấm 30.000 tin còn lại. Không nối bốn mốc thành 40 epoch của một mô hình.
- XLM-R chỉ đọc văn bản, tối đa 128 token. Cố định embedding và 11 khối đầu, cập nhật khối thứ 12 cùng đầu phân loại hai logit. Softmax có 2 đơn vị. Cây dùng chênh lệch logit spam trừ logit hợp lệ. AdamW với tốc độ học 0,00003 cho khối cuối và 0,0001 cho đầu phân loại, weight decay 0,01, batch tối đa 128, giới hạn chuẩn gradient 1. Mốc 70.000 ghi nhận 5.470 bước cập nhật.
- Học lại LightGBM riêng từng epoch với 160 cây, 15 lá tối đa, độ sâu tối đa 5, tốc độ học 0,05. Đầu vào gồm chênh lệch logit và 28 đặc trưng ngữ cảnh. Khớp sigmoid chung rồi chọn ngưỡng riêng cho nhóm có hoặc thiếu lịch sử người gửi trong 24 giờ. Tối đa hóa recall với FPR thực nghiệm từng nhóm trên validation không quá 0,5%.
- Trước khi mở kết quả test, chọn chính theo AP trên validation và phụ theo số spam phát hiện, ưu tiên ít báo nhầm rồi epoch sớm khi hòa. [Cả hai chọn epoch 9](artifacts/v7/run/selection.json). Không thay đổi ngưỡng dựa vào kết quả kiểm thử.

## 2. Diễn biến khi huấn luyện

CE học là cross-entropy trung bình trong epoch trên 70.000 mẫu khi có dropout. CE val đo trên validation khi tắt dropout. Các cột còn lại cũng đo trên validation. AP là average precision, đánh giá xếp hạng trên nhiều ngưỡng. LS là lịch sử 24 giờ.

| Epoch | CE học | CE val | AP XLM-R | AP kết hợp | Recall | FPR | Ngưỡng có LS | Ngưỡng thiếu LS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0,6158 | 0,6385 | 0,5945 | 0,8261 | 17,29% | 0,48% | 0,9644 | 0,9787 |
| 2 | 0,4893 | 0,5859 | 0,6664 | 0,8649 | 28,47% | 0,48% | 0,9181 | 0,9786 |
| 3 | 0,4335 | 0,5735 | 0,7062 | 0,8796 | 27,55% | 0,48% | 0,9143 | 0,9799 |
| 4 | 0,3974 | 0,5759 | 0,7199 | 0,8888 | 30,79% | 0,48% | 0,8936 | 0,9788 |
| 5 | 0,3757 | 0,5554 | 0,7319 | 0,8930 | 32,21% | 0,47% | 0,8938 | 0,9841 |
| 6 | 0,3594 | 0,5581 | 0,7499 | 0,8965 | 30,74% | 0,48% | 0,8721 | 0,9841 |
| 7 | 0,3510 | 0,6091 | 0,7451 | 0,8799 | 29,63% | 0,32% | 0,9065 | 0,9672 |
| 8 | 0,3410 | 0,6297 | 0,7501 | 0,8808 | 29,79% | 0,48% | 0,9135 | 0,9583 |
| 9 | 0,3329 | 0,5679 | 0,7679 | 0,9106 | 42,00% | 0,48% | 0,7627 | 0,9684 |
| 10 | 0,3271 | 0,5533 | 0,7660 | 0,9034 | 34,95% | 0,48% | 0,8903 | 0,9764 |

Loss học giảm đều từ 0,6158 xuống 0,3271. CE validation dao động và tăng rõ ở epoch 7–8, rồi giảm lại. CE kiểm thử của riêng XLM-R đạt 0,5520 ở epoch 2 và tăng lên 0,6071 ở epoch 9, trong khi AP của mạng tăng từ 0,7001 lên 0,7480. Mạng có thể xếp hạng tốt hơn nhưng phạt nặng hơn ở một số dự đoán sai với độ tự tin cao. Đây là dấu hiệu cần theo dõi hiệu chỉnh xác suất và quá khớp. Một lần chạy chưa đủ kết luận có mốc quá khớp cố định.

## 3. So sánh trên cùng 10.000 tin kiểm thử

TP là spam phát hiện đúng. FP là tin hợp lệ bị gắn nhầm. Recall bằng TP chia 3.800, precision bằng TP chia tổng TP và FP, FPR bằng FP chia 6.200. Top 2.000 đếm số spam trong 2.000 tin có điểm cao nhất, giữ thứ tự thời gian khi bằng điểm. Cột cuối đếm báo nhầm trong 580 tin rất khẩn hợp lệ.

| Epoch | TP | FP | Recall | Precision | FPR | AP | Top 2.000 | FP rất khẩn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 584 | 10 | 15,37% | 98,32% | 0,16% | 0,8536 | 1771 | 1 |
| 2 · đối chứng | 1060 | 27 | 27,89% | 97,52% | 0,44% | 0,8867 | 1852 | 1 |
| 3 | 990 | 25 | 26,05% | 97,54% | 0,40% | 0,8868 | 1866 | 1 |
| 4 | 1125 | 32 | 29,61% | 97,23% | 0,52% | 0,8911 | 1884 | 1 |
| 5 | 1129 | 25 | 29,71% | 97,83% | 0,40% | 0,8963 | 1883 | 1 |
| 6 | 1092 | 21 | 28,74% | 98,11% | 0,34% | 0,8971 | 1872 | 1 |
| 7 | 1083 | 28 | 28,50% | 97,48% | 0,45% | 0,8939 | 1853 | 1 |
| 8 | 1082 | 28 | 28,47% | 97,48% | 0,45% | 0,8854 | 1842 | 1 |
| 9 · AP, recall | 1513 | 74 | 39,82% | 95,34% | 1,19% | 0,8921 | 1860 | 1 |
| 10 | 1265 | 41 | 33,29% | 96,86% | 0,66% | 0,8928 | 1869 | 1 |

Ở ngân sách cố định 2.000 lượt, epoch 9 chỉ tăng 8 spam so với epoch 2, còn epoch 5 tăng 31. Mức tăng 453 spam của epoch 9 ở ngưỡng đã chốt đi kèm số lượt bị gắn cờ tăng từ 1.087 lên 1.587. Vì vậy không thể quy toàn bộ mức tăng recall cho chất lượng xếp hạng.

## 4. Vì sao epoch 9 vượt giới hạn báo nhầm?

- Trên validation, epoch 9 nhầm 10/2.011 tin có lịch sử và 20/4.189 tin thiếu lịch sử. Sang test, tỷ lệ tương ứng là 32/2.163 (1,48%) và 42/4.037 (1,04%). Cả hai nhóm đều vượt mục tiêu. Tỷ lệ ở validation sát trần và dựa trên ít lỗi, nên dễ thay đổi khi phân bố câu thay đổi.
- So với epoch 2 trên test, nhóm thiếu lịch sử tăng 36 FP, nhóm có lịch sử tăng 11. Xét theo lĩnh vực, riêng nhóm 5 và 6 tăng 39/47 FP ròng. Đây là hai cách phân chia cùng dữ liệu, không cộng dồn.
- Ở epoch 9, tin báo thông thường trong kịch bản `report` chuyển từ 0/1.526 báo nhầm trên validation sang 17/1.431 trên test. Kịch bản `retry` tăng từ 6/1.155 lên 19/1.349. Đây là số liệu theo toàn bộ kịch bản, khác với hàng chỉ tính lượt gửi lại sau lần đầu ở bảng dưới.
- Ngưỡng nhóm có lịch sử giảm từ 0,9181 ở epoch 2 xuống 0,7627 ở epoch 9. Mỗi epoch có cây và hàm hiệu chỉnh riêng nên không thể coi đây là phép thử chỉ thay ngưỡng. Kết quả cho thấy rủi ro khi chọn ngưỡng trên một lát thời gian và áp dụng cho lát tiếp theo.

Mỗi ô epoch bên dưới là **TP / FP**. Các nhóm lịch sử, khẩn cấp và gửi lại có thể giao nhau.

| Nhóm | Spam | Hợp lệ | Epoch 2 | Epoch 5 | Epoch 6 | Epoch 9 | Epoch 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 · Trật tự công cộng | 500 | 1000 | 93 / 0 | 106 / 1 | 102 / 1 | 145 / 5 | 126 / 3 |
| 2 · Điều kiện ANTT cơ sở | 500 | 1000 | 131 / 1 | 145 / 0 | 138 / 0 | 197 / 2 | 152 / 1 |
| 3 · Tệ nạn xã hội | 500 | 1000 | 119 / 2 | 125 / 2 | 129 / 1 | 176 / 2 | 151 / 2 |
| 4 · Nghi chứa chấp, truy nã | 300 | 700 | 78 / 0 | 72 / 2 | 72 / 1 | 91 / 2 | 86 / 2 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 300 | 700 | 78 / 12 | 90 / 17 | 89 / 12 | 113 / 34 | 106 / 22 |
| 6 · Lừa đảo, ép giá du khách | 500 | 1000 | 150 / 2 | 165 / 0 | 158 / 2 | 225 / 19 | 176 / 4 |
| 7 · Khác | 1200 | 800 | 411 / 10 | 426 / 3 | 404 / 4 | 566 / 10 | 468 / 7 |
| Gộp 1–6 | 2600 | 5400 | 649 / 17 | 703 / 22 | 688 / 17 | 947 / 64 | 797 / 34 |
| Có lịch sử 24 giờ | 2426 | 2163 | 803 / 21 | 856 / 13 | 905 / 19 | 1050 / 32 | 889 / 14 |
| Thiếu lịch sử 24 giờ | 1374 | 4037 | 257 / 6 | 273 / 12 | 187 / 2 | 463 / 42 | 376 / 27 |
| Rất khẩn | 0 | 580 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 |
| Gửi lại sau lần đầu | 0 | 1011 | 0 / 13 | 0 / 6 | 0 / 10 | 0 / 17 | 0 / 6 |
| Gửi lại rất khẩn | 0 | 115 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 |

Epoch 5 giảm tổng FP từ 27 xuống 25 nhưng tăng FP trong sáu lĩnh vực chính từ 17 lên 22, riêng nhóm 5 từ 12 lên 17. Epoch 6 giữ 17 FP trong sáu lĩnh vực nhưng phát hiện ít hơn 70 spam ở nhóm thiếu lịch sử. Mọi mốc đều gắn nhầm một lượt gửi lại rất khẩn. Chỉ nên dùng để hỗ trợ rà soát và giữ nguyên đường tiếp nhận tin gốc.

## 5. Độ bất định của chênh lệch

So từng tin với epoch 2. Với recall, cột thêm và mất tính các spam được phát hiện thêm và bỏ sót thêm. Với FPR, đó là các báo nhầm mới và báo nhầm đã tránh được. Lấy mẫu lại theo cặp 3.000 lần từ 20 khối thời gian 12 giờ, giữ cố định điểm số và ngưỡng. Đơn vị chênh lệch là điểm phần trăm.

| Epoch | So với epoch 2 | Thêm | Mất | Chênh lệch (đpt) | Khoảng 95% (đpt) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5 | RECALL | 256 | 187 | 1,82 | [0,23 đến 3,55] |
| 5 | FPR | 13 | 15 | -0,03 | [-0,29 đến 0,18] |
| 6 | RECALL | 243 | 211 | 0,84 | [-1,18 đến 2,88] |
| 6 | FPR | 10 | 16 | -0,10 | [-0,40 đến 0,13] |
| 9 | RECALL | 564 | 111 | 11,92 | [9,64 đến 14,25] |
| 9 | FPR | 59 | 12 | 0,76 | [0,49 đến 1,05] |
| 10 | RECALL | 418 | 213 | 5,39 | [2,98 đến 7,91] |
| 10 | FPR | 28 | 14 | 0,23 | [-0,03 đến 0,48] |

Epoch 5 phát hiện thêm 256 spam nhưng mất 187 spam từng bắt được. Khoảng biến thiên FPR chứa 0 nên chưa thể kết luận việc giảm hai báo nhầm sẽ lặp lại. Phân tích này không bao gồm biến thiên do khởi tạo, chọn epoch sau khi xem test hoặc nguồn dữ liệu mới. V6 đã dùng tập kiểm thử này. Tỷ lệ spam 38% cũng do thiết kế mô phỏng.

## 6. Bước thử nghiệm tiếp theo

Giữ cố định ba mốc 2, 5, 6 trước khi thu thập tập đánh giá mới. So sánh trên nhiều giai đoạn thời gian và hạt giống. Thử chọn ngưỡng có khoảng dự phòng cho từng nhóm lịch sử, đo FPR theo giai đoạn và ưu tiên recall tại mức lỗi cho phép. Bổ sung các ca dễ nhầm ở nhóm 5–6, tin ngắn, gửi lại hợp lệ và người gửi thiếu lịch sử vào tập học riêng. Dành riêng một tập tin thật đã được kiểm duyệt, chưa dùng để thiết kế dữ liệu hoặc chọn mô hình.

## 7. Tái lập và kiểm chứng

[Nhật ký](artifacts/v7/run/train.json) · [Chỉ số](artifacts/v7/run/comparison.csv) · [Phân nhóm](artifacts/v7/run/slices.csv) · [Chênh lệch](artifacts/v7/run/paired.csv) · [Ngưỡng và hệ số](artifacts/v7/run/config.json) · [Xác minh](artifacts/v7/run/verification.json)

ZIP của Colab có manifest và 19 tệp đã xác minh SHA-256, gồm trọng số phần cập nhật ở epoch 9. [Trọng số epoch 5](artifacts/v7/run/E05.safetensors) được lưu bổ sung. Mỗi checkpoint cần ghép với mô hình gốc theo [manifest](artifacts/v7/run/manifest.json), cây và cấu hình đúng epoch.

Đã đối chiếu dữ liệu, phát lại 10 cây và 300.000 điểm dự đoán, tính lại ngưỡng và chỉ số từ đầu ra đã xuất bằng [mã kiểm tra](v7/check.py). Epoch 2 khớp toàn bộ 30.000 chênh lệch logit, xác suất và quyết định của V6.2. Máy cá nhân chỉ thực hiện kiểm tra và tổng hợp, không fine-tune hoặc chạy lại toàn bộ Transformer. Chưa đo độ trễ CPU và chưa thay đổi mô hình vận hành.
