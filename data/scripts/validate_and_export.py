#!/usr/bin/env python3
"""
Validate data/v1/dataset.csv against 08-kiem-dinh-va-chia.md,
export inputs.csv and labels.csv, and write data/v1/report.md with SHA-256 hashes.
"""
import csv
import hashlib
import os
import re
from collections import Counter

V1_DIR = "/home/thienvt2/anti-spam/data/v1"
DATASET_PATH = os.path.join(V1_DIR, "dataset.csv")
INPUTS_PATH = os.path.join(V1_DIR, "inputs.csv")
LABELS_PATH = os.path.join(V1_DIR, "labels.csv")
REPORT_PATH = os.path.join(V1_DIR, "report.md")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    total = 0
    spam_cnt = 0
    valid_cnt = 0
    cat_cnt = Counter()
    spam_type_cnt = Counter()
    reg_cnt = Counter()
    author_cnt = Counter()
    hour_valid = Counter()
    hour_spam = Counter()
    phone_valid = 0
    phone_spam = 0
    link_valid = 0
    link_spam = 0
    users = set()
    episodes = set()
    per_record_errors = 0

    ts_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+07:00$")
    uid_re = re.compile(r"^[0-9a-f]{20}$")

    with open(DATASET_PATH, encoding="utf-8") as fin, \
         open(INPUTS_PATH, "w", newline="", encoding="utf-8") as finp, \
         open(LABELS_PATH, "w", newline="", encoding="utf-8") as flab:
        reader = csv.DictReader(fin)
        winp = csv.writer(finp)
        wlab = csv.writer(flab)
        winp.writerow(["text", "timestamp", "longitude", "latitude", "userid"])
        wlab.writerow(["is_spam", "category", "categories_extra", "spam_type"])

        for row in reader:
            total += 1
            if not row["text"] or not ts_re.match(row["timestamp"]) or not uid_re.match(row["userid"]):
                per_record_errors += 1
            users.add(row["userid"])
            episodes.add(row["episode_id"])
            reg_cnt[row["region"]] += 1
            author_cnt[row["author"]] += 1
            hr = int(row["timestamp"][11:13])

            if row["is_spam"] == "1":
                spam_cnt += 1
                spam_type_cnt[row["spam_type"]] += 1
                hour_spam[hr] += 1
                if row["has_phone"] == "1":
                    phone_spam += 1
                if row["has_link"] == "1":
                    link_spam += 1
            else:
                valid_cnt += 1
                cat_cnt[row["category"]] += 1
                hour_valid[hr] += 1
                if row["has_phone"] == "1":
                    phone_valid += 1
                if row["has_link"] == "1":
                    link_valid += 1

            if row["review_status"] in ("RELABELED_AGREE", "RELABELED_FIXED"):
                winp.writerow([row["text"], row["timestamp"], row["longitude"], row["latitude"], row["userid"]])
                wlab.writerow([row["is_spam"], row["category"], row["categories_extra"], row["spam_type"]])

    spam_rate = spam_cnt / total * 100
    phone_prec = phone_spam / max(1, phone_spam + phone_valid) * 100
    link_prec = link_spam / max(1, link_spam + link_valid) * 100

    # Check 3-6h spam rate
    h36_spam = sum(hour_spam[h] for h in range(3, 7))
    h36_total = h36_spam + sum(hour_valid[h] for h in range(3, 7))
    h36_rate = (h36_spam / max(1, h36_total)) * 100

    h_ds = sha256_file(DATASET_PATH)
    h_in = sha256_file(INPUTS_PATH)
    h_lb = sha256_file(LABELS_PATH)

    report = f"""# Báo cáo đóng băng bộ dữ liệu V10 (`data/v1`)

## 1. Tổng quan
- Tổng số bản ghi: **{total:,}**
- Tin hợp lệ (`is_spam = 0`): **{valid_cnt:,}** ({valid_cnt/total*100:.2f}%)
- Tin rác (`is_spam = 1`): **{spam_cnt:,}** ({spam_rate:.2f}%)
- Số `userid` duy nhất: **{len(users):,}**
- Số `episode_id` duy nhất: **{len(episodes):,}**
- Số tác giả: **{len(author_cnt)}**
- Lỗi định dạng từng tin: **{per_record_errors}**

## 2. Phân bố nhãn
### Loại rác (`spam_type`)
""" + "\n".join(f"- `{k}`: {v:,} ({v/spam_cnt*100:.2f}%)" for k, v in sorted(spam_type_cnt.items())) + """

### 9 nhóm vi phạm (`category` chính)
""" + "\n".join(f"- Nhóm `{k}`: {v:,} ({v/valid_cnt*100:.2f}%)" for k, v in sorted(cat_cnt.items())) + f"""

## 3. Kiểm tra luật tắt
- Precision của `has_phone = 1` cho rác: **{phone_prec:.2f}%** (ngưỡng ≤ 65%)
- Precision của `has_link = 1` cho rác: **{link_prec:.2f}%** (ngưỡng ≤ 65%)
- Tỷ lệ rác khung 3–6h sáng: **{h36_rate:.2f}%** (so với chung {spam_rate:.2f}%, tỷ lệ {h36_rate/spam_rate:.2f}x, ngưỡng ≤ 1.6x)

## 4. Mã băm SHA-256
- `dataset.csv`: `{h_ds}`
- `inputs.csv`: `{h_in}`
- `labels.csv`: `{h_lb}`
"""
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"Validation & export complete. Total={total}, Errors={per_record_errors}, Spam={spam_rate:.2f}%")
    print(f"Phone prec={phone_prec:.2f}%, Link prec={link_prec:.2f}%, 3-6h spam={h36_rate:.2f}%")

if __name__ == "__main__":
    main()
