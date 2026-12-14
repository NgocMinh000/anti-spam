"""Small synthetic stream for CPU unit tests only."""
from datetime import datetime, timedelta, timezone
import random


def sample_rows(n: int = 2400, seed: int = 42) -> list[dict]:
    """Synthetic only. Simulate clusters, retries, spam bursts and noisy labels."""
    if n < 1:
        raise ValueError("cần ít nhất một tin báo")
    rng = random.Random(seed)
    events = (
        ("Đường ngập quá, xe không đi được", "Nước tràn lên vỉa hè", "ngap duong roi"),
        ("Cột đèn bị nghiêng", "Cột điện sắp đổ, nhờ kiểm tra", "cot den bi nghieng"),
        ("Rác chất thành đống", "Có người đổ trộm rác", "rac thai chua duoc don"),
        ("Có khói, giúp với!", "Cháy nhà", "chay roi cuu voi"),
        ("Xe máy va chạm", "Có tai nạn giao thông", "tai nan tren duong"),
        ("Có người dán quảng cáo cho vay nhanh", "Tờ rơi mời vay tiền dán đầy tường",
         "Họ lại dán giấy ghi ‘vay tiền ngay, không thế chấp’"),
        ("Có người rao nhận thưởng miễn phí", "Có dấu hiệu lừa đảo nhận quà",
         "Tôi bị dụ bấm vào link nhận thưởng"),
    )
    promos = (
        "Vay tiền ngay, không thế chấp", "Quảng cáo cho vay nhanh",
        "Nhận thưởng miễn phí", "Bấm vào link nhận thưởng",
        "Đăng ký mua hàng giảm giá ngay", "Cho vay tien nhanh",
    )
    now = datetime(2026, 1, 1, 8, tzinfo=timezone(timedelta(hours=7)))
    rows = []
    while len(rows) < n:
        now += timedelta(seconds=rng.randint(60, 1200))
        spam = rng.random() < 0.18
        burst = rng.random() < (0.45 if spam else 0.22)
        count = rng.randint(3, 7) if burst else 1
        # Some real reports are retries, some repeated ads have different authors.
        repeat_user = rng.random() < (0.72 if spam else 0.25)
        user = rng.randrange(95 if spam else 500)
        center = rng.choice([(105.85, 21.03), (108.20, 16.06), (106.68, 10.77)])
        x, y = (v + rng.uniform(-0.02, 0.02) for v in center)
        place = rng.choice(("cổng trường", "ngã tư", "trước chợ", "khu")) + f" {rng.randint(1, 80)}"
        event = rng.choice(events)
        phrase = rng.choice(event)
        if spam:
            kind = rng.random()
            if kind < 0.60:
                phrase = rng.choice(promos)
            elif kind < 0.86:
                phrase = rng.choice(("alo test", "123 abc", "test thu", "aaaaa", ""))
            # Remaining synthetic spam copies a plausible report, hence ambiguity.
        for j in range(min(count, n - len(rows))):
            if j:
                now += timedelta(seconds=rng.randrange(0, 25 if spam else 90))
                if not repeat_user:
                    user = rng.randrange(500)
                if not spam and rng.random() < 0.6:
                    phrase = rng.choice(event)
            text = phrase
            if text and rng.random() < (0.30 if spam else 0.80):
                text += " tại " + place
            if text and rng.random() < 0.2:
                text += rng.choice(("!!!", ".", " ạ", "…"))
            if rng.random() < 0.04:
                text = text.upper()
            absent = rng.random() < 0.05
            jitter = 0.08 if spam and not repeat_user else 0.0007
            rows.append({
                "text": text,
                "timestamp": now.isoformat(),
                "longitude": "" if absent else round(x + rng.uniform(-jitter, jitter), 6),
                "latitude": "" if absent else round(y + rng.uniform(-jitter, jitter), 6),
                "userid": f"demo_{user:04d}",
                "label": int(spam ^ (rng.random() < 0.015)),
            })
    return rows
