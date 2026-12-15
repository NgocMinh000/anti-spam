"""Fusion model and incremental scoring. Inputs are parsed rows in arrival order."""
from dataclasses import dataclass
from math import cos, pi, sin

import lightgbm as lgb
import numpy as np
from sklearn.linear_model import LogisticRegression

from .alerts import alert
from .behavior import BehaviorStore, sender_profile
from .categories import CODES, FALLBACK, NAMES
from .text import TextModel

TEXT_FEATURES = ("text_margin", *(f"group_p{c}" for c in CODES), "group_max",
                 "length", "char_diversity", "digit_ratio", "sin_hour", "cos_hour")


def fit_tree(X, y, names):
    dataset = lgb.Dataset(X, label=y, feature_name=list(names))
    return lgb.train(dict(objective="binary", learning_rate=0.05, num_leaves=15,
                          max_depth=5, min_data_in_leaf=15, num_threads=1,
                          deterministic=True, force_col_wise=True,
                          seed=42, verbosity=-1, device_type="cpu"),
                     dataset, num_boost_round=160)


def tree_scores(tree, X):
    return tree.predict(X, raw_score=True, num_threads=1)


def text_features(row, margin, groups):
    s = row["text"]
    angle = 2 * pi * ((row["timestamp"] + 25_200) % 86_400) / 86_400  # Vietnam local time
    values = [float(margin), *map(float, groups), float(max(groups)), len(s),
              len(set(s)) / max(len(s), 1), sum(c.isdigit() for c in s) / max(len(s), 1),
              sin(angle), cos(angle)]
    return dict(zip(TEXT_FEATURES, values))


def build_matrix(rows, margins, groups, store):
    """Observe rows in order. Return names, X, events and each sender's earlier events."""
    X, events, pasts, names = None, [], [], None
    for i, row in enumerate(rows):
        behaviour, event, past = store.observe(row, margins[i] > 0)
        f = text_features(row, margins[i], groups[i]) | behaviour
        if names is None:
            names = tuple(f)
            X = np.empty((len(rows), len(names)), dtype=np.float32)
        elif tuple(f) != names:
            raise ValueError("Lược đồ đặc trưng không nhất quán.")
        X[i] = list(f.values())
        events.append(event)
        pasts.append(past)
    return names, X, events, pasts


@dataclass
class Model:
    text: TextModel
    tree: lgb.Booster
    sigmoid: LogisticRegression
    names: tuple
    threshold: float
    review_threshold: float
    group_confidence: float
    group_extra_threshold: float
    kind: str

    def score(self, rows, history=(), explain=False):
        """Batch scoring. History is replayed through the model before the batch."""
        session = Session(self, history)
        return session.score(rows, explain)


def group_output(probs, confidence, extra):
    order = np.argsort(-probs, kind="stable")
    best = int(order[0])
    code = CODES[best]
    high = probs[best] >= confidence
    main = {"code": code, "name": NAMES[code], "score": float(probs[best]),
            "confidence": "HIGH" if high else "LOW"}
    if not high and code != FALLBACK:
        main["fallback"] = {"code": FALLBACK, "name": NAMES[FALLBACK]}
    secondary = [{"code": CODES[j], "name": NAMES[CODES[j]], "score": float(probs[j])}
                 for j in order[1:] if probs[j] >= extra]
    return main, secondary


class Session:
    """Keeps the behaviour store between calls. Reports must arrive in time order."""

    def __init__(self, model, history=()):
        self.model = model
        self.store = BehaviorStore()
        history = list(history)
        if history:
            self.score(history)

    def score(self, rows, explain=False):
        if not rows:
            return []
        model, store = self.model, self.store
        if ((store.last_ts is not None and rows[0]["timestamp"] < store.last_ts)
                or any(a["timestamp"] > b["timestamp"] for a, b in zip(rows, rows[1:]))):
            raise ValueError("Tin mới phải theo thứ tự thời gian và không sớm hơn lịch sử.")
        if tuple(model.tree.feature_name()) != model.names:
            raise ValueError("Phiên bản đặc trưng khác với mô hình.")
        margins, groups = model.text.transform([r["text"] for r in rows])
        start = store.seq
        names, X, events, pasts = build_matrix(rows, margins, groups, store)
        if names != model.names:
            raise ValueError("Phiên bản đặc trưng khác với mô hình.")
        p = model.sigmoid.predict_proba(tree_scores(model.tree, X).reshape(-1, 1))[:, 1]
        flags = p >= model.threshold
        for event, flag in zip(events, flags):
            event.suspected = bool(flag)
        contrib = model.tree.predict(X, pred_contrib=True, num_threads=1) if explain else None
        out = []
        for i, row in enumerate(rows):
            f = dict(zip(names, X[i].tolist()))
            flag = bool(flags[i])
            profile = sender_profile(pasts[i], row["timestamp"])
            main, secondary = group_output(groups[i], model.group_confidence, model.group_extra_threshold)
            result = {
                "seq": start + i,
                "timestamp": row["timestamp"],
                "is_spam": flag,
                "spam_probability": float(p[i]),
                "decision": ("SUSPECTED_SPAM" if flag else
                             "REVIEW" if p[i] >= model.review_threshold or not row["text"] else "ACCEPT"),
                "category": main,
                "categories_secondary": secondary,
                "user_stats": {k: profile[k] for k in ("1s", "1m", "1h", "24h")},
                "user_alert": alert(profile, flag),
                "duplicate_candidate": bool(row["text"] and (f["exact_n_24h"] or f["max_trigram_jaccard"] >= .9)),
                "history_limited": bool(f["history_limited"]),
                "verification_status": "UNVERIFIED",
                "model_kind": model.kind,
            }
            if explain:
                # Contributions to the raw tree score, not probability percentages.
                top = np.argsort(-np.abs(contrib[i, :-1]))[:4]
                result["top_features"] = [
                    {"name": names[j], "value": f[names[j]], "raw_contribution": float(contrib[i, j])}
                    for j in top if contrib[i, j] != 0]
            out.append(result)
        return out
