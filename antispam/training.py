"""Chronological stacking, calibration, threshold and group-confidence selection, audit."""
import os
from bisect import bisect_left
from time import perf_counter

import numpy as np
from sklearn.linear_model import LogisticRegression

from .behavior import BehaviorStore
from .categories import CODES, NAMES
from .evaluation import (choose_group_confidence, choose_threshold, group_metrics, metrics,
                         subgroup_metrics)
from .model import Model, build_matrix, fit_tree, tree_scores
from .text import fit_text

GROUP_EXTRA = 0.5
ABLATIONS = {
    "no_user": ("user_",),
    "no_place": ("gps_", "near_"),
    "no_similarity": ("exact_", "template_", "max_trigram"),
    "no_text": ("text_margin", "group_"),
    "no_time": ("sin_hour", "cos_hour"),
}


def boundaries(rows):
    # Move cuts left to exclude all rows with the same UTC second.
    ts = [r["timestamp"] for r in rows]
    if not ts or any(b < a for a, b in zip(ts, ts[1:])):
        raise ValueError("Cần danh sách tin theo thứ tự thời gian.")
    cuts = [bisect_left(ts, ts[len(ts) * p // 100]) for p in (25, 40, 55, 70, 80, 90)]
    if len(set([0, *cuts, len(ts)])) != 8:
        raise ValueError("Không đủ mốc thời gian khác nhau cho các phần dữ liệu.")
    return cuts


def _sets(rows):
    """Category codes to column indices, primary first; empty for uncategorised rows."""
    return [tuple(CODES.index(c) for c in r["categories"]) for r in rows]


def prepare_training(rows, fit=fit_text):
    a, b, c, d, e, f = boundaries(rows)
    y = np.array([r["is_spam"] for r in rows], dtype=np.int8)
    texts = [r["text"] for r in rows]
    cats = [r["categories"] for r in rows]
    for name, lo, hi in [("khởi động", 0, a), ("huấn luyện cây", a, d),
                         ("hiệu chỉnh", d, e), ("chọn ngưỡng", e, f)]:
        if len(np.unique(y[lo:hi])) != 2:
            raise ValueError(f"Phần {name} thiếu một trong hai giá trị is_spam.")
    # Text scores for later rows always come from a model fit on earlier rows only.
    margins = np.zeros(len(rows))
    groups = np.zeros((len(rows), len(CODES)))
    folds = []
    for left, right in [(a, b), (b, c), (c, d), (d, len(rows))]:
        fold_start = perf_counter()
        text = fit(texts[:left], y[:left], cats[:left])
        margins[left:right], groups[left:right] = text.transform(texts[left:right])
        folds.append(dict(fit_n=left, score_n=right - left,
                          last_fit_ts=rows[left - 1]["timestamp"],
                          first_score_ts=rows[left]["timestamp"],
                          seconds=round(perf_counter() - fold_start, 1)))
    names, X, _, _ = build_matrix(rows, margins, groups, BehaviorStore())
    return (a, b, c, d, e, f), y, margins, groups, folds, names, X, text


def train(rows, kind="user_csv", max_fpr=0.01, ablate=False, group_target=0.9, text_backend=None):
    """text_backend: a fit(texts, is_spam, categories) callable, e.g. neural.backend("phobert")."""
    start = perf_counter()
    fit = text_backend or fit_text
    (a, b, c, d, e, f), y, margins, groups, folds, names, X, text = prepare_training(rows, fit)
    report = dict(kind=kind,
                  text_backend=dict(name=getattr(fit, "backend_name", "tfidf"),
                                    options=getattr(fit, "backend_options", {}),
                                    info=getattr(text, "info", {})), n=len(rows), spam_n=int(y.sum()), target_validation_fpr=max_fpr,
                  split_counts=dict(warmup=a, stack=d - a, calibration=e - d, validation=f - e, test=len(y) - f),
                  folds=folds, features=list(names), models={}, threads=1,
                  allowed_cpus=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None)

    def evaluate(name, scores):
        # Same three disjoint tail partitions for every alternative.
        sig = LogisticRegression(max_iter=200).fit(scores[d:e, None], y[d:e])
        probs = sig.predict_proba(scores[e:, None])[:, 1]
        valid, test = probs[:f - e], probs[f - e:]
        threshold = choose_threshold(y[e:f], valid, max_fpr)
        report["models"][name] = dict(validation=metrics(y[e:f], valid, threshold),
                                      test=metrics(y[f:], test, threshold))
        return sig, threshold, test

    evaluate("text_only", margins)
    tree = fit_tree(X[a:d], y[a:d], names)
    sigmoid, threshold, test_p = evaluate("stack", tree_scores(tree, X))
    review = min(0.20, threshold / 2)

    # Group confidence is chosen on validation rows that carry a category.
    sets = _sets(rows)
    val = [i for i in range(e, f) if sets[i] and not y[i]]
    confidence = choose_group_confidence([sets[i][0] for i in val], groups[val], group_target)
    model = Model(text, tree, sigmoid, names, threshold, review, confidence, GROUP_EXTRA, kind)

    test_rows = rows[f:]
    legit = [i for i in range(f, len(rows)) if sets[i] and not y[i]]
    flagged = test_p >= threshold
    per_group = {}
    for code in CODES:
        idx = [i - f for i in legit if rows[i]["category"] == code]
        per_group[str(code)] = dict(name=NAMES[code], legit_n=len(idx),
                                    false_spam=int(flagged[idx].sum()) if idx else 0)
    report.update(
        review_threshold=review, n_trees=tree.num_trees(), sigmoid_slope=float(sigmoid.coef_[0, 0]),
        test_slices=subgroup_metrics(rows[:d], test_rows, test_p, threshold),
        false_spam_by_group=per_group,
        groups=dict(target_accuracy=group_target, confidence=confidence, extra_threshold=GROUP_EXTRA,
                    validation=group_metrics([sets[i] for i in val], groups[val], confidence, GROUP_EXTRA),
                    test=group_metrics([sets[i] for i in legit], groups[legit], confidence, GROUP_EXTRA)))
    if ablate:
        # Drop one family at a time. The scoring model is unchanged.
        for title, excluded in ABLATIONS.items():
            idx = [j for j, k in enumerate(names) if not k.startswith(excluded)]
            sub = X[:, idx]
            candidate = fit_tree(sub[a:d], y[a:d], [names[j] for j in idx])
            evaluate(title, tree_scores(candidate, sub))
    report["elapsed_seconds"] = round(perf_counter() - start, 3)
    return model, report
