# Gán lại nhãn `sonnet_1000_flood5.csv` (A3)

Áp dụng ngưỡng FLOOD ≥ 5 tin trong ≤ 30 phút (theo `data/09-sua-v1-thanh-v2.md` mục A1, A3). Tệp gốc `sonnet_1000.csv` được giữ nguyên.

- Đã chuyển **17** tin (5 đợt 3–4 tin) từ `FLOOD` sang hợp lệ:
  - `b27cbb97` (4 tin, 327s): `is_spam=0, category=3`
  - `29ee3f08` (3 tin, 40s): `is_spam=0, category=5`
  - `c1a5a227` (4 tin, 384s): `is_spam=0, category=3`
  - `7e142114` (3 tin, 65s, "Cầm đồ lãi cao!!!"): `is_spam=0, category=6` (quảng cáo cầm đồ luôn rao "lãi thấp/ưu đãi", không bao giờ rao "lãi cao!!!"; đây là phản ánh ngắn bức xúc hành vi 6.05)
  - `f0674144` (3 tin, 147s): `is_spam=0, category=4`
- Giữ nguyên **10** tin (2 đợt 5 tin: `864fa2db`, `094f5a05`) là `FLOOD`.
