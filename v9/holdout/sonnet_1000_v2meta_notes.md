# Ghi chú: sonnet_1000_v2meta.csv

**Nguồn:** `v9/holdout/sonnet_1000_flood5.csv` (1000 dòng). Tham chiếu tập huấn luyện: `data/v2/inputs.csv` (chỉ đọc).
**Seed:** `random.Random(20261216)`, duyệt dòng theo thứ tự file.
**Lệnh chạy lại:** `cd /home/thienvt2/anti-spam && .venv/bin/python v9/holdout/remeta.py`

**Thời gian**
- Mốc cuối tập huấn luyện: 2026-06-29 23:59:57 (UTC+7).
- Trước: 2026-03-01 00:06:12 đến 2026-03-14 23:55:32 (UTC+7).
- Sau: 2026-07-01 00:06:12 đến 2026-07-14 23:55:32 (UTC+7).
- Độ lệch: k = 122 ngày (10540800 giây), cộng đều cho mọi dòng. Giờ trong ngày và khoảng cách giữa các tin được giữ nguyên.

**GPS (dòng thiếu tọa độ: 174)**
- Quy tắc a (cùng userid có GPS, lấy trung vị vĩ độ/kinh độ, jitter sigma 20 m): 20 dòng.
- Quy tắc b (userid không có GPS nào, lấy điểm GPS ngẫu nhiên từ file gốc, jitter sigma 25 m): 154 dòng.
- Sau khi làm tròn 6 chữ số thập phân, không còn dòng nào thiếu GPS.
- Lệch khỏi đặc tả: quy tắc b chọn một điểm neo ngẫu nhiên cho mỗi userid, không chọn lại cho từng dòng. Lý do: chọn lại cho từng dòng khiến cùng một user nhảy khoảng 7 km trong vài phút, làm 3 cặp vi phạm kiểm tra tốc độ. Mỗi dòng vẫn có jitter 25 m riêng.

**Không đổi:** text, userid, is_spam, category, categories_extra, spam_type giữ nguyên giá trị và thứ tự dòng. Header giữ nguyên. Các file gốc (data/, antispam/, tests/, và file đầu vào) không bị sửa, di chuyển hay xóa.

**Kiểm tra đã pass:** 1000 dòng; cột giữ nguyên; min thời gian mới > mốc huấn luyện; ngày đầu là 2026-07-01 (UTC+7); giờ trong ngày không đổi; GPS trong khung lon [105.70, 105.95], lat [20.90, 21.15]; 0 cặp vi phạm (>2 km và >120 km/h); 10 dòng FLOOD thuộc 2 user, đều có cửa sổ 30 phút chứa ≥5 FLOOD.
