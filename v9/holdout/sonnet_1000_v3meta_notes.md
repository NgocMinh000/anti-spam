# Ghi chú: sonnet_1000_v3meta.csv

**Nguồn:** `v9/holdout/sonnet_1000_v2meta.csv` (1000 dòng, GPS đầy đủ, nhãn flood5). Tham chiếu huấn luyện (chỉ đọc): `data/v2/inputs.csv`, `data/v2/labels.csv`.
**Seed:** `random.Random(20261217)` (script hiện không cần RNG vì ánh xạ là xác định; seed được giữ theo yêu cầu).
**Lệnh chạy lại:** `cd /home/thienvt2/anti-spam && .venv/bin/python v9/holdout/remeta_v3.py`

**Mốc huấn luyện:** T_END = 2026-06-29 23:59:57+07:00.

**Bước 1: thời gian**
- Đóng gói: d = số ngày từ 2026-07-01 (0..13), base = D0 + (d // 4) * 86400 + giây-từ-nửa-đêm, D0 = 2026-06-30 00:00 (UTC+7). 14 ngày được nén vào 4 ngày.
- Phiên: theo userid, sắp theo thời gian gốc, tách phiên khi khoảng cách >= 6 giờ. Dòng đầu phiên lấy base; các dòng sau giữ khoảng cách gốc so với dòng đầu.
- Số phiên: 845. Số lần cộng +1 giây để tránh trùng (userid, timestamp): 0.
- Khoảng thời gian trước: 2026-07-01 00:06:12 đến 2026-07-14 23:55:32 (UTC+7).
- Khoảng thời gian sau: 2026-06-30 00:06:12 đến 2026-07-04 08:21:07 (UTC+7).
- 6 dòng rơi sang 2026-07-04 do tiếp tục phiên (đã báo cáo theo yêu cầu). Không có dòng nào của user bị đổi chế độ d//2: danh sách ghi đè rỗng.
- Số dòng theo ngày (UTC+7): 06-30: 224; 07-01: 279; 07-02: 263; 07-03: 228; 07-04: 6.

**Bước 2: ánh xạ người gửi**
- Người dùng huấn luyện "Hà Nội": có ít nhất một dòng GPS với vĩ độ > 20.5. Tọa độ là trung vị các dòng GPS Hà Nội của user. n_total, n_spam và last_ts tính trên toàn bộ dòng huấn luyện của user.
- Người dùng holdout: trung vị lat/lon trên các dòng holdout; is_spam_user = có dòng is_spam = 1.
- Ứng viên: cách <= 3 km, chưa dùng, last_ts >= T_END - 7 ngày, cùng loại spam/không spam.
- Thứ tự: theo thời gian mới đầu tiên của user holdout. Ưu tiên ứng viên có last_ts >= T_END - 24 giờ; nếu nhóm này rỗng thì dùng tất cả ứng viên. Chọn ứng viên gần nhất.
- Kiểm tra biên: điểm GPS huấn luyện cuối cùng -> dòng holdout đầu tiên không được vượt 2 km và 120 km/h. Nếu vi phạm thì thử ứng viên kế tiếp trong nhóm đã chọn.
- Kết quả: ánh xạ 285 / 318 user holdout (932 / 1000 dòng, tỉ lệ 0.932 có userid tồn tại trong huấn luyện). Không ánh xạ: 33 user, giữ nguyên userid.
- User ánh xạ có báo cáo huấn luyện trong 24 giờ trước báo cáo holdout đầu tiên: 64 user, 345 dòng holdout.
- User spam ánh xạ: 64; user không spam ánh xạ: 221.

**Điểm lệch so với đặc tả**
- Nhóm ưu tiên không rỗng thì chỉ thử các ứng viên trong nhóm đó, không thử ứng viên ngoài nhóm khi biên thất bại (làm đúng theo chữ của đặc tả). Hệ quả: một số user có thể không ánh xạ dù có ứng viên ngoài nhóm.
- Điểm GPS "cuối" của user huấn luyện là điểm GPS cuối cùng (bỏ qua dòng không có GPS khi kiểm tra biên và chuyển động).

**Không đổi:** text, longitude, latitude, is_spam, category, categories_extra, spam_type giữ nguyên giá trị theo từng dòng gốc. Chỉ timestamp và userid thay đổi. Thứ tự dòng là theo timestamp mới (ổn định, hòa theo thứ tự gốc). Các file gốc không bị sửa, di chuyển hay xóa.

**Kiểm tra đã pass:** 1000 dòng; min mới > T_END; giờ trong ngày của dòng đầu phiên không đổi; khoảng cách trong phiên giữ nguyên; không trùng (userid, timestamp); quy tắc FLOOD đạt (10 dòng FLOOD, 2 user); không có user toàn không spam có >= 5 dòng trong cửa sổ 30 phút; chuyển động trong holdout: 0 cặp; biên huấn luyện -> holdout: 0 cặp. load_csv: OK 1000.
