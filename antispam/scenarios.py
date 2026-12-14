"""Synthetic-only benchmark. No hidden scenario attributes enter the model."""
from datetime import datetime, timedelta, timezone
import random

from .data import parse_row

# label, evaluation tag, alternatives. The second table is held back until test.
COMMON = [
    (0, "report", ["Rác chất thành đống", "Có người đổ trộm rác", "rac thai chua don"]),
    (0, "report", ["Cột đèn bị nghiêng", "Đèn đường hỏng đã ba ngày", "Tối lắm, đề nghị sửa đèn"]),
    (0, "report", ["Xe đỗ chắn đường", "Nhiều ô tô đậu trên vỉa hè", "Không đi được vì xe đậu kín lối"]),
    (0, "report", ["Ồn quá, loa mở từ sáng tới giờ", "Hàng quán mở nhạc lớn", "Hát karaoke cả đêm"]),
    (0, "crowd", ["Đường bị ngập", "Nước lên tới đầu gối", "xe chet may vi ngap", "Nước đang tràn vào nhà"]),
    (0, "urgent", ["Có tai nạn giao thông", "Hai xe va chạm, có người bị thương", "tai nan can cap cuu"]),
    (0, "urgent", ["Cháy nhà", "Cứu với có khói đen", "chay nha cuu voi"]),
    (0, "quote", ["Có người dán quảng cáo cho vay nhanh", "Đề nghị xử lý tờ rơi vay tiền không thế chấp",
                  "Người ta dán giấy ghi vay tiền ngay lên cột điện"]),
    (0, "quote", ["Tôi bị lừa nhận quà miễn phí", "Tôi muốn trình báo vụ trúng thưởng giả",
                  "Họ nhắn tôi bấm vào link nhận thưởng, xin kiểm tra"]),
    (1, "advert", ["Vay tiền ngay không thế chấp", "Cho vay nhanh giải ngân trong ngày", "vay tien ngay"]),
    (1, "advert", ["Nhận quà miễn phí, bấm vào link nhận thưởng", "Chúc mừng bạn đã trúng thưởng"]),
    (1, "advert", ["Thanh lý bàn ghế giá rẻ", "Giảm giá hôm nay, chốt đơn ngay", "Tuyển cộng tác viên làm tại nhà"]),
    (1, "junk", ["test thử", "alo alo", "abc123xyz", "đang thử ứng dụng", "123456789", ""]),
]
RESERVED = [
    (0, "report", ["Miệng hố ga mất nắp", "Nắp cống bị lấy mất, người đi bộ dễ té"]),
    (0, "crowd", ["Nước máy đục và hôi", "Vòi nước chảy ra toàn màu vàng"]),
    (0, "urgent", ["Cứu tôi có người mắc kẹt trong thang máy", "co nguoi bat tinh"]),
    (0, "quote", ["Kẻ lạ nhắn tin mời mở thẻ tín dụng, tôi muốn báo cơ quan chức năng",
                  "Tôi vừa bị dụ chuyển tiền cọc thuê phòng", "Phản ánh việc rải tờ quảng cáo bán sim"]),
    (1, "advert", ["Mở thẻ tín dụng miễn phí tặng voucher", "Cho thuê phòng đẹp, chuyển cọc để giữ chỗ",
                   "Bán sim đẹp ưu đãi liên hệ ngay"]),
    (1, "junk", ["qwertyuiop", "bấm nhầm bỏ qua nha", "kiểm tra nút gửi có chạy không"]),
]


