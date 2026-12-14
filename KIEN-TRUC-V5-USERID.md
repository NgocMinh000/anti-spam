# Phát hiện spam trong tin báo tiếng Việt với lịch sử người gửi

**Nghiên cứu thực nghiệm V5 · 100.000 lượt · 26.631 mã người gửi · 7 lĩnh vực · 1 mục tiêu nhị phân**

[Colab đã chạy](https://colab.research.google.com/drive/1_x391L8OSe_SjGJHBkjpKw0DnZ6s96hX) · [CSV năm cột](artifacts/v5/inputs.csv) · [Chỉ số](artifacts/v5/metrics.csv) · [Trọng số cây và tham số hiệu chỉnh](artifacts/v5/AntiSpam_V5_UserHistory.zip) · [Đối chứng V4](KIEN-TRUC-V4-BON-TRUONG.md)

## Tóm tắt

**Câu hỏi.** Khi đã biết văn bản, thời điểm và tọa độ thiết bị, liệu một mã ổn định cho mỗi người gửi có giúp phát hiện spam? Cần tách hai hiệu ứng. Người này có liên tục gửi lại cùng một câu không? Có bao nhiêu người khác nhau cùng gửi những tin tương tự?

**Phương pháp.** Dùng cùng điểm XLM-R nhị phân đã tinh chỉnh trên T4, cùng tập chia thời gian và cùng 21 đặc trưng nền của V4. Trên Colab học lại ba mô hình ghép theo ba bộ biến. Bản `stream` không sử dụng mã người gửi. Bản `personal` thêm tám biến về lịch sử 24 giờ của chính người gửi. Bản `history` thêm hai biến về số người gửi khác nhau. Mỗi bản có ngưỡng riêng, chọn với cùng trần FPR 1% trên validation.

**Kết quả chính.** Khi thêm tám biến cá nhân, số spam phát hiện tăng từ 1.057 lên 1.215 trên 3.844 spam, số tin hợp lệ bị gắn nhầm tăng từ 59 lên 62 trên 6.156 lượt. Cả 158 lượt tăng ròng đến từ nhóm có lịch sử 24 giờ. Tại sáu lĩnh vực đầu, số bắt đúng tăng từ 6 lên 76 trên 1.137. Thêm hai biến đếm người gửi làm AP tăng từ 0,8830 lên 0,8841 nhưng số bắt đúng tại ngưỡng riêng giảm 15.

**Kết luận.** Chọn `personal` làm ứng viên đánh giá tiếp trên tin thật. Nó cho recall cao nhất trong phép thử có kiểm soát này. FPR test 1,007% vẫn vượt nhẹ mục tiêu 1%, và còn bỏ lọt 1.061/1.137 spam trong sáu lĩnh vực đầu. Chỉ nên dùng điểm để hỗ trợ rà soát.

> **Điểm cần nhớ.** Năm trường đi vào hệ thống, riêng văn bản đi vào XLM-R. Mã người gửi làm khóa tra cứu. Cây chính nhận 29 số. Đầu phân loại có hai logit, bộ hiệu chỉnh xuất một xác suất. Không cần nhãn kèm tin mới.

*Dùng trình xem Markdown hỗ trợ Mermaid và LaTeX để hiện đủ sáu sơ đồ và các công thức.*

### Mục lục

1. [Câu hỏi, đầu vào và vai trò của nhãn](#s1)
2. [Dữ liệu và bảy lĩnh vực](#s2)
3. [Toàn cảnh kiến trúc suy luận](#s3)
4. [XLM-R từ ký tự tới hai logit](#s4)
5. [Lịch sử theo người gửi, thời gian và không gian](#s5)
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

Mỗi lần gửi là một quan sát $x_i=(s_i,\lambda_i,\phi_i,t_i,u_i)$. Mô hình ước lượng $P(Y_i=1\mid x_i,H_i)$, với $H_i=\{x_j:t_i-86400\le t_j<t_i\}$ và $H_i^u=\{x_j\in H_i:u_j=u_i\}$. Tập thứ nhất chứa các lượt trước trên toàn hệ thống. Tập thứ hai chỉ chứa các lượt trước của người gửi hiện tại. Đơn vị đánh giá là một lần gửi, không gán nhãn spam vĩnh viễn cho một tài khoản.

| Tên trường ngoài hệ thống | Kiểu và đơn vị | Quy tắc thực nghiệm |
|---|---|---|
| `text` | Chuỗi Unicode tiếng Việt | Bắt buộc có nội dung sau khi bỏ khoảng trắng hai đầu để kiểm tra. Giữ chuỗi gốc khi tính đặc trưng. |
| `longtitude` | Số độ kinh, từ −180 đến 180 | Giữ đúng cách viết người dùng yêu cầu. Cột nguồn `longitude` được đổi tên khi xuất. Không nhận đồng thời hai tên. |
| `latitude` | Số độ vĩ, từ −90 đến 90 | Tọa độ thiết bị khi gửi. Không giả định đây là vị trí sự việc. |
| `timestamp` | Số nguyên không âm, giây Unix | Sắp tăng dần. Cùng giây dùng chung ảnh chụp lịch sử. Giờ trong ngày tính theo UTC+7. |
| `userid` | Chuỗi đã mã hóa ổn định, bắt buộc khác rỗng | So sánh bằng chuỗi chính xác. Không chuyển sang số, không dùng mã làm đặc trưng, không nối vào câu. |

Nếu một trong hai tọa độ trống hoặc null, coi cả cặp là thiếu. Nếu có đủ hai số nhưng ngoài miền hợp lệ, trả lỗi dữ liệu. Không tự thay tọa độ thiếu bằng (0, 0). Phải chuyển mili giây về giây trước khi gọi, bộ đọc thử nghiệm chưa tự nhận biết sai đơn vị. Chuỗi trắng, thời gian sai định dạng và trường thừa đều bị từ chối ở bộ tạo đặc trưng. Lỗi đầu vào không phải bằng chứng spam.

```json
{
  "text": "mấy xe máy nẹt pô chạy vòng vòng trước cửa khoa nhi nãy giờ (phường 33)",
  "longtitude": 109.119436,
  "latitude": 12.183985,
  "timestamp": 1777751627,
  "userid": "ma_mo_phong_001"
}
```

### 1.2. Phân biệt dữ liệu thấy khi dự đoán với đáp án để nghiên cứu

| Thành phần | Có trong yêu cầu dự đoán? | Được dùng ở đâu? |
|---|---|---|
| Năm trường trên | Có | Mã hóa văn bản, tính đặc trưng, cập nhật lịch sử nếu dùng bản có trạng thái |
| Lịch sử và số người khác nhau | Không phải trường gửi thêm | Hệ thống tự tính từ các lượt cũ, không cần nhãn xác nhận của những lượt đó |
| Loại nội dung, hành vi, mức khẩn | Không | Không dùng làm đầu vào, đích học phụ, đầu ra phụ hay điều kiện chọn ngưỡng của V5 |
| Lĩnh vực 1–7 | Không | Thống kê phân bổ và kiểm toán sau khi đã chấm điểm. Không định tuyến, chọn mô hình hay đặt ngưỡng theo lĩnh vực |
| Đáp án nhị phân $y$ | Không | Đích huấn luyện và đối chiếu ngoại tuyến. 1 là spam theo mô phỏng, 0 là lượt còn lại |
| Mã sự việc, họ mẫu, tập chia, số dòng | Không | Bộ sinh cũ kiểm tra tách tập. V5 dùng thứ tự hàng để đối chiếu tệp, không biến số thứ tự thành đặc trưng |

**Giả định nghiên cứu.** Dựa trên thông tin trước đây rằng có dữ liệu đã gán nhãn, thí nghiệm giữ duy nhất đáp án spam/không spam ở tệp riêng. Nếu thực tế cũng không có đáp án nhị phân để học, bảy tỷ lệ lĩnh vực không xác định được tin nào là spam. Mục 9.5 đo thêm một quy tắc hoàn toàn không cần học nhãn. Muốn đo precision hay recall thực địa vẫn cần mẫu đã được con người xác nhận.

### 1.3. Kiểm soát thay đổi so với bản trước

V3 có cả nhánh học nhiều nhiệm vụ và các biến theo người dùng. V4 bỏ mã người gửi, đồng thời thay cách tính lịch sử chung. So trực tiếp hai bản đó không tách được đóng góp của `userid`. V5 lấy nhánh **nhị phân** từ V3, giữ lịch sử chung của V4 rồi lần lượt thêm các biến từ mã người gửi. Cả ba cấu hình không dùng TF-IDF, không học đầu ra nội dung, hành vi, khẩn cấp hay lĩnh vực. Không sử dụng tỷ lệ spam quá khứ theo người vì giả định không có nhãn phản hồi lúc chấm.

<a id="s2"></a>
## 2. Dữ liệu và bảy lĩnh vực

### 2.1. Nguồn và quy ước đáp án

Đây là **phép chiếu lại cùng 100.000 lượt mô phỏng**. V5 giữ nguyên câu, tọa độ, thời điểm, mã người gửi ổn định, thứ tự và đáp án nhị phân để không thay cả mẫu kiểm thử lẫn kiến trúc cùng lúc. Bộ sinh V3 bắt đầu từ 350 câu nghiệp vụ và 205 câu bổ trợ, biến đổi địa danh, tiền tố, hậu tố, chữ viết tắt, dấu tiếng Việt, trích dẫn, nhiễu và các kịch bản gửi nhiều lần. Nguồn dùng seed 913 để tách họ câu, 37019 để sinh lượt. Có 20 khối thời gian, mỗi khối 5.000 lượt trải trên năm ngày mô phỏng.

Đáp án kế thừa quy tắc của bộ sinh. Một lượt được đánh dấu spam nếu kịch bản là quảng cáo, lừa đảo, thử ứng dụng, vô nghĩa **hoặc** bị mô phỏng là phát tán lạm dụng. Tin thiếu thông tin hoặc ngoài phạm vi có thể vẫn được gán 0. Phản ánh trích dẫn quảng cáo cũng có thể hợp lệ. Việc gán đáp án diễn ra trước khi tạo tệp năm cột. Mô hình V5 không đọc các trường mô tả kịch bản. Quy ước này vẫn ảnh hưởng đến điều mà mô hình được yêu cầu học.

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

Có 26.631 mã người gửi và 52.652 nhóm sự việc giả lập. Không trùng nguyên văn, mã họ câu hoặc sự việc giữa bốn tập chính theo kiểm tra V3. Các quy tắc sinh câu và kịch bản lặp vẫn dùng chung. Chia theo họ câu không loại hết dấu hiệu của bộ sinh. Các mốc nhỏ bên trong 70.000 lượt học chia theo thời gian, không có cam kết tách họ câu giữa các mốc này.

**Sai lệch lớn nhất.** Tất cả mẫu không thuộc kiểu báo cáo của bộ sinh đều dồn vào lĩnh vực 7. Trong các lĩnh vực 1–6, spam chỉ xuất hiện do kịch bản phát tán lại. Tỷ lệ spam kiểm thử ở sáu lĩnh vực đầu là 19,64%, ở lĩnh vực 7 là 64,27%. Không được lấy kết quả lĩnh vực 7 để suy ra khả năng phát hiện spam trong sáu lĩnh vực còn lại.

<a id="s3"></a>
## 3. Toàn cảnh kiến trúc suy luận

**Hình 1. Bản `personal` dùng lịch sử theo người gửi.** Đọc từ trên xuống. Mũi tên nét đứt là cập nhật sau khi tính đặc trưng của toàn bộ nhóm cùng giây.

```mermaid
flowchart TD
    I["Một tin mới<br/>text · longtitude · latitude · timestamp · userid"]:::input
    V["Kiểm tra năm khóa, thời gian và GPS"]:::input
    I --> V
    V --> X["Văn bản → tokenizer → XLM-R<br/>12 khối · 768 chiều"]:::nn
    X --> C["Dense 768 → tanh → Dense 2<br/>z₀ và z₁"]:::nn
    C --> M["m = z₁ − z₀<br/>1 số"]:::nn
    V --> A["Độ dài, đa dạng ký tự, sin và cos giờ,<br/>cờ thiếu GPS · 5 số"]:::ctx
    V --> H["Tra lịch sử trước t<br/>cửa sổ tối đa 24 giờ"]:::ctx
    DB[("Tin quá khứ<br/>cùng năm trường")]:::ctx --> H
    H --> T["Lặp nguyên văn và mẫu số<br/>9 số"]:::ctx
    H --> G["Khoảng cách và mật độ trong 300 m<br/>6 số"]:::ctx
    H --> W["Lọc theo userid<br/>8 số về chính người gửi"]:::ctx
    W --> F
    M --> F["Ghép đúng thứ tự · 29 số float32"]:::join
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


**Cách đọc sơ đồ.** XLM-R cung cấp 1 số, tin hiện tại thêm 5 số, lịch sử trùng câu và vị trí thêm 9 + 6 số. Lọc theo người gửi thêm 8 số, tổng cộng 29. Cây không nhìn thấy mã gốc hay vector 768 chiều. Nhánh `history` ghép thêm hai số đếm người khác nhau, nâng lên 31.

**Hình 2. Cách dùng mã ổn định trong một nhóm cùng giây.**

```mermaid
flowchart TD
    G["Gom các tin cùng giây t"] --> E["Loại lượt cũ hơn 24 giờ"]
    E --> U["Tra userid của tin hiện tại"]
    U --> B{"Có lượt trước t trong 24 giờ?"}
    B -->|Không| N["no_history = 1, gap = -1<br/>các thống kê cá nhân còn lại bằng 0"]
    B -->|Có| Y["Đếm 1 phút, 10 phút, 1 giờ, 24 giờ<br/>khoảng nghỉ, tỷ lệ lặp, số lần trùng"]
    N --> M["Ghép đặc trưng và chấm điểm"]
    Y --> M
    M --> S["Hoàn tất cả nhóm rồi ghi lịch sử<br/>cả tin có cờ và không cờ"]
```

Không có lượt trong 24 giờ khác với thiếu mã. Nếu mã trống, bộ đọc từ chối dữ liệu thay vì gộp nhiều người vào cùng một khóa. Nếu nguồn thỉnh thoảng mất mã, có thể chuyển sang bản `stream` sau khi kiểm định luồng dự phòng. Thử nghiệm hiện tại không tự động chuyển nhánh.

<a id="s4"></a>
## 4. XLM-R từ ký tự tới hai logit

### 4.1. Cấu hình thực tế

Checkpoint `bangta/Scam-detection`, revision `d1cffe625ecdfdcaf208cd2b6ee8fe769a16fd0c`, kiến trúc `XLMRobertaForSequenceClassification`. Kích thước dưới đây được đối chiếu với [cấu hình cục bộ](artifacts/pretrained/sms/config.json), header trọng số, [mã khối Transformer](colab/encoder.py), [mã tạo bộ nhớ đệm](v3/encode.py) và [mã tinh chỉnh](v3/learn.py). Ký hiệu $B$ là kích thước lô và $L$ là độ dài đã đệm trong lô.

**Hình 3. Từ token đến điểm đưa cho cây.** Màu tím là phần đã tinh chỉnh ở lượt T4. Trong lần tính V5, toàn bộ mạng dùng lại kết quả đó.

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

Unit 0 ứng với nhãn 0, unit 1 ứng với spam. Khi học, cross-entropy nhận logits trực tiếp. Khi xuất dữ liệu cho cây, mã tính $m$ trực tiếp. Không cần chạy softmax rồi lấy logit ngược. **Softmax chú ý có $L$ vị trí, softmax phân loại có 2 lớp.** Không có softmax 7 lĩnh vực, 7 loại nội dung, 6 hành vi hay 4 mức khẩn trong V5. $p_1$ của mạng, xác suất đã hiệu chỉnh của bản `text` ở V4 và xác suất của `personal` là ba giá trị khác nhau.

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

Khoảng 2,76% tham số được tinh chỉnh ở V3. V5 không cập nhật lại tham số XLM-R. Lưu riêng 7.680.002 tham số giúp giảm kích thước gói thay đổi. Khi suy luận tin mới, vẫn cần checkpoint nền, tokenizer và toàn bộ phép tính của 12 khối.

<a id="s5"></a>
## 5. Lịch sử theo người gửi, thời gian và không gian

### 5.1. Thứ tự cập nhật

1. Đọc các tin tăng dần theo `timestamp`. Gom tất cả tin có cùng giây $t$ thành một nhóm.
2. Loại các phần tử có thời gian nhỏ hơn $t-86400$. Tại đúng biên trái vẫn giữ phần tử.
3. Với từng tin, tra bốn chỉ mục theo mã người gửi, chuỗi nguyên văn, mẫu thay số và ô không gian. Không đọc nhãn hay kết quả chấm trước.
4. Xuất các đặc trưng cho mọi tin trong nhóm. Sau đó thêm cả nhóm vào chỉ mục. Hai tin cùng giây không được nhìn thấy nhau.
5. Giữ trạng thái qua ranh giới các tập vì tin trước thời điểm dự đoán đã quan sát được. Không dùng tin tương lai. Nếu xử lý trực tuyến, phải đóng nhóm cùng giây trước khi đưa vào lịch sử. Mã thử nghiệm xử lý một luồng đã sắp xếp, chưa xử lý sự kiện đến muộn qua nhiều máy.

Chuỗi nguyên văn so sánh bằng phép bằng trên `text`. Mẫu thay mỗi dãy chữ số liên tiếp bằng một dấu `#`. Ví dụ “tổ 12” và “tổ 35” có cùng mẫu. Đây là phép gom thô, có thể làm trùng hai địa điểm hoàn toàn khác nhau. Dùng chính mã ổn định để liên kết các lượt, không suy đoán danh tính từ tọa độ.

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

### 5.3. Từ điển đầy đủ 33 cột trung gian

Số thứ tự tính từ 0. **B** là bộ biến nền dùng ở cả ba cấu hình. **P** dùng ở `personal` và `history`. **H** chỉ dùng ở `history`. Dấu gạch ngang là hai cột giữ để kiểm tra tương thích V4, không cấp cho cây V5. Độ dài tính theo ký tự Unicode của Python. Cửa sổ $w$ giây luôn là $[t-w,t)$.

| Cột | Tên | Công thức hoặc ý nghĩa | Dùng |
|---:|---|---|---|
| 0 | `margin` | Logit spam trừ logit còn lại của XLM-R | B |
| 1 | `length` | `len(text)` | B |
| 2 | `diversity` | Số ký tự khác nhau chia độ dài | B |
| 3 | `sin_hour` | $\sin\theta$ với $\theta=2\pi((t+25200)\bmod86400)/86400$ | B |
| 4 | `cos_hour` | $\cos\theta$, giúp giữ tính tuần hoàn qua nửa đêm | B |
| 5 | `missing` | 1 khi thiếu cặp GPS, 0 nếu có | B |
| 6 | `lon_01` | Kinh độ làm tròn một chữ số thập phân, thiếu dùng −999 | — |
| 7 | `lat_01` | Vĩ độ làm tròn một chữ số thập phân, thiếu dùng −999 | — |
| 8 | `exact_60` | Số lần trùng nguyên văn trong 60 giây | B |
| 9 | `exact_600` | Trùng nguyên văn trong 10 phút | B |
| 10 | `exact_3600` | Trùng nguyên văn trong 1 giờ | B |
| 11 | `exact_86400` | Trùng nguyên văn trong 24 giờ | B |
| 12 | `gap_exact` | Giây từ lần trùng nguyên văn gần nhất trong 24 giờ, vắng dùng −1 | B |
| 13 | `template_600` | Trùng mẫu thay số trong 10 phút | B |
| 14 | `template_3600` | Trùng mẫu trong 1 giờ | B |
| 15 | `template_86400` | Trùng mẫu trong 24 giờ | B |
| 16 | `gap_template` | Giây từ lần trùng mẫu gần nhất trong 24 giờ, vắng dùng −1 | B |
| 17 | `near_600` | Số lượt trong 300 m và 10 phút | B |
| 18 | `near_3600` | Số lượt trong 300 m và 1 giờ | B |
| 19 | `near_exact_3600` | Trong 300 m và 1 giờ, có cùng nguyên văn | B |
| 20 | `near_template_3600` | Trong 300 m và 1 giờ, có cùng mẫu | B |
| 21 | `gap_near` | Giây từ lượt gần nhất về thời gian trong 300 m và 1 giờ, vắng dùng −1 | B |
| 22 | `far_exact_3600` | Cùng nguyên văn trong giờ qua, có GPS và xa hơn 300 m | B |
| 23 | `no_history` | 1 nếu không có lần gửi nào của cùng mã trong 24 giờ, ngược lại 0 | P |
| 24 | `user_60` | Số lượt cùng mã trong 60 giây | P |
| 25 | `user_600` | Số lượt cùng mã trong 10 phút | P |
| 26 | `user_3600` | Số lượt cùng mã trong 1 giờ | P |
| 27 | `user_86400` | Số lượt cùng mã trong 24 giờ | P |
| 28 | `user_gap` | Giây từ lần gửi gần nhất của mã này trong 24 giờ. Vắng dùng −1 | P |
| 29 | `user_dup` | Với n lượt cũ cùng mã trong 24 giờ có d chuỗi khác nhau, lấy 1 − d/n. Khi n = 0 lấy 0 | P |
| 30 | `user_exact` | Số lượt cũ cùng mã trong 24 giờ trùng nguyên văn với tin hiện tại | P |
| 31 | `near_users` | Số mã khác nhau trong 300 m và 1 giờ. Tin hiện tại thiếu GPS dùng −1 | H |
| 32 | `template_users` | Số mã khác nhau có cùng mẫu thay số trong 24 giờ | H |

**Thứ tự cột.** `stream` lấy 0–5 và 8–22. `personal` lấy 0–5 và 8–30. `history` lấy 0–5 và 8–32. Không đưa tọa độ tuyệt đối đã làm tròn ở cột 6–7 vào ba cây. Không chuẩn hóa z-score. Những mã từng xuất hiện trong vùng hoặc mẫu được đếm một lần mỗi mã, kể cả mã hiện tại nếu đã có lượt cũ phù hợp.

### 5.4. Phân biệt người gửi lặp với nhiều người cùng báo

Giả sử trong 10 phút qua có ba lượt có cùng nội dung ở cùng khu vực, không có lịch sử nào khác. Tin thứ tư có cùng câu và do A gửi. A, B, C, D chỉ là mã mô phỏng.

| Ba mã trong quá khứ | `exact_600` | `user_600` | `user_exact` | `user_dup` | `near_users` | `no_history` |
|---|---:|---:|---:|---:|---:|---:|
| A, A, A | 3 | 3 | 3 | 2/3 | 1 | 0 |
| A, B, C | 3 | 1 | 1 | 0 | 3 | 0 |
| B, C, D | 3 | 0 | 0 | 0 | 3 | 1 |

V4 không phân biệt được ba trường hợp khi văn bản, thời gian và vị trí đều giống nhau. V5 có thêm căn cứ, nhưng không biết A cố tình phát tán, đang bổ sung thông tin hay chỉ gửi lại do chưa có phản hồi. Tỷ lệ lặp chỉ đo trong **các câu trước**. Số lần trùng hiện tại mới so sánh các câu trước với câu vừa đến.

<a id="s6"></a>
## 6. LightGBM, xác suất và quyết định

### 6.1. Cây học gì?

Gọi $u_i$ là vector 21, 29 hoặc 31 số. Mỗi cây phân nhánh theo những phép so sánh trên từng cột, đi đến đúng một lá chứa giá trị thực. Các cây được thêm tuần tự để giảm mất mát nhị phân. Với $F$ là điểm thô và $p=\sigma(F)$, mất mát từng mẫu là $-y\log p-(1-y)\log(1-p)$, gradient là $p-y$ và đạo hàm bậc hai là $p(1-p)$.

Mô hình đã xuất trả tổng giá trị lá $F(u)=\sum_{j=1}^{160}f_j(u)$. Điểm nền và hệ số học đã phản ánh trong mô hình lưu. Dùng `raw_score=True`, không tự nhân thêm 0,05 lần nữa. Một cây không bỏ phiếu một nhãn cứng. Không có tầng softmax mới sau 160 cây.

| Tham số | Giá trị của cả ba mô hình ghép |
|---|---|
| Mục tiêu | `binary`, 1 điểm mỗi vòng |
| Số vòng, tốc độ học | 160, 0,05 |
| Số lá tối đa, độ sâu tối đa | 15, 5 |
| Số quan sát tối thiểu đăng ký cho một lá | 15 |
| Chế độ | CPU Colab, 1 luồng, deterministic, force_col_wise |
| Seed | 42 |
| Chọn vòng, trọng số | Dùng đủ 160 vòng, không bật dừng sớm hay trọng số lớp riêng |
| Tổng lá quan sát | 2.400 ở mỗi mô hình |

### 6.2. Hiệu chỉnh và chọn ngưỡng

Đặt $v=F(u)$ cho từng cây. Hồi quy logistic một chiều học trên 10.000 lượt hiệu chỉnh, dùng `LogisticRegression(max_iter=300)` với thiết lập còn lại mặc định trong scikit-learn 1.6.1.

$$
\widehat p=\sigma(av+b)=\frac{1}{1+\exp(-(av+b))},\qquad
\widehat y=\mathbf 1\{\widehat p\geq\tau\}.
$$

| Mô hình | Số biến trước cây | $a$ | $b$ | $\tau$ |
|---|---:|---:|---:|---:|
| `stream` | 21 | 0,897725698 | −0,149595453 | 0,9951563697929816 |
| `personal` | 29 | 0,938540556 | −0,108319789 | 0,9951578293048038 |
| `history` | 31 | 0,940813553 | −0,112068639 | 0,9952812367838808 |

Khi triển khai, dùng hệ số đầy đủ trong [calibration.json](artifacts/v5/calibration.json). Cả ba hệ số a đều dương nên hiệu chỉnh riêng giữ nguyên thứ tự điểm trong mỗi mô hình. Không dùng mặc định 0,5 hoặc so trực tiếp điểm chưa hiệu chỉnh với ngưỡng đã hiệu chỉnh.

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
    G --> H["Ghép thống kê lịch sử cùng hàng<br/>và học 3 mô hình cây"]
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

Tạo [inputs.csv](artifacts/v5/inputs.csv), [target.csv](artifacts/v5/target.csv) và [domains.csv](artifacts/v5/domains.csv) theo cùng thứ tự hàng. Hàm tạo đặc trưng chỉ mở tệp thứ nhất. Tính lịch sử trên 100.000 dòng. Kiểm tra 23 cột đầu và đáp án trùng khớp với bộ V4 sau khi ghép. Nối 75.000 giá trị `old` từ `scores.npz` của V3 với các hàng 25.001–100.000. `old` là margin của **mạng văn bản nhị phân trước mọi cây**. Điểm `legacy`, `p_abuse` và `p_bad` đều không được nối.

Ma trận tính toán có shape $75.000\times33$, lưu chuyển vị trong tệp nén để giảm kích thước. Mã người gửi, câu gốc, tọa độ gốc và lĩnh vực không có trong gói học V5 trên Colab. Vector đích dài 75.000 nằm riêng. Cây học 45.000 hàng đầu của ma trận, gồm 16.175 spam và 28.825 lượt hợp lệ. Không cho cây học điểm của một mạng đã thấy chính mẫu đó trong tập huấn luyện. Sổ tay V5 chạy trên Colab CPU, không cần thêm lượt tinh chỉnh GPU. Không huấn luyện trên máy cá nhân.

### 7.3. Giai đoạn 3 · Hiệu chỉnh, chốt ngưỡng và kiểm thử

Học sigmoid trên 10.000 hàng tiếp theo. Dùng 10.000 hàng kế tiếp chọn ngưỡng. Chỉ sau đó đo trên 10.000 hàng cuối. Mỗi biến thể có hàm sigmoid và ngưỡng riêng nhưng dùng cùng giới hạn FPR. Các bảng phân tích sau kiểm thử không quay ngược để thay mô hình. Vì đã phân tích nhiều lần trên tập V3, cần một tập tương lai độc lập trước khi chốt sản phẩm.

<a id="s8"></a>
## 8. Phép đo và kết quả so sánh

### 8.1. Định nghĩa

- **TP** là spam gắn đúng cờ, **FN** là spam lọt, **FP** là lượt hợp lệ bị gắn nhầm, **TN** là lượt hợp lệ không bị gắn cờ.
- **Precision** $=TP/(TP+FP)$ trả lời trong số bị gắn cờ có bao nhiêu spam. **Recall** $=TP/(TP+FN)$ trả lời bắt được bao nhiêu spam. **FPR** $=FP/(FP+TN)$ đo phần tin hợp lệ bị ảnh hưởng.
- **F1** $=2TP/(2TP+FP+FN)$. **AP** $=\sum_k(R_k-R_{k-1})P_k$ tổng hợp precision theo mức tăng recall khi hạ ngưỡng. AP cao hơn cho biết xếp hạng tốt hơn trên cùng dữ liệu. AP không phải tỷ lệ bắt được ở một ngưỡng.
- **Brier** $=N^{-1}\sum_i(\widehat p_i-y_i)^2$. Thấp hơn nghĩa là sai số bình phương xác suất nhỏ hơn. Không đủ để khẳng định điểm đã hiệu chỉnh tốt trên các nhóm nhỏ hay dữ liệu thật.

### 8.2. Kết quả chọn ngưỡng trên validation

| Mô hình | TP | FP | Recall | FPR | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|
| `stream` | 1.174 | 62 | 32,49% | 0,971% | 0,8498 | 0,1235 |
| `personal` | 1.273 | 63 | 35,23% | 0,986% | 0,8688 | 0,1142 |
| `history` | 1.267 | 60 | 35,07% | 0,939% | 0,8696 | 0,1136 |

### 8.3. Kết quả trên test sau khi cố định ngưỡng

| Mô hình | TP | FP | TN | FN | Precision | Recall | FPR | F1 | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `stream` | 1.057 | 59 | 6.097 | 2.787 | 94,71% | 27,50% | 0,958% | 0,4262 | 0,8616 | 0,1239 |
| **`personal`** | **1.215** | **62** | **6.094** | **2.629** | **95,14%** | **31,61%** | **1,007%** | **0,4745** | **0,8830** | **0,1127** |
| `history` | 1.200 | 63 | 6.093 | 2.644 | 95,01% | 31,22% | 1,023% | 0,4699 | 0,8841 | 0,1119 |

`personal` bắt thêm 167 lượt và mất 9 lượt spam mà `stream` từng bắt, đồng thời tạo 4 FP và sửa 1 FP cũ. Chênh lệch ròng là +158 TP và +3 FP. Recall tăng 4,11 điểm phần trăm. Số FP tối đa để đạt 1% trên test là 61. `personal` vượt 1 lượt và `history` vượt 2 lượt. Không điều chỉnh lại ngưỡng trên test.

So với `history`, `personal` bắt thêm 24 và mất 9 spam, giảm 1 FP. `history` có AP và Brier nhỉnh hơn, phù hợp làm đối chứng nếu ưu tiên xếp hạng thay vì quyết định tại một ngưỡng cố định.

**Độ ổn định nội bộ.** Chia 10 ngày test thành 20 khối 12 giờ, lấy lại 20 khối có hoàn lại 5.000 lần, seed 913. Giữ nguyên dự đoán ghép cặp và ngưỡng. Khoảng phân vị 2,5–97,5% của chênh lệch `personal` trừ `stream` là +3,69 đến +4,54 điểm phần trăm recall và −0,016 đến +0,119 điểm FPR. Đây là phép kiểm tra độ nhạy theo thời gian trên cùng một tập mô phỏng, không đo được biến động do huấn luyện lại hay dùng dữ liệu thực.

### 8.4. Đặt trong bối cảnh các thí nghiệm cũ

| Mô hình | Dùng lịch sử theo người? | Học nhãn phụ? | TP | FP | Recall | AP | TP lĩnh vực 1–6 |
|---|---|---|---:|---:|---:|---:|---:|
| V3 nhị phân + cây + TF-IDF | Có | Không | 934 | 0 | 24,30% | 0,9166 | 84 |
| V3 nhị phân + cây bỏ TF-IDF | Có | Không | 1.196 | 47 | 31,11% | 0,8914 | 93 |
| V3 đa nhiệm + cây + TF-IDF | Có | Có | 1.696 | 3 | 44,12% | 0,9197 | 200 |
| V3 đa nhiệm + cây bỏ TF-IDF | Có | Có | 2.117 | 59 | 55,07% | 0,8992 | 238 |
| V3 tách ba nhiệm vụ | Có | Có | 1.882 | 42 | 48,96% | 0,8949 | 348 |
| **V4 một tin** | Không | Không | **998** | **59** | **25,96%** | **0,7732** | **0** |
| **V4 lịch sử ẩn danh** | Không | Không | **1.057** | **59** | **27,50%** | **0,8616** | **6** |
| V5 `personal` | Có | Không | 1.215 | 62 | 31,61% | 0,8830 | 76 |
| V5 `history` | Có | Không | 1.200 | 63 | 31,22% | 0,8841 | 68 |

V3 nhị phân bỏ TF-IDF vẫn là đối chứng đáng giữ. Nó bắt ít hơn `personal` 19 spam toàn tập nhưng giảm 15 FP, đạt AP cao hơn và bắt thêm 17 spam ở sáu lĩnh vực đầu. V3 dùng bộ đặc trưng khác. Chỉ phép so giữa ba cấu hình V5 giữ cố định các cột nền. Các bản đa nhiệm V3 cần nhãn phụ khi học nên không phù hợp giả định hiện tại.

<a id="s9"></a>
## 9. Sai số theo lĩnh vực, ngưỡng và tải duyệt

### 9.1. Kết quả trên bảy lĩnh vực

Các cột TP là số spam phát hiện. Hai cột cuối áp dụng cho `personal`. Toàn bộ FP của cả ba cấu hình nằm trong lĩnh vực 7.

| Lĩnh vực | Spam | Hợp lệ | TP stream | TP personal | TP history | Recall personal | FP personal |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 · Trật tự công cộng | 232 | 1.029 | 1 | 9 | 8 | 3,88% | 0 |
| 2 · Điều kiện ANTT | 139 | 808 | 2 | 9 | 8 | 6,47% | 0 |
| 3 · Tệ nạn xã hội | 257 | 925 | 0 | 19 | 19 | 7,39% | 0 |
| 4 · Nghi chứa chấp | 185 | 555 | 1 | 11 | 8 | 5,95% | 0 |
| 5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ | 112 | 554 | 1 | 13 | 12 | 11,61% | 0 |
| 6 · Lừa đảo, ép giá du khách | 212 | 780 | 1 | 15 | 13 | 7,08% | 0 |
| 7 · Khác / ngoài phạm vi | 2.707 | 1.505 | 1.051 | 1.139 | 1.132 | 42,08% | 62 |
| **Sáu lĩnh vực đầu** | **1.137** | **4.651** | **6** | **76** | **68** | **6,68%** | **0** |

Recall trung bình khi mỗi lĩnh vực có cùng trọng số là 6,09% ở `stream`, 12,06% ở `personal` và 11,37% ở `history`. AP của `personal` trong sáu nhóm đầu là 0,6233 và ở nhóm 7 là 0,9483. FPR riêng nhóm 7 đạt 4,12%. Một ngưỡng chung có thể che khuất chênh lệch lớn giữa các nhóm. Không dùng ngưỡng theo lĩnh vực vì không có đầu vào này.

### 9.2. Độ nhạy của `personal` theo trần FPR

Mỗi ngưỡng được chọn ở validation, áp nguyên sang test. Các hàng ngoài mức 1% chỉ để phân tích và chưa được kiểm định trên tập mới.

| Trần validation | Ngưỡng xấp xỉ | TP | FP | TP nhóm 1–6 | FP nhóm 1–6 | FP nhóm 7 |
|---:|---:|---:|---:|---:|---:|---:|
| 0% | 0,997427 | 838 | 2 | 56 | 0 | 2 |
| 0,1% | 0,996999 | 1.006 | 2 | 64 | 0 | 2 |
| 0,5% | 0,996336 | 1.132 | 32 | 66 | 0 | 32 |
| **1%** | **0,995158** | **1.215** | **62** | **76** | **0** | **62** |
| 2% | 0,843433 | 2.160 | 132 | 178 | 30 | 102 |
| 5% | 0,557668 | 2.550 | 284 | 360 | 124 | 160 |
| 10% | 0,396763 | 2.855 | 562 | 573 | 341 | 221 |

Nếu siết trần từ 1% xuống 0,5%, giảm 30 FP nhưng mất 83 TP. Nới từ 1% lên 2% tăng 945 TP nhưng thêm 70 FP. Đây là lựa chọn chính sách theo khả năng duyệt và chi phí gắn nhầm. Không dùng các số liệu trên để hứa hẹn trần lỗi ngoài thực địa.

### 9.3. Cùng ngân sách duyệt

Mỗi ô là TP / FP trong nhóm điểm cao nhất, giữ trọn nhóm đồng điểm ở biên. Đây là xếp hạng ngoại tuyến trên toàn bộ test.

| Ngân sách | `stream` | `personal` | `history` |
|---:|---:|---:|---:|
| 500 | 500 / 0 | 500 / 0 | 500 / 0 |
| 1.000 | 973 / 36 | 998 / 2 | 999 / 3 |
| 1.500 | 1.427 / 73 | 1.428 / 72 | 1.428 / 72 |
| 2.000 | 1.885 / 115 | 1.902 / 98 | 1.906 / 94 |
| 2.500 | 2.284 / 216 | 2.326 / 174 | 2.332 / 168 |
| 3.000 | 2.585 / 415 | 2.639 / 361 | 2.645 / 355 |

Ở 2.000 lượt, `personal` chỉ bắt thêm 17 so với `stream`. Chênh 158 ở ngưỡng riêng bao gồm tác động của thay đổi số lượng gắn cờ. Tại mốc này `personal` bắt đúng 162 và nhầm 7 lượt ở sáu lĩnh vực đầu.

### 9.4. Những tin nào được lợi từ lịch sử cá nhân?

| Nhóm | Lượt | Spam | Hợp lệ | TP stream | TP personal | FP personal | Recall personal |
|---|---:|---:|---:|---:|---:|---:|---:|
| Không có lịch sử cùng mã trong 24 giờ | 6.206 | 1.681 | 4.525 | 607 | 607 | 62 | 36,11% |
| Có lịch sử cùng mã trong 24 giờ | 3.794 | 2.163 | 1.631 | 450 | 608 | 0 | 28,11% |
| Cùng mã từng gửi đúng câu trong 24 giờ | 2.626 | 1.694 | 932 | 351 | 502 | 0 | 29,63% |
| Có GPS | 8.183 | 3.094 | 5.089 | 871 | 994 | 57 | 32,13% |
| Thiếu GPS | 1.817 | 750 | 1.067 | 186 | 221 | 5 | 29,47% |
| Trùng nguyên văn toàn hệ thống trong 1 giờ | 3.297 | 2.060 | 1.237 | 434 | 582 | 0 | 28,25% |
| Chưa trùng nguyên văn toàn hệ thống trong 1 giờ | 6.703 | 1.784 | 4.919 | 623 | 633 | 62 | 35,48% |

Hai hàng đầu chia hết tập test. Những hàng khác có thể chồng nhau. Trong 158 TP tăng ròng, 151 thuộc nhóm đã từng gửi đúng câu. Có 932 lượt hợp lệ cũng cùng người gửi và cùng câu trong 24 giờ. Vì vậy đặt luật cứng “gửi lại là spam” sẽ gây nhiều báo nhầm. Nhóm không có lịch sử gồm cả người đã gửi trước đó hơn 24 giờ. Không được đồng nhất với tài khoản mới.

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
  "timestamp": 1777717213,
  "userid": "ed3629ba872232cc34e6"
}
```

**Bước A.** Tokenizer sinh 41 ID. Với lô một mẫu không đệm, embedding có dạng $1\times41\times768$, mỗi khối có 12 ma trận chú ý $41\times41$, biểu diễn token đầu sau khối cuối là vector 768 phần tử.

```text
[0, 2259, 21928, 9216, 12, 2059, 808, 120050, 60996, 15091,
 2259, 16036, 1885, 4, 3090, 4603, 5031, 26148, 4449, 2232,
 687, 15995, 68090, 5031, 4, 2259, 1408, 18145, 1917, 4449,
 5, 2558, 1008, 1000, 8086, 1943, 2261, 5995, 6, 113612,
 2]
```

**Bước B.** Chạy lại ở CPU FP32 với trọng số đã lưu cho logits $[0{,}71426654,\ -0{,}70848203]$. Margin CPU là −1,42274857 và softmax spam là 0,19423105. T4 chỉ lưu hiệu hai logit, bằng −1,42285156, tương đương softmax spam 0,19421494. Không thể khôi phục hai logit tuyệt đối của T4 từ hiệu của chúng. Điểm `text` sau sigmoid riêng là 0,21032745.

**Bước C.** Trước giây này có sáu tin cùng nguyên văn trong 10 phút, trong đó không có tin nào cùng nguyên văn trong 60 giây. Có bảy tin trong 300 m, sáu trùng nguyên văn. Tin trùng gần nhất cách 106 giây. Tuy nhiên, chính người gửi hiện tại chưa có lượt trước trong 24 giờ. Vector thực đưa cho cây `personal` theo đúng thứ tự của mục 5, đã làm tròn khi trình bày,

```text
[-1.42285156, 143, 0.3146853, -0.98497146, -0.17271708, 0,
 0, 6, 6, 6, 106, 6, 6, 6, 106, 7, 7, 6, 6, 106, 0,
 1, 0, 0, 0, 0, -1, 0, 0]
```

**Bước D.** Lần theo [cây đầu tiên](artifacts/v5/personal.txt). Các ngưỡng dưới đây làm tròn để đọc.

| Nút | Phép so sánh của cây | Kết quả | Đi tiếp |
|---|---|---|---|
| 0 | `margin` = −1,42285 ≤ 0,35167 | Đúng | Trái |
| 1 | `template_600` = 6 ≤ khoảng $10^{-35}$ | Sai | Phải |
| 2 | `length` = 143 ≤ 70,5 | Sai | Phải |
| 4 | `template_3600` = 6 ≤ 3,5 | Sai | Phải |
| 9 | `user_3600` = 0 ≤ 5,5 | Đúng | Trái, lá số 5 |

Lá số 5 của cây đầu có giá trị −0,51902216. Cộng lá đã chọn từ toàn bộ 160 cây được $F=4{,}30451663$. Không lấy riêng dấu của cây đầu để kết luận.

**Bước E.** Hiệu chỉnh và so ngưỡng,

$$
\widehat p=\sigma(0{,}938540556\times4{,}30451663-0{,}108319789)
=0{,}98076580 < 0{,}99515783.
$$

Đáp án mô phỏng là 1. `personal` bỏ lọt lượt này, trong khi `stream` cho 0,997803 và bắt đúng. Mô hình mới có thể hạ điểm khi phát hiện các câu trùng đến từ những mã khác. Ở ví dụ này, có bốn mã trước đó đã dùng cùng mẫu trong 24 giờ.

### 10.2. Mẫu 90.032 · Khi lịch sử giúp sửa lỗi

Tin mô phỏng phản ánh phiếu giảm giá nghỉ dưỡng bị khách sạn xác nhận là giả. GPS bị thiếu. Cùng một mã đã gửi 8 lần trong 10 phút, trong đó 6 lần giống hệt tin hiện tại. Lượt trước cách 15 giây. Có 3 câu phân biệt trong 8 lượt, nên `user_dup` bằng 1 − 3/8 = 0,625. Vector cá nhân là `[0, 1, 8, 8, 8, 15, 0.625, 6]`.

Điểm `stream` bằng 0,977376, dưới ngưỡng của nó. `personal` cho 0,997397, vượt ngưỡng và bắt đúng theo đáp án mô phỏng. Hai mẫu 90.032 và 90.471 đều có sáu lần trùng trong mười phút nhưng có lịch sử cá nhân rất khác. Không thể quy toàn bộ chênh lệch giữa hai tin cho một biến vì câu và GPS cũng khác.

### 10.3. Hai lỗi có nguyên nhân khác nhau

| Dòng | Nội dung mô phỏng | Đáp án | Điểm `personal` | Nhận định |
|---|---|---:|---:|---|
| 90.180 | “em gửi: tui có việc cần báo mà chưa có đủ thông tin. !” | 0 | 0,996755 | Gắn nhầm. Chưa có trùng nguyên văn hay trùng mẫu trong 24 giờ, margin văn bản đã rất cao (6,425781). Cần ví dụ tin thiếu chi tiết nhưng hợp lệ. |
| 90.840 | “mấy xe máy nẹt pô chạy vòng vòng trước cửa khoa nhi nãy giờ (phường 33)” | 1 | 0,437849 | Bỏ lọt. Một lần trùng cách 411 giây, cùng khu vực. Dữ liệu quan sát cũng phù hợp với trường hợp báo lại chính đáng. |
| 90.842 | Cùng nguyên văn dòng 90.840, tọa độ khác và sau 48 giây | 1 | 0,714370 | Hai lần trùng trước đều ở xa hơn 300 m. Điểm tăng nhưng chưa đủ vượt ngưỡng. |

Hai dòng cuối cho thấy cùng một câu có margin bằng nhau nhưng khác điểm cuối. Chênh lệch này không chứng minh được ý định gửi tin của bất kỳ cá nhân nào.

<a id="s11"></a>
## 11. Chẩn đoán, giới hạn và hướng cải tiến

### 11.1. Sai ở dữ liệu, mô hình hay quyết định?

| Tầng | Bằng chứng | Điều được phép kết luận |
|---|---|---|
| Định nghĩa mục tiêu | Một tin mô tả sự việc đúng dạng có thể mang nhãn spam vì cách nó được phát tán | Một nhãn đang gộp chất lượng nội dung với cách xuất hiện trong luồng. Năm trường không xác nhận động cơ hay tính có thật của vụ việc. |
| Khả năng phân biệt của văn bản | Trong 5.574 chuỗi test có 149 chuỗi mang cả hai đáp án ở những lượt khác nhau, bao phủ 1.298 lượt | Ngay cả bộ phân loại chỉ đọc chuỗi và biết nhãn đa số của từng chuỗi test cũng sai tối thiểu 394 lượt. Đây là cận dưới lỗi của quy tắc cố định theo nguyên văn, không phải cận của mô hình có thời gian và GPS. |
| Phân bố các kịch bản | Sáu miền đầu chỉ có spam phát tán lại, miền 7 tập trung các dạng spam nội dung | Dữ liệu 100.000 hàng vẫn thiếu tổ hợp khó. Cần đa dạng tình huống gốc và tình huống đối chứng. |
| Lịch sử | 151/158 TP tăng ròng thuộc nhóm chính người đó đã gửi đúng câu | Tác dụng tập trung ở nhóm lặp. Mã mới hoặc lâu không gửi mang ít tín hiệu cá nhân hơn. |
| Tầng ghép | Trong `personal`, margin chiếm 54,42% tổng gain, số lượt trong giờ 4,34%, tỷ lệ lặp 4,12%, số lượt trong 10 phút 1,81% | Gain đo giảm mất mát ở các lần tách nút trên tập học. Không diễn giải thành phần trăm nguyên nhân hoặc xác suất của từng tin. |
| Chính sách | Nới trần FPR từ 1% lên 2% làm TP nhóm 1–6 tăng từ 76 lên 178 | Ở mức 2% vẫn bỏ sót 959/1.137, cần sửa cách sinh và đánh giá dữ liệu. |
| Phạm vi kiểm chứng | Một bộ mô phỏng, một cách sinh, một chuỗi mốc học | Chưa tách được ảnh hưởng riêng của số epoch, kích thước mô hình, lượng dữ liệu và quy tắc gán nhãn. Không có căn cứ kết luận chỉ cần fine-tune lâu hơn. |

Cận 394 được tính bằng $\sum_s\min(n_{s,0},n_{s,1})$ trên các chuỗi của test. Đây chỉ là phép chẩn đoán sau đo. Không sử dụng nhãn đa số của test để dự đoán.

### 11.2. Kiến trúc nên thử tiếp theo trong giới hạn năm trường

**Hình 6. Đề xuất nghiên cứu, chưa được tính như một mô hình mới trong các bảng trên.**

```mermaid
flowchart TD
    I["Cùng năm trường"] --> X["Điểm spam từ văn bản<br/>giữ mô hình nhị phân đối chứng"]
    I --> H["Tra tin gần trước thời điểm t<br/>nguyên văn, gần nghĩa, thời gian, khoảng cách"]
    H --> D["Điểm tương đồng và cụm trùng<br/>không suy danh tính"]
    X --> A["Xếp hạng để kiểm tra nội dung"]
    D --> B["Gợi ý liên kết các tin có thể cùng sự việc"]
    A --> R["Người tiếp nhận xem tin gốc"]
    B --> R
    R --> F["Đối chiếu đáp án spam độc lập<br/>cho lượt đánh giá tiếp theo"]
```

1. **Tách quyết định nghiệp vụ.** Khi một tin có nhiều bản giống nhau, gợi ý nhóm liên quan nhưng vẫn giữ từng bản gốc. Không tự chuyển mọi tin cùng cụm thành spam. Nếu chính sách muốn coi lạm dụng phát tán là spam, ghi rõ tiêu chí mà người duyệt thực sự có thể quan sát khi chỉ có năm trường.
2. **Sửa phân bố trước khi tăng epoch.** Tạo riêng các cặp tin hợp lệ và spam cùng chủ đề ở cả bảy lĩnh vực. Đưa vào tin thật ngắn, báo từ xa, mất GPS, trích dẫn lời quảng cáo, nhiều người báo cùng việc và tin thay đổi một phần câu. Đồng nhất độ dài, lỗi chính tả và tiền tố giữa các lớp. Không ép tỷ lệ 1/7 thành giả định lưu lượng thực.
3. **Kiểm soát thông tin thời gian.** Khi đánh giá lượt đầu của một cụm, không gán cho mô hình trách nhiệm nhận biết hành vi chỉ xuất hiện sau đó mà không báo riêng giới hạn này. Nếu cần gộp sau vài phút, đánh giá thành nhiệm vụ cập nhật riêng, duy trì đường tiếp nhận ban đầu.
4. **Thử nghiệm có kiểm soát.** Cố định chia tập, checkpoint và phương pháp chọn ngưỡng. Thử thêm độ tương tự ký tự và ngữ nghĩa chỉ với các tin quá khứ. So với `personal` cả khi có và khi thiếu GPS. Chạy nhiều seed, đánh giá trên tập thời gian mới cùng các mẫu do người duyệt gán nhãn độc lập.
5. **Điều kiện sử dụng.** Báo cáo recall từng lĩnh vực, macro recall, FP trên 1.000 tin hợp lệ và số lượt phải duyệt mỗi ngày. Dùng một ngưỡng chung nếu lĩnh vực không có lúc suy luận. Trước khi vận hành, đo p50, p95, p99 trên CPU ở lưu lượng thực, gồm token hóa, truy vấn lịch sử và chấm mô hình. Mục tiêu dưới 10 giây chưa được xác nhận bằng thí nghiệm này.

### 11.3. Các giới hạn vận hành còn lại

Dữ liệu tổng hợp chưa đại diện cho ngôn ngữ, tỷ lệ spam hay mật độ thiết bị thật. Lịch sử liên kết bằng mã ổn định có thể sai khi đổi mã, nhiều người dùng chung tài khoản hoặc một người có nhiều tài khoản. Khi không có lịch sử do sự cố lưu trữ, tránh coi toàn bộ tài khoản là người chưa từng gửi. Bộ nhớ tạm chứa câu gốc, vị trí và mã. Dùng mã thay tên không làm dữ liệu tự động trở thành vô danh tuyệt đối. Cần có quy tắc lưu, truy cập và xóa phù hợp khi thay mô phỏng bằng dữ liệu thật.

Chưa đo xử lý tin dài, sai đơn vị thời gian, nghẽn một ô không gian, khởi động lại mất lịch sử hoặc trễ mạng. Chưa thay hệ thống CPU cũ trong dự án. Các mô hình ở đây là hiện vật nghiên cứu. Điểm spam không được dùng để xác nhận hoặc bác bỏ sự việc mà người dân mô tả.

<a id="s12"></a>
## 12. Tái lập và kiểm toán

### 12.1. Tệp và nguồn số liệu

| Thành phần | Dấu vết có thể kiểm tra |
|---|---|
| Nguồn mô phỏng V3 | [Bộ sinh](v3/generate.py), [phân bổ gốc](artifacts/v3/run/dataset.json), [kết quả V3](KET-QUA-V3-100K.md) |
| Học mạng nhị phân | [Notebook T4 đã chạy](https://colab.research.google.com/drive/12O_wq_csdB0BPY2hwzlhpFPpCRRezMb3), [nhật ký](artifacts/v3/run/train.json), [trọng số cập nhật và margin](artifacts/v3/run/AntiSpam_V3_T4_20261213_090939.zip) |
| Đầu vào V5 | [CSV năm trường](artifacts/v5/inputs.csv), [tệp đáp án riêng](artifacts/v5/target.csv), [tệp phân bổ riêng](artifacts/v5/domains.csv) |
| Chuyển đổi | [Tách dữ liệu](v5/prepare.py), [đặc trưng](v5/features.py), [kiểm thử đặc trưng](v5/test_features.py), [ma trận dành cho Colab](artifacts/v5/batch.npz) |
| Học cây V5 | [Notebook nguồn](AntiSpam_V5_UserHistory.ipynb), [notebook đã chạy](https://colab.research.google.com/drive/1_x391L8OSe_SjGJHBkjpKw0DnZ6s96hX), [mã học](v5/colab.py), [gói đã tải](artifacts/v5/AntiSpam_V5_UserHistory.zip) |
| Đầu ra | [Điểm 20.000 dòng](artifacts/v5/scores.csv), [tham số](artifacts/v5/calibration.json), [metrics](artifacts/v5/metrics.csv), [phân nhóm](artifacts/v5/slices.csv), [ngưỡng](artifacts/v5/sensitivity.csv), [ngân sách](artifacts/v5/budget.csv), [so cặp](artifacts/v5/paired.csv) |
| Phát lại | [Kiểm toán](v5/verify.py), [mã chạy CPU](v4/replay.py), [logit và token](artifacts/v4/cpu.json), [đối chiếu T4 và CPU](artifacts/v5/replay.csv), [phân tích bổ sung](v5/detail.py) |

Thứ tự hàng không bao gồm dòng tiêu đề. Hàng 1 trong `batch.npz` sau chuyển vị tương ứng 25.001 trong `inputs.csv`. Hàng 1 trong `scores.csv` là 80.001. Hàng 10.001 của tệp điểm là lượt 90.001. Không sắp xếp riêng một trong các tệp sau khi tách.

### 12.2. Trình tự tái lập

Trong thư mục `/home/min/anti-spam` của môi trường đã chuẩn bị, có thể thực hiện các phép kiểm tra sau. Không có bước huấn luyện cục bộ.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
.venv/bin/python v5/test_features.py
.venv/bin/python v5/prepare.py
.venv/bin/python v5/build.py
```

Mở notebook V5 trên Colab, chạy tất cả các ô. Notebook chứa ma trận nén và đáp án nhị phân riêng để không phải tải dữ liệu gốc. Bước chuẩn bị đối chiếu với `artifacts/v4/batch.npz`. Bản V5 cần điểm nhị phân từ lần chạy V3 nếu dựng lại ma trận. Khi chỉ phát lại notebook đã đóng gói, không cần chạy lại T4. Gói kết quả đã tải đặt ở `artifacts/v5/AntiSpam_V5_UserHistory.zip`.

```bash
.venv/bin/python v5/verify.py
artifacts/pretrained/env/bin/python v4/replay.py
.venv/bin/python v5/detail.py
```

Bộ kiểm toán ghim SHA-256 của **đúng lần chạy này**. Lần chạy mới có thể thay đổi byte ZIP do thời gian đóng gói. Lưu kết quả lần mới riêng và đối chiếu nội dung, không ghi đè bằng chứng gốc. Môi trường T4 gốc dùng PyTorch 2.14.1+cu130. Các lần chạy dùng LightGBM 4.6.0 và scikit-learn 1.6.1 cho phần tương ứng.

### 12.3. Dấu kiểm và phạm vi xác minh

| Đối tượng | SHA-256 |
|---|---|
| 100.000 bản ghi chuẩn hóa V3 | `8ac3e9ee86943df43354c77b3621ef07dee987d33bd713ef77597a47809c98e5` |
| CSV năm cột V5 | `3c2a996937e3deb7be2f47442e275a216a73d0c60a1754668e2aa5a2962c482b` |
| Ma trận V5 và đáp án riêng trong NPZ | `99302b0f72c0e53ca01230b98fe389988a3cae994594acc5f976233ee43589a3` |
| ZIP đầu ra V5 | `5ce2364e7479af8e2d4c11bb6a983d12b6bc9fd02a2a5332d78b9884318b5438` |

Đã xác minh sáu tệp theo manifest ZIP, tạo lại đặc trưng, kiểm tra từ chối trường thừa, cùng giây, biên thời gian, khoảng cách và GPS thiếu. Đã nạp lại ba mô hình cây, tính lại ba cấu hình trên 20.000 lượt validation và test bằng margin T4, đối chiếu điểm với sai số tuyệt đối dưới $10^{-12}$, ngưỡng và chỉ số. Điểm `stream` khớp từng hàng với bản V4. Kiểm tra thêm mã trống, đổi tên mã đồng nhất, tách các người dùng và hết hạn cửa sổ 24 giờ.

V5 dùng lại năm margin CPU FP32 đã đo ở V4 từ token với checkpoint nền cộng phần cập nhật nhị phân. Các câu đầu vào không đổi. Dùng các margin đó thay cho điểm T4 để chạy lại cây `personal`. Cả năm có cùng quyết định và cùng điểm cây cuối với kết quả từ margin T4 dù margin khác nhẹ. Không suy rộng năm ví dụ thành cam kết tương đương số học toàn bộ tập, tốc độ phục vụ hoặc hiệu quả thực địa.
