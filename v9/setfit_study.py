"""SetFit study: text-only quality and generalisation to unseen phrasing, against TF-IDF.

    python -m v9.data.prepare --n 20000 --days 60 --out artifacts/v9-mid
    TQDM_DISABLE=1 python -m v9.setfit_study --data artifacts/v9-mid

Writes <data>/study/study.json. Synthetic data: compare encoders with each other, do not read
the numbers as accuracy on real reports.

Part A (in-distribution, chronological): heads learn on the first 70% of the stream, the
regularisation C is chosen on 70-80%, metrics are on the last 20%.
Part B (unseen phrasing): for every group, one behaviour phrasing in three is removed from
training; test rows are the later legitimate reports written with those phrasings.
"""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
from time import perf_counter
import unicodedata
import warnings

import numpy as np
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score

from antispam.categories import CODES
from antispam.data import load_csv
from antispam.neural import _heads, backend
from antispam.text import fit_text, make_vectorizer
from antispam.training import boundaries

ROOT = Path(__file__).resolve().parents[1]
MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
BKAI = "bkai-foundation-models/vietnamese-bi-encoder"
C_GRID = (1, 10, 100)
# Contrastive budgets: a small one that fits a 4-core CPU, a larger one for a Colab T4.
TUNED = {"cpu": [("minilm-setfit", dict(body=MINILM, samples_per_label=32, num_iterations=5))],
         "gpu": [("minilm-setfit", dict(body=MINILM, samples_per_label=64, num_iterations=20)),
                 ("bkai-setfit", dict(body=BKAI, samples_per_label=64, num_iterations=20))]}


def accentless(text):
    """True when the text carries no Vietnamese diacritic (typed without accents)."""
    return "đ" not in text.lower() and not any(unicodedata.combining(ch)
                                                for ch in unicodedata.normalize("NFD", text))


def score(text_model, rows):
    margins, probs = text_model.transform([r["text"] for r in rows])
    return np.asarray(margins, dtype=float), np.asarray(probs, dtype=float)


def spam_metrics(rows, margins):
    y = np.array([r["is_spam"] for r in rows])
    legit = margins[y == 0]
    cut = np.quantile(legit, 0.99)  # recall at 1% FPR on these rows (ranking measure)
    types = {}
    for t in sorted({r["spam_type"] for r in rows if r["spam_type"]}):
        idx = [i for i, r in enumerate(rows) if r["spam_type"] == t]
        types[t] = round(float((margins[idx] > cut).mean()), 4)
    no_flood = np.array([r["spam_type"] != "FLOOD" for r in rows])
    return dict(n=len(rows), spam_n=int(y.sum()),
                ap=round(average_precision_score(y, margins), 4),
                auc=round(roc_auc_score(y, margins), 4),
                recall_at_1pct_fpr=round(float((margins[y == 1] > cut).mean()), 4),
                ap_without_flood=round(average_precision_score(y[no_flood], margins[no_flood]), 4),
                recall_at_1pct_fpr_by_type=types)


def group_metrics(rows, probs):
    """Rows are legitimate reports with a category; top-1 is compared to the primary group."""
    true = np.array([CODES.index(r["category"]) for r in rows])
    rank = np.argsort(-probs, axis=1)
    top1 = rank[:, 0]
    sets = [{CODES.index(c) for c in r["categories"]} for r in rows]
    out = dict(n=len(rows),
               accuracy=round(float((top1 == true).mean()), 4),
               accuracy_in_label_set=round(float(np.mean([t in s for t, s in zip(top1, sets)])), 4),
               top2=round(float(np.mean([true[i] in rank[i, :2] for i in range(len(rows))])), 4),
               macro_f1=round(float(f1_score(true, top1, average="macro", labels=range(len(CODES)))), 4))
    out["f1_per_group"] = {str(CODES[j]): round(float(v), 3) for j, v in enumerate(
        f1_score(true, top1, average=None, labels=range(len(CODES)), zero_division=0))}
    for name, mask in (("accentless", [accentless(r["text"]) for r in rows]),
                       ("short_40", [len(r["text"]) <= 40 for r in rows])):
        mask = np.array(mask)
        out[f"accuracy_{name}"] = (round(float((top1[mask] == true[mask]).mean()), 4) if mask.any() else None)
        out[f"n_{name}"] = int(mask.sum())
    return out


def legit(rows):
    return [r for r in rows if not r["is_spam"] and r["category"]]


def evaluate(name, model, val, test, seconds):
    vm, vp = score(model, val)
    start = perf_counter()
    tm, tp = score(model, test)
    per_text = (perf_counter() - start) / len(test) * 1000
    lv, lt = legit(val), legit(test)
    vg = score(model, lv)[1] if lv else None
    tg = score(model, lt)[1]
    return dict(name=name, fit_seconds=round(seconds, 1), score_ms_per_text=round(per_text, 3),
                validation=dict(ap=round(average_precision_score([r["is_spam"] for r in val], vm), 4),
                                group_accuracy=group_metrics(lv, vg)["accuracy"] if lv else None),
                spam=spam_metrics(test, tm), groups=group_metrics(lt, tg))


