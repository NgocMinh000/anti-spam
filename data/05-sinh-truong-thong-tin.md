# 05 · Sinh các trường `timestamp`, tọa độ, `userid`

Bốn trường này **do script sinh**, không do LLM viết. Script đọc bảng kế hoạch (mỗi dòng là một khe tin, có `episode_id`, `persona`, nhãn, vùng, quan hệ vị trí), rồi gán thời điểm, tọa độ và mã người gửi cho từng khe **trước khi** viết văn bản. Văn bản được viết sau, theo đúng giờ và nơi đã gán.

Mọi tin luôn có đủ 5 trường. Không có tọa độ trống, không có `userid` trống.

## 1. Danh mục nền

Tạo một lần, có seed cố định, lưu ở `data/plan/`:

| Tệp | Nội dung | Quy mô cho 30.000 tin |
|---|---|---|
| `regions.csv` | Vùng: tâm, bán kính, danh sách tên đường và địa danh | 6 vùng; vùng `TINH` gồm 6 thành phố |
| `establishments.csv` | Cơ sở: `establishment_id`, loại, vùng, tọa độ, tên hư cấu, tên đường, số nhà | khoảng 2.000 |
| `users.csv` | Người gửi: `userid`, vùng nhà, tọa độ nhà | khoảng 14.000 |
| `incidents.csv` | Vụ việc: cơ sở, hành vi, khoảng thời gian diễn ra | khoảng 4.000 |

## 2. Vùng và tọa độ

### 2.1 Tâm và bán kính

| `region` | Tâm (vĩ độ, kinh độ) | Bán kính | Lưu ý |
|---|---|---:|---|
| `HN` | 21.0285, 105.8542 | 8 km | Tránh mặt Hồ Tây và sông Hồng |
| `HCM` | 10.7769, 106.7009 | 9 km | Tránh sông Sài Gòn |
| `DN` | 16.0544, 108.2022 | 5 km | Kinh độ ≤ 108.245 (phía đông là biển) |
| `HP` | 20.8449, 106.6881 | 5 km | |
| `CT` | 10.0452, 105.7469 | 5 km | Tránh sông Hậu |
| `TINH` · Bắc Ninh | 21.1861, 106.0763 | 3 km | |
| `TINH` · Nam Định | 20.4200, 106.1683 | 3 km | |
| `TINH` · Vinh | 18.6796, 105.6813 | 3 km | |
| `TINH` · Thái Nguyên | 21.5942, 105.8482 | 3 km | |
| `TINH` · Buôn Ma Thuột | 12.6667, 108.0383 | 3 km | |
| `TINH` · Long Xuyên | 10.3864, 105.4352 | 3 km | Tránh sông |

Lấy điểm trong vùng bằng cách lấy ngẫu nhiên khoảng cách theo `r = R·√u` và góc đều, để mật độ đều trên diện tích. Điểm rơi xuống nước thì lấy lại. Có thể dùng một lớp ranh giới mặt nước đơn giản, hoặc danh sách hình chữ nhật cần tránh.

### 2.2 Tên đường và địa danh theo vùng

Văn bản phải nhắc **địa danh đúng vùng** với tọa độ. Dưới đây là danh sách khởi đầu; mỗi vùng cần mở rộng lên ít nhất 40 tên.

