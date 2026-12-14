"""Two-stage CPU model. Public scoring input is a sorted list of parsed rows."""
from dataclasses import dataclass
from itertools import groupby
import re
import unicodedata

import lightgbm as lgb
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.linear_model import LogisticRegression

from .context import Context


def fit_text(texts, labels):
    # A zero score for an unseen vocabulary is handled by the learned intercept.
    union = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=2,
                                 max_features=120_000, sublinear_tf=True, dtype=np.float32)),
        ("word", TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b",
                                 min_df=2, max_features=80_000, sublinear_tf=True,
                                 dtype=np.float32)),
    ], n_jobs=1)
    return make_pipeline(union, LogisticRegression(max_iter=300, random_state=42)).fit(
        texts, labels)


def fit_tree(X, y, names):
    dataset = lgb.Dataset(X, label=y, feature_name=list(names))
    return lgb.train(dict(objective="binary", learning_rate=0.05, num_leaves=15,
                          max_depth=5, min_data_in_leaf=15, num_threads=1,
                          deterministic=True, force_col_wise=True,
                          seed=42, verbosity=-1, device_type="cpu"),
                     dataset, num_boost_round=160)


def tree_scores(tree, X):
    return tree.predict(X, raw_score=True, num_threads=1)


def feature_row(row, margin, ctx):
    s = row["text"]
    return {"text_margin": float(margin), "length": len(s),
            "char_diversity": len(set(s)) / max(len(s), 1), **ctx.features(row)}


def signals(rows, margins, ctx):
    """Never insert any member of a timestamp group until the group is scored."""
    if len(rows) != len(margins):
        raise ValueError("Thiếu điểm văn bản.")
    last = None
    for ts, batch in groupby(zip(rows, margins), key=lambda pair: pair[0]["timestamp"]):
        if last is not None and ts < last:
            raise ValueError("Dữ liệu phải được sắp xếp theo thời gian.")
        group = list(batch)
        for row, margin in group:
            yield feature_row(row, margin, ctx)
        for row, _ in group:
            ctx.add(row)
        last = ts


def matrix(rows, margins, ctx):
    it = signals(rows, margins, ctx)
    first = next(it)
    names = tuple(first)
    X = np.empty((len(rows), len(names)), dtype=np.float32)
    X[0] = list(first.values())
    for i, d in enumerate(it, 1):
        if tuple(d) != names:
            raise ValueError("Lược đồ đặc trưng không nhất quán.")
        X[i] = list(d.values())
    return names, X


# Operational cue only. Independent of training labels and probability.
_URGENT = re.compile(r"\b(cuu (toi|voi|nguoi|em|giup)|cap cuu|khan cap|chay (nha|lon|no|rung)|"
                     r"(dang|bi|co dam) chay|hoa hoan|duoi nuoc|mac ket|bat tinh|"
                     r"nguy hiem tinh mang|tai nan|co nguoi bi thuong|sap nha)\b")


def urgency_hint(text):
    s = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return bool(_URGENT.search("".join(c for c in s if not unicodedata.combining(c))))


@dataclass
class Model:
    text: object
    tree: lgb.Booster
    sigmoid: LogisticRegression
    names: tuple
    threshold: float
    review_threshold: float
    kind: str
    expert_keys: tuple = ()
    expert_revisions: tuple = ()

    def score(self, rows, history=(), explain=False):
        """Causal batch scoring. History is optional and must strictly precede input."""
        return Session(self, history).score(rows, explain)


class Session:
    """In-memory incremental inference. Hold the last second out across calls."""
    def __init__(self, model, history=(), experts=None):
        self.model = model
        self.experts = experts
        self.context = Context()
        self.history_end = None
        self.pending = []
        for row in history:
            self.context.add(row)
            self.history_end = row["timestamp"]

    def score(self, rows, explain=False):
        if not rows:
            return []
        model = self.model
        t = rows[0]["timestamp"]
        if ((self.history_end is not None and t <= self.history_end)
                or (self.pending and t < self.pending[0]["timestamp"])
                or any(a["timestamp"] > b["timestamp"] for a,b in zip(rows,rows[1:]))):
            raise ValueError("Lịch sử phải có trước lô tin và tin mới phải theo thời gian.")
        margins = model.text.decision_function([r["text"] for r in rows])
        names = model.names
        if tuple(model.tree.feature_name()) != names:
            raise ValueError("Phiên bản đặc trưng khác với mô hình.")
        if model.expert_keys:
            from .frozen import Experts
            def encode(enc):
                if any(enc.info[k]["revision"] != rev for k, rev in
                       zip(model.expert_keys, model.expert_revisions, strict=True)):
                    raise ValueError("Phiên bản transformer đã thay đổi.")
                cols = [enc.keys.index(k) for k in model.expert_keys]
                return enc.transform([r["text"] for r in rows])[:,cols]
            if self.experts is None:
                with Experts(model.expert_keys) as enc:
                    extra = encode(enc)
            else:
                extra = encode(self.experts)
        X = np.empty((len(rows), len(names)), dtype=np.float32)
        for i, (row, margin) in enumerate(zip(rows, margins)):
            if self.pending and row["timestamp"] > self.pending[0]["timestamp"]:
                for old in self.pending:
                    self.context.add(old)
                self.pending.clear()
            d = feature_row(row, margin, self.context)
            if model.expert_keys:
                d.update(zip(model.expert_keys, extra[i], strict=True))
            if tuple(d) != names:
                raise ValueError("Phiên bản đặc trưng khác với mô hình.")
            X[i] = list(d.values())
            self.pending.append(row.copy())
        p = model.sigmoid.predict_proba(tree_scores(model.tree, X).reshape(-1, 1))[:, 1]
        contrib = model.tree.predict(X, pred_contrib=True, num_threads=1) if explain else None
        result = []
        for i, (row, prob) in enumerate(zip(rows, p)):
            f = dict(zip(names, X[i].tolist()))
            urgent = urgency_hint(row["text"])
            flag = bool(prob >= model.threshold)
            action = ("PRIORITY_REVIEW" if urgent else "SUSPECTED_SPAM" if flag else
                      "REVIEW" if prob >= model.review_threshold or not row["text"] else "ACCEPT")
            out = dict(model_kind=model.kind, spam_probability=float(prob), suspected_spam=flag,
                       decision=action, urgency_hint=urgent, verification_status="UNVERIFIED",
                       duplicate_candidate=bool(row["text"] and
                           (f["exact_count_24h"] or f["max_trigram_jaccard"] >= .9)),
                       history_limited=any(f[k] for k in names if k.endswith("_capped")))
            if explain:
                if model.expert_keys:
                    out["transformer_margins"] = {k:f[k] for k in model.expert_keys}
                # Contributions to the raw tree score, not probability percentages.
                top = np.argsort(-np.abs(contrib[i, :-1]))[:4]
                out["top_features"] = [
                    {"name": names[j], "value": f[names[j]], "raw_contribution": float(contrib[i,j])}
                    for j in top if contrib[i,j] != 0
                ]
            result.append(out)
        return result
