"""Chronological stacking, calibration, validation and final audit."""
import os
from bisect import bisect_left
from time import perf_counter

import numpy as np
from sklearn.linear_model import LogisticRegression

from .context import Context
from .evaluation import choose_threshold, metrics, subgroup_metrics
from .model import Model, fit_text, fit_tree, matrix, tree_scores


def boundaries(rows):
    # Move cuts left to exclude all rows with the same UTC second.
    ts = [r["timestamp"] for r in rows]
    if not ts or any(b < a for a, b in zip(ts, ts[1:])):
        raise ValueError("Cần danh sách tin theo thứ tự thời gian.")
    cuts = [bisect_left(ts, ts[len(ts) * p // 100]) for p in (25, 40, 55, 70, 80, 90)]
    if len(set([0, *cuts, len(ts)])) != 8:
        raise ValueError("Không đủ mốc thời gian khác nhau cho các phần dữ liệu.")
    return cuts


def prepare_training(rows):
    a, b, c, d, e, f = boundaries(rows)
    y = np.array([r["label"] for r in rows], dtype=np.int8)
    texts = [r["text"] for r in rows]
    for name, lo, hi in [("khởi động", 0, a), ("huấn luyện cây", a, d),
                         ("hiệu chỉnh", d, e), ("chọn ngưỡng", e, f)]:
        if len(np.unique(y[lo:hi])) != 2:
            raise ValueError(f"Phần {name} thiếu một trong hai nhãn 0/1.")
    # Warmup rows seed Context but never train the stack with in-sample scores.
    margins = np.zeros(len(rows))
    folds = []
    for left, right in [(a, b), (b, c), (c, d), (d, len(rows))]:
        text = fit_text(texts[:left], y[:left])
        margins[left:right] = text.decision_function(texts[left:right])
        folds.append(dict(fit_n=left, score_n=right-left,
                          last_fit_ts=rows[left-1]["timestamp"],
                          first_score_ts=rows[left]["timestamp"]))
    names, X = matrix(rows, margins, Context())
    return (a, b, c, d, e, f), y, margins, folds, names, X, text


def train(rows, kind="user_csv", max_fpr=0.01, ablate=False):
    start = perf_counter()
    (a, b, c, d, e, f), y, margins, folds, names, X, text = prepare_training(rows)
    report = dict(kind=kind, n=len(rows), spam_n=int(y.sum()), target_validation_fpr=max_fpr,
                  split_counts=dict(warmup=a, stack=d-a, calibration=e-d,
                                    validation=f-e, test=len(y)-f),
                  folds=folds, features=list(names), models={}, threads=1,
                  allowed_cpus=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None)

    def evaluate(name, scores):
        # Use the same three disjoint tail partitions for every alternative.
        sig = LogisticRegression(max_iter=200).fit(scores[d:e, None], y[d:e])
        probs = sig.predict_proba(scores[e:, None])[:, 1]
        valid, test = probs[:f-e], probs[f-e:]
        threshold = choose_threshold(y[e:f], valid, max_fpr)
        report["models"][name] = dict(validation=metrics(y[e:f], valid, threshold),
                                      test=metrics(y[f:], test, threshold))
        return sig, threshold, test

    evaluate("text_only", margins)
    tree = fit_tree(X[a:d], y[a:d], names)
    sigmoid, threshold, test_p = evaluate("stack", tree_scores(tree, X))
    review = min(0.20, threshold / 2)
    model = Model(text, tree, sigmoid, names, threshold, review, kind)
    report.update(review_threshold=review, n_trees=tree.num_trees(),
                  sigmoid_slope=float(sigmoid.coef_[0,0]),
                  test_slices=subgroup_metrics(rows[:d], rows[f:], test_p, threshold))
    if ablate:
        # Drop one family at a time. No change to the model used for scoring.
        for title, excluded in {
            "no_user": ("user_",),
            "no_spatial": ("gps_", "nearby_"),
            "no_similarity": ("template_", "exact_", "max_trigram", "user_exact",
                              "user_duplicate", "nearby_same_template"),
            "no_text_classifier": ("text_margin",),
        }.items():
            idx = [j for j, k in enumerate(names) if not k.startswith(excluded)]
            sub = X[:, idx]
            candidate = fit_tree(sub[a:d], y[a:d], [names[j] for j in idx])
            evaluate(title, tree_scores(candidate, sub))
    report["elapsed_seconds"] = round(perf_counter()-start, 3)
    return model, report