| Vùng | Tên đường | Địa danh, khu vực |
|---|---|---|
| HN | Trần Duy Hưng, Kim Mã, Láng Hạ, Tạ Hiện, Hàng Bông, Giải Phóng, Minh Khai, Nguyễn Trãi, Cầu Giấy, Xuân Thủy, Lạc Long Quân, Âu Cơ, Tôn Đức Thắng, Xã Đàn, Thái Hà, Kim Giang, Định Công, Lĩnh Nam, Tam Trinh, Ngọc Lâm | phố cổ, chợ Đồng Xuân, hồ Ba Mẫu, ký túc xá Bách Khoa, khu đô thị Linh Đàm, Mỹ Đình, Times City |
| HCM | Bùi Viện, Phạm Ngũ Lão, Lê Văn Sỹ, Nguyễn Trãi (Q5), Cách Mạng Tháng Tám, Phan Xích Long, Quang Trung (Gò Vấp), Lê Đức Thọ, Âu Cơ (Tân Phú), Tô Hiến Thành, Sư Vạn Hạnh, Nguyễn Thị Minh Khai, Võ Văn Ngân, Kha Vạn Cân | chợ Bến Thành, hẻm 51, khu Bàu Cát, Thủ Đức, Bình Thạnh, Gò Vấp, Quận 7 |
| DN | Bạch Đằng, Nguyễn Văn Linh, Hoàng Diệu, Lê Duẩn, Ông Ích Khiêm, Hùng Vương, Điện Biên Phủ, Hàm Nghi, Núi Thành, Trưng Nữ Vương | chợ Cồn, chợ Hàn, khu An Thượng, Hải Châu, Thanh Khê |
| HP | Lạch Tray, Văn Cao, Tô Hiệu, Cầu Đất, Điện Biên Phủ, Trần Nguyên Hãn, Lê Lợi, Hai Bà Trưng | chợ Sắt, Lê Chân, Ngô Quyền, khu Vĩnh Niệm |
| CT | 30 Tháng 4, Mậu Thân, Nguyễn Văn Cừ, Trần Hưng Đạo, Hòa Bình, Nguyễn Trãi, 3 Tháng 2 | bến Ninh Kiều, chợ Xuân Khánh, Ninh Kiều, Cái Răng |
| TINH | Theo từng thành phố: Bắc Ninh (Ngô Gia Tự, Lý Thái Tổ), Vinh (Quang Trung, Lê Lợi), Buôn Ma Thuột (Phan Bội Châu, Lê Duẩn), ... | thị trấn, khu công nghiệp, bến xe |

Tên riêng của cơ sở phải là **hư cấu và chung chung**, không trùng doanh nghiệp có thật mà mình biết: "Karaoke Ánh Dương", "Nhà nghỉ Bình An", "Cầm đồ Phát Đạt".

### 2.3 Tọa độ người gửi theo `location_relation`

| Giá trị | Cách lấy điểm | Ghi chú |
|---|---|---|
| `AT_SITE` | Tọa độ cơ sở cộng nhiễu Gauss, độ lệch 25 m | Đứng trước cửa |
| `NEARBY` | Vòng tròn 60–500 m quanh cơ sở | Hàng xóm |
| `HOME` | Tọa độ nhà của người gửi (cố định theo `userid`), cách cơ sở 0,5–3 km | Người gửi ở nhà |
| `FAR` | Điểm trong cùng vùng, cách cơ sở > 3 km | Nhắc lại sau |
| `RANDOM` | Điểm đều trong vùng | Máy gửi |

Với tin không nhắm vào cơ sở (rác không có `establishment_id`, tin ngoài phạm vi): dùng `HOME` hoặc `RANDOM` theo hạn ngạch.

**Nhiễu thiết bị:** mọi tin cộng thêm nhiễu Gauss 5–30 m (GPS điện thoại), trừ `BOT_FIXED`, nơi 70% đợt có tọa độ y hệt nhau đến 6 chữ số. Ghi tọa độ 6 chữ số thập phân.

**Người gửi ở yên trong vùng:** mỗi `userid` có một vùng nhà. Tối đa 2% số tin của một người gửi nằm ở vùng khác (đi công tác).

## 3. `timestamp`

### 3.1 Khung chung

