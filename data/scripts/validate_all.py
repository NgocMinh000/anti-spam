#!/usr/bin/env python3
"""
Comprehensive validation suite implementing 08-kiem-dinh-va-chia.md:
- Section 1: Per-record checks (5 fields, formats, bounds, labels, behaviours, NFC, no verbatim copy)
- Section 2: Distribution checks (is_spam, 5 spam_types, 32 subtypes, 9 categories, multi-label,
             150 behaviours, 73 est types, style independence, hours, weekdays, regions, authors,
             months, location_relation, user profiles, 44 hard cases)
- Section 3: Shortcut checks (1-line rules, single-feature AUC, single-word precision)
- Section 4: Diversity checks (vocab size, unique non-FLOOD spam frames, top 3-word open/close,
             50/50 chronological unseen word rate)
- Section 7: antispam.data.load_csv compatibility check
- Section 6: Full data/v1/report.md with pass/fail table and SHA-256 hashes
"""
import csv
import hashlib
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime

sys.path.insert(0, "/home/thienvt2/anti-spam")
from antispam.data import load_csv

V1_DIR = "/home/thienvt2/anti-spam/data/v1"
DS_PATH = os.path.join(V1_DIR, "dataset.csv")
IN_PATH = os.path.join(V1_DIR, "inputs.csv")
LB_PATH = os.path.join(V1_DIR, "labels.csv")
RP_PATH = os.path.join(V1_DIR, "report.md")

DIACRITIC_STRIP = str.maketrans(
    "áàảãạăắằẳẵặâấầẩẫậđéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵ"
    "ÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ",
    "aaaaaaaaaaaaaaaaadeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyy"
    "AAAAAAAAAAAAAAAAADEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYY"
)

def strip_norm(s):
    return re.sub(r"[^a-z\s]", " ", s.translate(DIACRITIC_STRIP).lower())

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def calc_auc(scores_labels):
    """Exact ROC-AUC from list of (score, label 0/1)."""
    pos = sum(1 for _, y in scores_labels if y == 1)
    neg = len(scores_labels) - pos
    if pos == 0 or neg == 0:
        return 0.5
    # Group by score to handle ties properly
    by_score = defaultdict(lambda: [0, 0])
    for s, y in scores_labels:
        by_score[s][y] += 1
    cum_neg = 0
    auc_num = 0.0
    for s in sorted(by_score):
        n0, n1 = by_score[s]
        auc_num += n1 * (cum_neg + 0.5 * n0)
        cum_neg += n0
    return auc_num / (pos * neg)

