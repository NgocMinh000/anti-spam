"""Holdout diagnosis for a trained model (docs 13 § 5, step T1). Nothing is fitted here.

The holdout is replayed in time order, after optional history (e.g. the last day of the training
stream), as `antispam predict --history` would. Then:

- family permutation importance: the columns of one feature family are shuffled together
  across rows (one permutation per repeat) and FPR, recall and AP are measured again at the
  model's own threshold. Content families are measured on the content verdict, behaviour
  families on the behaviour risk (the model that reads them). A family whose shuffle *lowers*
  FPR is one that pushes false alarms up;
- the advisory: how many spam reports the content verdict missed are caught by the behaviour
  advisory, and how many legit reports receive it;
- bootstrap 95% intervals (rows resampled with replacement) for the stack and every
  text-only view, so that differences of one or two points can be judged.
"""
import numpy as np
from sklearn.metrics import average_precision_score, f1_score

from .categories import CODES, SPAM_TYPES
from .model import Session, group_probs
from .training import advisory_summary
from .vn import accent_ratio

SURFACE = ("length", "char_diversity", "digit_ratio", "upper_ratio", "accent_ratio")


def family(name, prefixes):
    for p in prefixes:
        if name.startswith(f"{p}_"):
            return f"text_{p}"
    if name.startswith("user_"):
        return "user"
    if name.startswith(("gps_", "near_")):
        return "place"
    if name.startswith(("exact_", "template_", "max_trigram")):
        return "duplicate"
    if name.startswith("sem_"):
        return "semantic"
    if name in SURFACE:
        return "surface"
    if name in ("sin_hour", "cos_hour"):
        return "time"
    return "other"


def families(names, prefixes):
    out = {}
    for j, name in enumerate(names):
        out.setdefault(family(name, prefixes), []).append(j)
    return out


def spam_metrics(y, p, threshold):
    flag = p >= threshold
    neg, pos = int((~y).sum()), int(y.sum())
    tp, fp = int((flag & y).sum()), int((flag & ~y).sum())
    return dict(recall=tp / pos if pos else None, fpr=fp / neg if neg else None,
                precision=tp / (tp + fp) if tp + fp else None,
                ap=float(average_precision_score(y, p)) if pos and neg else None)


def _interval(values):
    v = np.array([x for x in values if x is not None], dtype=float)
    if not len(v):
        return None
    lo, hi = np.percentile(v, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def bootstrap(y, scores, thresholds, n=1000, seed=0):
    """95% percentile intervals for every (name -> score array) at its threshold."""
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in scores}
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        for k, s in scores.items():
            draws[k].append(spam_metrics(y[idx], s[idx], thresholds[k]))
    return {k: {m: _interval([d[m] for d in v]) for m in ("recall", "fpr", "precision", "ap")}
            for k, v in draws.items()}


def diagnose(model, rows, repeats=20, n_boot=1000, seed=0, history=()):
    """history: earlier reports (unlabelled is fine) replayed before the holdout, so that the
    behaviour store does not start empty; nothing is measured on them."""
    if any(r.get("is_spam") is None for r in rows):
        raise ValueError("Chẩn đoán cần nhãn is_spam.")
    history = list(history)
    session = Session(model, history)
    raw, names, X, *_ = session.matrix(rows)
    y = np.array([r["is_spam"] for r in rows], dtype=bool)
    p, risk, combined = model.probabilities(X)
    targets = {"content": (0, model.threshold, model.content_names),
               "behavior": (1, model.behavior_threshold, model.behavior_names)}
    base = {t: spam_metrics(y, (p, risk)[k], thr) for t, (k, thr, _) in targets.items()}
    prefixes = [t.prefix for t in model.texts]
    rng = np.random.default_rng(seed)
    importance = {}
    for fam, cols in families(names, prefixes).items():
        hit = [t for t, (_, _, part) in targets.items() if any(names[j] in part for j in cols)]
        if not hit:
            continue                       # *_text_flag_* columns feed neither model
        target = hit[0]
        k, thr, _ = targets[target]
        deltas = []
        for _ in range(repeats):
            M = X.copy()
            M[:, cols] = X[rng.permutation(len(X))][:, cols]
            m = spam_metrics(y, model.probabilities(M)[k], thr)
            deltas.append({key: (m[key] - base[target][key])
                           if m[key] is not None and base[target][key] is not None else None for key in m})
        importance[fam] = dict(target=target, columns=[names[j] for j in cols], **{
            f"delta_{key}": dict(mean=round(float(np.mean(v)), 4), std=round(float(np.std(v)), 4))
            for key in base[target] if (v := [d[key] for d in deltas if d[key] is not None])})

    # Text-only views at margin 0 (the flag the behaviour store keeps), the content verdict,
    # the behaviour risk at its advisory threshold and the combined score (ranking only).
    scores = {"content": p, "behavior": risk, "combined": combined}
    thresholds = {"content": model.threshold, "behavior": model.behavior_threshold, "combined": model.threshold}
    for pre in prefixes:
        scores[f"text_only_{pre}"] = raw[f"{pre}_spam_logit"]
        thresholds[f"text_only_{pre}"] = 0.0
    point = {k: spam_metrics(y, s, thresholds[k]) for k, s in scores.items()}

    flag = p >= model.threshold
    advised = ~flag & (risk >= model.behavior_threshold)
    by_type = {t: dict(n=int(m.sum()), recall=round(float(flag[m].mean()), 4),
                       recall_with_advisory=round(float((flag | advised)[m].mean()), 4))
               for t in SPAM_TYPES if (m := np.array([r.get("spam_type") == t for r in rows])).any()}
    legit = [i for i, r in enumerate(rows) if not r["is_spam"] and r.get("categories")]
    groups = None
    if legit:
        probs = group_probs(raw, model.group_source)[legit]
        truth = [CODES.index(rows[i]["categories"][0]) for i in legit]
        pred = probs.argmax(1)
        groups = dict(n=len(legit), source=model.group_source,
                      accuracy=round(float((pred == np.array(truth)).mean()), 4),
                      macro_f1=round(float(f1_score(truth, pred, labels=list(range(len(CODES))),
                                                    average="macro", zero_division=0)), 4))
    accentless = np.array([accent_ratio(r["text"]) == 0 for r in rows])
    return dict(
        n=len(rows), spam_n=int(y.sum()), history_n=len(history), threshold=model.threshold,
        behavior_threshold=model.behavior_threshold, repeats=repeats, bootstrap_n=n_boot,
        metrics=point,
        intervals=bootstrap(y, scores, thresholds, n_boot, seed) if n_boot else None,
        advisory=advisory_summary(y, flag, risk >= model.behavior_threshold),
        accentless=dict(n=int(accentless.sum()), **spam_metrics(y[accentless], p[accentless], model.threshold))
        if accentless.any() else None,
        recall_by_type=by_type, groups=groups,
        permutation=dict(sorted(importance.items(), key=lambda kv: kv[1].get("delta_fpr", {}).get("mean", 0))))
