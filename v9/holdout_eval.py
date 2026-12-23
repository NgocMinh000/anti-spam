"""Score an independent, hand-written holdout with already trained models.

Nothing is fitted here: each model replays the holdout in time order with an
empty behaviour store, exactly as `antispam predict` would.

    python -m v9.holdout_eval --csv v9/holdout/sonnet_1000.csv \
        --model tfidf-120k=artifacts/v9/run/model.joblib --out artifacts/holdout
"""
import argparse
import csv
import io
import json
import unicodedata
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, f1_score

from antispam.categories import CODES, NAMES
from antispam.data import load_csv
from antispam.model import Session, group_probs


def accentless(text):
    return not any(unicodedata.decomposition(c) or c in "đĐ" for c in text if c.isalpha() and ord(c) > 127)


def read(path):
    """Accept '|' as an extra-category separator as well as ';'."""
    raw = Path(path).read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(raw)))
    for r in rows:
        r["categories_extra"] = (r.get("categories_extra") or "").replace("|", ";")
    tmp = Path(path).with_suffix(".normalized.csv")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    try:
        return load_csv(tmp)
    finally:
        tmp.unlink()


def rate(num, den):
    return round(num / den, 4) if den else None


def evaluate(model, rows):
    out = Session(model).score(rows)
    cols = model.columns(rows)
    # Text-only view of the backend that sets the behaviour flag; groups as the model reports them.
    margins, probs = cols[model.flag_column], group_probs(cols, model.group_source)
    y = np.array([r["is_spam"] for r in rows], dtype=bool)
    p = np.array([o["spam_probability"] for o in out])
    flag = np.array([o["is_spam"] for o in out])
    margins = np.asarray(margins)
    res = {"n": len(rows), "spam_n": int(y.sum())}

    def block(pred, score):
        tp, fp = int((pred & y).sum()), int((pred & ~y).sum())
        fn = int(y.sum()) - tp
        return {"tp": tp, "fp": fp, "fn": fn, "recall": rate(tp, tp + fn), "fpr": rate(fp, int((~y).sum())),
                "precision": rate(tp, tp + fp), "ap": round(float(average_precision_score(y, score)), 4)}

    res["content"] = block(flag, p)
    risk = np.array([o["behavior"]["risk"] for o in out])
    res["behavior"] = block(np.array([o["behavior"]["suspicious"] for o in out]), risk)
    res["advisory"] = dict(Counter(o["advisory"]["level"] for o in out))
    res["text_only"] = block(margins > 0, margins)
    for t in model.texts:
        key = f"{t.prefix}_spam_logit"
        res[f"text_only_{t.prefix}"] = block(cols[key] > 0, cols[key])
    res["recall_by_type"] = {t: f"{int(flag[[r['spam_type'] == t for r in rows]].sum())}/{n}"
                             for t, n in sorted(Counter(r["spam_type"] for r in rows if r["is_spam"]).items())}
    res["decisions"] = dict(Counter(o["decision"] for o in out))
    res["alerts"] = dict(Counter(o["user_alert"]["level"] if isinstance(o["user_alert"], dict) else str(o["user_alert"])
                                 for o in out))

    legit = [i for i, r in enumerate(rows) if not r["is_spam"]]
    col = {c: j for j, c in enumerate(CODES)}
    truth = np.array([col[rows[i]["category"]] for i in legit])
    pred = probs[legit].argmax(1)
    in_set = np.array([CODES[pred[k]] in rows[i]["categories"] for k, i in enumerate(legit)])
    acc_mask = np.array([accentless(rows[i]["text"]) for i in legit])
    high = np.array([out[i]["category"]["confidence"] == "HIGH" for i in legit])
    conf = Counter((NAMES[CODES[t]], NAMES[CODES[q]]) for t, q in zip(truth, pred) if t != q)
    res["groups"] = {
        "n": len(legit),
        "accuracy": rate(int((pred == truth).sum()), len(legit)),
        "in_label_set": rate(int(in_set.sum()), len(legit)),
        "macro_f1": round(float(f1_score(truth, pred, labels=list(range(9)), average="macro", zero_division=0)), 4),
        "f1_per_group": dict(zip(CODES, np.round(f1_score(truth, pred, labels=list(range(9)), average=None,
                                                          zero_division=0), 3).tolist())),
        "accentless_n": int(acc_mask.sum()),
        "accentless_accuracy": rate(int((pred == truth)[acc_mask].sum()), int(acc_mask.sum())),
        "high_share": rate(int(high.sum()), len(legit)),
        "high_accuracy": rate(int((pred == truth)[high].sum()), int(high.sum())),
        "top_confusions": [f"{a} → {b}: {n}" for (a, b), n in conf.most_common(8)],
    }
    errors = {
        "false_negatives": [(rows[i]["spam_type"], round(float(p[i]), 3), rows[i]["text"])
                            for i in np.flatnonzero(y & ~flag)],
        "false_positives": [(rows[i]["category"], round(float(p[i]), 3), rows[i]["text"])
                            for i in np.flatnonzero(~y & flag)],
        "group_errors": [(NAMES[rows[i]["category"]], NAMES[CODES[pred[k]]], rows[i]["text"])
                         for k, i in enumerate(legit) if pred[k] != truth[k]],
    }
    return res, errors


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--model", action="append", required=True, metavar="TÊN=ĐƯỜNG_DẪN")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    rows = read(args.csv)
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for spec in args.model:
        name, path = spec.split("=", 1)
        res, errors = evaluate(joblib.load(path), rows)
        summary[name] = res
        (args.out / f"errors-{name}.json").write_text(json.dumps(errors, ensure_ascii=False, indent=1))
        print(name, json.dumps(res, ensure_ascii=False))
    (args.out / "holdout.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
