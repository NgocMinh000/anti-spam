"""Build holdout v3: time packed right after training, senders mapped to training users.

Deterministic. Stdlib only. random.Random(20261217). Reads the v2 holdout and the
training set read-only; writes three new files (output CSV, mapping table, and
nothing else).
"""
import csv
import datetime
import math
import random
import statistics
import collections

ROOT = "/home/thienvt2/anti-spam"
SRC = ROOT + "/v9/holdout/sonnet_1000_v2meta.csv"
TRAIN_IN = ROOT + "/data/v2/inputs.csv"
TRAIN_LAB = ROOT + "/data/v2/labels.csv"
OUT = ROOT + "/v9/holdout/sonnet_1000_v3meta.csv"
USERS_OUT = ROOT + "/v9/holdout/sonnet_1000_v3meta_users.csv"

SEED = 20261217
VN = datetime.timezone(datetime.timedelta(hours=7))
HEADER = ["text", "timestamp", "longitude", "latitude", "userid",
          "is_spam", "category", "categories_extra", "spam_type"]
EARTH_R = 6371.0
DAY = 86400
SESSION_GAP = 6 * 3600
D0 = int(datetime.datetime(2026, 6, 30, tzinfo=VN).timestamp())
JUL1 = datetime.date(2026, 7, 1)
JUL3_END = int(datetime.datetime(2026, 7, 4, tzinfo=VN).timestamp())
HANOI_LAT = 20.5


