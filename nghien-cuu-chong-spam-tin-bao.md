# Phát hiện spam trong tin báo của người dân

**Báo cáo nghiên cứu và đề xuất thử nghiệm · 12/12/2026**

Đầu vào hiện có gồm mô tả tiếng Việt, thời điểm gửi, tọa độ thiết bị và mã người gửi đã mã hóa. Chưa có mẫu dữ liệu, thống kê lưu lượng, tỷ lệ spam, danh mục tin được tiếp nhận hay kết quả xác minh tại hiện trường. Các tham số thử nghiệm bên dưới là đề xuất ban đầu.

## 1. Quyết định quan trọng nhất

**Giữ riêng bản tin và sự việc.** Mỗi lần gửi tạo một bản tin để lưu bằng chứng và phản hồi. Nhiều bản tin có thể bổ sung cho cùng một sự việc. Khi một người báo “cột điện nghiêng” rồi báo tiếp “đã đổ chắn đường”, xử lý bản sau như tin trùng đơn thuần sẽ làm mất thông tin quan trọng nhất.

Hệ thống cần trả lời riêng bốn câu hỏi.

| Câu hỏi | Kết quả cần lưu | Căn cứ |
|---|---|---|
| Người gửi có đang mô tả một sự việc cần xử lý? | Báo việc, yêu cầu khác, quảng cáo, thử hệ thống, chưa rõ | Câu chữ và phạm vi nghiệp vụ |
| Có dấu hiệu lạm dụng kênh tiếp nhận? | Điểm nghi spam, lý do, mức chắc chắn | Nội dung, chuỗi gửi, dấu hiệu phát tán theo nhóm |
| Tin có liên quan một vụ đang theo dõi? | Vụ mới, gửi lại, bổ sung, có thể trùng, chưa rõ | So sánh với các tin trước đó |
| Sự việc có thật không? | Chưa xác minh, đã xác nhận, đã bác bỏ, chưa đủ bằng chứng | Kết quả kiểm tra của người xử lý hoặc nguồn độc lập |

Mức khẩn cấp là một cờ ưu tiên riêng, áp dụng trước khi quyết định giữ tin. Với bốn trường hiện có, có thể ước lượng ba câu hỏi đầu ở các mức độ khác nhau. Hai người có thể gửi cùng câu, cùng nơi, cùng thời điểm trong hai tình huống khác nhau, một lần có sự cố và một lần bịa đặt. Muốn giải quyết câu hỏi cuối phải có thêm bằng chứng. Ngay cả khi sự việc bị bác bỏ, người gửi vẫn có thể đã quan sát nhầm.

## 2. Hệ thống thực tế đang làm gì?

Các cột về cách vận hành chỉ mô tả phần công khai. Cột cuối là khuyến nghị riêng cho kênh tin báo.

