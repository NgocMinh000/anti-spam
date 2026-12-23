"""Rebuild the holdout CSV with timestamps and GPS that follow the training set.

Deterministic: random.Random(20261216), rows processed in file order.
Reads the input and the training set read-only; writes only the output CSV.
"""
import csv
import datetime
import math
import random
import statistics
import collections

ROOT = "/home/thienvt2/anti-spam"
IN_PATH = ROOT + "/v9/holdout/sonnet_1000_flood5.csv"
TRAIN_PATH = ROOT + "/data/v2/inputs.csv"
OUT_PATH = ROOT + "/v9/holdout/sonnet_1000_v2meta.csv"

SEED = 20261216
VN = datetime.timezone(datetime.timedelta(hours=7))
HEADER = ["text", "timestamp", "longitude", "latitude", "userid",
          "is_spam", "category", "categories_extra", "spam_type"]
KEEP = ["text", "userid", "is_spam", "category", "categories_extra", "spam_type"]
EARTH_R = 6371.0


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [dict(zip(header, r)) for r in reader]
    return header, rows


def main():
    header, rows = read_rows(IN_PATH)
    assert header == HEADER, header
    assert len(rows) == 1000, len(rows)

    # Training max timestamp (ISO strings with +07:00).
    _, train = read_rows(TRAIN_PATH)
    train_max = max(datetime.datetime.fromisoformat(r["timestamp"]) for r in train)
    train_max_ts = int(train_max.timestamp())

    # Day offset k: earliest new timestamp lands on 2026-07-01 00:00 UTC+7 or later
    # within that same day.
    target = int(datetime.datetime(2026, 7, 1, tzinfo=VN).timestamp())
    old_min = min(int(r["timestamp"]) for r in rows)
    k = -((old_min - target) // 86400)  # ceiling of (target - old_min) / 86400
    assert k > 0
    offset = k * 86400
    assert old_min + offset >= target
    assert old_min + offset - target < 86400

    has_gps = lambda r: r["longitude"] != "" and r["latitude"] != ""
    gps_by_user = collections.defaultdict(list)
    all_gps = []
    for r in rows:
        if has_gps(r):
            gps_by_user[r["userid"]].append(r)
            all_gps.append(r)

    rng = random.Random(SEED)
    out_rows = []
    filled_a = filled_b = 0
    anchor_by_user = {}
    for r in rows:
        new_ts = int(r["timestamp"]) + offset
        if has_gps(r):
            lon, lat = r["longitude"], r["latitude"]
        else:
            user_pts = gps_by_user.get(r["userid"], [])
            if user_pts:
                mlat = statistics.median(float(p["latitude"]) for p in user_pts)
                mlon = statistics.median(float(p["longitude"]) for p in user_pts)
                sigma = 20.0
                filled_a += 1
            else:
                # One random GPS anchor per user without any GPS, so that the
                # user's points stay mutually consistent (a fresh anchor per row
                # made the same user jump ~7 km within minutes).
                if r["userid"] not in anchor_by_user:
                    anchor_by_user[r["userid"]] = rng.choice(all_gps)
                anchor = anchor_by_user[r["userid"]]
                mlat = float(anchor["latitude"])
                mlon = float(anchor["longitude"])
                sigma = 25.0
                filled_b += 1
            dlat = rng.gauss(0, sigma) / 111000
            dlon = rng.gauss(0, sigma) / (111000 * math.cos(math.radians(mlat)))
            lat = str(round(mlat + dlat, 6))
            lon = str(round(mlon + dlon, 6))
        out = {"text": r["text"], "timestamp": str(new_ts), "longitude": lon,
               "latitude": lat}
        for c in KEEP[1:]:
            out[c] = r[c]
        out_rows.append(out)

    with open(OUT_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(HEADER)
        for o in out_rows:
            w.writerow([o[c] for c in HEADER])

    # ---------------- validation (re-read the written file) ----------------
    with open(OUT_PATH, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        out_header = next(reader)
        new = [dict(zip(out_header, x)) for x in reader]
    assert out_header == HEADER
    assert len(new) == 1000, len(new)

    for o, n in zip(rows, new):
        for c in KEEP:
            assert o[c] == n[c], (c, o[c], n[c])

    new_ts = [int(n["timestamp"]) for n in new]
    assert min(new_ts) > train_max_ts
    first_day = datetime.datetime.fromtimestamp(min(new_ts), VN).date()
    assert first_day == datetime.date(2026, 7, 1), first_day

    for o, n in zip(rows, new):
        old_t = int(o["timestamp"])
        nt = int(n["timestamp"])
        assert nt - old_t == offset
        assert datetime.datetime.fromtimestamp(old_t, VN).hour == \
            datetime.datetime.fromtimestamp(nt, VN).hour

    for n in new:
        assert n["longitude"] != "" and n["latitude"] != ""
        lon, lat = float(n["longitude"]), float(n["latitude"])
        assert 105.70 <= lon <= 105.95, lon
        assert 20.90 <= lat <= 21.15, lat

    by_user = collections.defaultdict(list)
    for n in new:
        by_user[n["userid"]].append(n)
    speed_viol = 0
    for uid, pts in by_user.items():
        pts.sort(key=lambda x: int(x["timestamp"]))
        for a, b in zip(pts, pts[1:]):
            dt = max(1, int(b["timestamp"]) - int(a["timestamp"]))
            d = haversine_km(float(a["latitude"]), float(a["longitude"]),
                             float(b["latitude"]), float(b["longitude"]))
            if d > 2 and d / dt * 3600 > 120:
                speed_viol += 1
    assert speed_viol == 0, speed_viol

    # FLOOD: each FLOOD user has >=5 FLOOD rows within some 30-minute window.
    flood_users = set()
    flood_rows = 0
    for uid, pts in by_user.items():
        fl = sorted(int(x["timestamp"]) for x in pts if x["spam_type"] == "FLOOD")
        if not fl:
            continue
        flood_users.add(uid)
        flood_rows += len(fl)
        assert any(
            sum(1 for t in fl if s <= t <= s + 1800) >= 5 for s in fl
        ), uid
    assert flood_rows == sum(1 for r in rows if r["spam_type"] == "FLOOD")

    old_dates = (datetime.datetime.fromtimestamp(min(int(r["timestamp"]) for r in rows), VN),
                 datetime.datetime.fromtimestamp(max(int(r["timestamp"]) for r in rows), VN))
    new_dates = (datetime.datetime.fromtimestamp(min(new_ts), VN),
                 datetime.datetime.fromtimestamp(max(new_ts), VN))

    print("rows:", len(new))
    print("header: identical")
    print("kept columns identical: OK")
    print("training max:", train_max)
    print("day offset k:", k, "(", offset, "s )")
    print("old range (UTC+7):", old_dates[0], "->", old_dates[1])
    print("new range (UTC+7):", new_dates[0], "->", new_dates[1])
    print("hour of day preserved: OK")
    print("GPS filled by rule a:", filled_a)
    print("GPS filled by rule b:", filled_b)
    print("rows with missing GPS:", sum(1 for n in new if n["longitude"] == "" or n["latitude"] == ""))
    print("speed violations (>2km and >120km/h):", speed_viol)
    print("FLOOD rows:", flood_rows, "FLOOD users:", len(flood_users))
    print("ALL VALIDATION PASSED")


if __name__ == "__main__":
    main()
