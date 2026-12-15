"""Write the V9 synthetic benchmark to artifacts/v9 (not tracked by Git).

    python -m v9.data.prepare            # 120.000 tin, seed mặc định
    python -m v9.data.prepare --n 5000 --out artifacts/v9-small
"""
import argparse
import csv
import json
from pathlib import Path

from .generate import AUDIT_FIELDS, INPUT_FIELDS, LABEL_FIELDS, generate, summary

ROOT = Path(__file__).resolve().parents[2]


def table(path, items, fields):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(items)


def main():
    p = argparse.ArgumentParser(description="Sinh bộ dữ liệu mô phỏng V9.")
    p.add_argument("--n", type=int, default=120_000)
    p.add_argument("--seed", type=int, default=20261215)
    p.add_argument("--spam-rate", type=float, default=0.15)
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--out", type=Path, default=ROOT / "artifacts/v9")
    a = p.parse_args()
    inputs, labels, audit = generate(a.n, a.seed, a.spam_rate, a.days)
    a.out.mkdir(parents=True, exist_ok=True)
    table(a.out / "inputs.csv", inputs, INPUT_FIELDS)
    table(a.out / "labels.csv", labels, LABEL_FIELDS)
    table(a.out / "audit.csv", audit, AUDIT_FIELDS)
    info = dict(args=dict(n=a.n, seed=a.seed, spam_rate=a.spam_rate, days=a.days), **summary(inputs, labels, audit))
    (a.out / "dataset.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("n", "spam", "users", "families", "families_shared_across_splits")}))


if __name__ == "__main__":
    main()