def build(seed=913, mixed=True):
    """20 equal time blocks. Bursts do not cross any planned split boundary."""
    rng = random.Random(seed)
    start = datetime(2026, 2, 1, 6, tzinfo=timezone(timedelta(hours=7)))
    rows, tags = [], []
    places = ["chợ", "khu dân cư", "cổng trường", "đường số", "ngõ", "bến xe"]
    for block in range(20):
        now = start + timedelta(hours=8*block)
        remaining = 120
        while remaining:
            held = block >= 18 and rng.random() < .42
            bank = RESERVED if held else COMMON
            label, tag, variants = rng.choice(bank)
            msg = rng.choice(variants)
            repeated = rng.random() < (.68 if label else .35)
            burst = tag == "crowd" or rng.random() < (.47 if label else .24)
            count = min(remaining, rng.randint(2, 6) if burst else 1)
            lon, lat = rng.choice([(105.85,21.03),(108.2,16.06),(106.68,10.77)])
            lon, lat = lon + rng.uniform(-.03,.03), lat + rng.uniform(-.03,.03)
            now += timedelta(seconds=rng.randint(35,160))
            suffix = (" tại " + rng.choice(places) + " " + str(rng.randrange(1,21))
                      if rng.random() < .42 and msg and tag!="junk" else "")
            def person():
                if block>=18 and rng.random()<.30:
                    return f"u{rng.randrange(500,700)}"
                return f"u{rng.randrange(70 if label and rng.random()<.6 else 500)}"
            uid = person()
            for j in range(count):
                if j:
                    now += timedelta(seconds=rng.randint(0, 25 if label else 55))
                    if not repeated or tag=="crowd":
                        uid = person()
                        msg = rng.choice(variants)
                # Some reports are filed remotely and some have missing GPS.
                jitter = .05 if rng.random()<.09 else .0009
                missing = rng.random()<.06
                body = (msg+suffix) if msg else ""
                if body and rng.random()<.10:
                    body += rng.choice(["!!!", " ạ", "."])
                rows.append(parse_row(dict(text=body, timestamp=now.isoformat(), userid=uid,
                    longitude=None if missing else round(lon+rng.uniform(-jitter,jitter),6),
                    latitude=None if missing else round(lat+rng.uniform(-jitter,jitter),6),
                    label=label)))
                tags.append(("new_" if held else "")+tag)
            remaining -= count
    if mixed:
        mix_cases(rows, tags, random.Random(seed+170))
    return rows, tags


def mix_cases(rows, tags, rng):
    """Synthetic latent labels for distinct uses of the same words.

    Make an unchanged copy of about three quarters of the source, and
    introduce campaign replay and legitimate repeated posts in every block.
    No selection uses model predictions, ID or GPS as a labeling rule.
    """
    pool = ["Nước tràn lên vỉa hè", "Xe đỗ chắn đường", "Cột đèn bị nghiêng",
            "Có người đổ trộm rác", "Đèn đường hỏng đã ba ngày", "Có tai nạn giao thông",
            "Đường bị ngập", "Tôi bị lừa nhận quà miễn phí", "Ồn quá, loa mở từ sáng tới giờ"]
    offers = ["Giảm giá hôm nay, chốt đơn ngay", "Thanh lý bàn ghế giá rẻ",
              "Tuyển cộng tác viên làm tại nhà", "Cho vay nhanh giải ngân trong ngày",
              "Vay tiền ngay không thế chấp", "Nhận quà miễn phí, bấm vào link nhận thưởng"]
    for start in range(0, len(rows), 120):
        # Simulated campaigns reuse full reports. Some residents quote ads.
        # Genuine reports include both individual retries and crowd reports.
        for offset, tag in zip((10, 38, 63, 88, 106),
                               ("replay","retry","quote","replay","genuine")):
            i = start + offset + rng.randrange(-4,4)
            n = rng.randint(4,8)
            sample = rng.choice(pool)
            uid = f"u{rng.randrange(100 if tag=='replay' else 500)}"
            point = rows[i]["longitude"], rows[i]["latitude"]
            for j in range(n):
                r = rows[i+j]
                if tag == "quote":
                    lead = rng.choice(["Xin xử lý tin rao", "Tôi phản ánh tờ rơi", "Có tin nhắn ghi"])
                    r["text"] = (lead + " “" + rng.choice(offers) + "”").lower()
                else:
                    r["text"] = sample.lower()
                    if tag == "retry" or (tag=="replay" and rng.random()<.8):
                        r["userid"] = uid
                    if tag in ("retry","genuine") or rng.random()<.35:
                        r["longitude"], r["latitude"] = point
                r["label"] = int(tag=="replay")
                tags[i+j] = tag
