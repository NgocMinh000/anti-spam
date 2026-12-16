#!/usr/bin/env python3
"""
V2 quota-driven planner for 120,000 records strictly meeting 09-sua-v1-thanh-v2.md:
- A1: 5-message FLOOD threshold (>= 800 FLOOD eps: 35% 5-6, 35% 7-10, 30% 11-30;
      25% FL_MULTI_ID; >= 1,500 HN05 valid dup eps with >= 300 4-msg eps;
      >= 300 2-4 msg repeated ADV/NS eps)
- C: Tight surface quotas so depth-3 tree has AP <= 0.40, AUC <= 0.68
- D1: Multi-msg users with both spam & valid strictly in 5-10%
- D2: Neighbor groups within 300m & 1h, FL_VARIANT, FL_MULTI_ID, 2-4 msg valid dups
- B7: Persistent typing habit (style_diacritics, style_abbrev) per userid
- E1/E3: Relative paths, honest author='script-v2'
"""
import csv
import hashlib
import math
import random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from catalogs_v2 import (
    BASE_BEHAVIOURS,
    CATALOG_VERSION,
    EST_PREFIXES,
    EST_TYPES_73,
    REGIONS,
    STREETS,
)

SEED = 20260710
TOTAL_N = 120000
VALID_N = 96000   # 80.0%
SPAM_N = 24000    # 20.0%
TZ = timezone(timedelta(hours=7))
START_DT = datetime(2026, 1, 1, 0, 0, 0, tzinfo=TZ)
END_DT = datetime(2026, 6, 29, 23, 59, 59, tzinfo=TZ)

DATA_DIR = Path(__file__).resolve().parent.parent
PLAN_DIR = DATA_DIR / "plan"
PLAN_DIR.mkdir(parents=True, exist_ok=True)

REGION_WEIGHTS = [("HN", 30), ("HCM", 30), ("DN", 12), ("HP", 8), ("CT", 8), ("TINH", 12)]
HOUR_PROFILES = {
    "A": [0.5, 0.3, 0.2, 0.2, 0.3, 0.9, 2.1, 4.3, 6.4, 7.5, 7.5, 7.0, 5.3, 5.3, 6.4, 7.0, 7.0, 6.4, 5.9, 5.9, 5.3, 4.3, 2.7, 1.3],
    "B": [8.1, 5.8, 4.1, 2.3, 1.2, 0.7, 0.7, 0.9, 1.2, 1.4, 1.6, 1.7, 1.7, 1.7, 1.9, 2.1, 2.3, 2.9, 4.1, 5.8, 8.1, 11.6, 15.3, 12.8],
    "C": [2.5]*6 + [4.72]*18,
}
DIALECT_BY_REG = {
    "HN": [("BAC", 75), ("TRUNGTINH", 20), ("NAM", 3), ("TRUNG", 2)],
    "HCM": [("NAM", 75), ("TRUNGTINH", 15), ("BAC", 5), ("TRUNG", 5)],
    "DN": [("TRUNG", 60), ("TRUNGTINH", 25), ("BAC", 10), ("NAM", 5)],
    "HP": [("BAC", 75), ("TRUNGTINH", 25)],
    "CT": [("NAM", 80), ("TRUNGTINH", 20)],
    "TINH": [("TRUNGTINH", 40), ("BAC", 30), ("NAM", 15), ("TRUNG", 15)],
}
STYLE_REG_W = [("FORMAL", 12), ("NEUTRAL", 38), ("ANGRY", 22), ("CASUAL", 22), ("POLITE_YOUNG", 6)]
STYLE_DIAC_W = [("FULL", 60), ("NONE", 25), ("MIXED", 10), ("WRONG", 5)]
STYLE_CASE_W = [("NORMAL", 68), ("LOWER", 28), ("UPPER", 4)]

BEHAVIOURS_BY_CAT = {c: sorted([b for b in BASE_BEHAVIOURS if b.startswith(f"{c}.")]) for c in range(1, 10)}

def wchoice(rng, pairs):
    items, weights = zip(*pairs)
    return rng.choices(items, weights=weights, k=1)[0]

def make_uid(idx):
    return hashlib.sha256(f"v10v2:{SEED}:{idx}".encode()).hexdigest()[:20]

def sample_disk(rng, lat0, lon0, rkm, reg):
    for _ in range(30):
        r = rkm * math.sqrt(rng.random())
        theta = rng.uniform(0, 2 * math.pi)
        lat = lat0 + (r * math.cos(theta)) / 111.0
        lon = lon0 + (r * math.sin(theta)) / (111.0 * math.cos(math.radians(lat0)))
        if reg == "DN" and lon > 108.245:
            continue
        if not (8.50 <= lat <= 23.40 and 102.10 <= lon <= 109.50):
            continue
        return round(lat, 6), round(lon, 6)
    return round(lat0, 6), round(lon0, 6)

def gauss_pt(rng, lat, lon, meters):
    dlat = rng.gauss(0, meters) / 111000.0
    dlon = rng.gauss(0, meters) / (111000.0 * math.cos(math.radians(lat)))
    return round(lat + dlat, 6), round(lon + dlon, 6)

