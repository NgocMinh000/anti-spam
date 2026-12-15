"""Shared TF-IDF text encoder with two heads: spam (one margin) and nine groups."""
from dataclasses import dataclass
import warnings

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion

from .categories import CODES


def indicator(categories):
    """Rows of category code tuples to an n x 9 0/1 matrix."""
    Y = np.zeros((len(categories), len(CODES)), dtype=np.int8)
    for i, codes in enumerate(categories):
        for c in codes:
            Y[i, CODES.index(c)] = 1
    return Y


@dataclass
class TextModel:
    vectorizer: FeatureUnion
    spam: LogisticRegression
    groups: OneVsRestClassifier

    def transform(self, texts):
        """Return the spam margin (log-odds) and nine independent group probabilities."""
        X = self.vectorizer.transform(texts)
        return self.spam.decision_function(X), self.groups.predict_proba(X)


def make_vectorizer():
    """Character 3-5 and word 1-2 TF-IDF, shared by the spam and group heads."""
    return FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=2,
                                 max_features=120_000, sublinear_tf=True, dtype=np.float32)),
        ("word", TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b",
                                 min_df=2, max_features=80_000, sublinear_tf=True, dtype=np.float32)),
    ], n_jobs=1)


def fit_text(texts, is_spam, categories):
    """Fit on past rows only. Groups are learned from rows that have a category."""
    vectorizer = make_vectorizer()
    X = vectorizer.fit_transform(texts)
    spam = LogisticRegression(max_iter=400, random_state=42).fit(X, is_spam)
    has = [i for i, c in enumerate(categories) if c]
    if not has:
        raise ValueError("Không có tin nào có nhóm vi phạm để học.")
    with warnings.catch_warnings():
        # A group absent from an early fold gets a constant predictor.
        warnings.simplefilter("ignore", UserWarning)
        groups = OneVsRestClassifier(LogisticRegression(max_iter=400, random_state=42), n_jobs=1)
        groups.fit(X[has], indicator([categories[i] for i in has]))
    return TextModel(vectorizer, spam, groups)
