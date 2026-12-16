# Bộ dữ liệu tin báo V10: hướng dẫn tạo dữ liệu

Thư mục này chứa bộ hướng dẫn để tạo **một bộ dữ liệu duy nhất** cho hệ thống lọc tin rác, hồ sơ người gửi và 9 nhóm vi phạm. Bộ dữ liệu dùng cho cả học và kiểm định. Việc trộn và chia được làm sau, theo [08-kiem-dinh-va-chia.md](08-kiem-dinh-va-chia.md). Dữ liệu tạo ra cũng nằm trong thư mục này.

Bộ dữ liệu cũ (V9, `artifacts/v9`) có 120.006 tin mô phỏng. Nó đủ để kiểm tra cơ chế, nhưng mô hình học từ nó thì sai nhiều trên tin viết tự nhiên: trên 1.000 tin độc lập, báo nhầm 24% thay vì 0,58%. Bộ hướng dẫn này sửa từng nguyên nhân đã đo được.

## Những gì dữ liệu cũ làm chưa tốt, và cách bộ mới sửa

| # | Vấn đề đo được ở V9 | Hậu quả | Bộ mới làm gì | Xem |
|---|---|---|---|---|
| 1 | Tin hợp lệ chỉ ghép từ 103 câu hành vi, 28 loại cơ sở, 30 tên đường. Cả 120.006 tin chỉ có 2.510 từ khác nhau. | Mô hình học thuộc cụm từ, gặp cách viết mới thì sai | 150 hành vi con, hơn 60 loại cơ sở, 6 vùng địa lý, nhiều giọng văn; văn bản do nhiều LLM và người viết theo thẻ kịch bản, không ghép mẫu | [03](03-ma-tran-kich-ban.md), [06](06-sinh-van-ban.md) |
| 2 | 99% tin hợp lệ có tên cơ sở, chỉ 39% tin rác có | Luật "không có tên cơ sở thì là rác" bắt được 61% tin rác với báo nhầm 1%; trên tin tự nhiên, luật này báo nhầm 47% | Quy định tỷ lệ nhắc tên cơ sở gần nhau ở cả hai lớp | [04](04-phan-bo-va-chong-thien-kien.md) |
| 3 | Không có tin hợp lệ nào gửi lúc 4–6 giờ sáng; tin rác gửi đều 24 giờ | Cây học "4–6 giờ sáng thì là rác"; 100% tin hợp lệ gửi giờ đó bị báo nhầm | Cả hai lớp dùng chung các hồ sơ giờ; mỗi khung giờ đều có đủ hai lớp | [04](04-phan-bo-va-chong-thien-kien.md), [05](05-sinh-truong-thong-tin.md) |
| 4 | Chỉ 45 mẫu câu rác (12 quảng cáo, 20 vô nghĩa, 8 báo đùa, 5 xúc phạm) | Rác kiểu mới (báo đùa hoang đường, quảng cáo trá hình, chửi kiểu mới) lọt hết | Phân loại 32 kiểu rác con, mỗi kiểu nhiều biến thể; có rác trá hình phản ánh | [02](02-dinh-nghia-nhan.md), [03](03-ma-tran-kich-ban.md) |
| 5 | Nhiễu (không dấu, viết tắt, viết thường) chỉ áp cho tin hợp lệ, không áp cho tin gửi hàng loạt | "Có dấu, viết hoa chuẩn" trở thành dấu hiệu rác | Giọng văn và nhiễu được gán độc lập với nhãn | [04](04-phan-bo-va-chong-thien-kien.md) |
| 6 | Số điện thoại và đường link chỉ có trong tin rác | Có số điện thoại thì bị coi là rác | Có tin hợp lệ chứa số điện thoại hoặc link (để lại số liên hệ, dán link fanpage của quán) | [04](04-phan-bo-va-chong-thien-kien.md) |
| 7 | 16,5% tin thiếu tọa độ, tin rác thiếu nhiều hơn tin hợp lệ | "Thiếu tọa độ" trở thành dấu hiệu rác | **Mọi tin luôn có đủ 5 trường**, kể cả tọa độ | [01](01-luoc-do.md), [05](05-sinh-truong-thong-tin.md) |
| 8 | Tọa độ chỉ nằm trong một hộp khoảng 13 × 12 km ở Hà Nội | Không học được vị trí ở nơi khác | 6 vùng, tên địa danh trong văn bản khớp với tọa độ | [05](05-sinh-truong-thong-tin.md) |
| 9 | Đa nhãn chỉ có 9 cặp cố định; không có tin mơ hồ | Mô hình chọn nhóm theo từ khóa bề mặt; nhóm 9 có F1 0,37 trên tin tự nhiên | Ít nhất 30 cặp nhóm, có tin ba nhóm; định nghĩa rõ nhóm 9; có tập ca khó | [02](02-dinh-nghia-nhan.md), [04](04-phan-bo-va-chong-thien-kien.md) |
| 10 | Tập kiểm thử gần như lặp lại tập học: 88% tin hợp lệ của test dùng câu hành vi đã có trong train, chỉ 1% từ chưa gặp | Số đo quá lạc quan, ngưỡng chọn sai | Mỗi tin có khóa nhóm (`episode_id`, `scenario_id`, `author`) để chia không rò rỉ | [01](01-luoc-do.md), [08](08-kiem-dinh-va-chia.md) |
| 11 | Mỗi vai người gửi gắn cứng với một nhãn | Hồ sơ người gửi trở thành nhãn | Có người dân gửi nhiều tin hợp lệ trong ngày, người gửi rác xen tin thật, gửi lặp do lỗi mạng | [03](03-ma-tran-kich-ban.md) |
| 12 | Chỉ có một tác giả (bộ sinh), sau đó là một LLM (Sonnet) | Văn phong đồng nhất | Ít nhất 3 họ LLM khác nhau và khoảng 10% tin do người viết; mỗi tác giả tối đa 35% | [06](06-sinh-van-ban.md) |

