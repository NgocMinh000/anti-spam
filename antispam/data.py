"""Read normalized, chronological reports."""

import csv
import math
import re
import unicodedata
from datetime import datetime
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
