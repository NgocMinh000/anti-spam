# Kết quả V9 trên dữ liệu mô phỏng

**Các số dưới đây chỉ chứng minh hệ thống chạy đúng cơ chế, không phải độ chính xác trên tin thật.** Dữ liệu do [bộ sinh V9](../v9/data) tạo từ một ngân hàng câu có giới hạn, nên mô hình gặp lại nhiều mẫu câu quen thuộc. Cần một tập kiểm thử tin thật do người gán theo [hướng dẫn](huong-dan-gan-nhan.md) trước khi dùng các con số này để ra quyết định.

Tái lập: `uv run --frozen python -m v9.data.prepare && uv run --frozen python -m v9.evaluate`. Số liệu gốc nằm trong `artifacts/v9/run/metrics.json` và `evaluation.json` (không có trong Git).

## Dữ liệu

- 120.006 tin trong 90 ngày, 40.975 mã người gửi, 19.333 tin rác (16,1%).
- 7 vai người gửi: người dân báo một lần, nhóm cùng báo một vụ, người báo lặp một quán nhiều đêm, người gửi thử, người quảng cáo, người gửi rác thủ công, máy gửi hàng loạt.
- Chia theo thời gian: 30.001 tin khởi động, 54.003 tin học cây, 12.000 hiệu chỉnh, 12.001 chọn ngưỡng, 12.001 kiểm thử. 2.501 họ câu; 46 họ nằm vắt qua hai phần, đều do một đợt gửi hàng loạt cắt ngang ranh giới hoặc do thiếu họ câu dự phòng.

## Tin rác (12.001 tin kiểm thử)

Ngưỡng được chọn trên tập chọn ngưỡng với trần báo nhầm 1%.

| Mô hình | Bắt đúng | Báo nhầm | Bỏ sót | Recall | Precision | FPR | AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ văn bản | 1.600 | 93 | 398 | 80,1% | 94,5% | 0,93% | 0,884 |
| **Kết hợp (dùng khi chạy)** | **1.983** | **58** | **15** | **99,2%** | **97,2%** | **0,58%** | **0,997** |
| Bỏ đặc trưng người gửi | 1.982 | 65 | 16 | 99,2% | 96,8% | 0,65% | 0,997 |
| Bỏ vị trí | 1.980 | 82 | 18 | 99,1% | 96,0% | 0,82% | 0,996 |
| Bỏ văn bản trùng | 1.939 | 7 | 59 | 97,1% | 99,6% | 0,07% | 0,989 |
| Bỏ điểm văn bản | 1.887 | 150 | 111 | 94,4% | 92,6% | 1,50% | 0,979 |
| Bỏ giờ trong ngày | 1.966 | 11 | 32 | 98,4% | 99,4% | 0,11% | 0,993 |

- Tín hiệu hành vi kéo recall từ 80% lên 99%. Lấy điểm văn bản bằng 0 làm mốc, 407 trên 412 tin rác kiểm thử mà riêng văn bản bỏ sót là tin gửi hàng loạt, phần lớn chép nội dung phản ánh thật. Loại này chỉ lộ ra qua tần suất và độ trùng.
- Bỏ văn bản trùng hoặc giờ trong ngày làm giảm AP nhưng lại giảm báo nhầm ở ngưỡng đã chốt. Ngưỡng của từng biến thể được chọn riêng trên tập chọn ngưỡng, nên số báo nhầm phụ thuộc vào ngưỡng. So sánh xếp hạng nên dựa vào AP.
- Recall theo loại rác: quảng cáo, vô nghĩa, báo đùa, xúc phạm đều 100%; gửi hàng loạt 98,2% (813/828).
- Phát lại toàn bộ dòng tin qua `Session`, đúng như khi chạy thật, cho cùng TP, FP, TN, FN với bảng trên.
- Báo nhầm theo nhóm: nhiều nhất ở nhóm 5 (16/990) và nhóm 3 (14/1.984); nhóm 1 và 8 không có.

## 9 nhóm vi phạm (10.003 tin hợp lệ kiểm thử)

| Chỉ số | Giá trị |
|---|---:|
| Nhóm chính đúng | 95,97% |
| Macro-F1 | 0,9645 |
| Nhóm dự đoán nằm trong tập nhãn (chính hoặc phụ) | 100% |
| Đúng trong 2 nhóm cao nhất | 100% |
| Tỷ lệ `confidence = HIGH` (ngưỡng 0,49 chọn cho độ chính xác ≥ 90%) | 99,98% |

F1 từng nhóm: 1: 0,968 · 2: 0,969 · 3: 0,932 · 4: 0,957 · 5: 0,955 · 6: 0,989 · 7: 0,961 · 8: 0,955 · 9: 0,993.

Các nhầm lẫn chính đều là cặp đã ghi trong hướng dẫn gán nhãn: 7 → 3 (157 tin), 3 → 7 (64), 5 → 3 (57), 2 → 4 (34), 8 → 1 (33). Tất cả là tin có hai hành vi, mô hình chọn hành vi phụ làm nhóm chính.

## Hồ sơ người gửi và cảnh báo (tin kiểm thử)

| Vai | Số tin | NONE | WATCH | WARN | BLOCK_SUGGESTED |
|---|---:|---:|---:|---:|---:|
| Người dân báo một lần | 5.210 | 5.210 | 0 | 0 | 0 |
| Nhóm cùng báo một vụ | 2.187 | 2.187 | 0 | 0 | 0 |
| Người báo lặp nhiều đêm | 1.983 | 1.983 | 0 | 0 | 0 |
| Người gửi thử | 146 | 145 | 1 | 0 | 0 |
| Người quảng cáo (một tin) | 93 | 93 | 0 | 0 | 0 |
| Người gửi rác thủ công | 1.554 | 726 | 450 | 368 | 10 |
| Máy gửi hàng loạt | 828 | 214 | 57 | 314 | 243 |

- Không có người gửi hợp lệ nào bị cảnh báo, kể cả người báo lặp một quán nhiều đêm và nhóm nhiều người cùng báo trong 1 giờ.
- Tin `NONE` của người gửi rác chủ yếu là tin đầu tiên của họ, và tin của các máy đổi mã người gửi sau mỗi tin. Với loại máy này, hồ sơ người gửi không giúp được; bộ lọc dựa vào văn bản trùng và vị trí.

## Vận hành

- Chấm một tin trong phiên đã có lịch sử: khoảng 3,2 ms trên một lõi CPU.
- Phát lại 120.006 tin: 33 giây. Học và chạy 5 phép bỏ đặc trưng: khoảng 3 phút.

## Việc tiếp theo

1. Gán nhãn một tập tin thật làm tập kiểm thử cuối. Đây là việc quan trọng nhất.
2. Chỉnh ngưỡng cảnh báo và trần báo nhầm theo năng lực duyệt của cán bộ.
3. P4: SetFit hoặc PhoBERT cho văn bản khi có nhãn thật, so sánh với TF-IDF ở bảng trên.
4. Bản Redis của kho hành vi nếu chạy nhiều máy.
