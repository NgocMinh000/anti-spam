# Luồng xử lý tin báo và chẩn đoán lỗi

**Phạm vi ngày 13/12/2026** · [Kết quả kiểm tra dữ liệu](artifacts/fusion-t4/scope_audit.json) · [Dự đoán theo dòng](artifacts/fusion-t4/predictions.csv) · [Notebook ghép điểm](https://colab.research.google.com/drive/1-rVjUWVaqVFTj3guLErc9eaos35njifE)

**Kết luận.** Sự sụt giảm từ 17 xuống 1 lượt spam mới xảy ra ở tầng ghép. Cùng điểm XLM-R, bỏ một cột đầu vào và học lại cây phục hồi cả 16 lượt. Còn việc báo nhầm khi người dân gửi lại liên quan đến nhãn, độ bao phủ dữ liệu và cách mô hình sử dụng lịch sử. Tăng số epoch cho XLM-R không cung cấp thông tin về ý định của người gửi. Ưu tiên sửa mục tiêu học, bổ sung tình huống còn thiếu và đánh giá ở cùng mức báo nhầm.

## 1. Hiện tại có những luồng nào?

| Luồng | Đang làm gì | Giới hạn |
|---|---|---|
| Lệnh `predict` trên CPU | Nạp tệp `.joblib` do người chạy chỉ định. Mô hình cơ sở dùng TF-IDF, lịch sử và LightGBM. Bộ đối chứng V2 có thể thêm PhoBERT, XLM-R hoặc cả hai với trọng số đóng băng. | Không tự nạp khối XLM-R đã tinh chỉnh từ ZIP Colab. Chưa có bằng chứng đây là dịch vụ đang vận hành trên dữ liệu thật. |
| [Thử nghiệm ba giai đoạn](KET-QUA-COLAB-T4.md) | So sánh điểm gốc, embedding cố định và tinh chỉnh khối cuối của cả hai mạng. | Điểm trong bảng đo trước bước ưu tiên khẩn cấp. |
| [Thử nghiệm ghép điểm](XLMR-PHAN-TICH-GHEP-DIEM.md) | Dùng XLM-R đã tinh chỉnh. So sánh cây cũ, cây bỏ điểm TF-IDF, nhánh riêng và hai luồng duyệt. | Cấu hình thử nghiệm chưa thay thế mô hình CPU. Chưa đo độ trễ đầu cuối dưới tải cho các bản này. |

### 1.1. Từ một tin mới tới quyết định trong mã CPU

```mermaid
flowchart TD
    A["Văn bản, thời gian, GPS thiết bị, mã người dùng"] --> B["Kiểm tra dữ liệu và chuẩn hóa"]
    B --> C["TF-IDF ký tự và từ → hồi quy logistic"]
    B --> D["Độ dài, độ đa dạng ký tự"]
    B --> E["Truy vấn lịch sử trước thời điểm gửi"]
    B --> F["Transformer đóng băng nếu tệp mô hình yêu cầu"]
    E --> G["Người gửi, lân cận, mẫu câu, độ giống"]
    C --> H["Ghép cột đúng thứ tự của mô hình"]
    D --> H
    G --> H
    F --> H
    H --> I["LightGBM → điểm thô → sigmoid → cờ nghi spam"]
    B --> J["Cờ khẩn theo cụm từ"]
    I --> K["Chọn mức xử lý"]
    J --> K
    K --> L["Ưu tiên duyệt / nghi spam / duyệt / tiếp nhận"]
    E --> M["Giữ tin cùng giây, cập nhật khi sang giây tiếp theo"]
```

**Bước 1. Kiểm tra và chuẩn hóa.** [data.py](antispam/data.py) nhận văn bản dạng chuỗi, userid ổn định không rỗng, timestamp Unix giây hoặc ISO 8601. Nếu thiếu múi giờ, hệ thống sử dụng giờ Việt Nam. JSON nhận cặp longitude và latitude trực tiếp hoặc trong location. Có thể thiếu cả hai giá trị GPS. Nếu chỉ thiếu một giá trị hoặc tọa độ vượt miền hợp lệ, bộ đọc báo lỗi. Văn bản chuyển về Unicode NFC, chữ thường, gom khoảng trắng, giữ dấu tiếng Việt và dấu câu. Nhãn chỉ cần khi học hoặc đánh giá.

**Bước 2. Thiết lập lịch sử.** CSV được xếp theo thời gian. Chế độ stream yêu cầu thứ tự thời gian không giảm. Lịch sử đầu vào phải kết thúc trước lô mới. Chỉ thông tin ở thời điểm nhỏ hơn t mới được dùng khi chấm tin tại t. Mọi tin cùng giây được giữ lại cho tới khi chuyển sang giây tiếp theo. Lịch sử gồm cả tin từng bị gắn cờ, không đưa nhãn kiểm duyệt vào đặc trưng.

**Rủi ro tích hợp.** Chạy từng lệnh JSON riêng mà không nạp lịch sử sẽ làm mất ngữ cảnh. Chế độ stream giữ lịch sử trong bộ nhớ của phiên. Khởi động lại phiên cần nạp lịch sử nếu muốn tiếp tục. Hiện chưa có bằng chứng lỗi này xảy ra trong thí nghiệm Colab.

**Bước 3. Tạo đặc trưng.** [model.py](antispam/model.py) và [context.py](antispam/context.py) tạo 24 cột cơ sở.

| Nhóm | Cột | Cách tính và giới hạn |
|---|---:|---|
| Tín hiệu từ vựng | 1 | TF-IDF ký tự 3–5 và từ 1–2, học Logistic Regression, lấy điểm thô. Từ hoặc cụm chỉ xuất hiện ở một văn bản huấn luyện bị loại theo min_df = 2. |
| Hình thức | 2 | Độ dài và số ký tự khác nhau chia cho độ dài. |
| Dung lượng lịch sử | 1 | Cờ khi phải bỏ sự kiện vẫn trong cửa sổ 24 giờ vì giới hạn 50.000 sự kiện. |
| Người gửi | 9 | Cờ giới hạn, thiếu lịch sử, số lần gửi trong 1 phút, 10 phút, 1 giờ và 24 giờ, thời gian từ tin gần nhất, tỷ lệ lặp và số tin trùng của người này. |
| Không gian | 5 | Thiếu GPS, cờ giới hạn, số tin, số người và số tin cùng mẫu trong bán kính 300 m, một giờ gần nhất. Đây là vị trí thiết bị lúc gửi. Người gửi có thể ở xa sự việc. |
| Mẫu và độ giống | 6 | Cờ giới hạn, tần suất mẫu trong 24 giờ và một giờ, số người cùng mẫu, số bản trùng nguyên văn, Jaccard lớn nhất trên bộ ba ký tự. |

Mẫu câu trong mã thay dãy chữ số bằng #. So sánh chính xác dùng toàn bộ văn bản. So sánh Jaccard dùng tối đa 512 ký tự và tối đa 20 ứng viên gần nhất gồm 6 theo người, 6 theo mẫu, 8 theo vị trí. Mỗi khóa lịch sử hoặc ô lưới xét tối đa 256 bản ghi. Khi có cờ giới hạn, một số bộ đếm chỉ phản ánh phần lịch sử còn giữ được.

**Bước 4. Tùy chọn thêm Transformer.** Khi tệp mô hình yêu cầu, [frozen.py](antispam/frozen.py) nạp đúng phiên bản trọng số và tính mỗi chuỗi phân biệt một lần trong cùng yêu cầu. Mỗi mạng thêm một điểm chênh giữa hai logit. Các bản ghi trùng câu vẫn tính riêng lịch sử. Tổng số cột có thể là 24, 25 hoặc 26.

**Bước 5. Chấm điểm và điều phối.** LightGBM có 160 cây, tối đa 15 lá mỗi cây, sâu tối đa 5, tối thiểu 15 mẫu mỗi lá. Sigmoid học trên phần hiệu chỉnh chuyển điểm thô thành điểm từ 0 tới 1. Điểm này ước lượng khả năng mang nhãn spam theo dữ liệu đã học. Hệ thống chưa kiểm chứng sự kiện ngoài đời. [Session.score](antispam/model.py) chọn hành động theo thứ tự sau.

| Ưu tiên | Điều kiện | Giá trị trả về |
|---:|---|---|
| 1 | Khớp cụm từ khẩn cấp sau khi bỏ dấu | `PRIORITY_REVIEW` |
| 2 | Điểm từ ngưỡng cao trở lên | `SUSPECTED_SPAM` |
| 3 | Điểm từ ngưỡng thấp trở lên hoặc văn bản trống và chưa rơi vào hai trường hợp trước | `REVIEW` |
| 4 | Còn lại | `ACCEPT` |

Ngưỡng thấp bằng giá trị nhỏ hơn giữa 0,20 và một nửa ngưỡng cao. Một tin có thể đồng thời có `suspected_spam=true` và `decision=PRIORITY_REVIEW`. Tích hợp chỉ đọc cờ spam sẽ bỏ qua ưu tiên này. Cờ trùng bật nếu có nội dung, đã trùng nguyên văn trong 24 giờ hoặc Jaccard đạt 0,9. Cờ trùng không tự loại tin. Kết quả luôn có `verification_status=UNVERIFIED`. Khi bật giải thích, trả về tối đa 4 đóng góp lớn nhất theo trị tuyệt đối trên thang điểm thô.

### 1.2. Huấn luyện và ghép điểm trong Colab

[Notebook gốc](AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb) dùng 2.400 lượt mô phỏng. Tập V2 chưa chứa hàng trăm nghìn tin thật mà người dùng mô tả. [Mã tạo dữ liệu](antispam/scenarios.py) quy ước các tình huống, gồm cả nhãn do bộ sinh gán cho từng đợt.

| Lượt, đánh số từ 1 | Vai trò |
|---|---|
| 1–600 | Khởi động lịch sử, học mô hình văn bản đầu tiên |
| 601–960 | Dùng mô hình đã học 600 lượt để chấm 360 lượt tiếp theo |
| 961–1.320 | Khởi tạo lại, học trên 960 lượt, chấm 360 lượt tiếp theo |
| 1.321–1.680 | Khởi tạo lại, học trên 1.320 lượt, chấm 360 lượt tiếp theo |
| 1.681–1.920 | Mô hình văn bản cuối học trên 1.680 lượt. Dùng 240 lượt sau đó để hiệu chỉnh sigmoid |
| 1.921–2.160 | Chọn ngưỡng có recall cao nhất với tỷ lệ gắn nhầm tin hợp lệ FPR ≤ 1% |
| 2.161–2.400 | Đánh giá 95 spam và 145 tin hợp lệ với ngưỡng đã chọn |

Ba đoạn 360 tạo 1.080 điểm ngoài mẫu để học LightGBM. Không dùng đầu ra trên chính các dòng đã dùng học mô hình văn bản để huấn luyện cây. Các lượt trùng văn bản vẫn có thể xuất hiện ở các đoạn khác nhau.

XLM-R bắt đầu từ checkpoint `bangta/Scam-detection`. Đầu vào có bước xử lý URL và dấu gạch dưới, cắt tối đa 128 token. Bản fine-tune giữ embedding và 11 khối đầu cố định, cập nhật khối 12 và đầu phân loại bằng AdamW, batch 32, hai epoch. Lượt cuối có 106 bước cập nhật. Mỗi lượt gửi đều đóng góp vào hàm mất mát dù khối đóng băng chỉ mã hóa một lần mỗi chuỗi. [Mã học](colab/learn.py) · [Nhật ký](artifacts/fusion-t4/manifest.json)

[Notebook ghép điểm](XLMR_Fusion_Audit_T4.ipynb) tái lập điểm ngoài mẫu của XLM-R với sai lệch tối đa 0 trên lần chạy đã lưu. Các cấu hình dưới đây dùng ngưỡng riêng trong [config.json](artifacts/fusion-t4/config.json).

| Tên cấu hình | Đường đi của điểm | Ngưỡng đã chốt |
|---|---|---:|
| xlm | Chênh lệch logit XLM-R → sigmoid | 0,5957 |
| stack | 24 cột cơ sở + điểm thô XLM-R → LightGBM → sigmoid | 0,6682 |
| no_tf | 23 cột còn lại + điểm thô XLM-R → học lại LightGBM → sigmoid | 0,6472 |
| dual_review | XLM-R và LightGBM cơ sở 24 cột tính độc lập. Gắn cờ duyệt nếu ít nhất một nhánh vượt ngưỡng | 0,5957 và 0,6967 |

Hai luồng dùng LightGBM cơ sở có TF-IDF, khác với cây no_tf. Mỗi luồng có ngân sách FPR 0,5% trên validation. Kết quả có bốn nhóm gồm cả hai báo, chỉ nội dung báo, chỉ cơ sở báo và không nhánh nào báo. **Đính chính** con số AP 0,872 từng được đặt ở dòng hai luồng là của XLM-R riêng. Quy tắc hai cờ chưa định nghĩa điểm xếp hạng chung để báo cáo AP.

## 2. Phân tích lỗi theo từng tầng

### 2.1. Tầng ghép làm mất 16 lượt đã được XLM-R nhận ra

[Phân tích từng lượt](artifacts/fusion-t4/cases27.csv) cho thấy nhóm 27 spam mới gồm 13 lượt “bấm nhầm bỏ qua nha”, 3 lượt “kiểm tra nút gửi có chạy không”, 10 lượt “qwertyuiop” và 1 quảng cáo. Sau khi gom biến thể dấu câu chỉ có bốn nội dung gốc. XLM-R nhận ra hai nhóm đầu và quảng cáo. Cây cũ chỉ giữ quảng cáo.

![So sánh ba cách chấm điểm](artifacts/fusion-t4/cases27.svg)

- **Cùng XLM-R, thay tầng ghép.** Bỏ riêng điểm TF-IDF, học lại cây, hiệu chỉnh và chọn lại ngưỡng theo cùng quy trình, phục hồi đúng 16 lượt. Tác động nằm ở cách kết hợp các điểm và thông tin ngữ cảnh trên dữ liệu này. Không cần thay trọng số XLM-R để khắc phục phần sụt giảm này.
- **Kiểm tra ngưỡng.** Điểm của 16 lượt nằm trong khoảng 0,6663–0,8521 khi dùng XLM-R riêng và 0,0100–0,3147 khi qua cây cũ. Hạ ngưỡng cây xuống 0,5 vẫn chỉ được 1/27. So ở cùng 62 lượt xếp cao nhất, XLM-R nhận 17/27, cây cũ 1/27 và cây no_tf 13/27. Cây no_tf cần 80 lượt ở ngưỡng đã chốt để đạt 17/27. [Phân tích xếp hạng](artifacts/fusion-t4/ranking.csv)
- **Vì sao cây chọn tín hiệu này?** Ở phần học cây, điểm TF-IDF dương cho 301/423 spam. Khi chấm 27 spam mới, chỉ 1 lượt dương. Cột này chiếm 76,79% tổng gain và được chọn ở gốc 105/160 cây. Điểm XLM-R tương ứng 2,33% và 7 cây. Gain mô tả cách học phân nhánh. Đóng góp trên từng tin còn phụ thuộc các cột khác. Với câu thử nút gửi, TreeSHAP trung bình của TF-IDF là −4,898. Với câu bấm nhầm, TF-IDF trung bình +0,009, các cột ngoài hai điểm văn bản đóng góp −1,155. [Phân bố](artifacts/fusion-t4/distribution.csv) · [Phân tích trước](XLMR-PHAN-TICH-GHEP-DIEM.md)

### 2.2. Dữ liệu ít đa dạng hơn số dòng thể hiện

Từ [dữ liệu mô phỏng](artifacts/parallel-v2/synthetic.csv), đối chiếu với [nhóm tình huống](artifacts/parallel-v2/tags.json), có các số đếm sau.

| Nhóm trong phần học Transformer | Lượt | Văn bản phân biệt | Mẫu gốc ước tính |
|---|---:|---:|---:|
| Toàn bộ | 1.680 | 456 | 61 |
| Quảng cáo | 345 | 117 | 8 |
| Thử, vô nghĩa, trống | 97 | 12 | 6 |
| Khẩn cấp | 175 | 63 | 6 |
| Gửi lại hợp lệ | 83 | 7 | 7 |
| Phát tán lại do bộ sinh gán nhãn lạm dụng | 181 | 8 | 8 |
| Trích dẫn hoặc tố cáo quảng cáo | 254 | 79 | 24 |

Bảng chỉ liệt kê một số nhóm. Để ước tính mẫu gốc, bỏ đúng phần địa điểm đánh số, dấu câu và đuôi “ạ” do bộ sinh thêm. Các nhóm có thể dùng chung mẫu. 61 là số chuỗi còn lại theo quy tắc này, không phải số vụ việc độc lập. Câu dài nhất trong tập học chỉ 69 ký tự và 23 dòng trống.

Trong 623 lượt spam học fine-tune, 181 lượt (29,1%) là câu báo tin được gán nhãn spam vì hành vi. Mạng đọc văn bản chỉ nhận câu và nhãn nhị phân. Nó không thấy lịch sử người gửi, GPS hay thời gian ở bước này.

**Khoảng trống cụ thể.** Mười lượt “qwertyuiop” đều bị cả XLM-R và cây bỏ sót. Trên 80 câu viết thêm, XLM-R riêng bắt 5/16 câu thử, 6/8 chuỗi nhiễu, 8/16 quảng cáo, tổng 19/40 spam. Bằng chứng cho thấy phạm vi kiểm thử và dữ liệu mô phỏng còn hẹp. Chưa có thí nghiệm thay lượng dữ liệu độc lập với độ đa dạng, chưa biết mức cải thiện khi thêm tin thật hay khi mở thêm khối Transformer. Không có cơ sở quy mọi lỗi cho số epoch.

### 2.3. Nhãn hành vi đang được giao cho mô hình chỉ đọc văn bản

| Câu giống hệt nhau trong 1.680 lượt | Hợp lệ | Spam |
|---|---:|---:|
| Có tai nạn giao thông | 37 | 20 |
| Có người đổ trộm rác | 24 | 45 |
| Đường bị ngập | 45 | 33 |
| Tôi bị lừa nhận quà miễn phí | 31 | 26 |
| Xe đỗ chắn đường | 45 | 19 |
| Ồn quá, loa mở từ sáng tới giờ | 26 | 12 |
| Đèn đường hỏng đã ba ngày | 22 | 15 |
| Cột đèn bị nghiêng | 23 | 11 |

Tổng cộng 434 lượt (25,83% phần học) thuộc 8 câu có cả hai nhãn. Với cùng văn bản và cùng một quy tắc quyết định, dự đoán nhị phân chỉ dựa vào câu chữ phải sai ít nhất số nhãn thiểu số của từng câu. Cộng lại là **160/1.680 lượt, tức 9,52% ngay trên chính phần học**. Đây là giới hạn mô tả tập dữ liệu này, không phải ước lượng lỗi ngoài thực tế hay giới hạn cho hệ thống có thêm hành vi. Nhãn hai chiều có thể hợp lý ở cấp lượt gửi nhưng thiếu thông tin ở cấp câu.

**Phân tích mới trên 240 tin kiểm thử.** Chia theo chuỗi chính xác nhìn thấy trong 1.680 lượt học. Mỗi ô kết quả là số spam bắt được / số tin hợp lệ bị gắn nhầm, theo ngưỡng riêng đã chốt.

| Nội dung so với tập học | Spam | Hợp lệ | XLM-R | Ghép cũ | Bỏ TF-IDF |
|---|---:|---:|---:|---:|---:|
| Đã gặp, có cả hai nhãn | 25 | 23 | 0 / 0 | 9 / 12 | 9 / 11 |
| Đã gặp, chỉ một nhãn | 26 | 44 | 25 / 1 | 26 / 0 | 26 / 0 |
| Chưa gặp chuỗi chính xác | 44 | 78 | 34 / 2 | 18 / 0 | 34 / 0 |

**Hai điểm nghẽn khác nhau.** Cải tiến cây tăng từ 18 lên 34 trên 44 spam chưa gặp chuỗi chính xác. Ở nhóm đã có cả hai nhãn, cây vẫn chỉ bắt 9/25. Toàn bộ 11 báo nhầm của no_tf tập trung vào nhóm này. Nhóm 44 rộng hơn 27 spam dành riêng vì có cả biến thể mới của những câu quen thuộc.

### 2.4. Cây nhầm hành vi gửi lại với lạm dụng

Trong 15 lượt báo lại hợp lệ cuối V2 chỉ có hai mã người dùng. Cây cũ đánh nhầm 12 lượt. Cây no_tf đánh nhầm 11, gồm 4 tin tai nạn và 7 tin đổ trộm rác. XLM-R riêng không báo nhầm lượt gửi lại nào nhưng bỏ lọt 25/25 lượt phát tán lại. Ba báo nhầm của XLM-R riêng đều thuộc nhóm phản ánh có nhắc tới quảng cáo hoặc lừa đảo.

**Ví dụ cùng một người gửi “có tai nạn giao thông”, thiếu GPS trong cả 8 lượt.** Các cột điểm lấy từ Colab, số lần trùng được tính lại từ lịch sử quá khứ. Mốc gắn cờ no_tf là 0,6472.

| Dòng V2 | Đã gửi cùng câu trong 24 giờ | XLM-R | Cây cũ | Cây bỏ TF-IDF |
|---|---:|---:|---:|---:|
| 2.199 | 0 | 0,219 | 0,232 | 0,111 |
| 2.200 | 1 | 0,219 | 0,727 | 0,507 |
| 2.203 | 4 | 0,219 | 0,810 | 0,675 |
| 2.206 | 7 | 0,219 | 0,888 | 0,945 |

Điểm ngữ nghĩa không đổi. Cùng lúc, nhiều cột ngữ cảnh thay đổi. Riêng câu “có người đổ trộm rác”, dòng 2.318 đã đạt 0,794 ở no_tf ngay cả khi người này chưa gửi cùng câu trong 24 giờ. Không thể giải thích mọi báo nhầm bằng một quy tắc đếm số lần gửi.

| Nhóm báo lại hợp lệ | Học | Chọn ngưỡng | Kiểm thử V2 |
|---|---:|---:|---:|
| Số lượt | 83 | 15 | 15 |
| Thiếu GPS | 0 | 0 | 8 |
| Có cùng câu, cùng người trong 24 giờ | 69 | 13 | 13 |
| Có cùng mẫu trong 300 m, một giờ | 69 | 13 | 6 |

Dữ liệu chưa bao phủ trường hợp báo lại hợp lệ thiếu GPS trước kiểm thử. Khi thiếu GPS, số tin gần bằng 0 do không truy vấn được. Cây cũ có gain bằng 0 cho cột gps_missing. Các biến lân cận vẫn có thể tác động gián tiếp. Cần thử theo cặp giữ nguyên nội dung và hành vi, chỉ thay tính sẵn có của GPS để xác định tác động. Ở nhóm phát tán lại, 17/25 lượt kiểm thử cũng có cùng người từng gửi cùng câu. Tín hiệu lặp hiện diện ở cả hai nhóm.

### 2.5. Quy tắc khẩn cấp và ngưỡng có điểm yếu riêng

**Kiểm tra trực tiếp hàm urgency_hint.** Trong nhóm được đánh dấu tình huống khẩn bởi bộ sinh, quy tắc nhận 25/25 lượt V2 nhưng chỉ 2/8 câu viết mới. Tín hiệu từ khóa bỏ qua “có người nằm giữa đường không cử động”, “day dien dut roi xuong duong” và bốn câu khác. Câu thứ nhất bị no_tf gắn cờ. Câu thứ hai bị cây cũ và hai luồng gắn cờ. Đây là đối chiếu hậu kiểm quy tắc CPU và dự đoán Colab, chưa phải thử nghiệm dịch vụ tích hợp. Mẫu quá nhỏ để ngoại suy tỷ lệ.

**Chọn ngưỡng.** Validation chỉ có 150 tin hợp lệ. Mục tiêu 1% tương ứng tối đa một tin nhầm. Cây no_tf chuyển từ 1/150 ở validation sang 11/145 ở test. Ở validation, không có báo nhầm nào trong 15 lượt báo lại. Sang test, 11/15 lượt báo lại bị nhầm. Vì mỗi tập chỉ chứa hai người báo lại, thay đổi của vài chuỗi có thể làm chỉ số dao động mạnh.

**So sánh giới hạn báo nhầm như nhau.** Nếu nhìn lại thứ hạng V2 và chỉ xét đoạn đầu có tối đa một báo nhầm, không chia các trường hợp đồng điểm, XLM-R bắt được 59/95 spam, cây cũ 50/95, no_tf 47/95. Đây là phép phân tích sau khi đã thấy nhãn kiểm thử, không dùng để đặt ngưỡng mới. AP cao nhất toàn dải chưa đảm bảo kết quả tốt nhất ở vùng yêu cầu ít báo nhầm.

## 3. Nên sửa theo thứ tự nào?

1. **Tách mục tiêu.** Lưu nhãn nội dung gồm phản ánh, quảng cáo, thử/gửi nhầm, vô nghĩa, thiếu thông tin. Lưu nhãn hành vi riêng gồm gửi mới, bổ sung, gửi lại hợp lệ, nhiều người cùng báo, nghi phát tán, chưa đủ bằng chứng. Khẩn cấp và trạng thái xác minh là hai trường độc lập. Không ép tin ngắn hoặc sự việc chưa xác minh thành spam.
2. **Sửa cách dùng nhãn.** Cho XLM-R học nhãn nội dung. Một câu phản ánh bị phát tán lại có thể giữ nhãn nội dung phản ánh và mang nhãn hành vi lạm dụng. Khi chưa có nhãn hành vi đáng tin cậy, đưa vào nhóm cần kiểm tra. Dùng lịch sử và thông tin về cùng vụ việc để học nhánh hành vi. Cho phép nhiều tin liên kết về một sự việc mà vẫn giữ lượt báo và cập nhật mới.
3. **Bổ sung dữ liệu theo tình huống.** Ưu tiên các cặp cùng câu, khác bối cảnh. Đưa vào báo lại khi chưa được xử lý, lỗi mạng, thiếu GPS, nhiều người cùng báo, báo từ xa, trích dẫn lừa đảo, spam ngụy trang, tiếng Việt không dấu, viết tắt, tin dài và tin khẩn ít từ. Rà soát bất đồng nhãn giữa người gán nhãn. Đếm câu gốc, người và sự việc độc lập bên cạnh số dòng.
4. **Bảo vệ đường tiếp nhận.** Gắn cờ khẩn độc lập và kiểm tra các câu khẩn diễn đạt gián tiếp. Không dùng điểm spam để chặn tiếp nhận. Giữ XLM-R riêng làm đối chứng. Cho cây no_tf và hai luồng chạy song song chỉ để ghi nhận và hỗ trợ người duyệt. Hiện luồng hai nhánh dùng nguyên mô hình cơ sở nên vẫn phải kiểm chứng lỗi trích dẫn và báo lại.
5. **Kiểm chứng nguyên nhân bằng thí nghiệm có kiểm soát.** Giữ lại một tập thật chưa mở, theo thời gian và nhóm sự việc/chiến dịch. V2 và 80 câu bổ sung đã được xem nhiều lần, chỉ dùng để chẩn đoán và kiểm tra hồi quy.

| Câu hỏi còn mở | Thay đổi một yếu tố | Giữ nguyên | Dấu hiệu để kết luận |
|---|---|---|---|
| Thiếu số lượng? | Tăng phần dữ liệu học theo 10%, 25%, 50%, 100% trên các nhóm sự việc, lặp với nhiều hạt giống | Tỷ lệ tình huống, kiến trúc, bộ kiểm thử | Nếu còn tăng ổn định ở cùng mức báo nhầm khi thêm sự việc độc lập, thu thập thêm có ích |
| Thiếu độ phủ? | So hai tập bằng số dòng, một tập có nhiều câu/vụ việc phân biệt hơn | Tỷ lệ nhãn và cấu hình học | Nếu tăng chủ yếu ở chiến dịch và cách diễn đạt chưa thấy, ưu tiên đa dạng hóa |
| Nhãn gây nhiễu? | So nhãn nhị phân cũ với nhãn nội dung và hành vi đã được rà soát riêng | Cùng lượt gửi và ngân sách học | Xem riêng tỷ lệ bỏ lọt phát tán lại và báo nhầm báo lại hợp lệ |
| Tầng ghép có vấn đề? | Giữ điểm văn bản ngoài mẫu, thay cách ghép, thử bỏ từng nhóm cột kể cả các cột GPS | Cùng đoạn lịch sử, tập hiệu chỉnh và quy tắc chọn ngưỡng | So ở cùng ngân sách duyệt, cùng trần FPR và trên từng nhóm |
| Fine-tune quá nông hoặc quá lâu? | So đóng băng, mở một khối, mở thêm khối và số epoch | Cùng dữ liệu, cùng đầu ra và tầng ghép | Theo dõi mất mát, AP và recall trên validation độc lập theo từng nhóm thay vì dựa vào loss huấn luyện |

Nên chọn cấu hình theo recall tại trần FPR đã chốt, số tin cần duyệt mỗi ngày, tỷ lệ nhầm báo lại, số tin khẩn bị chuyển sai luồng và tỷ lệ nhận diện theo chiến dịch. Đo cả theo lượt và theo vụ việc, kèm khoảng bất định lấy mẫu theo nhóm. Sau khi chốt cấu hình mới mở tập kiểm thử cuối. Chưa có kết quả nào chứng minh chất lượng thực tế trên hàng trăm nghìn tin hay đáp ứng thời gian dưới 10 giây trong môi trường vận hành.

## 4. Tái kiểm tra

[Chương trình kiểm tra](colab/audit_scope.py) đọc dữ liệu mô phỏng và dự đoán đã xuất, tính lại đặc trưng lịch sử, gọi quy tắc khẩn cấp CPU, đối chiếu các nhóm với [metrics.csv](artifacts/fusion-t4/metrics.csv). Không nạp trọng số, không huấn luyện hay thay đổi mô hình. Kết quả được lưu ở [scope_audit.json](artifacts/fusion-t4/scope_audit.json).

```bash
cd /home/min/anti-spam
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python colab/audit_scope.py
```