| Nền tảng | Cách vận hành đã công bố | Áp dụng cho bài toán này |
|---|---|---|
| [iHanoi, Điều 6–7](https://datafiles.hanoi.gov.vn/gov-hni/6985/VanBan/2025/10/23/2.%20QD%20QUY%20CH%E1%BA%BE%20QU%E1%BA%A2N%20L%C3%9D-%20V%E1%BA%ACN%20H%C3%80NH%20IHANOI.pdf#page=6) | Quy chế liệt kê riêng thông tin thiếu, nội dung dùng lại của người khác, xác minh không thành công và quảng cáo. Cán bộ có thể xác minh thêm khi chưa rõ. | Tách lý do từ chối khi xây dữ liệu. Một trạng thái “không tiếp nhận” có thể chứa nhiều loại nhãn. Đây là tham khảo nghiệp vụ, chưa thể suy ra thuật toán nội bộ. |
| [FixMyStreet Pro, mục Setting a duplicate report radius](https://fixmystreet.org/pro-manual/print/) | Gợi ý các phản ánh cùng loại ở gần, cho phép cấu hình bán kính theo loại và theo dõi phản ánh đã có. Có công cụ riêng để xử lý lạm dụng. | Gợi ý trùng theo loại sự việc. Nếu có giao diện, cho phép chọn “cùng vụ”, “có tình tiết mới” hoặc “vụ khác”. Chỉ hiển thị thông tin đã được phép chia sẻ. |
| [Waze, báo tình trạng giao thông](https://support.google.com/waze/answer/13740207?hl=en) | Hạn chế báo quá dày, dùng phản hồi của người đi đường để điều chỉnh thời gian hiển thị. Tin có thể gửi muộn sau khi kết nối trở lại. | Dùng tần suất làm tín hiệu. Phân biệt thời điểm xảy ra, thời điểm gửi và thời điểm nhận. Tránh áp quy tắc hiển thị trên bản đồ vào khâu tiếp nhận tin đầu tiên. |
| [Ushahidi, quy trình Uchaguzi](https://docs.ushahidi.com/uchaguzi-support/digital-response-teams/verification) | Nhóm xác minh đối chiếu với đối tác tại chỗ, báo chí, báo cáo khác và lưu trạng thái chưa xác minh. | Thiết lập hàng đợi xác minh riêng. Một tin đơn lẻ vẫn có thể đúng. |
| [Google Maps, 2024](https://blog.google/products-and-platforms/products/maps/how-machine-learning-keeps-contributed-content-helpful/) và [cập nhật tháng 4/2026](https://blog.google/products-and-platforms/products/maps/new-ways-were-protecting-businesses-on-maps/) | Kiểm tra lúc đăng, tiếp tục theo dõi mẫu lặp qua nhiều địa điểm và đợt đánh giá tăng bất thường. Google mô tả cả mô hình và chuyên viên phân tích. | Chấm lần đầu khi nhận, đánh giá lại khi xuất hiện nhiều bản cùng mẫu. Một đợt tăng do mưa ngập rất khác chiến dịch quảng cáo. |
| [LinkedIn Engineering](https://www.linkedin.com/blog/engineering/trust-and-safety/viral-spam-content-detection-at-linkedin) | Lớp phát hiện sớm và lớp đánh giá lại. Lớp sau kết hợp luật và mô hình cây tăng cường với thông tin hành vi, nội dung và tương tác. | Chạy bộ phân loại văn bản trước, kết hợp lịch sử và cụm tin khi có đủ dữ liệu. |
| [Gmail, RETVec](https://security.googleblog.com/2023/11/improving-text-classification.html?m=0) | Dùng biểu diễn ký tự có khả năng xử lý văn bản bị biến đổi để cải thiện bộ lọc spam. | Thử đặc trưng ký tự với tiếng Việt sai dấu, chèn ký tự, viết tắt. Đo hiệu quả trước khi dùng mô hình phức tạp. |
| [Facebook, 2025](https://about.fb.com/news/2025/04/cracking-down-spammy-content-facebook/) và [Meta Research, CopyCatch](https://ai.meta.com/research/publications/copycatch-stopping-group-attacks-by-spotting-lockstep-behavior-in-social-networks/) | Facebook mô tả mạng phát tán nội dung lặp. Công trình CopyCatch trước đây phát hiện nhóm tài khoản cùng tương tác với các trang theo nhịp thời gian giống nhau. | Tìm nhóm mã người dùng lặp lại cùng mẫu và cùng đích liên hệ qua nhiều đợt. Một đợt nhiều người báo cùng vụ chưa đủ chứng minh phối hợp. |
| [Reddit, Reputation Filter](https://support.reddithelp.com/hc/en-us/articles/27441485903124-Reputation-filter) | Bộ lọc tùy chọn đưa nội dung có rủi ro theo tài khoản vào hàng chờ điều hành viên. | Ghi lý do cho người duyệt. Mã mới xuất hiện được coi là chưa có lịch sử. |

## 3. Nghiên cứu nào áp dụng được?

### Bằng chứng gần với tin báo nhất

- [VGI and crowdsourced data credibility analysis using spam email detection techniques](https://doi.org/10.1080/17538947.2017.1341558) thử kỹ thuật lọc thư rác trên tin cộng đồng về lũ ở Úc qua Ushahidi. Đây là tiền lệ cho việc làm mô hình văn bản cơ sở. Cách gán nhãn độ tin cậy và bối cảnh một trận lũ giới hạn khả năng chuyển kết quả sang ứng dụng khác.
- [Comparison of Waze crash and disabled vehicle records with video ground truth, 2019](https://doi.org/10.1016/j.trip.2019.100019) đối chiếu với bốn camera trên một đoạn đường dài 2,7 dặm. Có 2/40 tin tai nạn và 131/560 tin xe gặp sự cố được xác định là báo động sai. Trong nhóm xe gặp sự cố, điểm tin cậy và thời lượng sự kiện không cho thấy tương quan với độ chính xác. Báo động sai có nhiều nguyên nhân. Các tỷ lệ này không đo ý định spam và chỉ phản ánh mẫu nghiên cứu.
- [Quantifying spatial under-reporting disparities in resident crowdsourcing](https://pubmed.ncbi.nlm.nih.gov/38177490/) phân tích hơn 100.000 tin ở New York và hơn 900.000 tin ở Chicago. Tốc độ báo tin khác nhau đáng kể giữa các khu vực. Nếu yêu cầu luôn có người thứ hai xác nhận, hệ thống có thể bỏ sót nơi ít người báo.
- [CrisisMMD](https://crisisnlp.qcri.org/crisismmd) tách tác vụ đánh giá giá trị thông tin khỏi phân loại nhu cầu nhân đạo. Với tin dân gửi, nên có nhãn riêng cho thiếu chi tiết, ngoài phạm vi và khẩn cấp.

### Bằng chứng về tiếng Việt và mô hình

- [ViSpamReviews, 2022](https://arxiv.org/abs/2207.14636) báo cáo PhoBERT đạt macro-F1 86,89% cho bài toán nhị phân và 72,17% cho phân loại kiểu spam trên đánh giá thương mại điện tử. [ViSpamReviews v2, 2024](https://arxiv.org/abs/2405.13292) thử kết hợp thông tin sản phẩm với văn bản. Có cơ sở để thử kết hợp nhiều trường, nhưng chưa có cơ sở dự đoán mức tăng từ GPS hoặc lịch sử người gửi.
- [Nghiên cứu phản hồi dịch vụ công tiếng Việt, 2026](https://www.sciencedirect.com/science/article/abs/pii/S0952197626014521) nghiên cứu phân loại cảm xúc. Lời phàn nàn gay gắt vẫn có thể chứa báo cáo chính xác. Tránh dùng mức tiêu cực làm nhãn spam.
- [PhoBERT](https://aclanthology.org/2020.findings-emnlp.92/) là ứng viên cho phân loại tiếng Việt. Khi thử cần nhất quán bước tách từ theo [hướng dẫn của VinAI](https://github.com/VinAIResearch/PhoBERT/blob/master/README.md). [Multilingual E5](https://arxiv.org/abs/2402.05672) là ứng viên tìm câu tương tự. Cần đánh giá lại khả năng phân biệt hai sự cố gần nhau, nhất là tên địa điểm và số nhà.

## 4. Thiết kế từ đúng bốn trường dữ liệu

| Trường | Cách khai thác | Cách xử lý khi yếu hoặc thiếu |
|---|---|---|
| `text` | Lưu bản gốc có phân quyền. Tạo bản chuẩn hóa Unicode NFC, khoảng trắng, chữ hoa. Tạo thêm bản không dấu để tìm gần trùng. Trích hành động, đối tượng, mốc địa điểm, phủ định, lời mời chào, URL và thông tin liên hệ. | Không xóa số nhà, số đường, biển số hoặc từ phủ định khi so khớp sự việc. Che dữ liệu định danh ở bản dùng cho thống kê và huấn luyện khi phù hợp. |
| `timestamp` | Thống nhất múi giờ và đơn vị. Tính số tin trước đó trong 1 phút, 10 phút, 1 giờ và 24 giờ, khoảng cách thời gian, số lần lặp mẫu. | Nếu là giờ thiết bị, lưu thêm giờ máy chủ nhận ở tầng tiếp nhận. Đánh dấu gửi muộn, sai đồng hồ, gửi bù sau mất mạng. |
| `longitude, latitude` | Kiểm tra thứ tự, miền giá trị, giá trị mặc định. Lưu điểm thiết bị riêng. Có thể dùng PostGIS với kiểu geography và [ST_DWithin](https://postgis.net/docs/ST_DWithin.html) để tìm điểm lân cận theo mét. | Thiết bị có thể ở xa hiện trường. Nếu văn bản và GPS lệch, giữ cả hai nguồn và hạ độ chắc chắn khi nối vụ. Luôn có nhánh tìm bằng địa danh trong câu. |
| `userid` | Kiểm tra một người qua nhiều lần gửi có cùng mã hay không. Nếu ổn định, dùng làm khóa tính hành vi và số mã khác nhau trong cụm. | Nếu mã đổi mỗi lần gửi, bỏ đặc trưng lịch sử cá nhân. Không cố khôi phục danh tính. Một mã khác không chứng minh một nhân chứng độc lập. |

Mã người dùng, nội dung và vị trí kết hợp có thể tiết lộ lịch trình cá nhân. Nên tính đặc trưng trong môi trường kiểm soát, phân quyền truy cập bản gốc, hạn chế thời gian lưu và tránh đưa tọa độ chi tiết vào log mô hình. Không cần giải mã định danh để xây hệ thống này.

## 5. Luồng xử lý đề xuất

### Khi nhận tin

1. Lưu bản tin với mã nội bộ và thời gian máy chủ. Nếu dịch vụ chấm điểm lỗi, chuyển thẳng vào luồng tiếp nhận và ghi nhận để chấm lại. Không làm mất tin vì hệ thống lọc bị lỗi.
2. Kiểm tra dấu hiệu khẩn bằng luật và bộ phân loại văn bản khi có nhãn. Khi nghi có người gặp nguy hiểm, chuyển ngay cho người trực theo quy trình hiện có, kể cả khi nghi spam. Tiếp tục tính các điểm khác song song. Cờ khẩn chỉ giúp ưu tiên kiểm tra.
3. Phân loại mục đích của câu. Ví dụ “cho vay nhanh, liên hệ…” và “có người dán tờ rơi cho vay nhanh ở cổng trường…” có thể cùng chứa số điện thoại và URL. Các dấu hiệu kể lại, trích dẫn, địa điểm và hành động cần được xem xét cùng nhau.
4. Tính đặc trưng hành vi từ các bản tin đã có trước lúc ra quyết định. Tách số lần bấm gửi, số nội dung khác nhau, tỷ lệ lặp, số đối tượng liên hệ chung và số lần đã được người duyệt xác nhận là spam. Nếu ít lịch sử, giữ trạng thái chưa đủ dữ liệu.
5. Tìm các sự việc có thể liên quan và các mẫu phát tán. Chấm điểm rủi ro spam và quan hệ cùng vụ bằng hai phép đánh giá riêng. Lưu lý do có thể kiểm tra, ví dụ “cùng mẫu quảng cáo và cùng liên hệ đã xuất hiện 16 lần trong 10 phút”.
6. Trả kết quả định tuyến, lưu phiên bản mô hình và quyết định của người duyệt. Chạy lại đánh giá theo cụm khi có thêm tin, giữ nguyên lịch sử quyết định ban đầu.

### Tìm cùng vụ và tìm phát tán

| | Tìm cùng vụ | Tìm chiến dịch spam |
|---|---|---|
| Câu hỏi | Các câu khác nhau có mô tả cùng sự việc? | Các tin có cùng mục đích phát tán dù được viết lại? |
| Tạo tập ứng viên | Hợp các kết quả tìm theo địa danh, nội dung tương tự, thời gian và điểm thiết bị lân cận. Cho phép tìm được tin dù GPS xa. | Tìm trên toàn hệ thống theo mẫu câu, tên miền, chuỗi liên hệ đã băm có khóa và các đợt lặp theo thời gian. |
| So sánh | Loại sự cố, tên đường, số nhà, chiều đường, đối tượng, trạng thái mới, thời gian, độ tương tự câu. | Tỷ lệ lặp gần nguyên văn, cùng lời mời chào, cùng đích liên hệ, nhóm mã tái xuất hiện qua nhiều đợt. |
| Sản phẩm | Gợi ý liên kết đến vụ đang mở, giữ từng tin và ghi tình tiết mới. | Gợi ý duyệt theo nhóm, kèm các ví dụ và dấu hiệu trái ngược. |
| Lỗi cần tránh | Hai cột điện khác nhau trên cùng phố bị nhập một vụ. | Cư dân dùng mẫu kiến nghị chung hoặc cùng báo một số điện thoại lừa đảo bị coi là kẻ phát tán. |

Có thể thử tìm theo bán kính thiết bị 100, 300 và 1.000 m để đo xem có lấy được đủ tin liên quan. Với sự cố nhanh, thử khoảng 15–60 phút. Với hạ tầng hư hỏng, tìm cả vụ chưa đóng trong nhiều ngày. Đây là tham số tìm ứng viên, không phải điều kiện xác nhận trùng. Khi một địa điểm hay xảy ra sự cố, cần kiểm tra khả năng tái diễn sau khi vụ cũ đã kết thúc.

### Chính sách ra quyết định

| Tình huống | Xử lý đề xuất |
|---|---|
| Có dấu hiệu khẩn dù điểm spam cao | Ưu tiên người trực, hiển thị cả cảnh báo nghi spam và tin liên quan. |
| Người gửi lặp nguyên văn sau vài giây | Gợi ý gửi lại do lỗi mạng hoặc bấm nhiều lần. Giữ lịch sử, tránh tạo thêm việc nếu đã xác nhận cùng vụ. |
| Nhiều người mô tả ngập tại cùng một ngã tư | Giữ từng nguồn, gợi ý một vụ chung, nêu độ sâu và diễn biến nếu có. |
| Tin đúng mục đích nhưng thiếu địa điểm | Hỏi bổ sung nếu có kênh phản hồi, nếu không thì chuyển người duyệt. |
| Tin mô tả rõ, ít dấu hiệu lạm dụng | Tiếp nhận bình thường, trạng thái thực tế vẫn là chưa xác minh. |
| Mẫu quảng cáo lặp, cùng liên hệ, không có ngữ cảnh trình báo | Đưa vào nhóm nghi spam có thể phục hồi sau khi hoàn thành giai đoạn chạy thử. |
| Bằng chứng mâu thuẫn, ngoài phạm vi hoặc chưa rõ | Chuyển người duyệt với lý do cụ thể, tách khỏi nhóm quảng cáo. |

Nếu đầu ra tích hợp chỉ chấp nhận một biến nhị phân, có thể xuất `suspected_spam`. Giá trị âm chỉ có nghĩa chưa đủ dấu hiệu spam. Nên lưu thêm `priority`, `reason_codes`, `related_incident_id`, `relation`, `verification_status` và `review_status` ở hệ thống nội bộ. Tin khẩn luôn có đường xử lý độc lập với biến nhị phân.

## 6. Thử nghiệm theo mức độ sẵn có của dữ liệu

| Thử nghiệm | Dữ liệu và mô hình | Điều cần chứng minh |
|---|---|---|
| A. Chưa có nhãn | Luật minh bạch, băm nội dung chuẩn hóa, đếm theo thời gian và tìm gần trùng bằng TF-IDF ký tự. Chỉ ghi kết quả dự đoán. | Lỗi phổ biến là spam, thao tác gửi lại hay nhiều người cùng báo? |
| B. Có nhãn ban đầu | TF-IDF ký tự 3–5 và từ 1–2 kết hợp Logistic Regression. Đánh giá thêm mô hình chỉ có hành vi để đối chiếu. | Nội dung riêng lẻ đã nhận diện được bao nhiêu quảng cáo, thử máy và tin báo hợp lệ? |
| C. Kết hợp | Thử LightGBM hoặc CatBoost trên điểm văn bản, tần suất, mẫu lặp và đặc trưng cụm. Tạo điểm văn bản cho tập huấn luyện bằng dự đoán ngoài mẫu theo thứ tự thời gian. | Cùng mức giữ nhầm tin hợp lệ, có bắt thêm spam và giảm công duyệt không? Bỏ lần lượt từng nhóm đặc trưng để đo đóng góp. |
| D. Nâng cấp có chọn lọc | Thử tinh chỉnh PhoBERT nếu vướng ngữ cảnh. Thử E5 tìm câu tương tự nếu bỏ sót diễn đạt khác. Chỉ thử đồ thị người gửi–mẫu–đích liên hệ nếu thực sự thấy nhóm phối hợp. | Lợi ích tăng thêm có đủ bù độ trễ, chi phí máy và rủi ro gộp sai? |

Khởi đầu có thể dùng Python và PostgreSQL/PostGIS, lưu chỉ mục theo mã người gửi, thời gian và mẫu nội dung. Chỉ thêm dịch vụ đếm riêng, tìm kiếm vector hoặc xử lý dòng khi số đo tải cho thấy cần thiết. Nếu thử mô hình ngôn ngữ lớn, nên dùng trên mẫu đã che thông tin để đề xuất nhãn hoặc phân tích lỗi, có người kiểm tra. Không dùng câu trả lời của mô hình làm bằng chứng sự việc đã xảy ra.

## 7. Xây bộ nhãn và kiểm chứng trước triển khai

**Thiết kế mẫu.** Nếu chưa có dữ liệu được duyệt, bắt đầu bằng khoảng 1.000–2.000 tin chọn ngẫu nhiên theo thời gian để ước lượng tỷ lệ tự nhiên. Lấy thêm mẫu có chủ đích từ các cụm lặp, tin ngắn, tin không dấu, bài tố cáo lừa đảo, người mới, giờ cao điểm và vùng ít tin. Ghi cách lấy mẫu. Nếu spam chỉ chiếm 1%, 2.000 tin ngẫu nhiên trung bình chỉ có 20 spam. Cỡ mẫu này giúp khảo sát, chưa đủ để kết luận chất lượng.

**Hướng dẫn gán nhãn.** Từng tin có nhãn mục đích, lạm dụng, ưu tiên và trạng thái xác minh riêng. Gán quan hệ theo cặp tin hoặc mã vụ, có lựa chọn chưa rõ. Hai người gán độc lập một phần mẫu, ví dụ 20%, thảo luận các ca bất đồng và chỉnh hướng dẫn. Không lấy tất cả hồ sơ bị từ chối, chưa xử lý hoặc thiếu phản hồi làm spam. Ghi rõ khi nào nhãn được xác nhận.

**Chống rò rỉ dữ liệu.** Dùng giai đoạn cũ để huấn luyện, giai đoạn sau để chọn ngưỡng và giai đoạn mới nhất để kiểm thử một lần. Khi phát lại lịch sử, chỉ tính thông tin có sẵn tại thời điểm nhận từng tin. Báo cáo riêng hiệu quả quyết định tức thời và đánh giá lại. Ngoài phép thử theo thời gian tự nhiên, tạo tập thử khó loại bỏ các vụ và mẫu đã có trong huấn luyện, đo thêm trên người gửi mới. Giữ tỷ lệ tự nhiên ở tập đánh giá chính.

**Chọn ngưỡng.** Với lớp spam là lớp dương, theo dõi precision, recall, đường cong precision–recall và FPR trên tin hợp lệ. Xem [Saito và Rehmsmeier, 2015](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0118432) về dữ liệu lệch lớp. Nếu diễn giải điểm thành xác suất thì [hiệu chỉnh trên dữ liệu riêng](https://scikit-learn.org/stable/modules/calibration) và kiểm tra theo thời gian. Chọn ngưỡng tối đa hóa số spam phát hiện trong giới hạn giữ nhầm và năng lực duyệt mà đơn vị vận hành chấp nhận. Khi không có ngưỡng đáp ứng cả hai, tiếp tục chỉ gợi ý.

### Ví dụ giả định tính chi phí giữ nhầm

Giả sử 10.000 tin/ngày có 200 spam và 9.800 tin hợp lệ. Xét hai bộ lọc giả định có cùng tỷ lệ bắt được spam là 80%. Các số làm tròn đến tin gần nhất.

| Tỷ lệ giữ nhầm trong tin hợp lệ | Spam bắt được | Tin hợp lệ bị giữ | Tổng tin phải duyệt nếu duyệt mọi cảnh báo | Tỷ lệ spam trong cảnh báo |
|---|---:|---:|---:|---:|
| 1% | 160 | 98 | 258 | 62,0% |
| 0,1% | 160 | khoảng 10 | khoảng 170 | khoảng 94,2% |

Với đúng phân bố này, mô hình cho qua toàn bộ có accuracy 98% dù bỏ lọt mọi spam. Cần theo dõi cả số tin hợp lệ bị chậm mỗi ngày, số **vụ** mất tin đầu tiên, số tin khẩn bị giữ, thời gian chờ ở phân vị 95, tỷ lệ nhập nhầm hai vụ và tỷ lệ bỏ sót tin bổ sung. Tách số liệu theo loại sự việc, khu vực, người mới, độ dài, có dấu hoặc không dấu. Khi số mẫu ít, báo cả mẫu số và khoảng bất định.

## 8. Lộ trình và tiêu chí chuyển giai đoạn

1. **Khảo sát dữ liệu.** Xác nhận độ ổn định mã người dùng, nguồn thời gian, chất lượng GPS, mục đích kênh, lượng tin theo giờ và các lý do từ chối cũ. Đầu ra là tỷ lệ từng nhóm lỗi và hướng dẫn gán nhãn.
2. **Chạy lại lịch sử.** So sánh A, B và C trên cùng tập kiểm thử. Duyệt các tin hợp lệ bị chấm spam cao nhất. Kiểm tra riêng các đợt sự cố diện rộng. Nếu chủ yếu là tin trùng, ưu tiên cải thiện ghép vụ.
3. **Chạy song song, giữ nguyên luồng tiếp nhận.** Ghi dự đoán, độ trễ, lượng tin phải duyệt và sai số. Lấy ngẫu nhiên cả tin được cho qua để nhìn thấy spam bỏ lọt. Đánh giá đủ các ca trực và điều kiện cao điểm.
4. **Hỗ trợ người duyệt.** Hiển thị lý do, tin liên quan và khác biệt mới. Cho phép tách vụ, phục hồi tin và ghi quyết định sửa. Chỉ chuyển tự động nhóm rủi ro cao sang hàng chờ khi đã đạt giới hạn sai số và thời gian chờ đã thống nhất.
5. **Giám sát.** Trở về chế độ chỉ gợi ý nếu tăng giữ nhầm, tồn đọng hàng duyệt, thay đổi mã người dùng, lỗi GPS hoặc có tin khẩn bị chặn. Kiểm tra mẫu định kỳ để tránh dùng sai lầm của phiên bản cũ làm nhãn đúng cho phiên bản mới.

**Ưu tiên nếu có thể bổ sung dữ liệu.** Thu kết quả xử lý cuối cùng kèm lý do và mã sự việc để phân biệt tin sai, tin thiếu và tin trùng. Cho phép chỉ vị trí sự việc khác với vị trí thiết bị và ghi thời gian xảy ra nếu biết. Mã yêu cầu do ứng dụng tạo và dùng lại khi gửi lại giúp nhận biết lỗi truyền tin. Chưa cần thu thêm danh tính thật.
