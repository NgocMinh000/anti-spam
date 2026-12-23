"""Past-only behaviour of senders, places and texts for one arrival-ordered stream.

Reports arrive in order of (timestamp, seq). observe() reads statistics from the
reports already seen, then stores the new one. Earlier reports in the same
second are visible, so a 1 second window can count a burst. A window of w
seconds holds earlier reports with t - w <= ts <= t; the current report is never
counted. Retention is 24 hours and memory is bounded. Counts are lower bounds
when history_limited is set.

Two kinds of flags are kept per report. text_flag comes from the text model
alone and is known when the report is observed, so it can feed the spam model
without a feedback loop. suspected is the final decision; the caller sets it
after scoring and it is only read for the sender profile and alerts.
"""
from collections import deque
from dataclasses import dataclass
from hashlib import blake2b
from itertools import product
from math import cos, floor, isfinite, radians, sin
import re
import unicodedata

import numpy as np

DAY = 86_400
HOUR = 3_600
WINDOWS = (("1s", 1), ("1m", 60), ("1h", HOUR), ("24h", DAY))
_RADIUS = 300.0
_EARTH = 6_371_008.8
_CHORD_SQUARED = (2 * _EARTH * sin(_RADIUS / (2 * _EARTH))) ** 2
_DIGITS = re.compile(r"\d+")
# B3 (docs 13 § 2.4): cosine at or above this marks a paraphrase of an earlier report.
PARAPHRASE_COS = 0.92
SEM_FEATURES = ("sem_max_cos_user_24h", "sem_max_cos_near_1h", "sem_para_n_24h", "sem_para_users_24h")
_NONWORD = re.compile(r"[\W_]+")


def _digest(value):
    return blake2b(value.encode("utf-8"), digest_size=16).digest()


def template_key(text):
    """Accent-free, digit-free skeleton so that small edits still match."""
    s = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(_NONWORD.sub(" ", _DIGITS.sub("#", s)).split())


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
    if len(text) < 3:
        return {text} if text else set()
    return {text[i:i + 3] for i in range(len(text) - 2)}


@dataclass(slots=True, eq=False)
class Event:
    seq: int
    ts: int
    uid: bytes
    exact: bytes
    template: bytes
    point: tuple | None
    excerpt: str
    text_flag: bool
    suspected: bool | None = None
    sem: object = None