def pick_day_and_hour(rng, prof_w, is_cat37_valid=False):
    p = wchoice(rng, list(prof_w.items()))
    hr = rng.choices(range(24), weights=HOUR_PROFILES[p], k=1)[0]
    day = rng.randint(0, 179)
    if is_cat37_valid and p == "B" and rng.random() < 0.25:
        dt0 = START_DT + timedelta(days=day)
        while dt0.weekday() not in (4, 5):
            day = (day + 1) % 180
            dt0 = START_DT + timedelta(days=day)
    dt = START_DT + timedelta(days=day, hours=hr, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
    if dt > END_DT - timedelta(minutes=35):
        dt = END_DT - timedelta(minutes=rng.randint(35, 180))
    return dt

def main():
    rng = random.Random(SEED)

    # 1. regions.csv
    with (PLAN_DIR / "regions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["region", "city", "lat0", "lon0", "radius_km"])
        for reg, cities in REGIONS.items():
            for lat0, lon0, rkm, cname in cities:
                w.writerow([reg, cname, lat0, lon0, rkm])

    # 2. establishments.csv
    ests_by_reg_cat = {(r, c): [] for r in REGIONS for c in range(1, 10)}
    ests_by_reg = {r: [] for r in REGIONS}
    est_rows = []
    for i in range(1, 8001):
        eid = f"est{i:04d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        lat0, lon0, rkm, cname = rng.choice(REGIONS[reg])
        lat, lon = sample_disk(rng, lat0, lon0, rkm, reg)
        etype, cname_t, aliases, pcats = EST_TYPES_73[(i - 1) % len(EST_TYPES_73)]
        street = rng.choice(STREETS[reg])
        num = rng.randint(1, 380)
        name = f"{cname_t.capitalize()} {rng.choice(EST_PREFIXES)}"
        est = {
            "id": eid, "type": etype, "type_name": cname_t, "aliases": aliases,
            "cats": pcats, "reg": reg, "city": cname, "lat": lat, "lon": lon,
            "name": name, "street": street, "num": num,
        }
        ests_by_reg[reg].append(est)
        for c in pcats:
            ests_by_reg_cat[(reg, c)].append(est)
        est_rows.append([eid, etype, reg, cname, f"{lat:.6f}", f"{lon:.6f}", name, street, num])

    with (PLAN_DIR / "establishments.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["establishment_id", "establishment_type", "region", "city", "latitude", "longitude", "name", "street", "house_number"])
        w.writerows(est_rows)

    # 3. Users with persistent typing habit (B7) and separated valid/spam/mixed pools (D1: 5-10% mixed!)
    valid_users = {r: [] for r in REGIONS}
    power_valid = {r: [] for r in REGIONS}
    single_valid = {r: [] for r in REGIONS}
    mixed_users = {r: [] for r in REGIONS}   # ~1,800 users (~7.5% of multi-msg users)
    spam_users = {r: [] for r in REGIONS}    # pure spam multi-msg pool
    user_rows = []
    uid_counter = 0

    def create_user(reg):
        nonlocal uid_counter
        uid_counter += 1
        uid = make_uid(uid_counter)
        lat0, lon0, rkm, cname = rng.choice(REGIONS[reg])
        lat, lon = sample_disk(rng, lat0, lon0, rkm, reg)
        # B7: persistent typing habit per user, independent of label
        u_diac = wchoice(rng, STYLE_DIAC_W)
        u_abb = 1 if rng.random() < 0.30 else 0
        u = {"userid": uid, "reg": reg, "city": cname, "lat": lat, "lon": lon, "diac": u_diac, "abb": u_abb}
        user_rows.append([uid, reg, cname, f"{lat:.6f}", f"{lon:.6f}"])
        return u

    for _ in range(22000):
        reg = wchoice(rng, REGION_WEIGHTS)
        valid_users[reg].append(create_user(reg))
    for _ in range(550):
        reg = wchoice(rng, REGION_WEIGHTS)
        power_valid[reg].append(create_user(reg))
    for _ in range(7000):
        reg = wchoice(rng, REGION_WEIGHTS)
        single_valid[reg].append(create_user(reg))
    for _ in range(1800):
        reg = wchoice(rng, REGION_WEIGHTS)
        mixed_users[reg].append(create_user(reg))
    for _ in range(3200):
        reg = wchoice(rng, REGION_WEIGHTS)
        spam_users[reg].append(create_user(reg))

    used_user_ts = set()
    def claim_ts(uid, dt, is_bot=False):
        if dt > END_DT:
            dt = END_DT - timedelta(seconds=rng.randint(1, 300))
        if dt < START_DT:
            dt = START_DT + timedelta(seconds=rng.randint(1, 300))
        if is_bot:
            return dt
        while (uid, int(dt.timestamp())) in used_user_ts:
            dt += timedelta(seconds=rng.randint(1, 4))
            if dt > END_DT:
                dt = START_DT + timedelta(seconds=rng.randint(1, 86400))
        used_user_ts.add((uid, int(dt.timestamp())))
        return dt

    # C: Tight surface quotas (Valid / Spam) so shallow tree AP <= 0.40, AUC <= 0.68
    def draw_style(reg, u, is_spam, spam_subtype=""):
        s_reg = wchoice(rng, STYLE_REG_W)
        s_diac = u["diac"]  # B7: persistent per user!
        s_abb = u["abb"]    # B7: persistent per user!
        s_case = wchoice(rng, STYLE_CASE_W)
        s_dial = wchoice(rng, DIALECT_BY_REG[reg])
        has_emoji = 1 if rng.random() < 0.08 else 0
        if is_spam == 0:
            len_b = wchoice(rng, [("XS", 5), ("S", 18), ("M", 50), ("L", 21), ("XL", 6)])
            has_phone = 1 if rng.random() < 0.08 else 0
            has_link = 1 if rng.random() < 0.04 else 0
            ment_est = wchoice(rng, [("NAMED", 15), ("TYPE", 47), ("VAGUE", 18), ("NONE", 20)])
            addr_prec = wchoice(rng, [("EXACT", 24), ("STREET", 22), ("LANDMARK", 16), ("AREA", 10), ("NONE", 28)])
            ment_time = 1 if rng.random() < 0.42 else 0
        else:
            if spam_subtype in ("NS_KEYBOARD", "NS_SYMBOL"):
                len_b = wchoice(rng, [("XS", 60), ("S", 40)])
                has_phone = 0
                has_link = 0
                ment_est = "NONE"
                addr_prec = "NONE"
                ment_time = 0
            else:
                len_b = wchoice(rng, [("XS", 7), ("S", 21), ("M", 48), ("L", 19), ("XL", 5)])
                has_phone = 1 if rng.random() < 0.145 else 0
                has_link = 1 if rng.random() < 0.072 else 0
                ment_est = wchoice(rng, [("NAMED", 15), ("TYPE", 44), ("VAGUE", 17), ("NONE", 24)])
                addr_prec = wchoice(rng, [("EXACT", 21), ("STREET", 20), ("LANDMARK", 15), ("AREA", 12), ("NONE", 32)])
                ment_time = 1 if rng.random() < 0.37 else 0
        return s_reg, s_diac, s_abb, s_dial, s_case, len_b, has_phone, has_link, has_emoji, ment_est, addr_prec, ment_time

    def pick_loc_rel(is_spam):
        # C: Valid RANDOM 5%, Spam RANDOM 7%; nearly identical distribution across other values
        if is_spam == 0:
            return wchoice(rng, [("AT_SITE", 25), ("NEARBY", 31), ("HOME", 24), ("FAR", 15), ("RANDOM", 5)])
        return wchoice(rng, [("AT_SITE", 23), ("NEARBY", 29), ("HOME", 26), ("FAR", 15), ("RANDOM", 7)])

    def pick_coords(est, u, loc_rel, reg, fixed_bot_pt=None, max_nearby_km=0.45):
        if fixed_bot_pt is not None:
            return fixed_bot_pt
        if loc_rel == "AT_SITE" and est:
            lat, lon = gauss_pt(rng, est["lat"], est["lon"], 25)
        elif loc_rel == "NEARBY" and est:
            lat, lon = sample_disk(rng, est["lat"], est["lon"], max_nearby_km, reg)
        elif loc_rel == "HOME":
            lat, lon = gauss_pt(rng, u["lat"], u["lon"], 20)
        else:
            lat0, lon0, rkm, _ = rng.choice(REGIONS[reg])
            lat, lon = sample_disk(rng, lat0, lon0, rkm, reg)
        if reg == "DN" and lon > 108.245:
            lon = round(108.244 - rng.random() * 0.01, 6)
        return lat, lon

    plan_rows = []
    incidents_rows = []
    ep_idx = 0
    inc_idx = 0
    rec_idx = 0

    def add_record(ep_id, scen_id, inc_id, est, batch_id, persona, is_spam, cat, cats_extra,
                   spam_type, spam_subtype, behav, est_type, reg, loc_rel, oos, hc, diff, dt, lon, lat, uid, style):
        nonlocal rec_idx
        rec_idx += 1
        s_reg, s_diac, s_abb, s_dial, s_case, len_b, has_phone, has_link, has_emoji, ment_est, addr_prec, ment_time = style
        plan_rows.append([
            f"r{rec_idx:06d}", ep_id, scen_id, inc_id, est["id"] if est else "", "script-v2", batch_id,
            persona, is_spam, cat, cats_extra, spam_type, spam_subtype, behav,
            est_type, reg, loc_rel, oos, hc, diff,
            dt.isoformat(), f"{lon:.6f}", f"{lat:.6f}", uid,
            s_reg, s_diac, s_abb, s_dial, s_case, len_b,
            has_phone, has_link, has_emoji, ment_est, addr_prec, ment_time
        ])

    # Category pool for 96,000 valid records (93,600 in-scope + 2,400 out_of_scope)
    cat_quota = {1: 10560, 2: 9600, 3: 12480, 4: 10560, 5: 12480, 6: 8640, 7: 13440, 8: 8640, 9: 7200}
    valid_cat_pool = []
    for c, q in cat_quota.items():
        valid_cat_pool.extend([c] * q)
    rng.shuffle(valid_cat_pool)
    valid_cat_ptr = 0

    def next_valid_cat():
        nonlocal valid_cat_ptr
        if valid_cat_ptr < len(valid_cat_pool):
            c = valid_cat_pool[valid_cat_ptr]
            valid_cat_ptr += 1
            return c
        return rng.randint(1, 9)

    est_type_cat_cnt = Counter()
    est_type_tot_cnt = Counter()
    def pick_est_for_cat(reg, cat):
        if rng.random() < 0.08:
            return None, rng.choice(["KH01", "KH04", "KH06"])
        cands = ests_by_reg_cat[(reg, cat)]
        if cands:
            est = rng.choice(cands)
            t = est["type"]
            if est_type_tot_cnt[t] > 30 and est_type_cat_cnt[(t, cat)] / est_type_tot_cnt[t] > 0.65:
                est = rng.choice(ests_by_reg[reg])
        else:
            est = rng.choice(ests_by_reg[reg])
        est_type_cat_cnt[(est["type"], cat)] += 1
        est_type_tot_cnt[est["type"]] += 1
        return est, est["type"]

    behav_rr = {c: 0 for c in range(1, 10)}
    def next_behav(cat):
        blist = BEHAVIOURS_BY_CAT[cat]
        b = blist[behav_rr[cat] % len(blist)]
        behav_rr[cat] += 1
        return b

    def build_valid_labels(cat, force_hc=""):
        behavs = [next_behav(cat)]
        extras = []
        r = rng.random()
        if force_hc == "HC02" or r < 0.026:
            others = [x for x in range(1, 10) if x != cat]
            c2, c3 = rng.sample(others, 2)
            extras = sorted([c2, c3])
            behavs.append(next_behav(c2))
            behavs.append(next_behav(c3))
        elif force_hc == "HC01" or r < 0.185:
            c2 = rng.choice([x for x in range(1, 10) if x != cat])
            extras = [c2]
            behavs.append(next_behav(c2))
        return ";".join(str(x) for x in extras), ";".join(behavs)

    # =========================================================================
    # PART A: 96,000 VALID RECORDS
    # =========================================================================
    valid_generated = 0

    # A0. 2,400 OUT_SCOPE (B5: natural hours including some night, phones, diacritics)
    for _ in range(2400):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        u = single_valid[reg].pop() if single_valid[reg] else rng.choice(valid_users[reg])
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, {"A": 65, "B": 15, "C": 20}))
        loc_rel = pick_loc_rel(0)
        lat, lon = pick_coords(None, u, loc_rel, reg)
        st = list(draw_style(reg, u, 0))
        st[9] = "NONE"
        add_record(ep_id, scen_id, inc_id, None, batch_id, "OUT_SCOPE", 0, 9, "", "", "", "",
                   "KH06", reg, loc_rel, 1, "HC10", "MEDIUM", dt, lon, lat, u["userid"], tuple(st))
        valid_generated += 1

    # A1. CIT_DUPSUBMIT (HN05): 1,600 episodes! 50% 2 msgs (800), 30% 3 msgs (480), 20% 4 msgs (320 >= 300!)
    # Includes boundary cases: 4 msgs in 3 min, and 4 msgs changing house number!
    dup_sizes = [2]*800 + [3]*480 + [4]*320
    rng.shuffle(dup_sizes)
    for d_idx, n_m in enumerate(dup_sizes):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        u = rng.choice(valid_users[reg])
        cat = next_valid_cat()
        est, etype = pick_est_for_cat(reg, cat)
        ce, bh = build_valid_labels(cat)
        prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
        base_dt = pick_day_and_hour(rng, prof_w, cat in (3, 7))
        loc_rel = pick_loc_rel(0)
        st = draw_style(reg, u, 0)
        # Boundary cases for 4-msg valid episodes:
        is_fast_4 = (n_m == 4 and d_idx % 3 == 0)     # 4 msgs in <= 3 minutes!
        is_var_4 = (n_m == 4 and d_idx % 3 == 1)      # 4 msgs changing house number!
        t_cur = base_dt
        for k in range(n_m):
            if k > 0:
                step = rng.randint(15, 50) if is_fast_4 else rng.randint(20, 420)
                t_cur = t_cur + timedelta(seconds=step)
            dt = claim_ts(u["userid"], t_cur)
            lat, lon = pick_coords(est, u, loc_rel, reg)
            hc = "HN05;HN05_VAR" if is_var_4 else "HN05"
            add_record(ep_id, scen_id, inc_id, est, batch_id, "CIT_DUPSUBMIT", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, hc, "HARD", dt, lon, lat, u["userid"], st)
            valid_generated += 1

    # A2. CIT_MULTI (1,100 eps x 8 msgs of DIFFERENT incidents/texts => >= 2% valid with >=5 in 24h)
    for _ in range(1100):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        u = rng.choice(power_valid[reg])
        base_dt = pick_day_and_hour(rng, {"A": 55, "B": 25, "C": 20})
        for k in range(8):
            cat = next_valid_cat()
            est, etype = pick_est_for_cat(reg, cat)
            ce, bh = build_valid_labels(cat)
            dt = claim_ts(u["userid"], base_dt + timedelta(minutes=k * rng.randint(12, 35)))
            loc_rel = pick_loc_rel(0)
            lat, lon = pick_coords(est, u, loc_rel, reg)
            st = draw_style(reg, u, 0)
            hc = "HN15" if k >= 2 else ""
            add_record(ep_id, scen_id, inc_id, est, batch_id, "CIT_MULTI", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, hc, "HARD" if hc else "EASY", dt, lon, lat, u["userid"], st)
            valid_generated += 1

    # A3. CIT_FOLLOWUP (1,600 eps x 2-4 msgs in 15m-3h)
    for _ in range(1600):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        u = rng.choice(valid_users[reg])
        cat = next_valid_cat()
        est, etype = pick_est_for_cat(reg, cat)
        ce, bh = build_valid_labels(cat)
        prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
        base_dt = pick_day_and_hour(rng, prof_w, cat in (3, 7))
        loc_rel = pick_loc_rel(0)
        n_m = rng.randint(2, 4)
        for k in range(n_m):
            dt = claim_ts(u["userid"], base_dt + timedelta(minutes=k * rng.randint(20, 55)))
            lat, lon = pick_coords(est, u, loc_rel, reg)
            st = list(draw_style(reg, u, 0))
            if k > 0:
                st[5] = "S" if k == 1 else "XS"
            add_record(ep_id, scen_id, inc_id, est, batch_id, "CIT_FOLLOWUP", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, "HN06" if k > 0 else "", "HARD" if k > 0 else "EASY", dt, lon, lat, u["userid"], tuple(st))
            valid_generated += 1

    # A4. CIT_GROUP (D2: 1,400 neighbor eps within 300m & 1h, each in own words; 200 HN07 eps with 3 users >12m apart)
    for g_idx in range(1400):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        cat = next_valid_cat()
        est, etype = pick_est_for_cat(reg, cat)
        ce, bh = build_valid_labels(cat)
        prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
        base_dt = pick_day_and_hour(rng, prof_w, cat in (3, 7))
        is_hn07 = g_idx < 200
        n_m = 3 if is_hn07 else rng.randint(3, 6)
        ep_users = rng.sample(valid_users[reg], min(n_m, len(valid_users[reg])))
        shared_st = draw_style(reg, ep_users[0], 0)
        for k, u in enumerate(ep_users):
            gap_m = k * rng.randint(13, 25) if is_hn07 else rng.randint(0, 55)
            dt = claim_ts(u["userid"], base_dt + timedelta(minutes=gap_m, seconds=rng.randint(0, 59)))
            loc_rel = "NEARBY" if not is_hn07 else pick_loc_rel(0)
            lat, lon = pick_coords(est, u, loc_rel, reg, max_nearby_km=0.28)
            st = shared_st if is_hn07 else draw_style(reg, u, 0)
            add_record(ep_id, scen_id, inc_id, est, batch_id, "CIT_GROUP", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, "HN07" if is_hn07 else "", "HARD" if is_hn07 else "EASY", dt, lon, lat, u["userid"], st)
            valid_generated += 1

    # A5. CIT_REPEAT (1,200 eps x 3-5 msgs on different days)
    for _ in range(1200):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        u = rng.choice(power_valid[reg] if rng.random() < 0.25 else valid_users[reg])
        cat = next_valid_cat()
        est, etype = pick_est_for_cat(reg, cat)
        ce, bh = build_valid_labels(cat)
        prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
        base_dt = pick_day_and_hour(rng, prof_w, cat in (3, 7))
        n_m = rng.randint(3, 5)
        incidents_rows.append([inc_id, est["id"] if est else "", bh, base_dt.date().isoformat(), (base_dt + timedelta(days=n_m*3)).date().isoformat()])
        for k in range(n_m):
            dt = claim_ts(u["userid"], base_dt + timedelta(days=k * rng.randint(1, 5), minutes=rng.randint(-45, 45)))
            loc_rel = pick_loc_rel(0)
            lat, lon = pick_coords(est, u, loc_rel, reg)
            st = draw_style(reg, u, 0)
            add_record(ep_id, scen_id, inc_id, est, batch_id, "CIT_REPEAT", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, "", "EASY", dt, lon, lat, u["userid"], st)
            valid_generated += 1

    # A6. Valid messages from mixed_users (D1: ensures every mixed_user has valid + spam)
    for reg in REGIONS:
        for u in mixed_users[reg]:
            ep_idx += 1
            inc_idx += 1
            ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
            batch_id = f"b{rng.randint(1, 200):03d}"
            cat = next_valid_cat()
            est, etype = pick_est_for_cat(reg, cat)
            ce, bh = build_valid_labels(cat)
            prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
            dt = claim_ts(u["userid"], pick_day_and_hour(rng, prof_w, cat in (3, 7)))
            loc_rel = pick_loc_rel(0)
            lat, lon = pick_coords(est, u, loc_rel, reg)
            st = draw_style(reg, u, 0)
            add_record(ep_id, scen_id, inc_id, est, batch_id, "TESTER", 0, cat, ce, "", "", bh,
                       etype, reg, loc_rel, 0, "", "EASY", dt, lon, lat, u["userid"], st)
            valid_generated += 1

    # A7. Remaining valid records: CIT_ONCE, INSIDER, COMPETITOR + all HN/HC hard cases
    rem_valid = VALID_N - valid_generated
    forced_hcs = (
        ["HN04"]*400 + ["HN09"]*400 + ["HN10"]*300 + ["HN11"]*350 + ["HN12"]*350 +
        ["HN13"]*350 + ["HN14"]*400 + ["HN16"]*350 + ["HN17"]*350 + ["HN18"]*400 +
        ["HN19"]*350 + ["HN20"]*400 +
        ["HC01"]*500 + ["HC02"]*400 + ["HC03"]*400 + ["HC04"]*400 + ["HC05"]*400 +
        ["HC06"]*400 + ["HC07"]*600 + ["HC08"]*500 + ["HC09"]*400 + ["HC11"]*400 + ["HC12"]*400
    )
    for i in range(rem_valid):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        if single_valid[reg] and rng.random() < 0.35:
            u = single_valid[reg].pop()
        else:
            u = rng.choice(valid_users[reg])

        fhc = forced_hcs[i] if i < len(forced_hcs) else ""
        cat = next_valid_cat()
        persona = "CIT_ONCE"
        if fhc == "HN16":
            persona = "COMPETITOR"
        elif rng.random() < 0.025:
            persona = "INSIDER"
        elif rng.random() < 0.02:
            persona = "COMPETITOR"

        if fhc == "HC07": cat = 5
        elif fhc == "HC08": cat = 8
        elif fhc == "HC11": cat = 7
        elif fhc in ("HC06", "HC09", "HN10", "HN13"): cat = 9
        elif fhc == "HC12": cat = 1

        est, etype = pick_est_for_cat(reg, cat)
        if fhc == "HC08":
            cands = [e for e in ests_by_reg[reg] if e["type"] == "GT01"]
            if cands:
                est = rng.choice(cands)
                etype = "GT01"
        ce, bh = build_valid_labels(cat, force_hc=fhc)

        prof_w = {"A": 25, "B": 55, "C": 20} if cat in (3, 7) else {"A": 65, "B": 15, "C": 20}
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, prof_w, cat in (3, 7)))
        loc_rel = "FAR" if fhc == "HN20" else pick_loc_rel(0)
        lat, lon = pick_coords(est, u, loc_rel, reg)
        st = list(draw_style(reg, u, 0))

        if fhc == "HN04": st[0] = "ANGRY"
        elif fhc == "HN09": st[1] = "NONE"; st[2] = 1
        elif fhc == "HN12": st[4] = "UPPER"
        elif fhc == "HN14": st[9] = "NONE"; st[10] = "NONE"
        elif fhc == "HN17": st[5] = "XL"
        elif fhc == "HN18": st[8] = 1
        elif fhc == "HN19": st[0] = "POLITE_YOUNG"

        hcs = [fhc] if fhc else []
        if st[6] == 1 and "HN01" not in hcs: hcs.append("HN01")
        if st[7] == 1 and "HN02" not in hcs: hcs.append("HN02")
        if st[5] == "XS" and "HN03" not in hcs: hcs.append("HN03")
        if 3 <= dt.hour <= 5 and "HN08" not in hcs: hcs.append("HN08")
        hc_str = ";".join(hcs)
        add_record(ep_id, scen_id, inc_id, est, batch_id, persona, 0, cat, ce, "", "", bh,
                   etype, reg, loc_rel, 0, hc_str, "HARD" if hcs else "EASY", dt, lon, lat, u["userid"], tuple(st))

    # =========================================================================
    # PART B: 24,000 SPAM RECORDS
    # =========================================================================
    # B1. FLOOD: 820 episodes (~7,050 recs, ~29.4% of 24k, within 28% ± 2%!)
    # Sizes: 35% 5-6 (287 eps), 35% 7-10 (287 eps), 30% 11-15 (246 eps) -> ~7,050 recs
    # 25% FL_MULTI_ID (205 eps: 5-10 distinct userids in <= 9 min)
    flood_sizes = (
        [rng.choice([5, 5, 6]) for _ in range(287)] +
        [rng.randint(7, 10) for _ in range(287)] +
        [rng.randint(11, 14) for _ in range(246)]
    )
    rng.shuffle(flood_sizes)
    flood_total = 0

    for f_idx, n_m in enumerate(flood_sizes):
        ep_idx += 1
        inc_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{inc_idx:06d}"
        reg = wchoice(rng, REGION_WEIGHTS)
        batch_id = f"b{rng.randint(1, 200):03d}"
        est = rng.choice(ests_by_reg[reg])

        # 25% FL_MULTI_ID, rest split across FL_REPORT_COPY, FL_AD_COPY, FL_VARIANT, FL_SHORT_REPEAT
        if f_idx < 205:
            sub, persona, hc = "FL_MULTI_ID", "BOT_ROTATE", "HP08"
        else:
            sub = wchoice(rng, [("FL_REPORT_COPY", 38), ("FL_AD_COPY", 26), ("FL_VARIANT", 20), ("FL_SHORT_REPEAT", 16)])
            if sub == "FL_REPORT_COPY": persona, hc = "BOT_COPY", "HP01"
            elif sub == "FL_VARIANT": persona, hc = "BOT_FIXED", "HP07"
            elif sub == "FL_SHORT_REPEAT": persona, hc = "ANGRY_FLOOD", ""
            else: persona, hc = "BOT_FIXED", ""

        cat = rng.choice(est["cats"]) if sub in ("FL_REPORT_COPY", "FL_VARIANT") or (sub == "FL_SHORT_REPEAT" and rng.random() < 0.5) else ""
        bh = next_behav(cat) if cat else ""
        base_dt = pick_day_and_hour(rng, {"A": 40, "B": 30, "C": 30})
        ep_u = create_user(reg)
        loc_rel = pick_loc_rel(1)
        fixed_pt = pick_coords(est, ep_u, loc_rel, reg) if (persona == "BOT_FIXED" and rng.random() < 0.7) else None
        ep_style = draw_style(reg, ep_u, 1, sub)

        # Gap regime: 50% bot (1-15s), 50% human (20s-5m, clamped strictly <= 28m!)
        # For FL_MULTI_ID: ALL within <= 9 minutes, >= 5 distinct userids!
        is_human_pace = (f_idx % 2 == 1) and sub != "FL_MULTI_ID"
        if sub == "FL_MULTI_ID":
            n_uids = max(5, min(n_m, rng.randint(5, 10)))
            multi_uids = [create_user(reg) for _ in range(n_uids)]
            max_span_sec = 520  # <= 9 min
        else:
            max_span_sec = 1680 if is_human_pace else min(15 * n_m, 240)
            # Explicit boundary case: 5-msg FLOOD spanning ~25 min!
            if n_m == 5 and is_human_pace:
                max_span_sec = 1500

        # Generate sorted offsets in [0, max_span_sec]
        if n_m == 5 and is_human_pace:
            offsets = sorted([0, 320, 690, 1080, 1500])
        elif is_human_pace:
            step_hi = max(25, max_span_sec // max(1, n_m - 1))
            offsets = [0]
            for _ in range(n_m - 1):
                offsets.append(min(max_span_sec, offsets[-1] + rng.randint(20, min(280, step_hi))))
        else:
            step_hi = max(2, max_span_sec // max(1, n_m - 1))
            offsets = [0]
            for _ in range(n_m - 1):
                offsets.append(min(max_span_sec, offsets[-1] + rng.randint(1, min(15, step_hi))))

        for k in range(n_m):
            u = multi_uids[k % len(multi_uids)] if sub == "FL_MULTI_ID" else ep_u
            dt = claim_ts(u["userid"], base_dt + timedelta(seconds=offsets[k]), is_bot=(sub != "FL_SHORT_REPEAT"))
            lat, lon = pick_coords(est, u, loc_rel, reg, fixed_bot_pt=fixed_pt)
            add_record(ep_id, scen_id, inc_id, est, batch_id, persona, 1, cat, "",
                       "FLOOD", sub, bh, est["type"], reg, loc_rel, 0, hc, "HARD" if hc else "EASY",
                       dt, lon, lat, u["userid"], ep_style)
            flood_total += 1

    # Remaining spam = SPAM_N - flood_total (~16,950 recs)
    # Allocate across ADVERTISING (22% ~ 5,200), NONSENSE (18% ~ 4,250), PRANK (16% ~ 3,750), HARASSMENT (16% ~ 3,750)
    rem_spam = SPAM_N - flood_total
    adv_n = int(rem_spam * 0.31)
    ns_n = int(rem_spam * 0.25)
    pr_n = int(rem_spam * 0.22)
    ha_n = rem_spam - adv_n - ns_n - pr_n

    # Mixed user spam assignments (D1: each of the 1,800 mixed_users gets 1-2 spam msgs)
    mixed_queue = []
    for reg in REGIONS:
        for u in mixed_users[reg]:
            mixed_queue.append((reg, u))
    rng.shuffle(mixed_queue)

    def pick_spam_u(reg):
        if mixed_queue and rng.random() < 0.14:
            r2, u2 = mixed_queue.pop()
            return r2, u2
        # 52% fresh single-use spammer (keeps first-time spam sender >= 40%), 48% pure spam pool
        if rng.random() < 0.52:
            return reg, create_user(reg)
        return reg, rng.choice(spam_users[reg])

    # B2. ADVERTISING (including 180 repeated 2-4 msg episodes per A1!)
    adv_subs = ["AD_LOAN", "AD_GAMBLING", "AD_JOB", "AD_PRODUCT", "AD_SERVICE", "AD_REALESTATE", "AD_FAKEDOC", "AD_PHISHING", "AD_DISGUISED"]
    adv_gen = 0
    for r_i in range(180):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        est = rng.choice(ests_by_reg[reg])
        sub = adv_subs[r_i % len(adv_subs)]
        base_dt = pick_day_and_hour(rng, {"A": 60, "B": 20, "C": 20})
        loc_rel = pick_loc_rel(1)
        st = draw_style(reg, u, 1, sub)
        cat = rng.choice(est["cats"]) if sub == "AD_DISGUISED" else ""
        bh = next_behav(cat) if cat else ""
        n_m = rng.choice([2, 3, 4])
        for k in range(n_m):
            dt = claim_ts(u["userid"], base_dt + timedelta(seconds=k * rng.randint(30, 300)))
            lat, lon = pick_coords(est, u, loc_rel, reg)
            add_record(ep_id, scen_id, inc_id, est, batch_id, "ADV_CAMPAIGN", 1, cat, "",
                       "ADVERTISING", sub, bh, est["type"], reg, loc_rel, 0, "HP02" if sub == "AD_DISGUISED" else "",
                       "HARD" if sub == "AD_DISGUISED" else "EASY", dt, lon, lat, u["userid"], st)
            adv_gen += 1

    for i in range(adv_n - adv_gen):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        est = rng.choice(ests_by_reg[reg])
        sub = adv_subs[i % len(adv_subs)]
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, {"A": 60, "B": 20, "C": 20}))
        loc_rel = pick_loc_rel(1)
        lat, lon = pick_coords(est, u, loc_rel, reg)
        st = list(draw_style(reg, u, 1, sub))
        cat = rng.choice(est["cats"]) if sub == "AD_DISGUISED" else ""
        bh = next_behav(cat) if cat else ""
        hc = "HP02" if sub == "AD_DISGUISED" else ("HP05" if (i < 300 and st[6] == 0 and st[7] == 0) else ("HP10" if (sub == "AD_SERVICE" and i < 600) else ""))
        add_record(ep_id, scen_id, inc_id, est, batch_id, "ADV_ONCE", 1, cat, "",
                   "ADVERTISING", sub, bh, est["type"], reg, loc_rel, 0, hc, "HARD" if hc else "EASY",
                   dt, lon, lat, u["userid"], tuple(st))

    # B3. NONSENSE (including 180 repeated 2-4 msg episodes per A1!)
    ns_weights = [("NS_TEST", 14), ("NS_KEYBOARD", 12), ("NS_SYMBOL", 12), ("NS_GREETING", 16), ("NS_CHATTER", 25), ("NS_MISDIRECTED", 21)]
    ns_gen = 0
    for r_i in range(180):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        sub = wchoice(rng, ns_weights)
        base_dt = pick_day_and_hour(rng, {"A": 50, "B": 30, "C": 20})
        loc_rel = pick_loc_rel(1)
        st = draw_style(reg, u, 1, sub)
        n_m = rng.choice([2, 3, 4])
        for k in range(n_m):
            dt = claim_ts(u["userid"], base_dt + timedelta(seconds=k * rng.randint(20, 240)))
            lat, lon = pick_coords(None, u, loc_rel, reg)
            add_record(ep_id, scen_id, inc_id, None, batch_id, "TESTER", 1, "", "",
                       "NONSENSE", sub, "", "KH06", reg, loc_rel, 0, "", "EASY", dt, lon, lat, u["userid"], st)
            ns_gen += 1

    for i in range(ns_n - ns_gen):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        sub = wchoice(rng, ns_weights)
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, {"A": 50, "B": 30, "C": 20}))
        loc_rel = pick_loc_rel(1)
        lat, lon = pick_coords(None, u, loc_rel, reg)
        st = list(draw_style(reg, u, 1, sub))
        hc = "HP09" if (sub == "NS_CHATTER" and i < 400) else ""
        add_record(ep_id, scen_id, inc_id, None, batch_id, "CHATTER", 1, "", "",
                   "NONSENSE", sub, "", "KH06", reg, loc_rel, 0, hc, "HARD" if hc else "EASY",
                   dt, lon, lat, u["userid"], tuple(st))

    # B4. PRANK
    pr_subs = [
        ("PR_ABSURD", True, "HP03"), ("PR_SILLY_COMPLAINT", True, ""),
        ("PR_FAKE_EMERGENCY", False, "HP12"), ("PR_PERSONAL_TROLL", False, ""),
        ("PR_TEST_POLICE", True, "HP06"), ("PR_FICTION", True, "HP03"),
    ]
    for i in range(pr_n):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        est = rng.choice(ests_by_reg[reg])
        sub, has_cat, hc = pr_subs[i % len(pr_subs)]
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, {"A": 35, "B": 45, "C": 20}))
        loc_rel = pick_loc_rel(1)
        lat, lon = pick_coords(est, u, loc_rel, reg)
        st = draw_style(reg, u, 1, sub)
        cat = rng.choice(est["cats"]) if has_cat else ""
        bh = next_behav(cat) if cat else ""
        add_record(ep_id, scen_id, inc_id, est, batch_id, "PRANKSTER", 1, cat, "",
                   "PRANK", sub, bh, est["type"], reg, loc_rel, 0, hc, "HARD" if hc else "EASY",
                   dt, lon, lat, u["userid"], st)

    # B5. HARASSMENT
    ha_subs = [
        ("HA_INSULT_PERSON", ""), ("HA_FALSE_ACCUSE", "HP04"), ("HA_NEIGHBOR_FEUD", "HP11"),
        ("HA_INSULT_AUTHORITY", ""), ("HA_DISCRIMINATION", ""), ("HA_DOXX", ""),
    ]
    for i in range(ha_n):
        ep_idx += 1
        ep_id, scen_id, inc_id = f"e{ep_idx:06d}", f"s{ep_idx:06d}", f"i{ep_idx:06d}"
        reg0 = wchoice(rng, REGION_WEIGHTS)
        reg, u = pick_spam_u(reg0)
        batch_id = f"b{rng.randint(1, 200):03d}"
        est = rng.choice(ests_by_reg[reg])
        sub, hc = ha_subs[i % len(ha_subs)]
        dt = claim_ts(u["userid"], pick_day_and_hour(rng, {"A": 50, "B": 30, "C": 20}))
        loc_rel = pick_loc_rel(1)
        lat, lon = pick_coords(est, u, loc_rel, reg)
        st = list(draw_style(reg, u, 1, sub))
        if hc == "HP11":
            st[0] = "FORMAL"
        add_record(ep_id, scen_id, inc_id, est, batch_id, "HARASSER", 1, "", "",
                   "HARASSMENT", sub, "", est["type"], reg, loc_rel, 0, hc, "HARD" if hc else "EASY",
                   dt, lon, lat, u["userid"], tuple(st))

    # Write users.csv, incidents.csv, plan.csv
    with (PLAN_DIR / "users.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["userid", "region", "city", "home_latitude", "home_longitude"])
        w.writerows(user_rows)

    with (PLAN_DIR / "incidents.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["incident_id", "establishment_id", "behaviours", "start_date", "end_date"])
        w.writerows(incidents_rows)

    plan_rows.sort(key=lambda r: r[20])

    with (PLAN_DIR / "plan.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "record_id", "episode_id", "scenario_id", "incident_id", "establishment_id", "author", "batch_id",
            "persona", "is_spam", "category", "categories_extra", "spam_type", "spam_subtype", "behaviours",
            "establishment_type", "region", "location_relation", "out_of_scope", "hard_case", "difficulty",
            "timestamp", "longitude", "latitude", "userid",
            "style_register", "style_diacritics", "style_abbrev", "style_dialect", "style_case", "length_bucket",
            "has_phone", "has_link", "has_emoji", "mentions_establishment", "address_precision", "mentions_time"
        ])
        w.writerows(plan_rows)

    print(f"V2 Plan ({CATALOG_VERSION}) built: {len(plan_rows):,} records, {len(user_rows):,} users, FLOOD={flood_total:,} ({len(flood_sizes)} eps).")

if __name__ == "__main__":
    main()
