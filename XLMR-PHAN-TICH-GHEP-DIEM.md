# Vì sao XLM-R phát hiện 17/27 lượt spam mới, còn LightGBM chỉ phát hiện 1/27?

[Notebook Colab đã chạy](https://colab.research.google.com/drive/1-rVjUWVaqVFTj3guLErc9eaos35njifE) · [Notebook nguồn](XLMR_Fusion_Audit_T4.ipynb) · [Kết quả](artifacts/fusion-t4/metrics.csv) · [Dự đoán](artifacts/fusion-t4/predictions.csv) · [Gói mô hình và nhật ký](artifacts/fusion-t4/XLMR_Fusion_T4_20261213_024841.zip)

**Kết luận.** Trên bộ mô phỏng V2, cây đã học cách dựa mạnh vào điểm của bộ phân loại TF-IDF và các dấu hiệu của mẫu câu quen thuộc. Khi những tín hiệu đó yếu, điểm XLM-R cao vẫn không đủ đưa tin lên đầu danh sách. Bỏ riêng điểm TF-IDF khỏi đầu vào và học lại cây khôi phục đúng cả 16 lượt bị mất. Còn 11 lượt báo lại hợp lệ bị gắn nhầm. Nên giữ XLM-R độc lập làm kênh rà soát nội dung và dùng cây đã sửa để xem xét hành vi. Chưa có căn cứ để tự động loại tin.

![Đối chiếu điểm của 27 lượt theo ba cấu hình](artifacts/fusion-t4/cases27.svg)

## 1. Đếm theo câu và theo lượt

[27 dòng dữ liệu](artifacts/fusion-t4/cases27.csv) thuộc bốn nội dung gốc sau khi gộp biến thể dấu chấm than. Các giá trị là số lượt gắn cờ.

| Nội dung | Lượt | XLM-R | Ghép cũ | Ghép bỏ điểm TF-IDF |
|---|---:|---:|---:|---:|
| Bấm nhầm bỏ qua nha | 13 | 13 | 0 | 13 |
| Kiểm tra nút gửi có chạy không | 3 | 3 | 0 | 3 |
| qwertyuiop | 10 | 0 | 0 | 0 |
| Mở thẻ tín dụng miễn phí tặng voucher | 1 | 1 | 1 | 1 |
| Tổng | 27 | 17 | 1 | 17 |

Như vậy theo nội dung gốc, tỷ lệ lần lượt là 3/4, 1/4 và 3/4. Sự khác biệt chỉ nằm ở hai câu. Bộ sinh coi bấm nhầm và thử chức năng là spam. Khi áp dụng thật nên tách tin gửi nhầm và tin thiếu thông tin khỏi quảng cáo hay lạm dụng cố ý. Điểm này cũng không xác minh tính có thật của một sự kiện.

## 2. Phân biệt lỗi xếp hạng, hiệu chỉnh và chọn ngưỡng

- Sau fine-tune lại trên Tesla T4, chênh lệch lớn nhất giữa điểm XLM-R và điểm ngoài mẫu đã lưu bằng 0. Dùng điểm lưu để cô lập thay đổi ở tầng ghép. Xác suất của cả hai cấu hình gốc trên 240 tin đều trùng lần trước. Kiểm tra lại các ngưỡng từ đầu trên tập chọn ngưỡng riêng.
- 16 lượt bị mất có điểm XLM-R từ 0,6663 đến 0,8521, đều trên ngưỡng 0,5957. Cây hạ điểm của chúng xuống 0,0100–0,3147, thấp hơn ngưỡng 0,6682. Cả hai hàm sigmoid có hệ số dương nên giữ thứ tự xếp hạng trong từng mô hình. Mỗi mô hình có thang điểm riêng.
- Với cùng ngân sách 62 lượt xếp cao nhất, XLM-R bắt 17/27 và gắn nhầm 3 tin. Cây cũ bắt 1/27 và gắn nhầm 9 tin. Hạng tốt nhất khi đồng điểm của nhóm bị mất chuyển từ khoảng 32–41 sang 81–162. Cây bỏ TF-IDF bắt 13/27 ở cùng 62 lượt, gắn nhầm 6 tin. Kết quả 17/27 của cây mới dùng 80 lượt, vì vậy cần cân nhắc sức duyệt.
- Nếu chỉ hạ ngưỡng của cây cũ xuống 0,5957 hoặc 0,5, kết quả vẫn là 1/27. Để lấy lại ít nhất một lượt đã mất phải chấp nhận tối thiểu 20 tin hợp lệ bị gắn nhầm. Muốn lấy đủ 16 lượt sẽ gắn nhầm 67/145 tin. Đây là phép chẩn đoán sau kiểm thử, không dùng để chọn ngưỡng vận hành. [Số liệu xếp hạng](artifacts/fusion-t4/ranking.csv)

## 3. Cây đã học gì?

Điểm text_margin là đầu ra của Logistic Regression học từ TF-IDF ký tự và từ. Điểm sms_margin là chênh lệch hai logit của XLM-R fine-tune. Trong kiến trúc cũ, LightGBM có thể chia dữ liệu theo bất kỳ cột nào trong 25 cột. Không có quy tắc buộc cây giữ một cảnh báo từ mạng.

**Lệch phân bố.** Ở 1.080 tin học cây, 694 lượt có chuỗi giống hệt chuỗi đã gặp trong phần học của mô hình văn bản tương ứng. Trong tập chọn ngưỡng, con số này là 161/240. Khi sang kiểm thử chỉ còn 118/240. Điểm TF-IDF dương với 301/423 spam học cây, 65/90 spam chọn ngưỡng, nhưng chỉ 1/27 spam mẫu mới và 0/16 lượt bị mất. Tỷ lệ lặp và cách sinh mẫu khiến tín hiệu từ vựng dễ được ưu tiên. [Phân bố](artifacts/fusion-t4/distribution.csv)

**Tầm quan trọng toàn cục.** Cột TF-IDF chiếm 76,79% tổng mức giảm hàm mất mát do chia nhánh và được chọn ở gốc 105/160 cây. XLM-R tương ứng 2,33% và 7/160 cây. Đây là thống kê về cách cây chia dữ liệu, không thể đọc như trọng số cố định khi dự đoán từng tin.

**Đóng góp cục bộ.** TreeSHAP phân rã điểm thô của cây trước hiệu chỉnh. Cột khác gồm tất cả đặc trưng trừ hai điểm văn bản. Số âm làm giảm điểm nghi spam. Điểm nền −1,606, ngưỡng trên thang điểm thô xấp xỉ +2,387.

| Nhóm bị mất | TF-IDF | XLM-R | Các cột khác | Điểm thô trung bình |
|---|---:|---:|---:|---:|
| Bấm nhầm, 13 lượt | +0,009 | +0,479 | −1,155 | −2,273 |
| Kiểm tra nút gửi, 3 lượt | −4,898 | +0,287 | −1,012 | −7,229 |
| Cả 16 lượt | −0,911 | +0,443 | −1,128 | −3,202 |

Với câu thử nút gửi, điểm TF-IDF kéo xuống rất mạnh. Với câu bấm nhầm, đóng góp trực tiếp trung bình của TF-IDF gần 0. Điểm nền và các biến còn lại kéo xuống nhiều hơn. Trên 16 lượt, số người sử dụng cùng mẫu trong 24 giờ đóng góp trung bình −0,871. Không nên gán mọi lỗi cho riêng TF-IDF. [Đóng góp từng cột](artifacts/fusion-t4/contributions.csv)

**Thay một giá trị, giữ nguyên cây.** Khi thay riêng điểm TF-IDF bằng phân vị 90 của phần học cây, cả 16 điểm dự đoán tăng lên 0,8825–0,9579. Thay bằng trung vị không khôi phục lượt nào. Đặt điểm XLM-R ở phân vị 90 giữ nguyên cả 16 đầu ra. Thí nghiệm cho thấy độ nhạy theo từng cột và tương tác giữa các nhánh. Các tổ hợp điểm giả định có thể không xuất hiện tự nhiên, nên không dùng phép thay này khi suy luận.

## 4. Thử nghiệm lại trên Colab

Giữ nguyên bốn mốc 600, 960, 1.320, 1.680 và thứ tự tin. Mỗi lượt fine-tune từ XLM-R gốc trên khối 12 và đầu phân loại trong hai epoch. Cây học 1.080 điểm ngoài mẫu theo thời gian, sigmoid học trên 240 tin tiếp theo, 240 tin chọn ngưỡng tối đa recall với FPR ≤ 1%, 240 tin cuối kiểm thử. Tập chọn ngưỡng có 150 tin hợp lệ nên được phép gắn nhầm tối đa một tin. Cấu hình hai luồng dùng 0,5% mỗi nhánh nên không chấp nhận báo nhầm trên phần này. Các ngưỡng không thay đổi khi sang tập 80 câu.

Bộ [80 câu viết thêm](colab/challenge.txt) gồm 40 tin hợp lệ, 40 spam. Mỗi câu chỉ xuất hiện một lần, mỗi người dùng mới gửi một tin, thiếu GPS. Tin spam gồm 16 câu thử, 8 chuỗi nhiễu và 16 quảng cáo. Tin hợp lệ gồm 16 báo cáo, 8 tin khẩn và 16 phản ánh có nhắc tới quảng cáo hoặc lừa đảo. Nạp lại khối XLM-R vừa lưu để chấm tập này. Đây là kiểm tra bổ sung do người làm thí nghiệm soạn sau khi đã thấy lỗi V2. Chưa kiểm chứng trên dữ liệu thực hoặc các chiến dịch gửi lặp mới.

| Cấu hình | Bắt /95 | Nhầm /145 | Spam mới /27 | AP V2 | Bắt mới /40 | Nhầm mới /40 |
|---|---:|---:|---:|---:|---:|---:|
| XLM-R riêng | 59 | 3 | 17 | 0,872 | 19 | 0 |
| Cây ghép cũ | 53 | 12 | 1 | 0,870 | 13 | 2 |
| Cây cơ sở không XLM-R | 54 | 11 | 1 | 0,861 | 14 | 2 |
| Cây bỏ điểm TF-IDF | 69 | 11 | 17 | 0,923 | 20 | 1 |
| Cây chỉ nhận điểm XLM-R | 54 | 1 | 16 | 0,866 | 15 | 0 |
| Cây bắt buộc đơn điệu theo XLM-R | 54 | 13 | 1 | 0,875 | 13 | 2 |
| Cây chỉ nhận hai điểm văn bản | 41 | 0 | 0 | 0,897 | 5 | 0 |
| Trung bình hai xác suất | 58 | 14 | 5 | 0,878 | 23 | 2 |
| Lấy xác suất lớn hơn | 70 | 12 | 17 | 0,872 | 22 | 2 |
| Hai luồng, duyệt khi ít nhất một nhánh báo | 69 | 12 | 17 | — | 24 | 2 |

Ghép muộn dùng XLM-R và mô hình cơ sở 24 cột có cả TF-IDF. Hai luồng trả về nhóm xử lý nên không có một điểm xếp hạng chung để tính AP. Ràng buộc đơn điệu cho phép cây giữ điểm gần như không đổi khi XLM-R tăng. Cây một cột học hàm bậc thang của điểm XLM-R nên có thể tạo đồng hạng và thay đổi kết quả khi chọn ngưỡng.

**Hạn chế thực tế.** Cây bỏ TF-IDF xếp hạng tốt nhất trên V2 và bộ 80 câu (AP 0,908). Trên V2, cây bắt thêm 17 spam và mất 1 spam so với cây cũ. Cả 11 tin nhầm đều là lượt báo lại hợp lệ. Trên bộ 80 câu, tin nhầm duy nhất là “có người nằm giữa đường không cử động”. Mô hình hai luồng tìm được 24/40 spam nhưng gắn cờ 2 tin hợp lệ, gồm “day dien dut roi xuong duong”. Đây là lý do không cho phép cờ spam chặn quy trình tiếp nhận.

## 5. Kiến trúc đề xuất để chạy thử song song với người duyệt

```mermaid
flowchart TD
    A[Tin đến] --> U[Kiểm tra khẩn cấp độc lập]
    U -->|Có dấu hiệu khẩn| H[Ưu tiên tiếp nhận ngay]
    A --> X[XLM-R tinh chỉnh]
    A --> B[TF-IDF và đặc trưng lịch sử]
    B --> L[LightGBM cơ sở]
    X --> S[Hiệu chỉnh và ngưỡng nội dung]
    L --> T[Hiệu chỉnh và ngưỡng nhánh cơ sở]
    S --> R{Đối chiếu hai cờ}
    T --> R
    R -->|Cùng báo| D[Duyệt ưu tiên]
    R -->|Chỉ XLM-R| E[Kiểm tra nội dung và trích dẫn]
    R -->|Chỉ cơ sở| F[Kiểm tra gửi lại và chiến dịch]
    R -->|Không báo| G[Tiếp nhận thường]
    X --> Z[Cây bỏ điểm TF-IDF chạy đối chứng]
    A --> Y[23 đặc trưng ngoài điểm TF-IDF]
    Y --> Z
```

Quy trình ưu tiên khẩn cấp và điều phối con người là đề xuất nghiệp vụ, chưa được đánh giá như một hệ thống hoàn chỉnh. Quyết định hai luồng đã được thử trên Colab. Trên V2, cả hai nhánh cùng báo 43 spam và 0 tin hợp lệ. Riêng XLM-R báo 16 spam và 3 tin hợp lệ có trích dẫn. Riêng nhánh cơ sở báo 10 spam và 9 tin báo lại hợp lệ. Hãy giữ các hàng đợi tách biệt vì chi phí sai khác nhau. Không yêu cầu đồng thuận mới cho duyệt, cách đó chỉ còn 1/27 spam mới.

Nếu ngân sách duyệt hạn chế, ưu tiên XLM-R riêng làm đối chứng chính. Nếu cần phục hồi nhóm phát tán lại, đánh giá cây bỏ TF-IDF song song. Với dữ liệu thật, cần tách theo thời gian và chiến dịch, loại trùng khi tính chỉ số theo sự việc, đo FPR riêng cho tin khẩn, tỷ lệ báo lại và số tin phải duyệt mỗi ngày. Chưa đo độ trễ CPU cho cấu hình mới và chưa thay mô hình đang dùng.

## 6. Tái lập và kiểm tra

[Thiết lập](artifacts/fusion-t4/config.json) · [Nhật ký GPU](artifacts/fusion-t4/manifest.json) · [Chương trình kiểm tra](colab/verify_fusion.py)

Notebook đã chứa dữ liệu mô phỏng, token và điểm đối chiếu. Chạy toàn bộ trên Colab T4 để tạo ZIP mới. ZIP lưu phần trọng số đã cập nhật, cần checkpoint gốc theo manifest và đúng tokenizer để suy luận. Không nạp trực tiếp ZIP vào lệnh predict cũ. Dùng lệnh dưới đây tại thư mục dự án để kiểm tra gói đã tải, không huấn luyện lại.

```bash
python3 colab/verify_fusion.py artifacts/fusion-t4/XLMR_Fusion_T4_20261213_024841.zip 3537f5364b49fa0058a6704ed77129bae033b2eb17683ca34e6eab9a47b4e26b
```