class BehaviorStore:
    """In-process store. The same code serves training, replay and inference."""

    def __init__(self, *, max_events=200_000, per_key_limit=512, semantic=False):
        if max_events < 1 or per_key_limit < 1:
            raise ValueError("Giới hạn lịch sử phải dương.")
        self._max = max_events
        self._limit = per_key_limit
        self.semantic = semantic
        self._history = deque()
        self._users, self._templates, self._grid = {}, {}, {}
        self._last_dropped = None
        self.seq = 0
        self.last_ts = None

    def _keys(self, e):
        yield self._users, e.uid
        yield self._templates, e.template
        if e.point is not None:
            yield self._grid, _cell(e.point)

    def _evict(self, ts):
        cutoff = ts - DAY
        while self._history and (self._history[0].ts < cutoff or len(self._history) >= self._max):
            old = self._history.popleft()
            if old.ts >= cutoff:
                self._last_dropped = old.ts
            for index, key in self._keys(old):
                bucket = index[key]
                bucket.popleft()
                if not bucket:
                    del index[key]

    def _recent(self, bucket, ts, window):
        """Newest first, at most per_key_limit records with ts >= ts - window."""
        out = []
        for e in reversed(bucket):
            if e.ts < ts - window:
                break
            if len(out) == self._limit:
                return out, True
            out.append(e)
        return out, False

    def _nearby(self, point, ts):
        if point is None:
            return [], False
        # A spherical arc <= 300 m has a chord <= 300 m in each Cartesian axis.
        a, b, c = _cell(point)
        x, y, z = point
        found, capped = [], False
        for i, j, k in product((-1, 0, 1), repeat=3):
            records, cut = self._recent(self._grid.get((a + i, b + j, c + k), ()), ts, HOUR)
            capped |= cut
            found += [e for e in records
                      if (x - e.point[0]) ** 2 + (y - e.point[1]) ** 2 + (z - e.point[2]) ** 2 <= _CHORD_SQUARED]
        found.sort(key=lambda e: e.seq, reverse=True)
        return found, capped

    def observe(self, row, text_flag=False, sem=None):
        """Return (features, event, sender's earlier events in 24 h, newest first).

        sem is the report's int8 semantic vector (B3); used only by a semantic store."""
        ts = row["timestamp"]
        if self.last_ts is not None and ts < self.last_ts:
            raise ValueError("Tin phải đến theo thứ tự thời gian.")
        text = row["text"]
        cur = Event(self.seq, ts, _digest(row["userid"]), _digest(text), _digest(template_key(text)),
                    _point(row), text[:512], bool(text_flag),
                    sem=np.asarray(sem, dtype=np.int8) if self.semantic and sem is not None else None)
        self._evict(ts)
        past, user_cut = self._recent(self._users.get(cur.uid, ()), ts, DAY)
        same, template_cut = self._recent(self._templates.get(cur.template, ()), ts, DAY)
        near, near_cut = self._nearby(cur.point, ts)
        grams = _grams(cur.excerpt)
        best = 0.0
        for e in dict.fromkeys(past[:6] + same[:6] + near[:8]):
            other = _grams(e.excerpt)
            common = len(grams & other)
            best = max(best, common / max(1, len(grams) + len(other) - common))
            if best == 1.0:
                break
        exact = [e for e in same if e.exact == cur.exact]

        def within(events, w):
            return sum(ts - e.ts <= w for e in events)

        f = {
            "user_no_history_24h": not past,
            "user_n_1s": within(past, 1),
            "user_n_1m": within(past, 60),
            "user_n_1h": within(past, HOUR),
            "user_n_24h": len(past),
            "user_text_flag_1h": sum(e.text_flag for e in past if ts - e.ts <= HOUR),
            "user_text_flag_24h": sum(e.text_flag for e in past),
            "user_gap_seconds": ts - past[0].ts if past else -1,
            "user_exact_24h": sum(e.exact == cur.exact for e in past),
            "user_dup_ratio_24h": 1 - len({e.exact for e in past}) / len(past) if past else 0,
            "exact_n_1h": within(exact, HOUR),
            "exact_n_24h": len(exact),
            "exact_users_24h": len({e.uid for e in exact}),
            "template_n_1m": within(same, 60),
            "template_n_1h": within(same, HOUR),
            "template_n_24h": len(same),
            "template_users_24h": len({e.uid for e in same}),
            "template_text_flag_24h": sum(e.text_flag for e in same),
            "gps_missing": cur.point is None,
            "near_n_1h": len(near),
            "near_users_1h": len({e.uid for e in near}),
            "near_same_template_1h": sum(e.template == cur.template for e in near),
            "near_text_flag_1h": sum(e.text_flag for e in near),
            "max_trigram_jaccard": best,
            "history_limited": (user_cut or template_cut or near_cut
                                or (self._last_dropped is not None and self._last_dropped >= ts - DAY)),
        }
        if self.semantic:
            f |= _semantic(cur, past, near, same)
        self._history.append(cur)
        for index, key in self._keys(cur):
            index.setdefault(key, deque()).append(cur)
        self.seq += 1
        self.last_ts = ts
        return {k: float(v) for k, v in f.items()}, cur, past


def _cos(a, b):
    """Cosine of two L2-normalised vectors stored as int8 (scale 127)."""
    return float(a.astype(np.int32) @ b.astype(np.int32)) / (127 * 127)


def _semantic(cur, past, near, same):
    """Paraphrase features against the same candidates as max_trigram_jaccard. Counts are
    lower bounds: at most 6 + 8 + 6 earlier reports are compared."""
    out = dict.fromkeys(SEM_FEATURES, 0.0)
    out["sem_max_cos_user_24h"] = out["sem_max_cos_near_1h"] = -1.0
    if cur.sem is None:
        return out
    user = [_cos(cur.sem, e.sem) for e in past[:6] if e.sem is not None]
    nearby = [_cos(cur.sem, e.sem) for e in near[:8] if e.sem is not None]
    para = [e for e in dict.fromkeys(past[:6] + near[:8] + same[:6])
            if e.sem is not None and _cos(cur.sem, e.sem) >= PARAPHRASE_COS]
    out["sem_max_cos_user_24h"] = max(user, default=-1.0)
    out["sem_max_cos_near_1h"] = max(nearby, default=-1.0)
    out["sem_para_n_24h"] = float(len(para))
    out["sem_para_users_24h"] = float(len({e.uid for e in para}))
    return out


def sender_profile(past, ts):
    """Counts of the sender's earlier reports per window, and of those finally flagged."""
    out = {}
    for name, w in WINDOWS:
        events = [e for e in past if ts - e.ts <= w]
        out[name] = {"total": len(events), "suspected_spam": sum(bool(e.suspected) for e in events)}
    return out
