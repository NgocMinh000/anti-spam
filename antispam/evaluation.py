"""Validation-only threshold selection and JSON-safe held-out metrics.

The positive class is spam. A positive prediction is always p >= threshold.
"""

import numpy as np
from sklearn.metrics import average_precision_score


# Strictly larger than 1 even if a downstream scorer uses float32.
NO_ALERTS = 1.01


def _arrays(y, p):
    y = np.asarray(y)
    p = np.asarray(p, dtype=float)
    if y.ndim != 1 or p.ndim != 1 or y.shape != p.shape:
        raise ValueError("Expected aligned one-dimensional labels and probabilities")
    if not np.all((y == 0) | (y == 1)):
        raise ValueError("Labels must be 0 or 1")
    if not np.all(np.isfinite(p) & (p >= 0) & (p <= 1)):
        raise ValueError("Probabilities must be finite and in [0, 1]")
    return y.astype(bool), p


def choose_threshold(y, p, max_fpr=0.01) -> float:
    """Maximize validation recall under an empirical false-positive rate cap.

    A full equal-score group must pass together. For equal recall prefer the
    highest threshold. Without both classes or any feasible true positives,
    decline to flag any records. This is not a bound on future error rates.
    """
    if not 0 <= max_fpr <= 1:
        raise ValueError("max_fpr must be in [0, 1]")
    y, p = _arrays(y, p)
    negatives = int((~y).sum())
    if not negatives or not y.any():
        return NO_ALERTS

    order = np.argsort(-p)
    scores = p[order]
    ends = np.flatnonzero(np.r_[scores[1:] != scores[:-1], True])
    tp = np.cumsum(y[order])[ends]
    fp = ends + 1 - tp
    feasible = (fp / negatives <= max_fpr) & (tp > 0)
    if not feasible.any():
        return NO_ALERTS
    # Sorted high to low, so argmax picks the most conservative equal optimum.
    best = np.argmax(np.where(feasible, tp, 0))
    return float(scores[ends[best]])


def metrics(y, p, threshold) -> dict:
    """Return counts, rates and probability quality. Undefined values are None."""
    y, p = _arrays(y, p)
    threshold = float(threshold)
    if not np.isfinite(threshold):
        raise ValueError("Threshold must be finite")
    flagged = p >= threshold
    tp = int((y & flagged).sum())
    fp = int((~y & flagged).sum())
    fn = int(y.sum()) - tp
    tn = len(y) - tp - fp - fn
    return {
        "n": len(y),
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "fpr": fp / (fp + tn) if fp + tn else None,
        "average_precision": (
            float(average_precision_score(y, p)) if y.any() and not y.all() else None
        ),
        "brier": float(np.mean((p - y) ** 2)) if len(y) else None,
    }


def subgroup_metrics(train_rows, test_rows, p, threshold) -> dict:
    """Evaluate overlapping slices relative to a fixed reference set.

    Inputs are normalized row dictionaries. 'Unseen' refers to exact text or
    user ID not present in train_rows, not to a new underlying incident.
    """
    users = set()
    texts = set()
    for row in train_rows:
        users.add(row["userid"])
        texts.add(row["text"])
    test_rows = list(test_rows)
    y, p = _arrays([r["label"] for r in test_rows], p)
    new_user = np.array([r["userid"] not in users for r in test_rows], dtype=bool)
    new_text = np.array([r["text"] not in texts for r in test_rows], dtype=bool)
    return {
        "unseen_user": metrics(y[new_user], p[new_user], threshold),
        "unseen_text": metrics(y[new_text], p[new_text], threshold),
        "unseen_both": metrics(y[new_user & new_text], p[new_user & new_text], threshold),
    }