def with_heads(text, train, C, hybrid):
    """Same body, new logistic heads (no re-encoding: embeddings are cached on the model)."""
    texts = [r["text"] for r in train]
    model = replace(text, vectorizer=make_vectorizer().fit(texts) if hybrid else None)
    model.spam, model.groups = _heads(model.features(texts), [r["is_spam"] for r in train],
                                      [r["categories"] for r in train], C=C)
    model.info = dict(text.info, head_c=C, hybrid=hybrid)
    return model


def body_family(prefix, fit, train, val, test, results):
    """Fit one body, then choose C on validation for embedding-only and hybrid heads."""
    start = perf_counter()
    base = fit([r["text"] for r in train], [r["is_spam"] for r in train], [r["categories"] for r in train])
    seconds = perf_counter() - start
    for hybrid in (False, True):
        candidates = []
        for C in C_GRID:
            start = perf_counter()
            model = with_heads(base, train, C, hybrid)
            res = evaluate(f"{prefix}{'+tfidf' if hybrid else ''} C={C}", model, val, test,
                           seconds + perf_counter() - start)
            candidates.append(res)
            print(json.dumps({k: res[k] for k in ("name", "validation")}, ensure_ascii=False), flush=True)
        # Pick by validation AP plus validation group accuracy (both on the 70-80% slice).
        best = max(candidates, key=lambda r: r["validation"]["ap"] + (r["validation"]["group_accuracy"] or 0))
        best["chosen_c"] = True
        results.extend(candidates)
    return base


def part_a(rows, out, budget="cpu"):
    a, b, c, d, e, f = boundaries(rows)
    train, val, test = rows[:d], rows[d:e], rows[e:]
    results = []
    start = perf_counter()
    tfidf = fit_text([r["text"] for r in train], [r["is_spam"] for r in train], [r["categories"] for r in train])
    results.append(evaluate("tfidf", tfidf, val, test, perf_counter() - start))
    print(json.dumps(results[-1]["spam"]["ap"]), flush=True)
    body_family("minilm-frozen", backend("setfit", body=MINILM, num_iterations=0), train, val, test, results)
    body_family("bkai-frozen", backend("setfit", body=BKAI, num_iterations=0), train, val, test, results)
    for prefix, options in TUNED[budget]:
        body_family(prefix, backend("setfit", **options), train, val, test, results)
    return dict(train_n=len(train), validation_n=len(val), test_n=len(test), results=results)


def part_b(rows, audit, budget="cpu"):
    """Hold out every third behaviour phrasing per group (family = report|group|behaviour|...)."""
    def held(i):
        fam = audit[i]["family"].split("|")
        return fam[0] == "report" and int(fam[2]) % 3 == 2

    a, b, c, d, e, f = boundaries(rows)
    train = [r for i, r in enumerate(rows[:d]) if not held(i)]
    unseen = [r for i, r in enumerate(rows[d:], d) if held(i) and not r["is_spam"] and r["category"]]
    seen = [r for i, r in enumerate(rows[d:], d)
            if not held(i) and not r["is_spam"] and r["category"] and audit[i]["family"].startswith("report")]
    texts, y, cats = [r["text"] for r in train], [r["is_spam"] for r in train], [r["categories"] for r in train]
    results = []
    fits = [("tfidf", lambda: fit_text(texts, y, cats))]
    bodies = [("minilm-frozen", backend("setfit", body=MINILM, num_iterations=0)),
              ("bkai-frozen", backend("setfit", body=BKAI, num_iterations=0))]
    bodies += [(prefix, backend("setfit", **options)) for prefix, options in TUNED[budget]]
    for prefix, fit in bodies:
        fits.append((prefix, lambda fit=fit: fit(texts, y, cats)))
    for name, make in fits:
        start = perf_counter()
        model = make()
        seconds = perf_counter() - start
        variants = [(name, model)]
        if name != "tfidf":
            variants = [(f"{name} C={C}", with_heads(model, train, C, False)) for C in C_GRID]
            variants += [(f"{name}+tfidf C={C}", with_heads(model, train, C, True)) for C in C_GRID]
        for label, m in variants:
            res = dict(name=label, fit_seconds=round(seconds, 1),
                       seen=group_metrics(seen, score(m, seen)[1]),
                       unseen=group_metrics(unseen, score(m, unseen)[1]))
            results.append(res)
            print(json.dumps({"name": label, "seen": res["seen"]["accuracy"],
                              "unseen": res["unseen"]["accuracy"]}), flush=True)
    return dict(train_n=len(train), seen_n=len(seen), unseen_n=len(unseen), results=results)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=ROOT / "artifacts/v9-mid")
    p.add_argument("--parts", default="a,b")
    p.add_argument("--budget", choices=sorted(TUNED), default="cpu", help="Contrastive tuning budget")
    args = p.parse_args()
    warnings.filterwarnings("ignore")
    rows = load_csv(args.data / "inputs.csv", labels=args.data / "labels.csv")
    with (args.data / "audit.csv").open(encoding="utf-8") as f:
        audit = list(csv.DictReader(f))
    assert len(audit) == len(rows)
    out = args.data / "study"
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    path = out / "study.json"
    if path.exists():
        report = json.loads(path.read_text())
    for part in args.parts.split(","):
        report[part] = part_a(rows, out, args.budget) if part == "a" else part_b(rows, audit, args.budget)
        report[part]["budget"] = args.budget
        path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(path)


if __name__ == "__main__":
    main()
