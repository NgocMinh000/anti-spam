# Phát hiện spam trong tin báo tiếng Việt khi chỉ có văn bản, tọa độ và thời điểm gửi

**Nghiên cứu thực nghiệm V4 · 100.000 lượt mô phỏng · 7 lĩnh vực · XLM-R và LightGBM**

[Notebook chạy trên Colab](https://colab.research.google.com/drive/1ZM_FuUEgIlks-DTI8Fl5ma5xpUYLzW3T) · [Dữ liệu chỉ có bốn cột](artifacts/v4/inputs.csv) · [Kết quả đầy đủ](artifacts/v4/metrics.csv) · [Ba mô hình cây và tham số hiệu chỉnh](artifacts/v4/AntiSpam_V4_FourInputs.zip)

## Tóm tắt

**Câu hỏi.** Có thể phân biệt một tin báo với spam đến mức nào khi không biết người gửi, loại nội dung, hành vi, mức khẩn cấp hay lĩnh vực của tin đang đến?

**Phương pháp.** Giữ nguyên thứ tự 100.000 lượt V3 để so trên cùng dữ liệu. Chỉ cấp `text`, `longtitude`, `latitude` và `timestamp`. Dùng lại điểm ngoài mẫu của XLM-R nhị phân đã tinh chỉnh trên Colab T4. Huấn luyện mới ba mô hình LightGBM trên Colab. Kiểm tra riêng trường hợp chỉ có một tin và trường hợp hệ thống lưu được lịch sử ẩn danh của các tin trước. Mỗi mô hình chọn một ngưỡng chung trên tập validation với tỷ lệ gắn nhầm tin hợp lệ tối đa 1%.

**Kết quả.** Trong 10.000 lượt kiểm thử, bản từng tin bắt 998/3.844 spam. Bản có lịch sử bắt 1.057/3.844, cả hai cùng nhầm 59/6.156 tin hợp lệ. Tuy nhiên, **1.051 trong số 1.057 lượt bắt đúng thuộc lĩnh vực 7**. Sáu lĩnh vực đầu chỉ bắt được 6/1.137. Recall gộp đạt 27,50%, còn trung bình recall của bảy lĩnh vực khi mỗi lĩnh vực có trọng số bằng nhau chỉ đạt 6,09%.

**Kết luận.** Lịch sử ẩn danh cải thiện xếp hạng. Nó chưa đủ để phân biệt đáng tin cậy việc nhiều người cùng báo một vụ với hành vi cố tình phát tán lại một tin có vẻ hợp lệ. Chỉ nên thử xếp hàng để con người xem xét. Không tự động chặn, hạ ưu tiên hay suy ra tính xác thực của sự việc.

> **Cách đọc kiến trúc.** Bốn trường là dữ liệu quan sát. Bảy lĩnh vực là cách chia tập để đo. Hai unit là hai logit của bộ phân loại văn bản. Cây trả một điểm thực và bộ hiệu chỉnh trả một xác suất spam. Một bản ghi mới không phải mang theo bất kỳ nhãn nào.

*Gợi ý đọc tệp Markdown trong trình xem hỗ trợ Mermaid và công thức LaTeX để hiện đủ sáu sơ đồ và các phương trình.*

### Mục lục

1. [Câu hỏi, đầu vào và vai trò của nhãn](#s1)
2. [Dữ liệu và bảy lĩnh vực](#s2)
3. [Toàn cảnh kiến trúc suy luận](#s3)
4. [XLM-R từ ký tự tới hai logit](#s4)
5. [Lịch sử ẩn danh, thời gian và không gian](#s5)
6. [LightGBM, xác suất và quyết định](#s6)
7. [Quy trình huấn luyện theo thời gian](#s7)
8. [Phép đo và kết quả so sánh](#s8)
9. [Sai số theo lĩnh vực, ngưỡng và tải duyệt](#s9)
10. [Lần theo từng phép tính của một tin](#s10)
11. [Chẩn đoán, giới hạn và hướng cải tiến](#s11)
12. [Tái lập và kiểm toán](#s12)

<a id="s1"></a>
## 1. Câu hỏi, đầu vào và vai trò của nhãn

### 1.1. Đơn vị dự đoán

Mỗi lần gửi là một quan sát $x_i=(s_i,\lambda_i,\phi_i,t_i)$. Với một tin độc lập, mô hình ước lượng $P(Y_i=1\mid x_i)$. Với luồng tin, mô hình ước lượng $P(Y_i=1\mid x_i,H_i)$, trong đó $H_i$ chỉ chứa những lần gửi có thời điểm trong $[t_i-86400,t_i)$, mỗi lần cũng có đúng bốn trường. Hai bài toán khác nhau về khả năng lưu trạng thái.

| Tên trường ngoài hệ thống | Kiểu và đơn vị | Quy tắc thực nghiệm |
|---|---|---|
| `text` | Chuỗi Unicode tiếng Việt | Bắt buộc có nội dung sau khi bỏ khoảng trắng hai đầu để kiểm tra. Giữ chuỗi gốc khi tính đặc trưng. |
| `longtitude` | Số độ kinh, từ −180 đến 180 | Giữ đúng cách viết người dùng yêu cầu. Cột nguồn `longitude` được đổi tên khi xuất. Không nhận đồng thời hai tên. |
| `latitude` | Số độ vĩ, từ −90 đến 90 | Tọa độ thiết bị khi gửi. Không giả định đây là vị trí sự việc. |
| `timestamp` | Số nguyên không âm, giây Unix | Sắp tăng dần. Cùng giây dùng chung ảnh chụp lịch sử. Giờ trong ngày tính theo UTC+7. |

Nếu một trong hai tọa độ trống hoặc null, coi cả cặp là thiếu. Nếu có đủ hai số nhưng ngoài miền hợp lệ, trả lỗi dữ liệu. Không tự thay tọa độ thiếu bằng (0, 0). Phải chuyển mili giây về giây trước khi gọi, bộ đọc thử nghiệm chưa tự nhận biết sai đơn vị. Chuỗi trắng, thời gian sai định dạng và trường thừa đều bị từ chối ở bộ tạo đặc trưng. Lỗi đầu vào không phải bằng chứng spam.

```json
{
  "text": "mấy xe máy nẹt pô chạy vòng vòng trước cửa khoa nhi nãy giờ (phường 33)",
  "longtitude": 109.119436,
  "latitude": 12.183985,
  "timestamp": 1777751627
}
```

### 1.2. Phân biệt dữ liệu thấy khi dự đoán với đáp án để nghiên cứu

| Thành phần | Có trong yêu cầu dự đoán? | Được dùng ở đâu? |
|---|---|---|
| Bốn trường trên | Có | Mã hóa văn bản, tính đặc trưng, cập nhật lịch sử nếu dùng bản có trạng thái |
| Mã người gửi, số người khác nhau, lịch sử từng người | Không | Loại khỏi V4, không dựng danh tính thay thế từ GPS |
| Loại nội dung, hành vi, mức khẩn | Không | Không dùng làm đầu vào, đích học phụ, đầu ra phụ hay điều kiện chọn ngưỡng của V4 |
| Lĩnh vực 1–7 | Không | Thống kê phân bổ và kiểm toán sau khi đã chấm điểm. Không định tuyến, chọn mô hình hay đặt ngưỡng theo lĩnh vực |
| Đáp án nhị phân $y$ | Không | Đích huấn luyện và đối chiếu ngoại tuyến. 1 là spam theo mô phỏng, 0 là lượt còn lại |
| Mã sự việc, họ mẫu, tập chia, số dòng | Không | Bộ sinh cũ kiểm tra tách tập. V4 dùng thứ tự hàng để đối chiếu tệp, không biến số thứ tự thành đặc trưng |

**Giả định nghiên cứu.** Dựa trên thông tin trước đây rằng có dữ liệu đã gán nhãn, thí nghiệm giữ duy nhất đáp án spam/không spam ở tệp riêng. Nếu thực tế cũng không có đáp án nhị phân để học, bảy tỷ lệ lĩnh vực không xác định được tin nào là spam. Mục 9.5 đo thêm một quy tắc hoàn toàn không cần học nhãn. Muốn đo precision hay recall thực địa vẫn cần mẫu đã được con người xác nhận.

### 1.3. Những gì thay đổi so với V3

| Khối | V3 đã thử | V4 được tính lại |
|---|---|---|
| Văn bản | Nhánh nhị phân 2 lớp hoặc đa nhiệm 7 loại nội dung và 4 mức khẩn | Chỉ nhánh nhị phân 2 lớp, giữ điểm đã tính từ văn bản |
| Hành vi | Có biến thể LightGBM 6 lớp, nhiều biến theo người dùng | Bỏ đầu 6 lớp và mọi phép nối người dùng |
| Ghép | Cây cũ có 25 đầu vào gồm 24 đặc trưng và một điểm XLM-R. Biến thể bỏ TF-IDF còn 24 | Học lại cây 8, 14 và 21 đặc trưng. Không dùng TF-IDF, không điền 0 vào cột người dùng của cây cũ |
| Khẩn cấp | Một đầu dự đoán riêng và thử nghiệm từ khóa | Không huấn luyện, không dự đoán, không lập hàng khẩn bằng điểm spam |
| Lĩnh vực | Lát cắt đánh giá | Vẫn chỉ là lát cắt. Bảy loại nội dung V3 khác bảy lĩnh vực nghiệp vụ |

<a id="s2"></a>
## 2. Dữ liệu và bảy lĩnh vực

### 2.1. Nguồn và quy ước đáp án

Đây là **phép chiếu lại cùng 100.000 lượt mô phỏng**. V4 giữ nguyên câu, tọa độ, thời điểm, thứ tự và đáp án nhị phân để không thay cả mẫu kiểm thử lẫn kiến trúc cùng lúc. Bộ sinh V3 bắt đầu từ 350 câu nghiệp vụ và 205 câu bổ trợ, biến đổi địa danh, tiền tố, hậu tố, chữ viết tắt, dấu tiếng Việt, trích dẫn, nhiễu và các kịch bản gửi nhiều lần. Nguồn dùng seed 913 để tách họ câu, 37019 để sinh lượt. Có 20 khối thời gian, mỗi khối 5.000 lượt trải trên năm ngày mô phỏng.

Đáp án kế thừa quy tắc của bộ sinh. Một lượt được đánh dấu spam nếu kịch bản là quảng cáo, lừa đảo, thử ứng dụng, vô nghĩa **hoặc** bị mô phỏng là phát tán lạm dụng. Tin thiếu thông tin hoặc ngoài phạm vi có thể vẫn được gán 0. Phản ánh trích dẫn quảng cáo cũng có thể hợp lệ. Việc gán đáp án diễn ra trước khi tạo tệp bốn cột. Mô hình V4 không đọc các trường mô tả kịch bản. Quy ước này vẫn ảnh hưởng đến điều mà mô hình được yêu cầu học.

| Lĩnh vực theo yêu cầu | Học | Hiệu chỉnh | Chọn ngưỡng | Kiểm thử | Tổng | Spam toàn bộ |
|---|---:|---:|---:|---:|---:|---:|
| 1 · Gây rối trật tự công cộng | 8.668 | 1.281 | 1.239 | 1.261 | 12.449 | 2.381 |
| 2 · Vi phạm điều kiện ANTT của cơ sở | 6.540 | 964 | 975 | 947 | 9.426 | 1.617 |
| 3 · Tệ nạn xã hội (ma túy, mại dâm, cờ bạc) | 8.407 | 1.172 | 1.157 | 1.182 | 11.918 | 2.156 |
| 4 · Nghi chứa chấp tội phạm, đối tượng truy nã | 4.853 | 729 | 732 | 740 | 7.054 | 1.354 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 4.908 | 639 | 717 | 666 | 6.930 | 1.329 |
| 6 · Lừa đảo, ép giá du khách | 7.743 | 1.100 | 1.096 | 992 | 10.931 | 2.223 |
| 7 · Khác / ngoài phạm vi | 28.881 | 4.115 | 4.084 | 4.212 | 41.292 | 25.332 |
| **Tổng** | **70.000** | **10.000** | **10.000** | **10.000** | **100.000** | **36.392** |

Không có yêu cầu về tỷ lệ đều nhau hay tỷ lệ thực địa. Giữ tỷ lệ quan sát của V3 và báo thêm trung bình theo lĩnh vực. Nếu hệ thống thực chỉ biết tỷ lệ tổng mà không biết lĩnh vực từng dòng, chỉ có thể lập bảng theo miền trên một tập kiểm định được phân loại riêng.

### 2.2. Chất lượng dữ liệu

| Tập | Hàng, tính từ 1 | Spam | Hợp lệ theo đáp án | Chuỗi khác nhau | Thiếu GPS |
|---|---|---:|---:|---:|---:|
| Học | 1–70.000 | 25.305 | 44.695 | 37.801 | 12.574 |
| Hiệu chỉnh | 70.001–80.000 | 3.630 | 6.370 | 5.662 | 1.832 |
| Chọn ngưỡng | 80.001–90.000 | 3.613 | 6.387 | 5.756 | 1.868 |
| Kiểm thử | 90.001–100.000 | 3.844 | 6.156 | 5.574 | 1.817 |
| **Tổng** | | **36.392** | **63.608** | **54.793** | **18.091** |

Có 52.652 nhóm sự việc giả lập. Không trùng nguyên văn, mã họ câu hoặc sự việc giữa bốn tập chính theo kiểm tra V3. Các quy tắc sinh câu và kịch bản lặp vẫn dùng chung. Chia theo họ câu không loại hết dấu hiệu của bộ sinh. Các mốc nhỏ bên trong 70.000 lượt học chia theo thời gian, không có cam kết tách họ câu giữa các mốc này.

**Sai lệch lớn nhất.** Tất cả mẫu không thuộc kiểu báo cáo của bộ sinh đều dồn vào lĩnh vực 7. Trong các lĩnh vực 1–6, spam chỉ xuất hiện do kịch bản phát tán lại. Tỷ lệ spam kiểm thử ở sáu lĩnh vực đầu là 19,64%, ở lĩnh vực 7 là 64,27%. Không được lấy kết quả lĩnh vực 7 để suy ra khả năng phát hiện spam trong sáu lĩnh vực còn lại.

<a id="s3"></a>
## 3. Toàn cảnh kiến trúc suy luận

**Hình 1. Bản `stream` dùng được lịch sử ẩn danh.** Đọc từ trên xuống. Mũi tên nét đứt là cập nhật sau khi tính đặc trưng của toàn bộ nhóm cùng giây.

```mermaid
flowchart TD
    I["Một tin mới<br/>text · longtitude · latitude · timestamp"]:::input
    V["Kiểm tra bốn khóa, thời gian và GPS"]:::input
    I --> V
    V --> X["Văn bản → tokenizer → XLM-R<br/>12 khối · 768 chiều"]:::nn
    X --> C["Dense 768 → tanh → Dense 2<br/>z₀ và z₁"]:::nn
    C --> M["m = z₁ − z₀<br/>1 số"]:::nn
    V --> A["Độ dài, đa dạng ký tự, sin và cos giờ,<br/>cờ thiếu GPS · 5 số"]:::ctx
    V --> H["Tra lịch sử trước t<br/>cửa sổ tối đa 24 giờ"]:::ctx
    DB[("Tin quá khứ<br/>cùng bốn trường")]:::ctx --> H
    H --> T["Lặp nguyên văn và mẫu số<br/>9 số"]:::ctx
    H --> G["Khoảng cách và mật độ trong 300 m<br/>6 số"]:::ctx
    M --> F["Ghép đúng thứ tự · 21 số float32"]:::join
    A --> F
    T --> F
    G --> F
    F --> L["LightGBM nhị phân<br/>160 cây → 1 điểm thô"]:::join
    L --> P["Sigmoid hiệu chỉnh<br/>1 xác suất spam"]:::out
    P --> Q{"p ≥ ngưỡng chung?"}:::out
    Q -->|Có| R["Đánh dấu để rà soát"]:::out
    Q -->|Không| N["Không gắn cờ spam"]:::out
    F -.-> U["Sau khi tạo xong đặc trưng<br/>cho cả nhóm cùng giây"]:::ctx
    U -.-> DB
    classDef input fill:#e9f3ff,stroke:#175399,color:#102d4c
    classDef nn fill:#eee9ff,stroke:#694fc1,color:#302054
    classDef ctx fill:#e4f7f0,stroke:#127762,color:#13453b
    classDef join fill:#fff1d8,stroke:#af660d,color:#68400c
    classDef out fill:#e7f2ff,stroke:#20588a,color:#123652
```

**Cách đọc khi trình xem không hỗ trợ Mermaid.** Một nhánh biến câu thành một số. Một nhánh lấy năm số trực tiếp từ tin. Hai nhóm thống kê quá khứ cung cấp chín số về trùng lặp và sáu số về không gian. Cây nhận $1+5+9+6=21$ số, sau đó hiệu chỉnh thành xác suất. Cây không nhận toàn bộ vector 768 chiều và không nhận các nhãn nghiệp vụ.

**Hình 2. Bản `single` khi chỉ được nhìn một tin.**

```mermaid
flowchart LR
    I["Bốn trường"] --> A["XLM-R<br/>1 margin"]
    I --> B["Độ dài và độ đa dạng<br/>2 số"]
    I --> C["Giờ địa phương<br/>2 số"]
    I --> D["Thiếu GPS và hai tọa độ làm tròn<br/>3 số"]
    A --> E["8 số"]
    B --> E
    C --> E
    D --> E
    E --> F["160 cây"]
    F --> G["Sigmoid<br/>1 điểm"]
```

`single` có bộ cây và bộ hiệu chỉnh riêng. Khi không được lưu lịch sử, dùng cấu hình này để đối chiếu. Cho toàn bộ lịch sử của `stream` bằng 0 sẽ biến tình trạng thiếu hệ thống lưu trữ thành tín hiệu “không có lần trùng nào”, làm thay đổi ý nghĩa dữ liệu.

<a id="s4"></a>
## 4. XLM-R từ ký tự tới hai logit

### 4.1. Cấu hình thực tế

Checkpoint `bangta/Scam-detection`, revision `d1cffe625ecdfdcaf208cd2b6ee8fe769a16fd0c`, kiến trúc `XLMRobertaForSequenceClassification`. Kích thước dưới đây được đối chiếu với [cấu hình cục bộ](artifacts/pretrained/sms/config.json), header trọng số, [mã khối Transformer](colab/encoder.py), [mã tạo bộ nhớ đệm](v3/encode.py) và [mã tinh chỉnh](v3/learn.py). Ký hiệu $B$ là kích thước lô và $L$ là độ dài đã đệm trong lô.

**Hình 3. Từ token đến điểm đưa cho cây.** Màu tím là phần đã tinh chỉnh ở lượt T4. Trong lần tính V4, toàn bộ mạng dùng lại kết quả đó.

```mermaid
flowchart TD
    S["text → thay dấu gạch dưới bằng khoảng trắng"] --> T["Unigram với token đặc biệt<br/>input_ids và mask · B × L"]
    T --> E["Embedding từ + vị trí + loại token<br/>LayerNorm · B × L × 768"]
    E --> K["Khối 1 đến 11 cố định<br/>B × L × 768"]
    K --> Z["Cache FP16 theo chuỗi duy nhất"]
    Z --> L["Khối 12<br/>B × L × 768"]:::learn
    L --> H["Lấy vị trí 0 của token mở đầu<br/>B × 768"]
    H --> D["Dropout 0,1 → Dense 768 → tanh<br/>Dropout 0,1 → Dense 2"]:::learn
    D --> O["Hai logits · B × 2"]
    O --> P["Softmax theo trục lớp<br/>P còn lại và P spam"]
    O --> M["z₁ − z₀ · B × 1<br/>đưa sang cây"]
    classDef learn fill:#eee9ff,stroke:#694fc1,color:#302054
```

### 4.2. Tokenizer và embedding

1. Văn bản V3 đã được bộ sinh đưa về Unicode NFC, chữ thường và gộp khoảng trắng. Đây là tính chất của dữ liệu. Trong hàm mã hóa, chỉ bổ sung bước thay `_` bằng khoảng trắng trước khi gọi tokenizer. Phép đếm trùng dùng chuỗi đầu vào gốc.
2. Đọc `tokenizer.json` đã ghim. Bộ chuẩn hóa `Precompiled` đi trước `WhitespaceSplit`, `Metaspace` dùng ký tự `▁` và mô hình phân đoạn Unigram. Mã `<s>` là 0, `<pad>` là 1, `</s>` là 2, `<unk>` là 3. Ví dụ kiểm tra `xin chào` sinh `[0, 21928, 113480, 2]`.
3. Mỗi chuỗi có token mở đầu và kết thúc. Giới hạn 128 token kể cả token đặc biệt. Lô đệm bên phải đến câu dài nhất lô. Dài nhất trong V3 là 90 token. Chưa đo suy giảm do cắt tin dài ngoài thực tế.
4. Gọi $M_{bi}=1$ nếu token khác 1. Chỉ số vị trí $p_{bi}=1+M_{bi}\sum_{j\leq i}M_{bj}$. Token thật đầu tiên dùng vị trí 2, phần đệm dùng vị trí 1, token type luôn bằng 0. Mặt nạ khóa có dạng $B\times1\times1\times L$.
5. Với ID token $w$, vector đầu vào là $H^{(0)}_{bi}=\operatorname{LN}(E_w[w_{bi}]+E_p[p_{bi}]+E_t[0])$. Ba bảng đều có chiều cuối 768. Chúng được cộng từng phần tử, không nối thành 2.304 chiều. Phần đóng băng chạy không dropout.

### 4.3. Bên trong từng khối Transformer

**Hình 4. Một khối, lặp 12 lần với bộ trọng số riêng.**

```mermaid
flowchart TD
    X["X · B × L × 768"] --> Q["Q · 12 đầu × 64"]
    X --> K["K · 12 đầu × 64"]
    X --> V["V · 12 đầu × 64"]
    Q --> A["QKᵀ / 8 + mặt nạ"]
    K --> A
    A --> P["Softmax theo vị trí khóa L<br/>Dropout nếu đang học"]
    V --> Y["Nhân với V, nối 12 đầu<br/>Dense 768 và dropout"]
    P --> Y
    Y --> N["Cộng đường tắt và LayerNorm"]
    X --> N
    N --> U["Dense 768 → 3072<br/>GELU → Dense 3072 → 768<br/>Dropout"]
    N --> O["Cộng đường tắt và LayerNorm"]
    U --> O
    O --> R["Đầu ra · B × L × 768"]
```

Với $X=H^{(\ell-1)}$, ba phép chiếu độc lập $Q=XW_Q^\top+b_Q$, $K=XW_K^\top+b_K$, $V=XW_V^\top+b_V$ đều có shape $B\times L\times768$. Chia chiều cuối thành 12 phần, chuyển trục để được $B\times12\times L\times64$. Trong mỗi đầu $h$,

$$
A_h=\operatorname{softmax}_{j}\left(\frac{Q_h K_h^\top}{\sqrt{64}}+M_{\text{pad}}\right),\qquad
U_h=\operatorname{Dropout}(A_h)V_h.
$$

$M_{\text{pad}}$ tương đương 0 cho khóa thật và $-\infty$ cho khóa đệm. Ma trận chú ý về mặt toán học có kích thước $B\times12\times L\times L$. Mỗi hàng phân bổ trọng số lên các token hợp lệ của cả câu. Đây là tự chú ý hai chiều. Điều kiện chỉ dùng quá khứ áp dụng giữa các bản tin, không cấm đọc phần cuối của chính câu đang xét.

$$
R=\operatorname{LN}\bigl(X+\operatorname{Dropout}(\operatorname{Concat}(U_1,\ldots,U_{12})W_O^\top+b_O)\bigr)
$$
$$
H^{(\ell)}=\operatorname{LN}\bigl(R+\operatorname{Dropout}(\operatorname{GELU}(RW_1^\top+b_1)W_2^\top+b_2)\bigr).
$$

LayerNorm chuẩn hóa 768 phần tử của từng token, có hệ số tỷ lệ và dịch học được, $\epsilon=10^{-5}$. Mạng truyền thẳng mở rộng lên 3.072 chiều rồi thu về 768. Dropout bằng 0,1 ở những vị trí trên khi học khối cuối, bằng 0 lúc chấm. Mã T4 dùng `scaled_dot_product_attention`, nên công thức mô tả kết quả toán học, không yêu cầu lưu toàn bộ ma trận chú ý ra đĩa.

### 4.4. Chính xác có bao nhiêu unit?

Lấy $h=H^{(12)}[:,0,:]$ của token `<s>`, không lấy trung bình tất cả token. Với $D$ là dropout xác suất 0,1 khi học và ánh xạ đồng nhất khi suy luận,

$$
r=D\bigl(\tanh(W_dD(h)+b_d)\bigr),\qquad
z=W_cr+b_c,\qquad z=(z_0,z_1).
$$

| Tầng | Trọng số theo thứ tự PyTorch | Bias | Đầu ra một mẫu |
|---|---|---|---|
| Chọn token đầu | Không | Không | 768 |
| Dropout, Dense, tanh, Dropout | $768\times768$ | 768 | 768 |
| Dense cuối `classifier.out_proj` | $2\times768$ | 2 | 2 logits thực |
| Softmax phân loại | 0 tham số | Không | **2 xác suất** cộng thành 1 |
| Trừ hai logit | 0 tham số | Không | **1 margin** cho cây |
| Cây nhị phân và sigmoid hiệu chỉnh | 160 cây, rồi 2 hệ số | Xem mục 6 | **1 xác suất cuối** |

$$
p_k=\frac{\exp z_k}{\exp z_0+\exp z_1},\quad k\in\{0,1\},\qquad
m=z_1-z_0,\qquad p_1=\frac{1}{1+\exp(-m)}.
$$

Unit 0 ứng với nhãn 0, unit 1 ứng với spam. Khi học, cross-entropy nhận logits trực tiếp. Khi xuất dữ liệu cho cây, mã tính $m$ trực tiếp. Không cần chạy softmax rồi lấy logit ngược. **Softmax chú ý có $L$ vị trí, softmax phân loại có 2 lớp.** Không có softmax 7 lĩnh vực, 7 loại nội dung, 6 hành vi hay 4 mức khẩn trong V4. $p_1$ của mạng, xác suất đã hiệu chỉnh của bản `text` và xác suất của `stream` là ba giá trị khác nhau.

### 4.5. Kiểm đếm tham số

| Thành phần | Cách tính | Số tham số |
|---|---|---:|
| Embedding từ | 250.002 × 768 | 192.001.536 |
| Embedding vị trí | 514 × 768 | 394.752 |
| Embedding loại token | 1 × 768 | 768 |
| LayerNorm đầu vào | 2 × 768 | 1.536 |
| **Tổng embedding** | | **192.398.592** |
| Q, K, V và chiếu đầu ra trong 1 khối | 4 × (768² + 768) | 2.362.368 |
| Hai LayerNorm trong 1 khối | 4 × 768 | 3.072 |
| Dense mở rộng | 768 × 3.072 + 3.072 | 2.362.368 |
| Dense thu gọn | 3.072 × 768 + 768 | 2.360.064 |
| **Một khối** | | **7.087.872** |
| **Mười hai khối** | 12 × 7.087.872 | **85.054.464** |
| Dense ẩn của đầu phân loại | 768² + 768 | 590.592 |
| Dense cuối | 2 × 768 + 2 | 1.538 |
| **Toàn bộ mạng nhị phân** | 192.398.592 + 85.054.464 + 592.130 | **278.045.186** |
| **Được cập nhật trên T4** | Khối 12 và đầu phân loại | **7.680.002** |
| **Đóng băng trên T4** | Embedding và 11 khối đầu | **270.365.184** |

Khoảng 2,76% tham số được tinh chỉnh ở V3. V4 không cập nhật lại tham số XLM-R. Lưu riêng 7.680.002 tham số giúp giảm kích thước gói thay đổi. Khi suy luận tin mới, vẫn cần checkpoint nền, tokenizer và toàn bộ phép tính của 12 khối.

<a id="s5"></a>
## 5. Lịch sử ẩn danh, thời gian và không gian

### 5.1. Thứ tự cập nhật

1. Đọc các tin tăng dần theo `timestamp`. Gom tất cả tin có cùng giây $t$ thành một nhóm.
2. Loại các phần tử có thời gian nhỏ hơn $t-86400$. Tại đúng biên trái vẫn giữ phần tử.
3. Với từng tin, tra ba chỉ mục theo chuỗi nguyên văn, mẫu thay số và ô không gian. Không đọc nhãn hay kết quả chấm trước.
4. Xuất các đặc trưng cho mọi tin trong nhóm. Sau đó thêm cả nhóm vào chỉ mục. Hai tin cùng giây không được nhìn thấy nhau.
5. Giữ trạng thái qua ranh giới các tập vì tin trước thời điểm dự đoán đã quan sát được. Không dùng tin tương lai. Nếu xử lý trực tuyến, phải đóng nhóm cùng giây trước khi đưa vào lịch sử. Mã thử nghiệm xử lý một luồng đã sắp xếp, chưa xử lý sự kiện đến muộn qua nhiều máy.

Chuỗi nguyên văn so sánh bằng phép bằng trên `text`. Mẫu thay mỗi dãy chữ số liên tiếp bằng một dấu `#`. Ví dụ “tổ 12” và “tổ 35” có cùng mẫu. Đây là phép gom thô, có thể làm trùng hai địa điểm hoàn toàn khác nhau. Không dùng nhận dạng người từ tần suất hay tọa độ.

### 5.2. Từ kinh độ và vĩ độ đến khoảng cách

Đổi $\lambda,\phi$ sang radian. Đặt $R=6.371.008{,}8$ mét theo tham số của mã. Tính điểm 3D trên mặt cầu và ô lập phương cạnh 300 m,

$$
P=R(\cos\phi\cos\lambda,\ \cos\phi\sin\lambda,\ \sin\phi),\qquad
C(P)=\lfloor P/300\rfloor.
$$

Duyệt ô hiện tại và 26 ô lân cận, sau đó kiểm tra chính xác điều kiện khoảng cách cung tròn không quá 300 m trên mô hình cầu,

$$
\lVert P_i-P_j\rVert^2\leq \left(2R\sin\frac{300}{2R}\right)^2.
$$

Ô lưới chỉ dùng để tìm ứng viên. Hai tin cùng ô chưa chắc đủ gần. Tin trước thiếu GPS bị loại khỏi phép đếm gần và xa, vẫn được tính khi trùng văn bản. Nếu tin hiện tại thiếu GPS thì sáu biến không gian bằng −1. Mã hiện tại dùng từ điển và hàng đợi, chi phí phụ thuộc số lượt trong cửa sổ và độ tập trung tại một vị trí. Chưa đặt trần số sự kiện hoặc số lần tra mỗi khóa.

### 5.3. Từ điển đầy đủ 23 cột trung gian

Số thứ tự bắt đầu từ 0 theo ma trận `X`. **S** là `single`, **T** là `no_gps`, **H** là `stream`. `text` chỉ lấy cột 0. Độ dài và số ký tự khác nhau tính trên mã Unicode theo Python, kể cả dấu câu và khoảng trắng. Cửa sổ $w$ giây luôn là $[t-w,t)$.

| Cột | Tên | Công thức hoặc ý nghĩa | Dùng |
|---:|---|---|---|
| 0 | `margin` | Logit spam trừ logit còn lại của XLM-R | S T H |
| 1 | `length` | `len(text)` | S T H |
| 2 | `diversity` | Số ký tự khác nhau chia độ dài | S T H |
| 3 | `sin_hour` | $\sin\theta$ với $\theta=2\pi((t+25200)\bmod86400)/86400$ | S T H |
| 4 | `cos_hour` | $\cos\theta$, giúp giữ tính tuần hoàn qua nửa đêm | S T H |
| 5 | `missing` | 1 khi thiếu cặp GPS, 0 nếu có | S H |
| 6 | `lon_01` | Kinh độ làm tròn một chữ số thập phân, thiếu dùng −999 | S |
| 7 | `lat_01` | Vĩ độ làm tròn một chữ số thập phân, thiếu dùng −999 | S |
| 8 | `exact_60` | Số lần trùng nguyên văn trong 60 giây | T H |
| 9 | `exact_600` | Trùng nguyên văn trong 10 phút | T H |
| 10 | `exact_3600` | Trùng nguyên văn trong 1 giờ | T H |
| 11 | `exact_86400` | Trùng nguyên văn trong 24 giờ | T H |
| 12 | `gap_exact` | Giây từ lần trùng nguyên văn gần nhất trong 24 giờ, vắng dùng −1 | T H |
| 13 | `template_600` | Trùng mẫu thay số trong 10 phút | T H |
| 14 | `template_3600` | Trùng mẫu trong 1 giờ | T H |
| 15 | `template_86400` | Trùng mẫu trong 24 giờ | T H |
| 16 | `gap_template` | Giây từ lần trùng mẫu gần nhất trong 24 giờ, vắng dùng −1 | T H |
| 17 | `near_600` | Số lượt trong 300 m và 10 phút | H |
| 18 | `near_3600` | Số lượt trong 300 m và 1 giờ | H |
| 19 | `near_exact_3600` | Trong 300 m và 1 giờ, có cùng nguyên văn | H |
| 20 | `near_template_3600` | Trong 300 m và 1 giờ, có cùng mẫu | H |
| 21 | `gap_near` | Giây từ lượt gần nhất về thời gian trong 300 m và 1 giờ, vắng dùng −1 | H |
| 22 | `far_exact_3600` | Cùng nguyên văn trong giờ qua, có GPS và xa hơn 300 m | H |

**Thứ tự khi cắt ma trận.** `single` lấy 0–7. `no_gps` lấy 0–4 và 8–16. `stream` lấy 0–5 và 8–22. Tất cả theo thứ tự tăng, không bỏ qua cột giữa lúc suy luận. Vì vậy chỉ số cục bộ của `template_600` trong cây `stream` là 11, trong ma trận chung là 13. Không có bộ chuẩn hóa z-score. Giá trị −1 và −999 là số quy ước mà cây thấy khi học.

<a id="s6"></a>
## 6. LightGBM, xác suất và quyết định

### 6.1. Cây học gì?

Gọi $u_i$ là vector 8, 14 hoặc 21 số. Mỗi cây phân nhánh theo những phép so sánh trên từng cột, đi đến đúng một lá chứa giá trị thực. Các cây được thêm tuần tự để giảm mất mát nhị phân. Với $F$ là điểm thô và $p=\sigma(F)$, mất mát từng mẫu là $-y\log p-(1-y)\log(1-p)$, gradient là $p-y$ và đạo hàm bậc hai là $p(1-p)$.

Mô hình đã xuất trả tổng giá trị lá $F(u)=\sum_{j=1}^{160}f_j(u)$. Điểm nền và hệ số học đã phản ánh trong mô hình lưu. Dùng `raw_score=True`, không tự nhân thêm 0,05 lần nữa. Một cây không bỏ phiếu một nhãn cứng. Không có tầng softmax mới sau 160 cây.

| Tham số | Giá trị của cả ba cây ghép |
|---|---|
| Mục tiêu | `binary`, 1 điểm mỗi vòng |
| Số vòng, tốc độ học | 160, 0,05 |
| Số lá tối đa, độ sâu tối đa | 15, 5 |
| Số quan sát tối thiểu đăng ký cho một lá | 15 |
| Chế độ | CPU Colab, 1 luồng, deterministic, force_col_wise |
| Seed | 42 |
| Chọn vòng, trọng số | Dùng đủ 160 vòng, không bật dừng sớm hay trọng số lớp riêng |
| Tổng lá quan sát | `single` 2.385, `no_gps` 2.397, `stream` 2.400 |

### 6.2. Hiệu chỉnh và chọn ngưỡng

Đặt $v=m$ ở bản `text` và $v=F(u)$ ở bản có cây. Hồi quy logistic một chiều học trên 10.000 lượt hiệu chỉnh, dùng `LogisticRegression(max_iter=300)` với thiết lập còn lại mặc định trong scikit-learn 1.6.1.

$$
\widehat p=\sigma(av+b)=\frac{1}{1+\exp(-(av+b))},\qquad
\widehat y=\mathbf 1\{\widehat p\geq\tau\}.
$$

| Mô hình | Số biến trước cây | $a$ | $b$ | $\tau$ |
|---|---:|---:|---:|---:|
| `text` | Không có cây | 0,887588497 | −0,060046056 | 0,9607338421060736 |
| `single` | 8 | 0,826896842 | −0,145519826 | 0,9940791871282064 |
| `no_gps` | 14 | 0,870302585 | −0,176980154 | 0,9966316418154637 |
| `stream` | 21 | 0,897725698 | −0,149595453 | 0,9951563697929816 |

Dùng hệ số đầy đủ trong [calibration.json](artifacts/v4/calibration.json). Với `stream`, ngưỡng xác suất tương ứng $F\geq6{,}09855646$ xấp xỉ. **Không làm tròn trước khi so** vì 18 lượt kiểm thử có điểm đúng bằng ngưỡng lưu. Cả bốn hệ số $a$ đều dương, nên hiệu chỉnh giữ thứ tự điểm trong cùng mô hình theo toán học. Nó không thể tự sửa một thứ hạng sai.

Ngưỡng được tìm trên 6.387 lượt hợp lệ và 3.613 lượt spam của validation. Sắp giảm dần theo điểm, xét tại cuối từng nhóm đồng điểm, chỉ giữ ngưỡng có tối đa 63 FP và tối thiểu một TP. Chọn ngưỡng có TP cao nhất, hòa thì lấy ngưỡng cao hơn. Nếu không có ngưỡng khả thi hoặc thiếu một lớp, dùng 1,01 để không gắn cờ. Mức 1% kế thừa giao thức V3 để so sánh, chưa phải cam kết vận hành.

### 6.3. Hợp đồng đầu ra

Một lượt nhận được `spam_score` trong [0,1] và `review_flag` đúng hoặc sai, tính bằng công thức trên. Có thể lưu tên phiên bản và ngưỡng trong nhật ký kỹ thuật. Không tạo nhãn lĩnh vực, mức khẩn, nhận dạng người gửi hay kết luận vụ việc có thật. Một tin dưới ngưỡng vẫn có thể là spam. Một tin trên ngưỡng vẫn có thể cần tiếp nhận ngay.

<a id="s7"></a>
## 7. Quy trình huấn luyện theo thời gian

**Hình 5. Tách nơi học tham số, nơi chọn chính sách và nơi đo.**

```mermaid
flowchart TD
    A["XLM-R học 1–25.000"] --> B["Chấm 25.001–40.000"]
    C["XLM-R học 1–40.000"] --> D["Chấm 40.001–55.000"]
    E["XLM-R học 1–55.000"] --> F["Chấm 55.001–70.000"]
    B --> G["45.000 margin ngoài mẫu"]
    D --> G
    F --> G
    G --> H["Ghép đặc trưng ẩn danh cùng hàng<br/>và học 3 mô hình cây"]
    X["XLM-R học 1–70.000"] --> Y["Chấm 70.001–100.000"]
    H --> J["Chấm 30.000 lượt bằng cây đã cố định"]
    Y --> J
    J --> K["70.001–80.000<br/>Học sigmoid"]
    K --> L["80.001–90.000<br/>Chọn ngưỡng"]
    L --> M["90.001–100.000<br/>Đo một ngưỡng chung"]
    M --> N["Ghép lĩnh vực chỉ để lập bảng"]
```

### 7.1. Giai đoạn 1 · Đặc trưng văn bản trên T4

Mạng nhị phân đã được tinh chỉnh ở bốn mốc trên Colab T4. Mỗi mốc khởi tạo lại từ cùng checkpoint. Với $z$ gồm hai logit, mất mát là $\mathcal L=-B^{-1}\sum_i \log(\operatorname{softmax}(z_i)_{y_i})$. Không cộng mất mát nội dung hay khẩn cấp. Lớp nhị phân dùng lại trọng số đầu phân loại của checkpoint ở bước khởi tạo.

- Tính trước đầu ra 11 khối đầu ở chế độ đóng băng cho 54.793 chuỗi khác nhau. Lưu token thực liên tiếp ở FP16, dùng chỉ số bắt đầu và độ dài để dựng lại từng lô. Mã hóa trước cả tập không cập nhật tham số, từ điển hoặc thống kê học từ test. Một chuỗi lặp vẫn tạo nhiều lượt khi tính mất mát.
- Hai epoch, mỗi epoch xáo trộn chỉ số rồi chia các cụm tối đa 2.048 lượt, sắp theo độ dài trong cụm, chia batch tối đa 128, xáo trộn thứ tự các batch. Seed khởi tạo bằng 913 cộng số hàng học, seed tạo batch cộng thêm chỉ số epoch bắt đầu từ 0.
- AdamW cho khối 12 với learning rate $3\times10^{-5}$, đầu phân loại $10^{-4}$, weight decay 0,01. AMP FP16, GradScaler khởi tạo 1.024. Gỡ scale rồi giới hạn chuẩn gradient toàn cục ở 1 trước cập nhật.
- Lưu các margin ngoài mẫu của mọi mốc và phần trọng số cập nhật của mốc 70.000. Mốc 25.000 không tạo điểm cho chính 25.000 hàng nó đã học.

| Số lượt học | Lượt chấm tiếp theo | Loss epoch 1 | Loss epoch 2 | Bước cập nhật |
|---:|---|---:|---:|---:|
| 25.000 | 25.001–40.000 | 0,641260 | 0,497766 | 392 |
| 40.000 | 40.001–55.000 | 0,609585 | 0,473199 | 626 |
| 55.000 | 55.001–70.000 | 0,586858 | 0,466955 | 860 |
| 70.000 | 70.001–100.000 | 0,548937 | 0,454954 | 1.094 |

### 7.2. Giai đoạn 2 · Tạo lại đặc trưng và học cây trên Colab

Tạo [inputs.csv](artifacts/v4/inputs.csv), [target.csv](artifacts/v4/target.csv) và [domains.csv](artifacts/v4/domains.csv) theo cùng thứ tự hàng. Hàm tạo đặc trưng chỉ mở tệp thứ nhất. Tính lịch sử trên 100.000 dòng. Nối 75.000 giá trị `old` từ `scores.npz` của V3 với các hàng 25.001–100.000. `old` là margin của **mạng văn bản nhị phân trước mọi cây**. Điểm `legacy`, `p_abuse` và `p_bad` đều không được nối.

Ma trận tính toán có shape $75.000\times23$, lưu chuyển vị trong tệp nén để giảm kích thước. Vector đích dài 75.000 nằm riêng. Cây học 45.000 hàng đầu của ma trận, gồm 16.175 spam và 28.825 lượt hợp lệ. Không cho cây học điểm của một mạng đã thấy chính mẫu đó trong tập huấn luyện. Sổ tay V4 chạy trên Colab CPU, không cần thêm lượt tinh chỉnh GPU. Không huấn luyện trên máy cá nhân.

### 7.3. Giai đoạn 3 · Hiệu chỉnh, chốt ngưỡng và kiểm thử

Học sigmoid trên 10.000 hàng tiếp theo. Dùng 10.000 hàng kế tiếp chọn ngưỡng. Chỉ sau đó đo trên 10.000 hàng cuối. Mỗi biến thể có hàm sigmoid và ngưỡng riêng nhưng dùng cùng giới hạn FPR. Các bảng phân tích sau kiểm thử không quay ngược để thay mô hình. Vì đã phân tích nhiều lần trên tập V3, cần một tập tương lai độc lập trước khi chốt sản phẩm.

<a id="s8"></a>
## 8. Phép đo và kết quả so sánh

### 8.1. Định nghĩa

- **TP** là spam gắn đúng cờ, **FN** là spam lọt, **FP** là lượt hợp lệ bị gắn nhầm, **TN** là lượt hợp lệ không bị gắn cờ.
- **Precision** $=TP/(TP+FP)$ trả lời trong số bị gắn cờ có bao nhiêu spam. **Recall** $=TP/(TP+FN)$ trả lời bắt được bao nhiêu spam. **FPR** $=FP/(FP+TN)$ đo phần tin hợp lệ bị ảnh hưởng.
- **F1** $=2TP/(2TP+FP+FN)$. **AP** $=\sum_k(R_k-R_{k-1})P_k$ tổng hợp precision theo mức tăng recall khi hạ ngưỡng. AP cao hơn cho biết xếp hạng tốt hơn trên cùng dữ liệu. AP không phải tỷ lệ bắt được ở một ngưỡng.
- **Brier** $=N^{-1}\sum_i(\widehat p_i-y_i)^2$. Thấp hơn nghĩa là sai số bình phương xác suất nhỏ hơn. Không đủ để khẳng định điểm đã hiệu chỉnh tốt trên các nhóm nhỏ hay dữ liệu thật.

### 8.2. Kiểm tra ràng buộc trên validation

| Mô hình | TP | FP | Recall | FPR | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Văn bản | 1.133 | 63 | 31,36% | 0,986% | 0,7561 | 0,1602 |
| Một tin | 1.087 | 63 | 30,09% | 0,986% | 0,7569 | 0,1598 |
| Lịch sử bỏ GPS | 1.136 | 63 | 31,44% | 0,986% | 0,8372 | 0,1288 |
| Lịch sử và GPS | 1.174 | 62 | 32,49% | 0,971% | 0,8498 | 0,1235 |

### 8.3. Kết quả kiểm thử với bốn cấu hình hợp lệ

| Mô hình | TP | FP | TN | FN | Precision | Recall | FPR | F1 | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `text` | 1.002 | 64 | 6.092 | 2.842 | 94,00% | 26,07% | 1,040% | 0,4081 | 0,7609 | 0,1656 |
| `single` | 998 | 59 | 6.097 | 2.846 | 94,42% | 25,96% | 0,958% | 0,4073 | 0,7732 | 0,1633 |
| `no_gps` | 1.014 | 58 | 6.098 | 2.830 | 94,59% | 26,38% | 0,942% | 0,4125 | 0,8516 | 0,1288 |
| **`stream`** | **1.057** | **59** | **6.097** | **2.787** | **94,71%** | **27,50%** | **0,958%** | **0,4262** | **0,8616** | **0,1239** |

**Cùng một tin có thể đổi quyết định.** So với `single`, `stream` bắt thêm 69 spam nhưng mất 10 spam đã bắt, sửa 4 FP cũ và tạo 4 FP mới. So với `no_gps`, nó thêm 53 TP, mất 10 TP, thêm 4 FP và sửa 3 FP. Số FP tổng bằng nhau không có nghĩa cùng người chịu ảnh hưởng. [Đối chiếu từng cặp](artifacts/v4/paired.csv)

**Độ ổn định nội bộ.** Với 20 khối thời gian liên tiếp, mỗi khối 12 giờ của test, lấy mẫu lại 20 khối có hoàn lại 5.000 lần, seed 913. Giữ nguyên các cặp dự đoán và ngưỡng. Khoảng phân vị 2,5–97,5% của chênh lệch recall `stream` trừ `single` là +0,86 đến +2,23 điểm phần trăm, chênh FPR là −0,081 đến +0,081 điểm. Với `stream` trừ `no_gps`, chênh recall là +0,73 đến +1,50 điểm. Đây là kiểm tra độ nhạy theo thời gian trên một lần sinh dữ liệu, không đo bất định do huấn luyện lại hoặc thay đổi nguồn dữ liệu.

### 8.4. So với mô hình cũ trên cùng 10.000 dòng

| Mô hình | Dùng lịch sử theo người? | Học nhãn phụ? | TP | FP | Recall | AP | TP lĩnh vực 1–6 |
|---|---|---|---:|---:|---:|---:|---:|
| V3 nhị phân + cây + TF-IDF | Có | Không | 934 | 0 | 24,30% | 0,9166 | 84 |
| V3 nhị phân + cây bỏ TF-IDF | Có | Không | 1.196 | 47 | 31,11% | 0,8914 | 93 |
| V3 đa nhiệm + cây + TF-IDF | Có | Có | 1.696 | 3 | 44,12% | 0,9197 | 200 |
| V3 đa nhiệm + cây bỏ TF-IDF | Có | Có | 2.117 | 59 | 55,07% | 0,8992 | 238 |
| V3 tách ba nhiệm vụ | Có | Có | 1.882 | 42 | 48,96% | 0,8949 | 348 |
| **V4 một tin** | Không | Không | **998** | **59** | **25,96%** | **0,7732** | **0** |
| **V4 lịch sử ẩn danh** | Không | Không | **1.057** | **59** | **27,50%** | **0,8616** | **6** |

Đối chứng gần nhất là V3 nhị phân bỏ TF-IDF. V4 `stream` bắt ít hơn 139 spam, nhầm thêm 12 tin, AP giảm 0,0298. Đồng thời các cửa sổ, đặc trưng không gian, đặc trưng trùng và ngưỡng cũng thay đổi. Không thể quy toàn bộ mức giảm cho việc bỏ mã người gửi. Với V3 có TF-IDF, V4 bắt nhiều hơn 123 nhưng thêm 59 FP và xếp hạng kém hơn. Không có cơ sở tuyên bố V4 thắng chung.

<a id="s9"></a>
## 9. Sai số theo lĩnh vực, ngưỡng và tải duyệt

### 9.1. Kết quả `stream` tại ngưỡng đã chốt

| Lĩnh vực | Spam | Hợp lệ | TP | FP | FN | TN | Recall | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 · Trật tự công cộng | 232 | 1.029 | 1 | 0 | 231 | 1.029 | 0,43% | 0% |
| 2 · Điều kiện ANTT | 139 | 808 | 2 | 0 | 137 | 808 | 1,44% | 0% |
| 3 · Tệ nạn xã hội | 257 | 925 | 0 | 0 | 257 | 925 | 0% | 0% |
| 4 · Nghi chứa chấp | 185 | 555 | 1 | 0 | 184 | 555 | 0,54% | 0% |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 112 | 554 | 1 | 0 | 111 | 554 | 0,89% | 0% |
| 6 · Lừa đảo, ép giá du khách | 212 | 780 | 1 | 0 | 211 | 780 | 0,47% | 0% |
| 7 · Khác / ngoài phạm vi | 2.707 | 1.505 | 1.051 | 59 | 1.656 | 1.446 | 38,83% | 3,92% |
| **Sáu lĩnh vực đầu** | **1.137** | **4.651** | **6** | **0** | **1.131** | **4.651** | **0,53%** | **0%** |

Cả `text`, `single` và `no_gps` đều bắt 0/1.137 trong sáu lĩnh vực đầu ở ngưỡng riêng. AP của `stream` trong sáu lĩnh vực này là 0,5418 với tỷ lệ dương 0,1964, còn lĩnh vực 7 đạt AP 0,9416 với tỷ lệ dương 0,6427. Mô hình vẫn có tín hiệu để xếp hạng trong nhóm 1–6. Ngưỡng chung đang đặt phần lớn nhóm này dưới mức cảnh báo. FPR tổng dưới 1% che khuất FPR 3,92% ở lĩnh vực 7. Không thể sử dụng bảy ngưỡng riêng nếu đầu vào không cho biết lĩnh vực.

### 9.2. Độ nhạy theo ngưỡng

Mỗi hàng chọn lại ngưỡng trên validation theo một giới hạn giả định, rồi áp sang test. Đây là phân tích bổ sung sau khi xem kết quả, không thay thế điểm chốt 1%.

| Trần FPR validation | Ngưỡng xấp xỉ | TP test | FP test | TP nhóm 1–6 | FP nhóm 1–6 | FP nhóm 7 |
|---:|---:|---:|---:|---:|---:|---:|
| 0% | 0,997243 | 729 | 1 | 5 | 0 | 1 |
| 0,1% | 0,996948 | 867 | 3 | 6 | 0 | 3 |
| 0,5% | 0,995799 | 1.000 | 39 | 6 | 0 | 39 |
| **1%** | **0,995156** | **1.057** | **59** | **6** | **0** | **59** |
| 2% | 0,845689 | 1.992 | 136 | 112 | 26 | 110 |
| 5% | 0,583047 | 2.383 | 262 | 273 | 105 | 157 |
| 10% | 0,391332 | 2.694 | 527 | 465 | 304 | 223 |

Nới từ 1% lên 2% giúp tăng 935 TP toàn tập nhưng thêm 77 FP. Riêng sáu nhóm đầu, tăng 106 TP đi kèm thêm 26 FP. Kể cả khi nới lên 10%, vẫn bỏ sót 672/1.137 spam ở sáu nhóm này. Chỉ đổi ngưỡng chưa giải quyết được giới hạn thông tin quan sát.

### 9.3. So ở cùng ngân sách duyệt

Mỗi ô là **TP / FP** khi lấy điểm cao nhất, bao gồm toàn bộ lượt đồng điểm ở biên. Tổng có thể vượt số dự kiến. Đây là xếp hạng ngoại tuyến cả tập, không giả định trực tuyến nhìn thấy tương lai.

| Số lượt dự kiến | `text` | `single` | `no_gps` | `stream` |
|---:|---:|---:|---:|---:|
| 500 | 477 / 29 | 500 / 0 | 500 / 0 | 500 / 0 |
| 1.000 | 966 / 57 | 948 / 52 | 963 / 38 | 973 / 36 |
| 1.500 | 1.384 / 116 | 1.406 / 98 | 1.427 / 73 | 1.427 / 73 |
| 2.000 | 1.755 / 250 | 1.762 / 239 | 1.884 / 117 | 1.885 / 115 |
| 2.500 | 2.053 / 450 | 2.081 / 419 | 2.252 / 248 | 2.284 / 216 |
| 3.000 | 2.302 / 699 | 2.337 / 664 | 2.525 / 475 | 2.585 / 415 |

Ở mốc 2.000, `stream` bắt đúng 86 và nhầm 15 trong sáu lĩnh vực đầu. V3 nhị phân có TF-IDF bắt 1.988/2.000 toàn tập và bản bỏ TF-IDF bắt 1.913/2.000. Cùng ngân sách cho thấy V4 chưa khôi phục được chất lượng xếp hạng cũ.

### 9.4. Trường hợp thiếu GPS và trùng lặp

| Nhóm của `stream` | Số lượt | Spam | Hợp lệ | TP | FP | Recall | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|
| Có GPS | 8.183 | 3.094 | 5.089 | 871 | 54 | 28,15% | 1,06% |
| Thiếu GPS | 1.817 | 750 | 1.067 | 186 | 5 | 24,80% | 0,47% |
| Đã thấy nguyên văn trong 1 giờ | 3.297 | 2.060 | 1.237 | 434 | 0 | 21,07% | 0% |
| Chưa thấy nguyên văn trong 1 giờ | 6.703 | 1.784 | 4.919 | 623 | 59 | 34,92% | 1,20% |

Hai cặp phân nhóm chồng nhau. Không cộng cả bốn hàng. Tỷ lệ khác nhau giữa có và thiếu GPS chưa chứng minh GPS gây ra chênh lệch vì phân bố tin ở hai nhóm khác nhau.

### 9.5. Nếu hoàn toàn không có nhãn để huấn luyện

Một đối chứng mô tả dùng điều kiện `exact_600 >= 3` và `near_exact_3600 >= 2`, tức đã có ít nhất ba lần trùng trong mười phút, đồng thời ít nhất hai lần trùng trong 300 m trong một giờ. Quy tắc không đọc đáp án. Chỉ sau khi đánh dấu mới so với đáp án mô phỏng.

Nó đánh dấu 739 lượt gồm 539 spam và 200 hợp lệ. Trong sáu lĩnh vực đầu có 186 spam và 175 lượt hợp lệ bị đánh dấu. Không thể gọi tất cả tin lặp là spam. Nếu thực tế không có cả nhãn nhị phân, có thể dùng tín hiệu này để lấy mẫu gán nhãn cùng với một mẫu ngẫu nhiên từ phần còn lại. Không diễn giải quy tắc thành xác suất spam đã hiệu chỉnh.

<a id="s10"></a>
## 10. Lần theo từng phép tính của một tin

### 10.1. Mẫu 90.471 · Tín hiệu lặp thay đổi quyết định

Đây là số thứ tự trong dữ liệu mô phỏng, không truyền số này cho mô hình.

```json
{
  "text": "tôi xin báo: ở tiệm cầm đồ tôi từng đến, nhân viên nhận giữ xe mà không đưa biên nhận, tôi đã lấy lại xe. nhiều người trong khu cũng quan tâm 🙏",
  "longtitude": 105.759859,
  "latitude": 10.118425,
  "timestamp": 1777717213
}
```

**Bước A.** Tokenizer sinh 41 ID. Với lô một mẫu không đệm, embedding có dạng $1\times41\times768$, mỗi khối có 12 ma trận chú ý $41\times41$, biểu diễn của token đầu sau khối 12 là vector 768 phần tử.

```text
[0, 2259, 21928, 9216, 12, 2059, 808, 120050, 60996, 15091,
 2259, 16036, 1885, 4, 3090, 4603, 5031, 26148, 4449, 2232,
 687, 15995, 68090, 5031, 4, 2259, 1408, 18145, 1917, 4449,
 5, 2558, 1008, 1000, 8086, 1943, 2261, 5995, 6, 113612,
 2]
```

**Bước B.** Chạy lại ở CPU FP32 với trọng số đã lưu cho logits $[0{,}71426654,\ -0{,}70848203]$. Margin CPU là −1,42274857 và softmax spam là 0,19423105. T4 chỉ lưu hiệu hai logit, bằng −1,42285156, tương đương softmax spam 0,19421494. Không thể khôi phục hai logit tuyệt đối của T4 từ hiệu của chúng. Điểm `text` sau sigmoid riêng là 0,21032745.

**Bước C.** Trước giây này có sáu tin cùng nguyên văn trong 10 phút, trong đó không có tin nào cùng nguyên văn trong 60 giây. Có bảy tin trong 300 m, sáu trùng nguyên văn. Tin trùng gần nhất cách 106 giây. Vector thực đưa cho cây `stream` theo đúng thứ tự của mục 5, đã làm tròn khi trình bày,

```text
[-1.42285156, 143, 0.3146853, -0.98497146, -0.17271708, 0,
 0, 6, 6, 6, 106, 6, 6, 6, 106, 7, 7, 6, 6, 106, 0]
```

**Bước D.** Lần theo [cây đầu tiên](artifacts/v4/stream.txt). Các ngưỡng dưới đây làm tròn để đọc.

| Nút | Phép so sánh của cây | Kết quả | Đi tiếp |
|---|---|---|---|
| 0 | `margin` = −1,42285 ≤ 0,35167 | Đúng | Trái |
| 1 | `template_600` = 6 ≤ khoảng $10^{-35}$ | Sai | Phải |
| 2 | `length` = 143 ≤ 70,5 | Sai | Phải |
| 3 | `template_3600` = 6 ≤ 3,5 | Sai | Phải |
| 8 | `exact_3600` = 6 ≤ 4,5 | Sai | Phải, lá số 9 |

Lá số 9 của cây đầu có giá trị −0,46303199. Cộng lá đã chọn từ toàn bộ 160 cây được $F=6{,}98227957$. Không lấy riêng dấu của cây đầu để kết luận.

**Bước E.** Hiệu chỉnh và so ngưỡng,

$$
\widehat p=\sigma(0{,}897725698\times6{,}98227957-0{,}149595453)
=0{,}99780325\ \geq\ 0{,}99515637.
$$

Kết quả là gắn cờ rà soát. Cùng mẫu này, `single` cho 0,21042614, `no_gps` cho 0,98915536 và chưa vượt ngưỡng riêng. Đáp án mô phỏng là 1. Việc nhiều tin ở gần cùng mô tả một sự việc vẫn có thể là hợp lệ trong thực tế.

### 10.2. Hai lỗi có nguyên nhân khác nhau

| Dòng | Nội dung mô phỏng | Đáp án | Điểm `stream` | Nhận định |
|---|---|---:|---:|---|
| 90.180 | “em gửi: tui có việc cần báo mà chưa có đủ thông tin. !” | 0 | 0,996880 | Gắn nhầm. Chưa có trùng nguyên văn hay trùng mẫu trong 24 giờ, margin văn bản đã rất cao (6,425781). Cần ví dụ tin thiếu chi tiết nhưng hợp lệ. |
| 90.840 | “mấy xe máy nẹt pô chạy vòng vòng trước cửa khoa nhi nãy giờ (phường 33)” | 1 | 0,401816 | Bỏ lọt. Một lần trùng cách 411 giây, cùng khu vực. Dữ liệu quan sát cũng phù hợp với trường hợp báo lại chính đáng. |
| 90.842 | Cùng nguyên văn dòng 90.840, tọa độ khác và sau 48 giây | 1 | 0,711266 | Hai lần trùng trước đều ở xa hơn 300 m. Điểm tăng nhưng chưa đủ vượt ngưỡng. |

Hai dòng cuối cho thấy cùng một câu có margin bằng nhau nhưng khác điểm cuối. Chênh lệch này không chứng minh được ý định gửi tin của bất kỳ cá nhân nào.

<a id="s11"></a>
## 11. Chẩn đoán, giới hạn và hướng cải tiến

### 11.1. Sai ở dữ liệu, mô hình hay quyết định?

| Tầng | Bằng chứng | Điều được phép kết luận |
|---|---|---|
| Định nghĩa mục tiêu | Một tin mô tả sự việc đúng dạng có thể mang nhãn spam vì cách nó được phát tán | Một nhãn đang gộp chất lượng nội dung với cách xuất hiện trong luồng. Bốn trường không xác nhận động cơ hay tính có thật của vụ việc. |
| Khả năng phân biệt của văn bản | Trong 5.574 chuỗi test có 149 chuỗi mang cả hai đáp án ở những lượt khác nhau, bao phủ 1.298 lượt | Ngay cả bộ phân loại chỉ đọc chuỗi và biết nhãn đa số của từng chuỗi test cũng sai tối thiểu 394 lượt. Đây là cận dưới lỗi của quy tắc cố định theo nguyên văn, không phải cận của mô hình có thời gian và GPS. |
| Phân bố các kịch bản | Sáu miền đầu chỉ có spam phát tán lại, miền 7 tập trung các dạng spam nội dung | Dữ liệu 100.000 hàng vẫn thiếu tổ hợp khó. Cần đa dạng tình huống gốc và tình huống đối chứng. |
| Thông tin lịch sử | Thêm lịch sử ẩn danh tăng AP từ 0,7732 lên 0,8616 so với bản một tin. Phiên bản không GPS đã đạt 0,8516 | Lặp theo thời gian đóng góp tín hiệu. So sánh một tin với luồng còn thay đổi cách dùng tọa độ. Phép bỏ GPS so sánh trực tiếp cả nhóm tín hiệu GPS. |
| Tầng ghép | Cây `stream` dành 58,52% tổng gain cho margin, 11,91% cho `template_600`, 8,14% cho độ dài, 5,90% cho `template_3600` | Mô hình dùng nhiều dấu hiệu văn bản và lặp. Gain là giảm mất mát khi chia nút trong tập học. Không thể đọc nó như tỷ lệ nguyên nhân hay phần đóng góp của từng tin. |
| Chính sách | Nới trần FPR từ 1% lên 2% làm TP nhóm 1–6 tăng từ 6 lên 112 | Ngưỡng rất quan trọng nhưng ngay ở 2% vẫn bỏ lọt 1.025/1.137 lượt nhóm đầu. |
| Phạm vi kiểm chứng | Một bộ mô phỏng, một cách sinh, một chuỗi mốc học | Chưa tách được ảnh hưởng riêng của số epoch, kích thước mô hình, lượng dữ liệu và quy tắc gán nhãn. Không có căn cứ kết luận chỉ cần fine-tune lâu hơn. |

Cận 394 được tính bằng $\sum_s\min(n_{s,0},n_{s,1})$ trên các chuỗi của test. Đây chỉ là phép chẩn đoán sau đo. Không sử dụng nhãn đa số của test để dự đoán.

### 11.2. Kiến trúc nên thử tiếp theo trong giới hạn bốn trường

**Hình 6. Đề xuất nghiên cứu, chưa được tính như một mô hình mới trong các bảng trên.**

```mermaid
flowchart TD
    I["Cùng bốn trường"] --> X["Điểm spam từ văn bản<br/>giữ mô hình nhị phân đối chứng"]
    I --> H["Tra tin gần trước thời điểm t<br/>nguyên văn, gần nghĩa, thời gian, khoảng cách"]
    H --> D["Điểm tương đồng và cụm trùng<br/>không suy danh tính"]
    X --> A["Xếp hạng để kiểm tra nội dung"]
    D --> B["Gợi ý liên kết các tin có thể cùng sự việc"]
    A --> R["Người tiếp nhận xem tin gốc"]
    B --> R
    R --> F["Đối chiếu đáp án spam độc lập<br/>cho lượt đánh giá tiếp theo"]
```

1. **Tách quyết định nghiệp vụ.** Khi một tin có nhiều bản giống nhau, gợi ý nhóm liên quan nhưng vẫn giữ từng bản gốc. Không tự chuyển mọi tin cùng cụm thành spam. Nếu chính sách muốn coi lạm dụng phát tán là spam, ghi rõ tiêu chí mà người duyệt thực sự có thể quan sát khi chỉ có bốn trường.
2. **Sửa phân bố trước khi tăng epoch.** Tạo riêng các cặp tin hợp lệ và spam cùng chủ đề ở cả bảy lĩnh vực. Đưa vào tin thật ngắn, báo từ xa, mất GPS, trích dẫn lời quảng cáo, nhiều người báo cùng việc và tin thay đổi một phần câu. Đồng nhất độ dài, lỗi chính tả và tiền tố giữa các lớp. Không ép tỷ lệ 1/7 thành giả định lưu lượng thực.
3. **Kiểm soát thông tin thời gian.** Khi đánh giá lượt đầu của một cụm, không gán cho mô hình trách nhiệm nhận biết hành vi chỉ xuất hiện sau đó mà không báo riêng giới hạn này. Nếu cần gộp sau vài phút, đánh giá thành nhiệm vụ cập nhật riêng, duy trì đường tiếp nhận ban đầu.
4. **Thử nghiệm có kiểm soát.** Cố định chia tập, checkpoint và phương pháp chọn ngưỡng. Thử thêm độ tương tự ký tự và ngữ nghĩa chỉ với các tin quá khứ. So với `stream` cả khi có và khi thiếu GPS. Chạy nhiều seed, đánh giá trên tập thời gian mới cùng các mẫu do người duyệt gán nhãn độc lập.
5. **Điều kiện sử dụng.** Báo cáo recall từng lĩnh vực, macro recall, FP trên 1.000 tin hợp lệ và số lượt phải duyệt mỗi ngày. Dùng một ngưỡng chung nếu lĩnh vực không có lúc suy luận. Trước khi vận hành, đo p50, p95, p99 trên CPU ở lưu lượng thực, gồm token hóa, truy vấn lịch sử và chấm mô hình. Mục tiêu dưới 10 giây chưa được xác nhận bằng thí nghiệm này.

### 11.3. Các giới hạn vận hành còn lại

Dữ liệu tổng hợp chưa đại diện cho ngôn ngữ, tỷ lệ spam hay mật độ thiết bị thật. Tọa độ làm tròn của `single` có thể học dấu hiệu địa phương ngẫu nhiên. `stream` chỉ đưa quan hệ gần xa vào cây nhưng bộ nhớ tạm vẫn chứa văn bản và vị trí. Bỏ mã người dùng không làm dữ liệu tự động trở thành vô danh tuyệt đối. Cần có quy tắc lưu, truy cập và xóa phù hợp khi thay mô phỏng bằng dữ liệu thật.

Chưa đo xử lý tin dài, sai đơn vị thời gian, nghẽn một ô không gian, khởi động lại mất lịch sử hoặc trễ mạng. Chưa thay hệ thống CPU cũ trong dự án. Các mô hình ở đây là hiện vật nghiên cứu. Điểm spam không được dùng để xác nhận hoặc bác bỏ sự việc mà người dân mô tả.

<a id="s12"></a>
## 12. Tái lập và kiểm toán

### 12.1. Tệp và nguồn số liệu

| Thành phần | Dấu vết có thể kiểm tra |
|---|---|
| Nguồn mô phỏng V3 | [Bộ sinh](v3/generate.py), [phân bổ gốc](artifacts/v3/run/dataset.json), [kết quả V3](KET-QUA-V3-100K.md) |
| Học mạng nhị phân | [Notebook T4 đã chạy](https://colab.research.google.com/drive/12O_wq_csdB0BPY2hwzlhpFPpCRRezMb3), [nhật ký](artifacts/v3/run/train.json), [trọng số cập nhật và margin](artifacts/v3/run/AntiSpam_V3_T4_20261213_090939.zip) |
| Đầu vào V4 | [CSV bốn trường](artifacts/v4/inputs.csv), [tệp đáp án riêng](artifacts/v4/target.csv), [tệp phân bổ riêng](artifacts/v4/domains.csv) |
| Chuyển đổi | [Tách dữ liệu](v4/prepare.py), [đặc trưng](v4/features.py), [kiểm thử đặc trưng](v4/test_features.py), [ma trận dành cho Colab](artifacts/v4/batch.npz) |
| Học cây V4 | [Notebook nguồn](AntiSpam_V4_FourInputs.ipynb), [notebook đã chạy](https://colab.research.google.com/drive/1ZM_FuUEgIlks-DTI8Fl5ma5xpUYLzW3T), [mã học](v4/colab.py), [gói đã tải](artifacts/v4/AntiSpam_V4_FourInputs.zip) |
| Đầu ra | [Điểm 20.000 dòng](artifacts/v4/scores.csv), [tham số](artifacts/v4/calibration.json), [metrics](artifacts/v4/metrics.csv), [phân nhóm](artifacts/v4/slices.csv), [ngưỡng](artifacts/v4/sensitivity.csv), [ngân sách](artifacts/v4/budget.csv), [so cặp](artifacts/v4/paired.csv) |
| Phát lại | [Kiểm toán](v4/verify.py), [mã chạy CPU](v4/replay.py), [logit và token](artifacts/v4/cpu.json), [đối chiếu T4 và CPU](artifacts/v4/replay.csv), [phân tích bổ sung](v4/detail.py) |

Thứ tự hàng không bao gồm dòng tiêu đề. Hàng 1 trong `batch.npz` sau chuyển vị tương ứng 25.001 trong `inputs.csv`. Hàng 1 trong `scores.csv` là 80.001. Hàng 10.001 của tệp điểm là lượt 90.001. Không sắp xếp riêng một trong các tệp sau khi tách.

### 12.2. Trình tự tái lập

Trong thư mục `/home/min/anti-spam` của môi trường đã chuẩn bị, có thể thực hiện các phép kiểm tra sau. Không có bước huấn luyện cục bộ.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
.venv/bin/python v4/test_features.py
.venv/bin/python v4/prepare.py
.venv/bin/python v4/build.py
```

Mở notebook V4 trên Colab, chạy tất cả các ô. Notebook chứa ma trận nén và đáp án nhị phân riêng để không phải tải dữ liệu gốc. Bản V4 cần điểm nhị phân từ lần chạy V3 nếu dựng lại ma trận. Khi chỉ phát lại notebook đã đóng gói, không cần chạy lại T4. Gói kết quả đã tải đặt ở `artifacts/v4/AntiSpam_V4_FourInputs.zip`.

```bash
.venv/bin/python v4/verify.py
artifacts/pretrained/env/bin/python v4/replay.py
.venv/bin/python v4/detail.py
```

Bộ kiểm toán ghim SHA-256 của **đúng lần chạy này**. Lần chạy mới có thể thay đổi byte ZIP do thời gian đóng gói. Lưu kết quả lần mới riêng và đối chiếu nội dung, không ghi đè bằng chứng gốc. Môi trường T4 gốc dùng PyTorch 2.14.1+cu130. Cả hai lần chạy dùng LightGBM 4.6.0 và scikit-learn 1.6.1 cho phần tương ứng.

### 12.3. Dấu kiểm và phạm vi xác minh

| Đối tượng | SHA-256 |
|---|---|
| 100.000 bản ghi chuẩn hóa V3 | `8ac3e9ee86943df43354c77b3621ef07dee987d33bd713ef77597a47809c98e5` |
| CSV bốn cột V4 | `32a06e04ab37d2f96c32b47d8a899208bcda4586ae7a288c063effbdd622ddfb` |
| Ma trận V4 và đáp án riêng trong NPZ | `84f117ec369f0f79793936de848ee051b03f3fe10f439f474cd0a30a6532d4a7` |
| ZIP đầu ra V4 | `227b0ac4dcec9a2807ab28ea1d7f38c1d465f463904f2ab81c8185cbb14a49fc` |

Đã xác minh sáu tệp theo manifest ZIP, tạo lại đặc trưng, kiểm tra từ chối trường thừa, cùng giây, biên thời gian, khoảng cách và GPS thiếu. Đã nạp lại ba cây, tính lại bốn cấu hình trên 20.000 lượt validation và test bằng margin T4, đối chiếu điểm với sai số tuyệt đối dưới $10^{-12}$, ngưỡng và chỉ số. Điểm bản `text` trùng với đối chứng văn bản V3.

Chỉ năm mẫu được **chạy lại từ token tới đầu ra** bằng checkpoint nền cộng phần cập nhật nhị phân ở CPU FP32. Cả năm có cùng quyết định và cùng điểm cây cuối với kết quả từ margin T4 dù margin khác nhẹ. Không suy rộng năm ví dụ thành cam kết tương đương số học toàn bộ tập, tốc độ phục vụ hoặc hiệu quả thực địa.
