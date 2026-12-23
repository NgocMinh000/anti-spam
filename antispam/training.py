"""Chronological stacking, calibration, threshold and group-confidence selection, audit.

Split by arrival time (boundaries): warm-up 0–25%, stacker 25–70% (text columns out of sample
from four expanding windows), calibration 70–80%, validation 80–90%, test 90–100%.
With early stopping (default) the first half of calibration stops the trees and Platt
scaling is fitted on the second half.

Two trees are grown on the same rows (docs 13 § 9): the content tree on text columns and
surface statistics decides is_spam; the behaviour tree on sender, copy, place and B3 columns
gives the behaviour risk behind the advisory. Each has its own validation threshold.
"""
import os
from bisect import bisect_left
from time import perf_counter

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from .behavior import BehaviorStore
from .categories import CODES, NAMES, SPAM_TYPES
from .evaluation import (choose_group_confidence, choose_threshold, group_metrics, metrics,
                         subgroup_metrics)
from .model import (BASE_STATS, TEXT_STATS, Model, advisory_level, apply_scale, build_matrix, fit_tree,
                    group_probs, split_names, tree_scores, type_probs)
from .text import fit_text
from .vn import accent_ratio

GROUP_EXTRA = 0.5
BEHAVIOR_FPR = 0.01
ABLATIONS = {
    "no_user": ("user_",),
    "no_place": ("gps_", "near_"),
    "no_similarity": ("exact_", "template_", "max_trigram", "sem_"),
    "no_text": ("tfidf_", "nn_", "setfit_"),
    "no_surface": ("length", "char_diversity", "digit_ratio", "upper_ratio", "accent_ratio"),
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


def _ap(y, s):
    y = np.asarray(y)
    return round(float(average_precision_score(y, s)), 4) if y.any() and not y.all() else None


def _spread(x):
    med = float(np.median(x))
    iqr = float(np.subtract(*np.percentile(x, [75, 25])))
    return med, iqr if iqr > 1e-9 else 1.0


def prepare_training(rows, fits=(fit_text,), semantic=None, standardize=(), stats=BASE_STATS):
    """Out-of-sample text columns for every backend, the stacker matrix and the fitted models.

    fits: fit(rows) callables, each with a distinct column prefix. semantic: fit(rows) for B3,
    fitted on the warm-up rows only. standardize: prefixes whose spam logit is scaled per window.
    """
    a, b, c, d, e, f = boundaries(rows)
    y = np.array([r["is_spam"] for r in rows], dtype=np.int8)
    for name, lo, hi in [("khởi động", 0, a), ("huấn luyện cây", a, d),
                         ("hiệu chỉnh", d, e), ("chọn ngưỡng", e, f)]:
        if len(np.unique(y[lo:hi])) != 2:
            raise ValueError(f"Phần {name} thiếu một trong hai giá trị is_spam.")
    windows = [(a, b), (b, c), (c, d), (d, len(rows))]
    cols, models, folds = {}, {}, []
    for left, right in windows:
        seen = []
        for fit in fits:
            start = perf_counter()
            model = fit(rows[:left])
            prefix = model.prefix
            if prefix in seen:
                raise ValueError("Mỗi bộ mã hóa văn bản cần một tiền tố cột riêng (tùy chọn prefix=...).")
            seen.append(prefix)
            out = model.outputs(rows[left:right])
            for k, v in out.items():
                cols.setdefault(k, np.zeros(len(rows)))[left:right] = v
            logit = out[f"{prefix}_spam_logit"]
            folds.append(dict(backend=prefix, fit_n=left, score_n=right - left,
                              last_fit_ts=rows[left - 1]["timestamp"], first_score_ts=rows[left]["timestamp"],
                              text_ap=_ap(y[left:right], logit),
                              logit_median=round(float(np.median(logit)), 4),
                              logit_iqr=round(_spread(logit)[1], 4),
                              seconds=round(perf_counter() - start, 1)))
            models[prefix] = model
    prefixes = list(models)
    flag_column = "tfidf_spam_logit" if "tfidf" in models else f"{prefixes[0]}_spam_logit"
    flags = cols[flag_column] > 0          # the text flag kept by the behaviour store, unscaled

    # Per-window scaling (docs 13 § 3.5): stacker windows use their own spread, later rows use
    # the calibration window, which is scored by the final model as in production.
    scale, scaled = {}, dict(cols)
    for prefix in standardize:
        key = f"{prefix}_spam_logit"
        if key not in cols:
            raise ValueError(f"Không có cột {key} để chuẩn hóa.")
        z = cols[key].copy()
        for lo, hi in windows[:3]:
            m, s = _spread(cols[key][lo:hi])
            z[lo:hi] = (cols[key][lo:hi] - m) / s
        scale[key] = _spread(cols[key][d:e])
        z[d:] = (cols[key][d:] - scale[key][0]) / scale[key][1]
        scaled[key] = z

    sem_model, sems = None, None
    if semantic is not None:
        sem_model = semantic(rows[:a])
        sems = sem_model.encode(rows)
    names, X, _, _ = build_matrix(rows, scaled, flags, BehaviorStore(semantic=sem_model is not None), sems, stats)
    return dict(cuts=(a, b, c, d, e, f), y=y, cols=cols, folds=folds, names=names, X=X,
                texts=tuple(models[p] for p in prefixes), prefixes=prefixes, flag_column=flag_column,
                scale=scale, semantic=sem_model, stats=tuple(stats))


def _pick_groups(prefixes, cols, val, sets):
    """Group source with the best validation top-1 accuracy: one backend or their mean."""
    options = list(prefixes) + (["+".join(prefixes)] if len(prefixes) > 1 else [])
    primary = np.array([sets[i][0] for i in val])
    scores = {}
    for src in options:
        probs = group_probs({k: v[val] for k, v in cols.items()}, src)
        scores[src] = float((probs.argmax(1) == primary).mean()) if len(val) else 0.0
    return max(options, key=lambda s: (scores[s], -options.index(s))), scores


def _pick_types(prefixes, cols, rows, idx):
    """Spam-type source with the best validation accuracy on spam rows that carry a type."""
    have = [p for p in prefixes if f"{p}_type_p{SPAM_TYPES[0]}" in cols]
    if not have:
        return None, {}
    keep = [i for i in idx if rows[i]["is_spam"] and rows[i].get("spam_type") in SPAM_TYPES]
    truth = np.array([SPAM_TYPES.index(rows[i]["spam_type"]) for i in keep])
    scores = {}
    for p in have:
        probs = type_probs({k: v[keep] for k, v in cols.items()}, p)
        scores[p] = float((probs.argmax(1) == truth).mean()) if len(keep) else 0.0
    return max(have, key=lambda p: (scores[p], -have.index(p))), scores


def advisory_summary(y, content_flag, behavior_flag):
    """What the behaviour advisory adds to the content verdict on one labelled slice."""
    y = np.asarray(y, dtype=bool)
    content_flag, behavior_flag = np.asarray(content_flag, bool), np.asarray(behavior_flag, bool)
    advised = ~content_flag & behavior_flag
    levels = [advisory_level(c, b) for c, b in zip(content_flag, behavior_flag)]
    missed, legit = y & ~content_flag, ~y
    return dict(levels={k: levels.count(k) for k in dict.fromkeys(levels)},
                content_missed_spam=int(missed.sum()), advisory_on_missed_spam=int((advised & missed).sum()),
                advisory_on_legit=int((advised & legit).sum()), legit=int(legit.sum()),
                advisory_legit_rate=round(float((advised & legit).sum() / legit.sum()), 4) if legit.any() else None,
                recall_content=round(float(content_flag[y].mean()), 4) if y.any() else None,
                recall_with_advisory=round(float((content_flag | advised)[y].mean()), 4) if y.any() else None,
                behavior_recall=round(float(behavior_flag[y].mean()), 4) if y.any() else None,
                behavior_fpr=round(float(behavior_flag[legit].mean()), 4) if legit.any() else None)


def train(rows, kind="user_csv", max_fpr=0.01, ablate=False, group_target=0.9, text_backend=None,
          text_backends=None, semantic=None, standardize=(), tree_rounds="early", style_stats=False,
          behavior_fpr=BEHAVIOR_FPR):
    """text_backends: fit(rows) callables, e.g. [neural.backend("tfidf"), neural.backend("visobert")].
    text_backend (one callable) is kept for older callers. semantic: e.g. neural.fit_semantic.
    tree_rounds: "early" (stop on half the calibration window) or a fixed number such as 160.
    style_stats: also feed upper_ratio and accent_ratio to the tree (off by default, see model.py).
    behavior_fpr: validation false-alarm cap of the behaviour advisory, over all legit reports."""
    start = perf_counter()
    fits = list(text_backends or ([text_backend] if text_backend else [fit_text]))
    prep = prepare_training(rows, fits, semantic, standardize, TEXT_STATS if style_stats else BASE_STATS)
    a, b, c, d, e, f = prep["cuts"]
    y, cols, names, X = prep["y"], prep["cols"], prep["names"], prep["X"]
    early = tree_rounds == "early"
    mid = d + (e - d) // 2 if early else d          # Platt on [mid:e], early stopping on [d:mid]
    content_names, behavior_names = split_names(names, prep["prefixes"])
    cidx = [names.index(n) for n in content_names]
    bidx = [names.index(n) for n in behavior_names]
    report = dict(kind=kind, n=len(rows), spam_n=int(y.sum()), target_validation_fpr=max_fpr,
                  target_behavior_validation_fpr=behavior_fpr,
                  text_backends=[dict(name=getattr(fit, "backend_name", "tfidf"), prefix=m.prefix,
                                      options=getattr(fit, "backend_options", {}), info=getattr(m, "info", {}))
                                 for fit, m in zip(fits, prep["texts"])],
                  semantic=getattr(prep["semantic"], "info", None),
                  split_counts=dict(warmup=a, stack=d - a, early_stopping=mid - d, calibration=e - mid,
                                    validation=f - e, test=len(y) - f),
                  folds=prep["folds"], flag_column=prep["flag_column"],
                  logit_scale={k: [round(v, 4) for v in s] for k, s in prep["scale"].items()},
                  features=list(names), content_features=list(content_names),
                  behavior_features=list(behavior_names), models={}, threads=1,
                  allowed_cpus=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None)
    # Older reports had a single text_backend entry.
    report["text_backend"] = report["text_backends"][0]

    def evaluate(name, scores, cap=max_fpr):
        # Same disjoint tail partitions for every alternative. scores: n x k raw scores.
        scores = scores.reshape(len(y), -1)
        sig = LogisticRegression(max_iter=500).fit(scores[mid:e], y[mid:e])
        probs = sig.predict_proba(scores[e:])[:, 1]
        valid, test = probs[:f - e], probs[f - e:]
        threshold = choose_threshold(y[e:f], valid, cap)
        report["models"][name] = dict(validation=metrics(y[e:f], valid, threshold),
                                      test=metrics(y[f:], test, threshold))
        return sig, threshold, valid, test

    def grow(sub, sub_names):
        valid = (sub[d:mid], y[d:mid]) if early else None
        return fit_tree(sub[a:d], y[a:d], sub_names, rounds=tree_rounds, valid=valid)

    for prefix in prep["prefixes"]:
        evaluate(f"text_only_{prefix}", apply_scale(cols, prep["scale"])[f"{prefix}_spam_logit"])
    report["models"]["text_only"] = report["models"][f"text_only_{prep['prefixes'][0]}"]
    content_tree = grow(X[:, cidx], content_names)
    content_raw = tree_scores(content_tree, X[:, cidx])
    sigmoid, threshold, valid_p, test_p = evaluate("content", content_raw)
    review = min(0.20, threshold / 2)
    behavior_tree = grow(X[:, bidx], behavior_names)
    behavior_raw = tree_scores(behavior_tree, X[:, bidx])
    behavior_sigmoid, behavior_threshold, valid_b, test_b = evaluate("behavior", behavior_raw, behavior_fpr)
    combiner, _, _, _ = evaluate("combined", np.column_stack([content_raw, behavior_raw]))

    sets = _sets(rows)
    val = [i for i in range(e, f) if sets[i] and not y[i]]
    group_source, group_scores = _pick_groups(prep["prefixes"], cols, val, sets)
    type_source, type_scores = _pick_types(prep["prefixes"], cols, rows, range(e, f))
    groups = group_probs(cols, group_source)
    confidence = choose_group_confidence([sets[i][0] for i in val], groups[val], group_target)
    model = Model(prep["texts"], content_tree, sigmoid, behavior_tree, behavior_sigmoid, combiner, names,
                  content_names, behavior_names, threshold, review, behavior_threshold, confidence, GROUP_EXTRA,
                  kind, flag_column=prep["flag_column"], group_source=group_source, type_source=type_source,
                  scale=prep["scale"], semantic=prep["semantic"])

    test_rows = rows[f:]
    legit = [i for i in range(f, len(rows)) if sets[i] and not y[i]]
    flagged = test_p >= threshold
    advised = (~flagged) & (test_b >= behavior_threshold)
    per_group = {}
    for code in CODES:
        idx = [i - f for i in legit if rows[i]["category"] == code]
        per_group[str(code)] = dict(name=NAMES[code], legit_n=len(idx),
                                    false_spam=int(flagged[idx].sum()) if idx else 0)
    by_type = {}
    for t in SPAM_TYPES:
        idx = [i - f for i in range(f, len(rows)) if y[i] and rows[i].get("spam_type") == t]
        if idx:
            by_type[t] = dict(n=len(idx), recall=round(float(flagged[idx].mean()), 4),
                              recall_with_advisory=round(float((flagged | advised)[idx].mean()), 4))
    accentless = [i - f for i in range(f, len(rows)) if rows[i]["text"] and accent_ratio(rows[i]["text"]) == 0]
    report.update(
        review_threshold=review, behavior_threshold=behavior_threshold,
        n_trees=content_tree.num_trees(), best_iteration=content_tree.best_iteration or content_tree.num_trees(),
        behavior_trees=behavior_tree.best_iteration or behavior_tree.num_trees(),
        sigmoid_slope=float(sigmoid.coef_[0, 0]), combiner_coef=[round(float(v), 4) for v in combiner.coef_[0]],
        advisory=dict(validation=advisory_summary(y[e:f], valid_p >= threshold, valid_b >= behavior_threshold),
                      test=advisory_summary(y[f:], flagged, test_b >= behavior_threshold)),
        test_slices=subgroup_metrics(rows[:d], test_rows, test_p, threshold),
        test_accentless=metrics(y[f:][accentless], test_p[accentless], threshold) if accentless else None,
        test_recall_by_type=by_type,
        false_spam_by_group=per_group,
        spam_types=dict(source=type_source, validation_accuracy=type_scores),
        groups=dict(source=group_source, source_validation_accuracy=group_scores,
                    target_accuracy=group_target, confidence=confidence, extra_threshold=GROUP_EXTRA,
                    validation=group_metrics([sets[i] for i in val], groups[val], confidence, GROUP_EXTRA),
                    test=group_metrics([sets[i] for i in legit], groups[legit], confidence, GROUP_EXTRA)))
    if ablate:
        # Drop one family at a time. The scoring model is unchanged.
        families = dict(ABLATIONS, no_text=tuple(f"{p}_" for p in prep["prefixes"]))
        if len(prep["prefixes"]) > 1:
            families |= {f"no_{p}": (f"{p}_",) for p in prep["prefixes"]}
        # Each family is dropped from the model that holds it: content columns from the content
        # tree (scored as content), behaviour columns from the behaviour tree (scored as behaviour).
        for title, excluded in families.items():
            for part, part_names, cap in (("content", content_names, max_fpr),
                                          ("behavior", behavior_names, behavior_fpr)):
                keep = [k for k in part_names if not k.startswith(excluded)]
                if len(keep) == len(part_names) or not keep:
                    continue
                sub = X[:, [names.index(k) for k in keep]]
                evaluate(f"{part}_{title}", tree_scores(grow(sub, keep), sub), cap)
    report["elapsed_seconds"] = round(perf_counter() - start, 3)
    return model, report