- Khoảng thời gian: **180 ngày**, ví dụ từ `2026-01-01T00:00:00+07:00` đến `2026-06-29T23:59:59+07:00`.
- Định dạng: `YYYY-MM-DDTHH:MM:SS+07:00`, một định dạng cho toàn tệp.
- Mỗi đợt chọn ngày bắt đầu đều trong khoảng. Giờ bắt đầu lấy theo hồ sơ giờ A/B/C với tỷ lệ của vai hoặc nhóm ([04 mục 2.5](04-phan-bo-va-chong-thien-kien.md#25-giờ-gửi)). Giây lấy đều trong giờ.
- Thứ Sáu và thứ Bảy: tăng 30% xác suất chọn với tin hợp lệ nhóm 3 và 7 có giờ trong hồ sơ B.
- Các ngày lễ (Tết Nguyên đán, 30/4–1/5): tăng nhẹ nhóm 3, 7 và PRANK. Không có ngày nào chỉ chứa một loại tin.

### 3.2 Nhịp trong đợt theo vai

| Vai | Khoảng cách giữa các tin trong đợt |
|---|---|
| `CIT_ONCE`, `INSIDER`, `OUT_SCOPE`, `ADV_ONCE` | Một tin |
| `CIT_MULTI` | Trong một ngày: 2–20 phút giữa hai tin; giữa các ngày: 1–7 ngày |
| `CIT_REPEAT` | Mỗi tin một ngày khác nhau, trong 1–6 tuần; cùng khung giờ vi phạm ± 90 phút |
| `CIT_FOLLOWUP` | 10 phút – 3 giờ |
| `CIT_GROUP` | Mỗi người lệch 0–120 phút so với lúc vi phạm rõ nhất; một số người gửi 2 tin |
| `CIT_DUPSUBMIT` | 3–90 giây |
| `TESTER` | 10 giây – 5 phút giữa các tin thử; nếu có tin thật sau đó thì cách 1–30 phút |
| `CHATTER`, `PRANKSTER`, `HARASSER` | Từ vài phút đến vài ngày |
| `ADV_CAMPAIGN` | ≥ 1 giờ giữa hai tin, trong 1–14 ngày, có thể nhiều `userid` |
| `SPAMMER_MIXED` | 5 phút – 2 ngày, trong 1–7 ngày |
| `BOT_FIXED`, `BOT_ROTATE`, `BOT_COPY` | Trong đợt: 0–10 giây (chọn trong 0, 0, 1, 1, 2, 3, 5, 8, 10); 1–3 đợt cách nhau 10 phút – 2 ngày |
| `ANGRY_FLOOD` | 20 giây – 5 phút giữa hai tin, tổng ≤ 30 phút |

**Ràng buộc:**
- Hai tin của cùng một `userid` không trùng đến từng giây, trừ các vai `BOT_*`.
- Tin được sắp theo thời gian trong tệp cuối.
- Không có tin nào sau thời điểm kết thúc khoảng.

### 3.3 Khớp giữa giờ gửi và nội dung

Script ghi kèm vào thẻ kịch bản giờ gửi và mô tả lúc vi phạm. Người viết phải viết đúng:

| Giờ gửi | Vi phạm | Câu phù hợp |
|---|---|---|
| 01:20 | Karaoke đang hát | "giờ là 1h20 rồi vẫn hát" |
| 08:45 | Karaoke hát đêm qua | "đêm qua hát tới 2h" |
| 14:00 | Không khai báo | Không cần nhắc giờ |
| 23:10 | Quán nhậu ồn | "từ 9h tối tới giờ vẫn hò dô" |

## 4. `userid`

- Sinh bằng `sha256("v10:" + seed + ":" + số thứ tự)[:20]`, chữ hex thường. Không mang thông tin cá nhân.
- Tạo trước một kho khoảng 14.000 người dân thường (có vùng nhà, tọa độ nhà). `CIT_ONCE`, `CIT_GROUP`, `TESTER`, `CHATTER` lấy người từ kho này, nên một người có thể vừa là người dân báo thật vừa là người gửi thử ở thời điểm khác.
- `CIT_REPEAT`, `CIT_MULTI`, `INSIDER`, `COMPETITOR`, `HARASSER`, `PRANKSTER`, `SPAMMER_MIXED`, `ADV_*` lấy người từ kho hoặc tạo người mới (50/50).
- `BOT_FIXED`: một mã mới cho mỗi máy. `BOT_ROTATE`: một mã mới cho mỗi tin (40%) hoặc mỗi đợt (60%). `ADV_CAMPAIGN`: 1–5 mã.
- Kiểm tra số `userid` chỉ có 1 tin, có ≥ 10 tin, có cả hai nhãn theo [04 mục 2.9](04-phan-bo-va-chong-thien-kien.md#29-vai-người-gửi-và-hồ-sơ-hành-vi).

## 5. Giả mã

```python
rng = Random(SEED)
regions, establishments, users = build_catalogs(rng)          # mục 1, 2
plan = []                                                     # các khe tin
for quota in persona_quotas():                                # từ 04
    for _ in range(quota.episodes):
        ep = new_episode(quota.persona, rng)                  # episode_id, nhãn, nhóm, cơ sở, vùng
        start = pick_start(ep, rng)                           # ngày đều trong 180 ngày, giờ theo A/B/C
        for k, slot in enumerate(expand(ep, start, rng)):     # nhịp ở mục 3.2
            slot.userid = pick_user(ep, k, rng)               # mục 4
            slot.lon, slot.lat = pick_point(ep, slot, rng)    # mục 2.3
            slot.style = draw_style(slot.region, rng)         # 04 mục 2.4, độc lập với nhãn
            plan.append(slot)
check_quotas(plan)                                            # chạy phép kiểm của 08 trên kế hoạch
write_csv("data/plan/plan.csv", sorted(plan, key=time))
```

Chạy phép kiểm phân bố **ngay trên bảng kế hoạch**, trước khi tốn công viết văn bản. Phần lớn thiên kiến (giờ, vùng, vị trí, tác giả) phát hiện được ở bước này.