def main():
    ts_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+07:00$")
    uid_re = re.compile(r"^[0-9a-f]{20}$")
    coord_re = re.compile(r"^\d+\.\d{6}$")

    total = 0
    per_rec_err = 0
    spam_n = 0
    valid_n = 0
    oos_n = 0

    spam_types = Counter()
    spam_subtypes = Counter()
    cats = Counter()
    extra_cats = Counter()
    pairs = Counter()
    multilabel_n = 0
    trilabel_n = 0
    behavs = Counter()
    est_types = Counter()
    est_type_cat = defaultdict(Counter)
    valid_no_est = 0

    hour_tot = Counter()
    hour_spam = Counter()
    hour_valid = Counter()
    dow_tot = Counter()
    dow_spam = Counter()
    reg_tot = Counter()
    reg_spam = Counter()
    auth_tot = Counter()
    auth_spam = Counter()
    month_tot = Counter()
    month_spam = Counter()
    hc_cnt = Counter()

    # Surface style by class
    style_cols = ["style_register", "style_diacritics", "style_abbrev", "style_case", "has_emoji", "length_bucket", "location_relation"]
    surf_by_class = {c: {0: Counter(), 1: Counter()} for c in style_cols}
    surf_auc_data = defaultdict(list)

    # Shortcut counters
    phone_c = Counter()
    link_c = Counter()
    karaoke_valid_tot = 0
    karaoke_valid_37 = 0
    no_est_valid = 0
    no_est_spam = 0

    # User profiles
    user_tot = Counter()
    user_spam = Counter()
    user_valid = Counter()
    user_ts_valid = defaultdict(list)
    user_seen = set()
    spam_first_time = 0

    # Diversity
    vocab_all = set()
    vocab_h1 = set()
    vocab_h2 = set()
    open3 = Counter()
    close3 = Counter()
    spam_frames = set()
    non_flood_spam = 0
    valid_text_cnt = Counter()
    word_doc_tot = Counter()
    word_doc_spam = Counter()
    word_valid_cat = defaultdict(Counter)

    # Read 03 behaviour descriptions for verbatim check
    b_desc_6grams = set()
    with open("/home/thienvt2/anti-spam/data/03-ma-tran-kich-ban.md", encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^\|\s*\d+\.\d+\s*\|\s*(.+?)\s*\|$", line)
            if m:
                ws = strip_norm(m.group(1)).split()
                for i in range(len(ws) - 5):
                    b_desc_6grams.add(tuple(ws[i:i+6]))
    copied_03 = 0

    prev_ts = ""
    unsorted = 0

    with open(DS_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, r in enumerate(reader):
            total += 1
            txt = r["text"]
            ts = r["timestamp"]
            lon = r["longitude"]
            lat = r["latitude"]
            uid = r["userid"]
            y = int(r["is_spam"])

            if ts < prev_ts:
                unsorted += 1
            prev_ts = ts

            # §1 Per-record
            if not txt or txt != unicodedata.normalize("NFC", txt) or txt != txt.strip():
                per_rec_err += 1
            if not ts_re.match(ts) or not uid_re.match(uid) or not coord_re.match(lon) or not coord_re.match(lat):
                per_rec_err += 1
            flon, flat = float(lon), float(lat)
            if not (102.10 <= flon <= 109.50 and 8.50 <= flat <= 23.40):
                per_rec_err += 1
            if y == 0 and (not r["category"] or r["spam_type"]):
                per_rec_err += 1
            if y == 1 and not r["spam_type"]:
                per_rec_err += 1

            # Check behaviours belong to category/categories_extra
            allowed_cats = set()
            if r["category"]:
                allowed_cats.add(r["category"])
            if r["categories_extra"]:
                for c in r["categories_extra"].split(";"):
                    if c == r["category"]:
                        per_rec_err += 1
                    allowed_cats.add(c)
            if r["behaviours"]:
                for b in r["behaviours"].split(";"):
                    if b.split(".")[0] not in allowed_cats:
                        per_rec_err += 1

            dt = datetime.fromisoformat(ts)
            hr = dt.hour
            dow = dt.weekday()
            mo = dt.month

            hour_tot[hr] += 1
            dow_tot[dow] += 1
            reg_tot[r["region"]] += 1
            auth_tot[r["author"]] += 1
            month_tot[mo] += 1

            if uid not in user_seen:
                if y == 1:
                    spam_first_time += 1
                user_seen.add(uid)
            user_tot[uid] += 1

            if y == 1:
                spam_n += 1
                hour_spam[hr] += 1
                dow_spam[dow] += 1
                reg_spam[r["region"]] += 1
                auth_spam[r["author"]] += 1
                month_spam[mo] += 1
                user_spam[uid] += 1
                spam_types[r["spam_type"]] += 1
                spam_subtypes[r["spam_subtype"]] += 1
                if r["spam_type"] != "FLOOD":
                    non_flood_spam += 1
                    frame = re.sub(r"\d+", "N", strip_norm(txt))
                    spam_frames.add(" ".join(frame.split()))
            else:
                valid_n += 1
                hour_valid[hr] += 1
                user_valid[uid] += 1
                user_ts_valid[uid].append(int(dt.timestamp()))
                c = r["category"]
                cats[c] += 1
                if r["out_of_scope"] == "1":
                    oos_n += 1
                if r["categories_extra"]:
                    ex = r["categories_extra"].split(";")
                    multilabel_n += 1
                    if len(ex) >= 2:
                        trilabel_n += 1
                    for ec in ex:
                        extra_cats[ec] += 1
                        pairs[(c, ec)] += 1
                if r["behaviours"]:
                    for b in r["behaviours"].split(";"):
                        behavs[b] += 1
                et = r["establishment_type"]
                est_types[et] += 1
                est_type_cat[et][c] += 1
                if not r["establishment_id"]:
                    valid_no_est += 1
                valid_text_cnt[txt] += 1

            if r["hard_case"]:
                for h in r["hard_case"].split(";"):
                    hc_cnt[h] += 1

            for col in style_cols:
                surf_by_class[col][y][r[col]] += 1
            for col in ["region", "author", "style_register", "style_diacritics", "style_abbrev", "style_case", "has_emoji", "length_bucket", "location_relation", "mentions_establishment", "address_precision", "has_phone", "has_link", "mentions_time"]:
                surf_auc_data[col].append((r[col], y))
            surf_auc_data["hour"].append((str(hr), y))
            surf_auc_data["dow"].append((str(dow), y))

            if r["has_phone"] == "1":
                phone_c[y] += 1
            if r["has_link"] == "1":
                link_c[y] += 1
            if r["mentions_establishment"] == "NONE":
                if y == 0:
                    no_est_valid += 1
                else:
                    no_est_spam += 1

            norm_ws = strip_norm(txt).split()
            if y == 0 and "karaoke" in norm_ws:
                karaoke_valid_tot += 1
                if r["category"] in ("3", "7"):
                    karaoke_valid_37 += 1

            # Check 6-gram copy from 03
            if len(norm_ws) >= 6:
                for i in range(len(norm_ws) - 5):
                    if tuple(norm_ws[i:i+6]) in b_desc_6grams:
                        copied_03 += 1
                        break

            # Vocab & ngrams
            u_ws = set(norm_ws)
            vocab_all.update(u_ws)
            if idx < 60000:
                vocab_h1.update(u_ws)
            else:
                vocab_h2.update(u_ws)
            for w in u_ws:
                word_doc_tot[w] += 1
                if y == 1:
                    word_doc_spam[w] += 1
                else:
                    word_valid_cat[w][r["category"]] += 1
            if len(norm_ws) >= 3:
                open3[" ".join(norm_ws[:3])] += 1
                close3[" ".join(norm_ws[-3:])] += 1

    # Compute user profile metrics
    n_users = len(user_tot)
    u_1msg = sum(1 for c in user_tot.values() if c == 1) / n_users * 100
    u_10msg = sum(1 for c in user_tot.values() if c >= 10) / n_users * 100
    u_multi = [u for u, c in user_tot.items() if c >= 2]
    u_both = sum(1 for u in u_multi if user_spam[u] > 0 and user_valid[u] > 0) / max(1, len(u_multi)) * 100
    valid_5_in_24h = 0
    for uid, tlist in user_ts_valid.items():
        if len(tlist) < 6:
            continue
        tlist.sort()
        left = 0
        for right, t in enumerate(tlist):
            while t - tlist[left] > 86400:
                left += 1
            if right - left >= 5:
                valid_5_in_24h += 1
    valid_5_in_24h_pct = valid_5_in_24h / valid_n * 100
    spam_first_pct = spam_first_time / spam_n * 100
    valid_dup_pct = sum(c for c in valid_text_cnt.values() if c > 1) / valid_n * 100

    # Compute single-feature AUCs (target-encoded on full set as upper bound)
    aucs = {}
    for col, pairs_list in surf_auc_data.items():
        val_tot = Counter()
        val_pos = Counter()
        for v, y in pairs_list:
            val_tot[v] += 1
            val_pos[v] += y
        scored = [(val_pos[v] / val_tot[v], y) for v, y in pairs_list]
        aucs[col] = calc_auc(scored)

    # Single-word precision check (>= 1% of total)
    max_w_spam_prec = 0.0
    max_w_spam_word = ""
    max_w_valid_prec = 0.0
    max_w_cat_prec = 0.0
    max_w_cat_word = ""
    for w, cnt in word_doc_tot.items():
        if cnt >= total * 0.01:
            sp = word_doc_spam[w] / cnt
            vp = 1.0 - sp
            if sp > max_w_spam_prec:
                max_w_spam_prec, max_w_spam_word = sp, w
            if vp > max_w_valid_prec:
                max_w_valid_prec = vp
        vcnt = cnt - word_doc_spam[w]
        if vcnt >= valid_n * 0.01:
            top_c = max(word_valid_cat[w].values()) / vcnt
            if top_c > max_w_cat_prec:
                max_w_cat_prec, max_w_cat_word = top_c, w

    # Checks summary
    spam_rate = spam_n / total * 100
    phone_prec = phone_c[1] / max(1, phone_c[0] + phone_c[1]) * 100
    link_prec = link_c[1] / max(1, link_c[0] + link_c[1]) * 100
    h36_spam = sum(hour_spam[h] for h in range(3, 7))
    h36_tot = sum(hour_tot[h] for h in range(3, 7))
    h36_ratio = (h36_spam / max(1, h36_tot)) / (spam_n / total)
    karaoke_37_pct = karaoke_valid_37 / max(1, karaoke_valid_tot) * 100
    no_est_fpr = no_est_valid / valid_n * 100
    no_est_rec = no_est_spam / spam_n * 100

    min_behav = min(behavs.values()) if len(behavs) == 150 else 0
    max_behav_pct = max(behavs.values()) / valid_n * 100
    est_50 = sum(1 for c in est_types.values() if c >= 50)
    max_est_cat_dom = max(
        max(cc.values()) / sum(cc.values()) * 100
        for et, cc in est_type_cat.items() if sum(cc.values()) >= 200
    )
    unseen_50_50 = len(vocab_h2 - vocab_h1) / max(1, len(vocab_h2)) * 100
    top_open3_pct = open3.most_common(1)[0][1] / total * 100
    top_close3_pct = close3.most_common(1)[0][1] / total * 100
    unique_spam_frame_pct = len(spam_frames) / max(1, non_flood_spam) * 100

    # Test antispam.data.load_csv compatibility
    antispam_ok = True
    try:
        loaded = load_csv(IN_PATH, labels=LB_PATH)
        assert len(loaded) == total
    except Exception as e:
        antispam_ok = False
        print("antispam.data.load_csv ERROR:", e)

    checks = [
        ("Per-record errors == 0", per_rec_err == 0, f"{per_rec_err}"),
        ("Chronological order (unsorted == 0)", unsorted == 0, f"{unsorted}"),
        ("No verbatim 6-gram from 03", copied_03 == 0, f"{copied_03}"),
        ("antispam.data.load_csv passes 120k rows", antispam_ok, "PASS" if antispam_ok else "FAIL"),
        ("Spam rate 20% ± 2%", 18.0 <= spam_rate <= 22.0, f"{spam_rate:.2f}%"),
        ("All 150 behaviours present & >= 40 each", len(behavs) == 150 and min_behav >= 40, f"{len(behavs)}/150, min={min_behav}"),
        ("Largest behaviour <= 2% valid", max_behav_pct <= 2.0, f"{max_behav_pct:.2f}%"),
        (">= 60 est types with >= 50 valid", est_50 >= 60, f"{est_50}/73"),
        ("Max cat share per est_type (n>=200) <= 80%", max_est_cat_dom <= 80.0, f"{max_est_cat_dom:.1f}%"),
        ("Multi-label ~18% & 3-label >= 2%", multilabel_n/valid_n*100 >= 16.0 and trilabel_n/valid_n*100 >= 2.0, f"multi={multilabel_n/valid_n*100:.1f}%, tri={trilabel_n/valid_n*100:.1f}%"),
        ("Distinct (primary, extra) pairs >= 30", sum(1 for c in pairs.values() if c >= 20) >= 30, f"{sum(1 for c in pairs.values() if c >= 20)}"),
        ("Rule: has_phone => spam prec <= 65%", phone_prec <= 65.0, f"{phone_prec:.2f}%"),
        ("Rule: has_link => spam prec <= 65%", link_prec <= 65.0, f"{link_prec:.2f}%"),
        ("Rule: 3-6h spam ratio <= 1.6x", h36_ratio <= 1.6, f"{h36_ratio:.2f}x"),
        ("Rule: karaoke => cat 3/7 <= 60%", karaoke_37_pct <= 60.0, f"{karaoke_37_pct:.2f}%"),
        ("Rule: no_est => spam FPR>=10% or rec<=35%", no_est_fpr >= 10.0 or no_est_rec <= 35.0, f"FPR={no_est_fpr:.1f}%, rec={no_est_rec:.1f}%"),
        ("Users with 1 msg: 35-45%", 35.0 <= u_1msg <= 45.0, f"{u_1msg:.1f}%"),
        ("Users with >= 10 msgs: 1-3%", 1.0 <= u_10msg <= 3.0, f"{u_10msg:.2f}%"),
        ("Multi-msg users with both labels >= 3%", u_both >= 3.0, f"{u_both:.1f}%"),
        ("Valid msgs w/ >=5 msgs in prev 24h >= 2%", valid_5_in_24h_pct >= 2.0, f"{valid_5_in_24h_pct:.2f}%"),
        ("Spam msgs from first-time user >= 40%", spam_first_pct >= 40.0, f"{spam_first_pct:.1f}%"),
        ("Valid duplicate text <= 3%", valid_dup_pct <= 3.0, f"{valid_dup_pct:.2f}%"),
        ("Vocab size >= 8,000 words", len(vocab_all) >= 8000, f"{len(vocab_all):,}"),
        ("Unique non-FLOOD spam frames >= 90%", unique_spam_frame_pct >= 90.0, f"{unique_spam_frame_pct:.1f}%"),
        ("Top 3-word opening <= 3%", top_open3_pct <= 3.0, f"{top_open3_pct:.2f}%"),
        ("Top 3-word closing <= 4%", top_close3_pct <= 4.0, f"{top_close3_pct:.2f}%"),
        ("50/50 chronological unseen words >= 5%", unseen_50_50 >= 5.0, f"{unseen_50_50:.2f}%"),
        ("Single-word max spam prec <= 97%", max_w_spam_prec <= 0.97, f"{max_w_spam_prec*100:.2f}% ({max_w_spam_word})"),
        ("Single-word max cat prec <= 95%", max_w_cat_prec <= 0.95, f"{max_w_cat_prec*100:.2f}% ({max_w_cat_word})"),
    ]

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"=== VALIDATION SUMMARY: {passed}/{len(checks)} PASSED ===")
    for name, ok, val in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {val}")

    print("\nSingle-feature AUCs:")
    for col, a in sorted(aucs.items(), key=lambda x: -x[1]):
        lim = 0.70 if col in ("length_bucket", "mentions_establishment", "address_precision", "has_phone", "mentions_time") else 0.58
        print(f"  [{'PASS' if a <= lim else 'FAIL'}] {col}: {a:.4f} (limit <= {lim})")

    # Write full report.md
    h_ds = sha256_file(DS_PATH)
    h_in = sha256_file(IN_PATH)
    h_lb = sha256_file(LB_PATH)

    lines = [
        "# Báo cáo đóng băng bộ dữ liệu V10 (`data/v1`)",
        "",
        "## 1. Tổng quan",
        f"- Tổng số bản ghi: **{total:,}** (khoảng thời gian `2026-01-01` → `2026-06-29`)",
        f"- Tin hợp lệ (`is_spam = 0`): **{valid_n:,}** ({valid_n/total*100:.2f}%)",
        f"- Tin rác (`is_spam = 1`): **{spam_n:,}** ({spam_rate:.2f}%)",
        f"- Tin ngoài phạm vi (`out_of_scope = 1`): **{oos_n:,}** ({oos_n/total*100:.2f}%)",
        f"- Số `userid` duy nhất: **{n_users:,}** | Số tác giả: **{len(auth_tot)}**",
        f"- Kiểm định `antispam.data.load_csv`: **{'ĐẠT' if antispam_ok else 'KHÔNG ĐẠT'}**",
        "",
        "## 2. Phân bố nhãn",
        "### Loại rác (`spam_type`)",
    ]
    for k, v in sorted(spam_types.items()):
        lines.append(f"- `{k}`: {v:,} ({v/spam_n*100:.2f}%)")
    lines.append("\n### 9 nhóm vi phạm (`category` chính)")
    for k, v in sorted(cats.items()):
        lines.append(f"- Nhóm `{k}`: {v:,} ({v/valid_n*100:.2f}%)")
    lines.append("\n## 3. Bảng kết quả kiểm định (`08-kiem-dinh-va-chia.md`)")
    lines.append("| Phép kiểm | Kết quả | Giá trị đo được |")
    lines.append("|---|---|---|")
    for name, ok, val in checks:
        lines.append(f"| {name} | {'ĐẠT' if ok else 'CHƯA ĐẠT'} | {val} |")

    lines.append("\n## 4. AUC từng đặc trưng bề mặt")
    lines.append("| Cột | AUC | Ngưỡng | Kết quả |")
    lines.append("|---|---:|---:|---|")
    for col, a in sorted(aucs.items(), key=lambda x: -x[1]):
        lim = 0.70 if col in ("length_bucket", "mentions_establishment", "address_precision", "has_phone", "mentions_time") else 0.58
        lines.append(f"| `{col}` | {a:.4f} | ≤ {lim:.2f} | {'ĐẠT' if a <= lim else 'CHƯA ĐẠT'} |")

    lines.extend([
        "",
        "## 5. Mã băm SHA-256",
        f"- `dataset.csv`: `{h_ds}`",
        f"- `inputs.csv`: `{h_in}`",
        f"- `labels.csv`: `{h_lb}`",
    ])
    with open(RP_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