def hav(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def too_fast(lat1, lon1, t1, lat2, lon2, t2):
    d = hav(lat1, lon1, lat2, lon2)
    dt = max(1, t2 - t1)
    return d > 2 and d / dt * 3600 > 120


def iso_ts(s):
    return int(datetime.datetime.fromisoformat(s).timestamp())


def iso_vn(ts):
    return datetime.datetime.fromtimestamp(ts, VN).isoformat()


def read_dicts(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- inputs
src = read_dicts(SRC)
assert len(src) == 1000, len(src)
orig = [int(r["timestamp"]) for r in src]
assert min(orig) >= int(datetime.datetime(2026, 7, 1, tzinfo=VN).timestamp())

tr = read_dicts(TRAIN_IN)
lab = read_dicts(TRAIN_LAB)
assert len(tr) == len(lab) == 120000, (len(tr), len(lab))
train_ts = [iso_ts(r["timestamp"]) for r in tr]
T_END = max(train_ts)
T_END_ISO = iso_vn(T_END)

# Per training user: last ts, label counts, Hanoi GPS points.
tu = collections.defaultdict(lambda: {"last": None, "n": 0, "spam": 0,
                                      "gps": [], "rows_gps": []})
for r, l, t in zip(tr, lab, train_ts):
    u = tu[r["userid"]]
    u["last"] = t if u["last"] is None else max(u["last"], t)
    u["n"] += 1
    u["spam"] += int(l["is_spam"])
    if r["longitude"] != "" and r["latitude"] != "":
        lat, lon = float(r["latitude"]), float(r["longitude"])
        u["rows_gps"].append((t, lat, lon))
        if lat > HANOI_LAT:
            u["gps"].append((lat, lon))
train_hanoi = {}
for uid, u in tu.items():
    if u["gps"]:
        train_hanoi[uid] = {
            "lat": statistics.median(p[0] for p in u["gps"]),
            "lon": statistics.median(p[1] for p in u["gps"]),
            "last": u["last"], "n": u["n"], "spam": u["spam"],
        }
train_user_ids = set(tu.keys())
for uid in train_hanoi:
    tu[uid]["rows_gps"].sort()


def pack(div):
    """Step 1: dense packing with session-preserving timing.

    Returns new timestamps per source row, session-first flags, session ids,
    and the number of +1 second bumps used to break duplicates.
    """
    by_user = collections.defaultdict(list)
    for i, r in enumerate(src):
        by_user[r["userid"]].append(i)
    new = [None] * len(src)
    first_flag = [False] * len(src)
    sess_id = [None] * len(src)
    bumps = 0
    for uid, idxs in by_user.items():
        idxs.sort(key=lambda i: (orig[i], i))
        sid = -1
        for j, i in enumerate(idxs):
            if j == 0 or orig[i] - orig[idxs[j - 1]] >= SESSION_GAP:
                sid += 1
                loc = datetime.datetime.fromtimestamp(orig[i], VN)
                d = (loc.date() - JUL1).days
                assert 0 <= d <= 13, d
                sod = loc.hour * 3600 + loc.minute * 60 + loc.second
                base = D0 + (d // div.get(uid, 4)) * DAY + sod
                first_new, first_orig = base, orig[i]
                first_flag[i] = True
            new[i] = first_new + (orig[i] - first_orig)
            sess_id[i] = (uid, sid)
    # Unique (userid, timestamp): +1 second until unique, in (new ts, row) order.
    for uid, idxs in by_user.items():
        used = set()
        for i in sorted(idxs, key=lambda i: (new[i], i)):
            while new[i] in used:
                new[i] += 1
                bumps += 1
            used.add(new[i])
    return new, first_flag, sess_id, bumps


def ho_stats(new):
    rows_by = collections.defaultdict(list)
    for i, r in enumerate(src):
        rows_by[r["userid"]].append(i)
    st = {}
    for uid, idxs in rows_by.items():
        st[uid] = {
            "idxs": idxs,
            "lat": statistics.median(float(src[i]["latitude"]) for i in idxs),
            "lon": statistics.median(float(src[i]["longitude"]) for i in idxs),
            "first_new": min(new[i] for i in idxs),
            "spam_user": any(int(src[i]["is_spam"]) == 1 for i in idxs),
        }
    return st


def boundary_ok(tuid, first_row_lat, first_row_lon, first_new):
    pts = tu[tuid]["rows_gps"]
    if not pts:
        return False
    t, lat, lon = pts[-1]
    return not too_fast(lat, lon, t, first_row_lat, first_row_lon, first_new)


def map_users(new):
    st = ho_stats(new)
    order = sorted(st, key=lambda u: (st[u]["first_new"], u))
    used = set()
    mapping = {}
    info = {}
    for u in order:
        s = st[u]
        cands = []
        for tuid, t in train_hanoi.items():
            if tuid in used:
                continue
            if t["last"] < T_END - 7 * DAY:
                continue
            if s["spam_user"] and t["spam"] < 1:
                continue
            if (not s["spam_user"]) and t["spam"] != 0:
                continue
            dist = hav(s["lat"], s["lon"], t["lat"], t["lon"])
            if dist > 3.0:
                continue
            cands.append((dist, tuid))
        pref = [c for c in cands if train_hanoi[c[1]]["last"] >= T_END - DAY]
        pool = pref if pref else cands
        pool.sort()
        # First holdout row of this user, by new timestamp.
        first_i = min(st[u]["idxs"], key=lambda i: (new[i], i))
        f_lat = float(src[first_i]["latitude"])
        f_lon = float(src[first_i]["longitude"])
        chosen = None
        for dist, tuid in pool:
            if boundary_ok(tuid, f_lat, f_lon, new[first_i]):
                chosen = (dist, tuid)
                break
        if chosen:
            used.add(chosen[1])
            mapping[u] = chosen[1]
            info[u] = chosen
        else:
            info[u] = None
    return st, mapping, info


def build(div):
    new, first_flag, sess_id, bumps = pack(div)
    st, mapping, info = map_users(new)
    out_user = [mapping.get(r["userid"], r["userid"]) for r in src]
    order = sorted(range(len(src)), key=lambda i: (new[i], i))
    return dict(new=new, first_flag=first_flag, sess_id=sess_id, bumps=bumps,
                st=st, mapping=mapping, info=info, out_user=out_user, order=order)


def flood_failures(b):
    """Return holdout userids (source ids) that fail the FLOOD / no-flood rule."""
    by_out = collections.defaultdict(list)
    for i in range(len(src)):
        by_out[b["out_user"][i]].append(i)
    bad = set()
    for ou, idxs in by_out.items():
        ts_all = sorted(b["new"][i] for i in idxs)
        fl = sorted(b["new"][i] for i in idxs if src[i]["spam_type"] == "FLOOD")
        all_legit = all(int(src[i]["is_spam"]) == 0 for i in idxs)
        ok = True
        if fl:
            ok = any(sum(1 for t in fl if s <= t <= s + 1800) >= 5 for s in fl)
        if ok and all_legit:
            ok = not any(sum(1 for t in ts_all if s <= t <= s + 1800) >= 5 for s in ts_all)
        if not ok:
            # map back to the source holdout userid
            for i in idxs:
                bad.add(src[i]["userid"])
    return bad


def main():
    div = {}
    for attempt in range(6):
        b = build(div)
        bad = flood_failures(b)
        if not bad:
            break
        print("FLOOD/legit window check failed for holdout users:", sorted(bad),
              "-> packing d//2 and rerun")
        for u in bad:
            div[u] = 2
    else:
        raise AssertionError("flood check still failing")

    new, first_flag, sess_id = b["new"], b["first_flag"], b["sess_id"]
    st, mapping, info, out_user = b["st"], b["mapping"], b["info"], b["out_user"]

    # ---------------- validation (in memory, by original row index) ----------
    assert len(src) == 1000
    assert min(new) > T_END, (min(new), T_END)
    assert min(new) >= D0
    assert max(new) < JUL3_END + 6 * DAY  # guard, spill reported below
    spill = sum(1 for t in new if t >= JUL3_END)
    for i in range(len(src)):
        assert int(src[i]["is_spam"]) in (0, 1)
    for i in range(len(src)):
        if first_flag[i]:
            assert iso_vn(new[i])[11:19] == datetime.datetime.fromtimestamp(orig[i], VN).strftime("%H:%M:%S")
    # Gaps within each session equal original gaps.
    sess_rows = collections.defaultdict(list)
    for i in range(len(src)):
        sess_rows[sess_id[i]].append(i)
    for sid, idxs in sess_rows.items():
        idxs.sort(key=lambda i: orig[i])
        for a, c in zip(idxs, idxs[1:]):
            assert new[c] - new[a] == orig[c] - orig[a], (sid, a, c)
    # No duplicate (userid, timestamp).
    keys = set()
    for i in range(len(src)):
        k = (out_user[i], new[i])
        assert k not in keys, k
        keys.add(k)

    # Build output rows; they are sorted by new ts, ties by original row order.
    out_rows = []
    for i in b["order"]:
        r = src[i]
        if r["userid"] in mapping:
            pass
        if r["longitude"] == "" or r["latitude"] == "":
            raise AssertionError("missing GPS in v2 source")
        out_rows.append({
            "text": r["text"],
            "timestamp": str(new[i]),
            "longitude": r["longitude"],
            "latitude": r["latitude"],
            "userid": out_user[i],
            "is_spam": r["is_spam"],
            "category": r["category"],
            "categories_extra": r["categories_extra"],
            "spam_type": r["spam_type"],
            "_i": i,
        })
    for o in out_rows:
        i = o["_i"]
        assert o["text"] == src[i]["text"]
        assert o["longitude"] == src[i]["longitude"] and o["latitude"] == src[i]["latitude"]
        for c in ("is_spam", "category", "categories_extra", "spam_type"):
            assert o[c] == src[i][c]
    assert len(out_rows) == 1000
    assert min(int(o["timestamp"]) for o in out_rows) > T_END

    # Re-read the written file and check it against the source multiset.
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(HEADER)
        for o in out_rows:
            w.writerow([o[c] for c in HEADER])
    with open(OUT, encoding="utf-8", newline="") as f:
        rd = csv.reader(f)
        assert next(rd) == HEADER
        written = list(rd)
    assert len(written) == 1000
    key_src = collections.Counter(
        (r["text"], r["longitude"], r["latitude"], r["is_spam"], r["category"],
         r["categories_extra"], r["spam_type"]) for r in src)
    key_out = collections.Counter(
        (w_[0], w_[2], w_[3], w_[5], w_[6], w_[7], w_[8]) for w_ in written)
    assert key_src == key_out

    # Holdout gaps and movement inside holdout by final userid.
    by_out = collections.defaultdict(list)
    for o in out_rows:
        by_out[o["userid"]].append(o)
    pair_b = 0
    for ou, rs in by_out.items():
        rs.sort(key=lambda o: int(o["timestamp"]))
        for a, c in zip(rs, rs[1:]):
            if too_fast(float(a["latitude"]), float(a["longitude"]), int(a["timestamp"]),
                        float(c["latitude"]), float(c["longitude"]), int(c["timestamp"])):
                pair_b += 1
    assert pair_b == 0, pair_b

    # Boundary pairs (a): last training GPS row -> first holdout row, mapped users.
    pair_a = 0
    for ou, tuid in mapping.items():
        fi = min(st[ou]["idxs"], key=lambda i: (new[i], i))
        t, lat, lon = tu[tuid]["rows_gps"][-1]
        if too_fast(lat, lon, t, float(src[fi]["latitude"]), float(src[fi]["longitude"]), new[fi]):
            pair_a += 1
    assert pair_a == 0, pair_a

    # FLOOD rule (final check).
    flood_rows = sum(1 for o in out_rows if o["spam_type"] == "FLOOD")
    flood_users = {o["userid"] for o in out_rows if o["spam_type"] == "FLOOD"}
    assert not flood_failures(b)

    # ---------------- mapping table ----------------
    train_in_out = sum(1 for o in out_rows if o["userid"] in train_user_ids)
    with open(USERS_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["holdout_userid", "train_userid", "distance_km", "train_last_ts_iso",
                    "train_n_total", "train_n_spam", "holdout_rows",
                    "holdout_is_spam_user", "first_new_ts_iso"])
        for u in sorted(st, key=lambda u: (st[u]["first_new"], u)):
            s = st[u]
            if info.get(u):
                dist, tuid = info[u]
                t = train_hanoi[tuid]
                row = [u, tuid, round(dist, 3), iso_vn(t["last"]), t["n"], t["spam"],
                       len(s["idxs"]), s["spam_user"], iso_vn(s["first_new"])]
            else:
                row = [u, "", "", "", "", "", len(s["idxs"]), s["spam_user"],
                       iso_vn(s["first_new"])]
            w.writerow(row)

    mapped = [u for u in st if info.get(u)]
    mapped_rows = sum(len(st[u]["idxs"]) for u in mapped)
    within24 = [u for u in mapped
                if tu[mapping[u]]["rows_gps"] and
                train_hanoi[mapping[u]]["last"] >= st[u]["first_new"] - DAY]
    within24_rows = sum(len(st[u]["idxs"]) for u in within24)
    mapped_spam = sum(1 for u in mapped if st[u]["spam_user"])
    mapped_legit = len(mapped) - mapped_spam

    days = collections.Counter(
        datetime.datetime.fromtimestamp(int(o["timestamp"]), VN).date().isoformat()
        for o in out_rows)

    old_min = datetime.datetime.fromtimestamp(min(orig), VN)
    old_max = datetime.datetime.fromtimestamp(max(orig), VN)
    new_min = datetime.datetime.fromtimestamp(min(new), VN)
    new_max = datetime.datetime.fromtimestamp(max(new), VN)

    print("rows:", len(out_rows))
    print("training T_END:", T_END_ISO)
    print("packing divisor overrides (d//2) for holdout users:", sorted(div))
    print("session count:", len(sess_rows), "duplicate bumps:", b["bumps"])
    print("old range (UTC+7):", old_min, "->", old_max)
    print("new range (UTC+7):", new_min, "->", new_max)
    print("rows spilling into 2026-07-04 or later:", spill)
    print("text/lon/lat/label columns unchanged per row: OK")
    print("min new ts > T_END: OK")
    print("session-first hour of day unchanged: OK")
    print("session internal gaps identical: OK")
    print("no duplicate (userid, timestamp): OK")
    print("FLOOD rule and no-flood legit window rule: OK",
          "FLOOD rows:", flood_rows, "FLOOD users:", len(flood_users))
    print("movement pairs (a) boundary train->holdout over 2km and 120km/h:", pair_a)
    print("movement pairs (b) within holdout over 2km and 120km/h:", pair_b)
    print("mapped holdout users:", len(mapped), "of", len(st))
    print("share of holdout rows whose userid exists in training:",
          round(train_in_out / len(out_rows), 4), "({} rows)".format(train_in_out))
    print("mapped users with training report in 24h before first holdout report:",
          len(within24), "users,", within24_rows, "holdout rows")
    print("mapped spam users:", mapped_spam, " mapped legit users:", mapped_legit,
          " (mapped holdout rows:", mapped_rows, ")")
    print("rows per new day (UTC+7):")
    for d_ in sorted(days):
        print("  ", d_, days[d_])
    print("ALL VALIDATION PASSED")


if __name__ == "__main__":
    main()
