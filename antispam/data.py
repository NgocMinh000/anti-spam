"""Read normalized, chronological reports and generate a small synthetic stream."""

import csv
import math
import random
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


FIELDS = ("text", "timestamp", "longitude", "latitude", "userid", "label")
_LOCAL = ZoneInfo("Asia/Ho_Chi_Minh")
_ISO = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):?[0-5][0-9])?"
)


def normalize(text: str) -> str:
    """Keep accents, punctuation and digits, collapsing whitespace."""
    return unicodedata.normalize("NFC", " ".join(text.lower().split()))


def _timestamp(value) -> int:
    token = str(value).strip()
    if re.fullmatch(r"[0-9]{1,10}", token):
        return int(token)
    if _ISO.fullmatch(token):
        try:
            dt = datetime.fromisoformat(token.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=_LOCAL)
            return math.floor(dt.timestamp())
        except (ValueError, OverflowError, OSError):
            pass
    raise ValueError("timestamp phải là giờ ISO 8601 hoặc Unix giây")


def _gps(raw):
    pair = ["" if raw[k] is None else str(raw[k]).strip()
            for k in ("longitude", "latitude")]
    if not any(pair):
        return None, None
    try:
        lon, lat = map(float, pair)
    except (ValueError, OverflowError):
        raise ValueError("cần đủ cặp tọa độ dạng số hoặc bỏ trống cả hai") from None
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("tọa độ ngoài miền hợp lệ")
    return lon, lat


def parse_row(raw: dict, labeled: bool = True) -> dict:
    """Validate one record. Unlabeled mode ignores any supplied label."""
    if not isinstance(raw, dict):
        raise ValueError("Mỗi tin cần là một đối tượng JSON.")
    if "location" in raw:
        raw = raw.copy()
        loc = raw.pop("location")
        if loc is None:
            loc = {"longitude": None, "latitude": None}
        if (not isinstance(loc, dict) or set(loc) != {"longitude", "latitude"}
                or "longitude" in raw or "latitude" in raw):
            raise ValueError("location cần chứa longitude và latitude, không lặp trường.")
        raw.update(loc)
    required = FIELDS if labeled else FIELDS[:-1]
    if not set(required).issubset(raw) or set(raw).difference(FIELDS):
        raise ValueError("sai cấu trúc cột, cần " + ", ".join(required))
    if not isinstance(raw["text"], str):
        raise ValueError("text phải là chuỗi")
    uid = raw["userid"]
    if not isinstance(uid, str) or not uid.strip():
        raise ValueError("userid phải là chuỗi không rỗng")
    lon, lat = _gps(raw)
    parsed = {
        "text": normalize(raw["text"]),
        "timestamp": _timestamp(raw["timestamp"]),
        "longitude": lon,
        "latitude": lat,
        "userid": uid.strip(),
    }
    if labeled:
        label = str(raw["label"]).strip()
        if label not in ("0", "1"):
            raise ValueError("label chỉ nhận 0 hoặc 1")
        parsed["label"] = int(label)
    return parsed


def load_csv(path, labeled: bool = True) -> list[dict]:
    """Parse CSV a record at a time, then stable-sort the materialized rows.

    Diagnostics identify the line without disclosing the submitted text or ID.
    Timestamps are UTC whole seconds. Naive date-times assume Vietnam time.
    """
    rows = []
    with Path(path).open("rb") as stream:
        # Decode by physical line so an invalid UTF-8 byte has a precise location.
        def lines():
            for number, data in enumerate(stream, 1):
                try:
                    yield data.decode("utf-8-sig" if number == 1 else "utf-8")
                except UnicodeDecodeError:
                    raise ValueError(f"Dòng {number}: cần tệp UTF-8") from None

        reader = csv.reader(lines(), strict=True)
        start = 1
        try:
            fields = [v.strip() for v in next(reader, [])]
            required = FIELDS if labeled else FIELDS[:-1]
            if (len(set(fields)) != len(fields) or not set(required).issubset(fields)
                    or set(fields).difference(FIELDS)):
                raise ValueError("Dòng 1: tiêu đề không hợp lệ, cần " + ", ".join(required))
            while True:
                start = reader.line_num + 1
                values = next(reader, None)
                if values is None:
                    break
                if not values:
                    continue
                if len(values) != len(fields):
                    raise ValueError(f"Dòng {start}: sai số cột")
                try:
                    rows.append(parse_row(dict(zip(fields, values)), labeled=labeled))
                except ValueError as err:
                    raise ValueError(f"Dòng {start}: {err}") from None
        except csv.Error:
            raise ValueError(f"Dòng {start}: CSV không hợp lệ") from None
    if not rows:
        raise ValueError("Dòng 1: tệp CSV thiếu tin báo")
    rows.sort(key=lambda row: row["timestamp"])
    return rows


def demo_rows(n: int = 2400, seed: int = 42) -> list[dict]:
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
