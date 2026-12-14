"""Render the verified V7 experiment report. Uses the frozen execution of 14 Dec 2026."""
from tables import *
first,second,domains,diff=tables()
assert pick['kept']==['E09'] and test['E09']['tp']=='1513'
assert json.loads((out/'verification.json').read_text())['max_probability_difference']==0
report=f"""# V7 · Tăng số epoch của XLM-R có giúp lọc tin rác?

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

{first}

Loss học giảm đều từ 0,6158 xuống 0,3271. CE validation dao động và tăng rõ ở epoch 7–8, rồi giảm lại. CE kiểm thử của riêng XLM-R đạt 0,5520 ở epoch 2 và tăng lên 0,6071 ở epoch 9, trong khi AP của mạng tăng từ 0,7001 lên 0,7480. Mạng có thể xếp hạng tốt hơn nhưng phạt nặng hơn ở một số dự đoán sai với độ tự tin cao. Đây là dấu hiệu cần theo dõi hiệu chỉnh xác suất và quá khớp. Một lần chạy chưa đủ kết luận có mốc quá khớp cố định.

## 3. So sánh trên cùng 10.000 tin kiểm thử

TP là spam phát hiện đúng. FP là tin hợp lệ bị gắn nhầm. Recall bằng TP chia 3.800, precision bằng TP chia tổng TP và FP, FPR bằng FP chia 6.200. Top 2.000 đếm số spam trong 2.000 tin có điểm cao nhất, giữ thứ tự thời gian khi bằng điểm. Cột cuối đếm báo nhầm trong 580 tin rất khẩn hợp lệ.

{second}

Ở ngân sách cố định 2.000 lượt, epoch 9 chỉ tăng 8 spam so với epoch 2, còn epoch 5 tăng 31. Mức tăng 453 spam của epoch 9 ở ngưỡng đã chốt đi kèm số lượt bị gắn cờ tăng từ 1.087 lên 1.587. Vì vậy không thể quy toàn bộ mức tăng recall cho chất lượng xếp hạng.

## 4. Vì sao epoch 9 vượt giới hạn báo nhầm?

- Trên validation, epoch 9 nhầm 10/2.011 tin có lịch sử và 20/4.189 tin thiếu lịch sử. Sang test, tỷ lệ tương ứng là 32/2.163 (1,48%) và 42/4.037 (1,04%). Cả hai nhóm đều vượt mục tiêu. Tỷ lệ ở validation sát trần và dựa trên ít lỗi, nên dễ thay đổi khi phân bố câu thay đổi.
- So với epoch 2 trên test, nhóm thiếu lịch sử tăng 36 FP, nhóm có lịch sử tăng 11. Xét theo lĩnh vực, riêng nhóm 5 và 6 tăng 39/47 FP ròng. Đây là hai cách phân chia cùng dữ liệu, không cộng dồn.
- Ở epoch 9, tin báo thông thường trong kịch bản `report` chuyển từ 0/1.526 báo nhầm trên validation sang 17/1.431 trên test. Kịch bản `retry` tăng từ 6/1.155 lên 19/1.349. Đây là số liệu theo toàn bộ kịch bản, khác với hàng chỉ tính lượt gửi lại sau lần đầu ở bảng dưới.
- Ngưỡng nhóm có lịch sử giảm từ 0,9181 ở epoch 2 xuống 0,7627 ở epoch 9. Mỗi epoch có cây và hàm hiệu chỉnh riêng nên không thể coi đây là phép thử chỉ thay ngưỡng. Kết quả cho thấy rủi ro khi chọn ngưỡng trên một lát thời gian và áp dụng cho lát tiếp theo.

Mỗi ô epoch bên dưới là **TP / FP**. Các nhóm lịch sử, khẩn cấp và gửi lại có thể giao nhau.

{domains}

Epoch 5 giảm tổng FP từ 27 xuống 25 nhưng tăng FP trong sáu lĩnh vực chính từ 17 lên 22, riêng nhóm 5 từ 12 lên 17. Epoch 6 giữ 17 FP trong sáu lĩnh vực nhưng phát hiện ít hơn 70 spam ở nhóm thiếu lịch sử. Mọi mốc đều gắn nhầm một lượt gửi lại rất khẩn. Chỉ nên dùng để hỗ trợ rà soát và giữ nguyên đường tiếp nhận tin gốc.

## 5. Độ bất định của chênh lệch

So từng tin với epoch 2. Với recall, cột thêm và mất tính các spam được phát hiện thêm và bỏ sót thêm. Với FPR, đó là các báo nhầm mới và báo nhầm đã tránh được. Lấy mẫu lại theo cặp 3.000 lần từ 20 khối thời gian 12 giờ, giữ cố định điểm số và ngưỡng. Đơn vị chênh lệch là điểm phần trăm.

{diff}

Epoch 5 phát hiện thêm 256 spam nhưng mất 187 spam từng bắt được. Khoảng biến thiên FPR chứa 0 nên chưa thể kết luận việc giảm hai báo nhầm sẽ lặp lại. Phân tích này không bao gồm biến thiên do khởi tạo, chọn epoch sau khi xem test hoặc nguồn dữ liệu mới. V6 đã dùng tập kiểm thử này. Tỷ lệ spam 38% cũng do thiết kế mô phỏng.

## 6. Bước thử nghiệm tiếp theo

Giữ cố định ba mốc 2, 5, 6 trước khi thu thập tập đánh giá mới. So sánh trên nhiều giai đoạn thời gian và hạt giống. Thử chọn ngưỡng có khoảng dự phòng cho từng nhóm lịch sử, đo FPR theo giai đoạn và ưu tiên recall tại mức lỗi cho phép. Bổ sung các ca dễ nhầm ở nhóm 5–6, tin ngắn, gửi lại hợp lệ và người gửi thiếu lịch sử vào tập học riêng. Dành riêng một tập tin thật đã được kiểm duyệt, chưa dùng để thiết kế dữ liệu hoặc chọn mô hình.

## 7. Tái lập và kiểm chứng

[Nhật ký](artifacts/v7/run/train.json) · [Chỉ số](artifacts/v7/run/comparison.csv) · [Phân nhóm](artifacts/v7/run/slices.csv) · [Chênh lệch](artifacts/v7/run/paired.csv) · [Ngưỡng và hệ số](artifacts/v7/run/config.json) · [Xác minh](artifacts/v7/run/verification.json)

ZIP của Colab có manifest và 19 tệp đã xác minh SHA-256, gồm trọng số phần cập nhật ở epoch 9. [Trọng số epoch 5](artifacts/v7/run/E05.safetensors) được lưu bổ sung. Mỗi checkpoint cần ghép với mô hình gốc theo [manifest](artifacts/v7/run/manifest.json), cây và cấu hình đúng epoch.

Đã đối chiếu dữ liệu, phát lại 10 cây và 300.000 điểm dự đoán, tính lại ngưỡng và chỉ số từ đầu ra đã xuất bằng [mã kiểm tra](v7/check.py). Epoch 2 khớp toàn bộ 30.000 chênh lệch logit, xác suất và quyết định của V6.2. Máy cá nhân chỉ thực hiện kiểm tra và tổng hợp, không fine-tune hoặc chạy lại toàn bộ Transformer. Chưa đo độ trễ CPU và chưa thay đổi mô hình vận hành.
"""
(out.parents[2]/'KET-QUA-V7.md').write_text(report)