## Thứ tự đọc

| Tệp | Nội dung | Ai cần đọc |
|---|---|---|
| [01-luoc-do.md](01-luoc-do.md) | Các cột của bộ dữ liệu: 5 trường đầu vào, 4 nhãn, cột siêu dữ liệu, định dạng, tệp xuất | Mọi người |
| [02-dinh-nghia-nhan.md](02-dinh-nghia-nhan.md) | Định nghĩa tin rác và 32 kiểu con, 9 nhóm, đa nhãn, ca biên, quy tắc quyết định | Người viết, người gán, người duyệt |
| [03-ma-tran-kich-ban.md](03-ma-tran-kich-ban.md) | Các chiều kịch bản: vai người gửi, đợt gửi, hành vi con, loại cơ sở, giọng văn, ca khó | Người lập kế hoạch, người viết |
| [04-phan-bo-va-chong-thien-kien.md](04-phan-bo-va-chong-thien-kien.md) | Hạn ngạch từng chiều, ràng buộc để không thành luật tắt, bảng thống kê mục tiêu | Người lập kế hoạch, người duyệt |
| [05-sinh-truong-thong-tin.md](05-sinh-truong-thong-tin.md) | Cách tạo `timestamp`, tọa độ, `userid` theo từng đợt gửi | Người viết script |
| [06-sinh-van-ban.md](06-sinh-van-ban.md) | Quy trình tạo văn bản bằng LLM và người viết, mẫu prompt, hậu xử lý | Người tạo văn bản |
| [07-vi-du-mau.md](07-vi-du-mau.md) | Khoảng 80 tin mẫu đủ 5 trường cùng nhãn và siêu dữ liệu, gồm các đợt gửi và ca khó | Mọi người |
| [08-kiem-dinh-va-chia.md](08-kiem-dinh-va-chia.md) | Kiểm tra chất lượng, tiêu chí nghiệm thu, cách trộn và chia sau này | Người duyệt, người huấn luyện |
| [09-sua-v1-thanh-v2.md](09-sua-v1-thanh-v2.md) | Các điểm phải sửa từ bộ `v1` để có `v2`, kèm số đo, mục tiêu và phép kiểm bổ sung | Người sinh dữ liệu, người duyệt |

## Quy trình tổng thể

```
1. Lập kế hoạch    Đặt hạn ngạch (04) → sinh bảng kế hoạch: mỗi dòng là một "khe tin"
                   gồm vai, đợt, nhãn, nhóm, hành vi con, cơ sở, vùng, giọng văn, ca khó
2. Sinh trường     Script tạo timestamp, tọa độ, userid cho từng khe theo đợt gửi (05)
3. Sinh văn bản    Gom khe thành thẻ kịch bản, gửi cho nhiều LLM và người viết (06)
4. Hậu xử lý       Áp nhiễu theo cột giọng văn (độc lập với nhãn), chuẩn hóa NFC
5. Gán lại nhãn    Một mô hình khác hoặc người gán mù, đối chiếu, xử lý bất đồng (02, 08)
6. Kiểm định       Chạy bộ thống kê, kiểm tra luật tắt, loại trùng (08); thiếu đâu sinh bù đó
7. Đóng băng       Lưu data/v1/dataset.csv và báo cáo thống kê; không sửa tay sau bước này
```

## Cấu trúc thư mục khi có dữ liệu

```
data/
├── README.md, 01-…08-*.md     hướng dẫn (tệp này và các tệp đi kèm)
├── plan/                      bảng kế hoạch khe tin và hạn ngạch đã chốt
├── raw/                       đầu ra thô của từng lô sinh (giữ nguyên, không sửa)
├── review/                    kết quả gán lại nhãn và bất đồng
├── v1/
│   ├── dataset.csv            bộ dữ liệu chính: 5 trường + 4 nhãn + siêu dữ liệu
│   ├── inputs.csv, labels.csv tệp xuất cho `python -m antispam train`
│   └── report.md              báo cáo thống kê lúc đóng băng
└── holdout/                   tập kiểm thử độc lập (tin thật hoặc tác giả chưa dùng)
```

## Quy mô đề xuất

| | Tối thiểu | Đề xuất | Ghi chú |
|---|---:|---:|---|
| Tổng số tin | 20.000 | **30.000** | Các tỷ lệ trong [04](04-phan-bo-va-chong-thien-kien.md) tính theo %, áp được cho mọi quy mô |
| Tin hợp lệ | 16.000 | 24.000 | Mỗi nhóm ít nhất 1.500 tin làm nhóm chính |
| Tin rác | 4.000 | 6.000 | Mỗi kiểu rác chính ít nhất 400 tin |
| Ca khó (cả hai lớp) | 2.000 | 3.600 | Khoảng 12% tổng |
| Tác giả khác nhau | 3 | 4–5 | Gồm cả người viết |

Mục tiêu không phải số lượng lớn. Đo trên tập Sonnet cho thấy 800 tin đa dạng tốt hơn 5.000 tin ghép mẫu. Nên ưu tiên đa dạng và đúng nhãn hơn là số tin.
