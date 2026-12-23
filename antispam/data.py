"""Read normalized, chronological reports and their optional labels."""

import csv
import math
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .categories import CODES, SPAM_TYPES

INPUTS = ("text", "timestamp", "longitude", "latitude", "userid")
LABELS = ("is_spam", "category", "categories_extra", "spam_type")
REQUIRED_LABELS = ("is_spam", "category")
FIELDS = INPUTS + LABELS
_LOCAL = ZoneInfo("Asia/Ho_Chi_Minh")
_ISO = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):?[0-5][0-9])?"
)


def normalize(text: str) -> str:
    """Keep accents, punctuation and digits, collapsing whitespace."""
    return unicodedata.normalize("NFC", " ".join(text.lower().split()))


def raw_view(text: str) -> str:
    """NFC and collapsed whitespace, case kept: the view read by transformer encoders."""
    return unicodedata.normalize("NFC", " ".join(text.split()))


def text_raw(row) -> str:
    """The case-preserving text of a parsed row; rows built by hand fall back to `text`."""
    return row.get("text_raw") or row["text"]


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
    pair = ["" if raw[k] is None else str(raw[k]).strip() for k in ("longitude", "latitude")]
    if not any(pair):
        return None, None
    try:
        lon, lat = map(float, pair)
    except (ValueError, OverflowError):
        raise ValueError("cần đủ cặp tọa độ dạng số hoặc bỏ trống cả hai") from None
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("tọa độ ngoài miền hợp lệ")
    return lon, lat


def _code(value, what):
    token = "" if value is None else str(value).strip()
    if not token:
        return None
    if not token.isdigit() or int(token) not in CODES:
        raise ValueError(f"{what} chỉ nhận mã 1–9")
    return int(token)


def parse_labels(raw: dict) -> dict:
    """is_spam 0/1; category 1–9, required for non-spam; extras separated by ';'."""
    spam = str(raw.get("is_spam", "")).strip()
    if spam not in ("0", "1"):
        raise ValueError("is_spam chỉ nhận 0 hoặc 1")
    category = _code(raw.get("category"), "category")
    if spam == "0" and category is None:
        raise ValueError("tin không phải rác cần category")
    extras = str(raw.get("categories_extra") or "").replace(",", ";").replace("|", ";")
    codes = [_code(v, "categories_extra") for v in extras.split(";") if v.strip()]
    if codes and category is None:
        raise ValueError("categories_extra cần category")
    spam_type = str(raw.get("spam_type") or "").strip().upper()
    if spam_type and spam_type not in SPAM_TYPES:
        raise ValueError("spam_type không hợp lệ")
    if spam_type and spam == "0":
        raise ValueError("spam_type chỉ dùng cho tin rác")
    categories = tuple(dict.fromkeys(([category] if category else []) + codes))
    return {"is_spam": int(spam), "category": category, "categories": categories,
            "spam_type": spam_type or None}


def parse_row(raw: dict, labeled: bool = True) -> dict:
    """Validate one record. Unlabeled mode ignores any supplied labels."""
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
    required = INPUTS + (REQUIRED_LABELS if labeled else ())
    if not set(required).issubset(raw) or set(raw).difference(FIELDS):
        raise ValueError("sai cấu trúc, cần " + ", ".join(required))
    if not isinstance(raw["text"], str):
        raise ValueError("text phải là chuỗi")
    uid = raw["userid"]
    if not isinstance(uid, str) or not uid.strip():
        raise ValueError("userid phải là chuỗi không rỗng")
    lon, lat = _gps(raw)
    parsed = {
        "text": normalize(raw["text"]),
        "text_raw": raw_view(raw["text"]),
        "timestamp": _timestamp(raw["timestamp"]),
        "longitude": lon,
        "latitude": lat,
        "userid": uid.strip(),
    }
    if labeled:
        parsed.update(parse_labels(raw))
    return parsed


def _records(path, wanted):
    """Yield (line number, dict) per CSV record. Messages never quote the content."""
    with Path(path).open("rb") as stream:
        def lines():
            for number, data in enumerate(stream, 1):
                try:
                    yield data.decode("utf-8-sig" if number == 1 else "utf-8")
                except UnicodeDecodeError:
                    raise ValueError(f"Dòng {number}: cần tệp UTF-8 ({Path(path).name})") from None

        reader = csv.reader(lines(), strict=True)
        start = 1
        try:
            fields = [v.strip() for v in next(reader, [])]
            if (len(set(fields)) != len(fields) or not set(wanted).issubset(fields)
                    or set(fields).difference(FIELDS)):
                raise ValueError(f"Dòng 1: tiêu đề cần {', '.join(wanted)} ({Path(path).name})")
            while True:
                start = reader.line_num + 1
                values = next(reader, None)
                if values is None:
                    return
                if not values:
                    continue
                if len(values) != len(fields):
                    raise ValueError(f"Dòng {start}: sai số cột ({Path(path).name})")
                yield start, dict(zip(fields, values))
        except csv.Error:
            raise ValueError(f"Dòng {start}: CSV không hợp lệ ({Path(path).name})") from None


def load_csv(path, labeled: bool = True, labels=None) -> list[dict]:
    """Parse reports, then stable-sort by timestamp so file order breaks ties.

    Labels come from the same CSV or, with labels=path, from a second CSV with
    the same number of records in the same order.
    """
    rows = []
    if labels is not None:
        pairs = zip(_records(path, INPUTS), _records(labels, REQUIRED_LABELS), strict=True)
    else:
        pairs = ((r, r) for r in _records(path, INPUTS + (REQUIRED_LABELS if labeled else ())))
    try:
        for (line, raw), (_, lab) in pairs:
            try:
                row = parse_row({k: raw[k] for k in INPUTS}, labeled=False)
                if labeled or labels is not None:
                    row.update(parse_labels(lab))
            except ValueError as err:
                raise ValueError(f"Dòng {line}: {err}") from None
            rows.append(row)
    except ValueError as err:
        if "zip()" in str(err):
            raise ValueError("Tệp nhãn và tệp tin báo khác số dòng.") from None
        raise
    if not rows:
        raise ValueError("Dòng 1: tệp CSV thiếu tin báo")
    rows.sort(key=lambda row: row["timestamp"])
    return rows
