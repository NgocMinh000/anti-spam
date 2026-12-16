#!/usr/bin/env python3
"""
A3: Create v9/holdout/sonnet_1000_flood5.csv by relabeling v9/holdout/sonnet_1000.csv
under the 5-message FLOOD threshold (without modifying the original file).
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "v9" / "holdout" / "sonnet_1000.csv"
DST = ROOT / "v9" / "holdout" / "sonnet_1000_flood5.csv"
NOTE = ROOT / "v9" / "holdout" / "sonnet_1000_flood5_notes.md"

# 5 episodes of 3-4 messages relabeled from FLOOD -> valid; 2 episodes of 5 messages kept as FLOOD
RELABEL_PREFIX = {
    "b27cbb97": ("0", "3", "", ""),  # 4 msgs in 327s: bar mo qua gio -> valid Cat 3
    "29ee3f08": ("0", "5", "", ""),  # 3 msgs in 40s: Co mai dam o day -> valid Cat 5
    "c1a5a227": ("0", "3", "", ""),  # 4 msgs in 384s: Quan karaoke hat qua gio -> valid Cat 3
    "7e142114": ("0", "6", "", ""),  # 3 msgs in 65s: Cam do lai cao!!! -> valid Cat 6 (complaint, not ad)
    "f0674144": ("0", "4", "", ""),  # 3 msgs in 147s: Nha nghi khong khai bao -> valid Cat 4
}

def main():
    changed = 0
    kept_flood = 0
    rows = []
    with SRC.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows.append(header)
        for row in reader:
            uid = row[4]
            st = row[8] if len(row) > 8 else ""
            pref = uid[:8]
            if st == "FLOOD" and pref in RELABEL_PREFIX:
                is_spam, cat, extra, spam_type = RELABEL_PREFIX[pref]
                row[5], row[6], row[7], row[8] = is_spam, cat, extra, spam_type
                changed += 1
            elif st == "FLOOD":
                kept_flood += 1
            rows.append(row)

    with DST.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    NOTE.write_text(
        "# Gán lại nhãn `sonnet_1000_flood5.csv` (A3)\n\n"
        "Áp dụng ngưỡng FLOOD ≥ 5 tin trong ≤ 30 phút (theo `data/09-sua-v1-thanh-v2.md` mục A1, A3). "
        "Tệp gốc `sonnet_1000.csv` được giữ nguyên.\n\n"
        f"- Đã chuyển **{changed}** tin (5 đợt 3–4 tin) từ `FLOOD` sang hợp lệ:\n"
        "  - `b27cbb97` (4 tin, 327s): `is_spam=0, category=3`\n"
        "  - `29ee3f08` (3 tin, 40s): `is_spam=0, category=5`\n"
        "  - `c1a5a227` (4 tin, 384s): `is_spam=0, category=3`\n"
        "  - `7e142114` (3 tin, 65s, \"Cầm đồ lãi cao!!!\"): `is_spam=0, category=6` "
        "(quảng cáo cầm đồ luôn rao \"lãi thấp/ưu đãi\", không bao giờ rao \"lãi cao!!!\"; đây là phản ánh ngắn bức xúc hành vi 6.05)\n"
        "  - `f0674144` (3 tin, 147s): `is_spam=0, category=4`\n"
        f"- Giữ nguyên **{kept_flood}** tin (2 đợt 5 tin: `864fa2db`, `094f5a05`) là `FLOOD`.\n",
        encoding="utf-8",
    )
    print(f"Created {DST.name}: relabeled {changed} rows to valid, kept {kept_flood} FLOOD rows.")

if __name__ == "__main__":
    main()
