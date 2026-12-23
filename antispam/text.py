"""B1: shared TF-IDF text encoder with three heads: spam (one margin), nine groups, five spam types.

Every text backend (this one, SetFit, the transformers in neural.py) is fitted by
``fit(rows)`` on past rows only and returns a model whose ``outputs(rows)`` gives named
columns for the stacker, all prefixed by the backend's ``prefix``.
"""
from dataclasses import dataclass, field
import warnings

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion

from .categories import CODES, SPAM_TYPES


def indicator(categories):
    """Rows of category code tuples to an n x 9 0/1 matrix."""
    Y = np.zeros((len(categories), len(CODES)), dtype=np.int8)
    for i, codes in enumerate(categories):
        for c in codes:
            Y[i, CODES.index(c)] = 1
    return Y


def type_index(rows):
    """Spam rows with a known spam type: (row indices, type column indices)."""
    idx = [i for i, r in enumerate(rows) if r.get("is_spam") and r.get("spam_type") in SPAM_TYPES]
    return idx, np.array([SPAM_TYPES.index(rows[i]["spam_type"]) for i in idx], dtype=np.int64)


def columns(prefix, margin, groups, types=None, entropy=False):
    """Named stacker columns of one text backend.

    tfidf: spam_logit, group_p1..9, group_max, type_p<TYPE> x5          (16)
    nn:    the same plus group_entropy                                    (17)
    """
    margin = np.asarray(margin, dtype=np.float64).reshape(-1)
    groups = np.asarray(groups, dtype=np.float64).reshape(len(margin), len(CODES))
    out = {f"{prefix}_spam_logit": margin}
    for j, c in enumerate(CODES):
        out[f"{prefix}_group_p{c}"] = groups[:, j]
    out[f"{prefix}_group_max"] = groups.max(1) if len(margin) else np.zeros(0)
    if types is not None:
        types = np.asarray(types, dtype=np.float64).reshape(len(margin), len(SPAM_TYPES))
        for j, t in enumerate(SPAM_TYPES):
            out[f"{prefix}_type_p{t}"] = types[:, j]
    if entropy:
        q = groups / np.clip(groups.sum(1, keepdims=True), 1e-9, None)
        out[f"{prefix}_group_entropy"] = -(q * np.log(np.clip(q, 1e-12, None))).sum(1)
    return out


@dataclass
class TypeHead:
    """Multinomial logistic regression over the five spam types, fitted on spam rows only.

    With fewer than two types in the past rows it returns their empirical shares.
    """
    model: LogisticRegression | None
    prior: np.ndarray

    @classmethod
    def fit(cls, X, rows):
        idx, t = type_index(rows)
        prior = np.bincount(t, minlength=len(SPAM_TYPES)).astype(np.float64) + 1.0
        prior /= prior.sum()
        if len(set(t.tolist())) < 2:
            return cls(None, prior)
        model = LogisticRegression(max_iter=600, random_state=42).fit(X[idx], t)
        return cls(model, prior)

    def predict_proba(self, X):
        if self.model is None:
            return np.tile(self.prior, (X.shape[0], 1))
        out = np.zeros((X.shape[0], len(SPAM_TYPES)))
        out[:, self.model.classes_] = self.model.predict_proba(X)
        return out


@dataclass
class TextModel:
    vectorizer: FeatureUnion
    spam: LogisticRegression
    groups: OneVsRestClassifier
    types: TypeHead | None = None
    prefix: str = "tfidf"
    info: dict = field(default_factory=dict)

    def transform(self, texts):
        """Return the spam margin (log-odds) and nine independent group probabilities."""
        X = self.vectorizer.transform(texts)
        return self.spam.decision_function(X), self.groups.predict_proba(X)

    def outputs(self, rows):
        X = self.vectorizer.transform([r["text"] for r in rows])
        types = self.types.predict_proba(X) if self.types is not None else None
        return columns(self.prefix, self.spam.decision_function(X), self.groups.predict_proba(X), types)


def make_vectorizer():
    """Character 3-5 and word 1-2 TF-IDF, shared by all heads."""
    return FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=2,
                                 max_features=120_000, sublinear_tf=True, dtype=np.float32)),
        ("word", TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b",
                                 min_df=2, max_features=80_000, sublinear_tf=True, dtype=np.float32)),
    ], n_jobs=1)


def group_heads(X, is_spam, categories, max_iter=400, C=1.0):
    spam = LogisticRegression(max_iter=max_iter, C=C, random_state=42).fit(X, is_spam)
    has = [i for i, c in enumerate(categories) if c]
    if not has:
        raise ValueError("Không có tin nào có nhóm vi phạm để học.")
    with warnings.catch_warnings():
        # A group absent from an early fold gets a constant predictor.
        warnings.simplefilter("ignore", UserWarning)
        groups = OneVsRestClassifier(LogisticRegression(max_iter=max_iter, C=C, random_state=42), n_jobs=1)
        groups.fit(X[has], indicator([categories[i] for i in has]))
    return spam, groups


def fit_text(rows):
    """Fit on past rows only. Groups are learned from rows that have a category,
    spam types from spam rows that have a type."""
    vectorizer = make_vectorizer()
    X = vectorizer.fit_transform([r["text"] for r in rows])
    spam, groups = group_heads(X, [r["is_spam"] for r in rows], [r["categories"] for r in rows])
    return TextModel(vectorizer, spam, groups, TypeHead.fit(X, rows), info=dict(backend="tfidf"))
