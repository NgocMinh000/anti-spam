"""Past-only, label-free user, spatial and text features for one ordered stream.

Input is a normalized report dict with an integer UTC timestamp in seconds.
For each timestamp, score the entire group with features() before calling add()
for any member. Use the same order for training, replay and inference. Windows
are [t-window, t). Context is mutable and contains sensitive recent excerpts
and positions. Keep it in memory, separate from trained model weights.
"""
from collections import deque
from dataclasses import dataclass
from hashlib import blake2b
from itertools import product
from math import cos, floor, isfinite, radians, sin
import re


_DAY = 86_400
_HOUR = 3_600
_RADIUS = 300.0
_EARTH = 6_371_008.8
_CHORD_SQUARED = (2 * _EARTH * sin(_RADIUS / (2 * _EARTH))) ** 2
_DIGITS = re.compile(r"\d+")


def _digest(value):
    return blake2b(value.encode("utf-8"), digest_size=16).digest()


def _point(row):
    lon, lat = row.get("longitude"), row.get("latitude")
    if (lon is None or lat is None or not isfinite(lon) or not isfinite(lat)
            or abs(lon) > 180 or abs(lat) > 90):
        return None
    lon, lat = radians(lon), radians(lat)
    r = _EARTH * cos(lat)
    return r * cos(lon), r * sin(lon), _EARTH * sin(lat)


def _cell(point):
    return tuple(floor(v / _RADIUS) for v in point)


def _grams(text):
    # Short messages have a single token, not two identical empty trigram sets.
    if len(text) < 3:
        return {text} if text else set()
    return {text[i:i + 3] for i in range(len(text) - 2)}


@dataclass(slots=True, eq=False)
class _Event:
    ts: int
    uid: bytes
    exact: bytes
    template: bytes
    point: tuple | None
    excerpt: str

    @classmethod
    def of(cls, row):
        text = row["text"]
        return cls(row["timestamp"], _digest(row["userid"]), _digest(text),
                   _digest(_DIGITS.sub("#", text)), _point(row), text[:512])


class Context:
    """Bound memory by recent events and bound CPU by events read per key.

    Counts are lower bounds when an associated cap flag is set. Global overflow
    can affect every branch. A missing user history means unseen in the retained
    24 hours, not necessarily a new account.
    """

    def __init__(self, *, max_events=50_000, per_key_limit=256):
        if max_events < 1 or per_key_limit < 1:
            raise ValueError("History limits must be positive")
        self._max_events = max_events
        self._limit = per_key_limit
        self._history = deque()
        self._users = {}
        self._templates = {}
        self._grid = {}
        self._last_dropped = None

    def _keys(self, e):
        yield self._users, e.uid
        yield self._templates, e.template
        if e.point is not None:
            yield self._grid, _cell(e.point)

    def _check_time(self, ts):
        if self._history and ts < self._history[-1].ts:
            raise ValueError("Context requires chronologically ordered reports")

    def add(self, row):
        event = _Event.of(row)
        self._check_time(event.ts)
        cutoff = event.ts - _DAY
        while self._history and (
            self._history[0].ts < cutoff or len(self._history) >= self._max_events
        ):
            old = self._history.popleft()
            if old.ts >= cutoff:
                self._last_dropped = old.ts
            for index, key in self._keys(old):
                bucket = index[key]
                bucket.popleft()
                if not bucket:
                    del index[key]
        self._history.append(event)
        for index, key in self._keys(event):
            if key not in index:
                index[key] = deque()
            index[key].append(event)

    def _recent(self, bucket, ts, window):
        records = []
        for e in reversed(bucket):
            if e.ts >= ts:
                continue
            if e.ts < ts - window:
                break
            if len(records) == self._limit:
                return records, True
            records.append(e)
        return records, False

    def _nearby(self, point, ts):
        if point is None:
            return [], False
        # A spherical arc <= 300 m has a chord <= 300 m in each Cartesian
        # dimension. Checking 27 neighbouring cells also works at +/-180°.
        a, b, c = _cell(point)
        x, y, z = point
        nearby = []
        capped = False
        for i, j, k in product((-1, 0, 1), repeat=3):
            bucket = self._grid.get((a + i, b + j, c + k), ())
            records, cut = self._recent(bucket, ts, _HOUR)
            capped |= cut
            for e in records:
                ex, ey, ez = e.point
                if (x-ex)**2 + (y-ey)**2 + (z-ez)**2 <= _CHORD_SQUARED:
                    nearby.append(e)
        nearby.sort(key=lambda e: e.ts, reverse=True)
        return nearby, capped

    def features(self, row) -> dict[str, float]:
        cur = _Event.of(row)
        ts = cur.ts
        self._check_time(ts)
        past, user_cut = self._recent(self._users.get(cur.uid, ()), ts, _DAY)
        same, template_cut = self._recent(
            self._templates.get(cur.template, ()), ts, _DAY)
        near, near_cut = self._nearby(cur.point, ts)
        # Limit the expensive comparison to 20 recent candidates. Hash matches
        # use the full text. Jaccard compares only the first 512 characters.
        grams = _grams(cur.excerpt)
        best = 0.0
        for e in dict.fromkeys(past[:6] + same[:6] + near[:8]):
            other = _grams(e.excerpt)
            common = len(grams & other)
            best = max(best, common / max(1, len(grams) + len(other) - common))
            if best == 1.0:
                break
        result = {
            "history_capped": self._last_dropped is not None and self._last_dropped >= ts - _DAY,
            "user_capped": user_cut,
            "user_no_history_24h": not past,
            "user_count_1m": sum(ts - e.ts <= 60 for e in past),
            "user_count_10m": sum(ts - e.ts <= 600 for e in past),
            "user_count_1h": sum(ts - e.ts <= _HOUR for e in past),
            "user_count_24h": len(past),
            "user_gap_seconds": ts - past[0].ts if past else -1,
            "user_duplicate_ratio": 1 - len({e.exact for e in past}) / len(past) if past else 0,
            "user_exact_count_24h": sum(e.exact == cur.exact for e in past),
            "gps_missing": cur.point is None,
            "nearby_capped": near_cut,
            "nearby_count_1h": len(near),
            "nearby_users_1h": len({e.uid for e in near}),
            "nearby_same_template_1h": sum(e.template == cur.template for e in near),
            "template_capped": template_cut,
            "template_count_24h": len(same),
            "template_users_24h": len({e.uid for e in same}),
            "template_count_1h": sum(ts - e.ts <= _HOUR for e in same),
            "exact_count_24h": sum(e.exact == cur.exact for e in same),
            "max_trigram_jaccard": best,
        }
        return {key: float(value) for key, value in result.items()}
