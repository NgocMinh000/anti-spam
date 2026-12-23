"""Content verdict, behaviour risk and advisory. Inputs are parsed rows in arrival order.

Two models are kept apart (docs 13 § 9):

- the content model decides is_spam from the report alone: the columns of every text backend
  (tfidf_*, nn_*, ...), surface statistics and the hour it was sent. No sender history;
- the behaviour model scores how suspicious the context is: the sender's volume and repeats,
  copies and templates across senders, reports nearby and, with B3, paraphrases (sem_*).
  It never reads what the text models said about earlier reports (the *_text_flag_* counts),
  so one false alarm of the content model does not spread to the sender's later reports.

The advisory joins the two: a report whose content looks clean but whose behaviour risk is
over its threshold is BEHAVIOR_SUSPECT, a recommendation to check it, never a spam verdict.
"""
from dataclasses import dataclass, field
from math import cos, pi, sin

import lightgbm as lgb
import numpy as np
from sklearn.linear_model import LogisticRegression

from .alerts import alert
from .behavior import BehaviorStore, sender_profile
from .categories import CODES, FALLBACK, NAMES, SPAM_TYPES
from .data import text_raw
from .vn import accent_ratio, upper_ratio

TEXT_STATS = ("length", "char_diversity", "digit_ratio", "upper_ratio", "accent_ratio", "sin_hour", "cos_hour")
# upper_ratio and accent_ratio (docs 13 § 2.1) are opt-in: on the v2 -> holdout shift they cut
# holdout AP of the B1 stack from 0.816 to 0.758 (docs 13, "Trạng thái triển khai").
STYLE_STATS = ("upper_ratio", "accent_ratio")
BASE_STATS = tuple(k for k in TEXT_STATS if k not in STYLE_STATS)
TREE = dict(objective="binary", learning_rate=0.05, num_leaves=15, max_depth=5, min_data_in_leaf=15,
            num_threads=1, deterministic=True, force_col_wise=True, seed=42, verbosity=-1, device_type="cpu")


def fit_tree(X, y, names, rounds=160, valid=None, patience=30):
    """Fixed rounds, or (rounds="early") up to 600 rounds with early stopping on valid=(X, y)."""
    dataset = lgb.Dataset(X, label=y, feature_name=list(names), free_raw_data=False)
    if rounds != "early":
        return lgb.train(TREE, dataset, num_boost_round=int(rounds))
    check = lgb.Dataset(valid[0], label=valid[1], reference=dataset)
    return lgb.train(TREE, dataset, num_boost_round=600, valid_sets=[check],
                     callbacks=[lgb.early_stopping(patience, verbose=False)])


def tree_scores(tree, X):
    return tree.predict(X, raw_score=True, num_threads=1)


def text_stats(row, names=TEXT_STATS):
    s = row["text"]
    angle = 2 * pi * ((row["timestamp"] + 25_200) % 86_400) / 86_400  # Vietnam local time
    n = max(len(s), 1)
    out = dict(length=len(s), char_diversity=len(set(s)) / n, digit_ratio=sum(c.isdigit() for c in s) / n)
    if "upper_ratio" in names:
        out["upper_ratio"] = upper_ratio(text_raw(row))
    if "accent_ratio" in names:
        out["accent_ratio"] = accent_ratio(s)
    out["sin_hour"], out["cos_hour"] = sin(angle), cos(angle)
    return out


def backend_columns(texts, rows):
    """Merged columns of all text backends, in backend order."""
    out = {}
    for m in texts:
        cols = m.outputs(rows)
        clash = set(cols) & set(out)
        if clash:
            raise ValueError(f"Hai bộ mã hóa văn bản trùng tên cột: {sorted(clash)[:3]}")
        out |= cols
    return out


def apply_scale(cols, scale):
    """(x - median) / IQR for the columns in scale (docs 13 § 3.5)."""
    if not scale:
        return cols
    return {k: (v - scale[k][0]) / scale[k][1] if k in scale else v for k, v in cols.items()}


# Behaviour columns that repeat the content model's verdict on earlier reports; kept in the store
# for the rules in alerts.py but never fed to either model.
FLAG_FEATURES = ("user_text_flag_1h", "user_text_flag_24h", "template_text_flag_24h", "near_text_flag_1h")


# Columns still computed (store, alerts, output) but fed to neither tree. Audit on v2 test and the
# v3meta holdout, 8 seeds (docs 13 § 9.5): the text statistics carry no gain next to the backend
# logit and cost ~0.016 holdout AP under the v2 -> holdout shift; place counts are generated with
# the same distribution for spam and legit (data/scripts/build_plan.py, pick_loc_rel) and dropping
# them changes nothing; the rest are constant on v2 or duplicate another column.
UNUSED_FEATURES = ("length", "char_diversity", "digit_ratio", "sin_hour", "cos_hour",
                   "gps_missing", "near_n_1h", "near_users_1h", "near_same_template_1h",
                   "history_limited", "user_n_1s", "exact_n_24h")


def split_names(names, prefixes):
    """Content and behaviour column names of a full stacker schema. The content tree reads the
    text backend columns (plus upper_ratio / accent_ratio when opted in); the behaviour tree the
    sender, copy and B3 columns."""
    content = tuple(n for n in names if n.startswith(tuple(f"{p}_" for p in prefixes)) or n in STYLE_STATS)
    behavior = tuple(n for n in names if n not in content and n not in FLAG_FEATURES
                     and n not in TEXT_STATS and n not in UNUSED_FEATURES)
    return content, behavior


def build_matrix(rows, cols, flags, store, sems=None, stats=BASE_STATS):
    """Observe rows in order. Return names, X, events and each sender's earlier events.

    cols holds the (scaled) backend columns aligned with rows; flags is the text-only flag
    kept in the behaviour store; sems the B3 vectors when the store is semantic."""
    keys = list(cols)
    n = len(rows)
    X, events, pasts, names = None, [], [], None
    for i, row in enumerate(rows):
        behaviour, event, past = store.observe(row, bool(flags[i]), None if sems is None else sems[i])
        f = {k: float(cols[k][i]) for k in keys} | text_stats(row, stats) | behaviour
        if names is None:
            names = tuple(f)
            X = np.empty((n, len(names)), dtype=np.float32)
        elif tuple(f) != names:
            raise ValueError("Lược đồ đặc trưng không nhất quán.")
        X[i] = list(f.values())
        events.append(event)
        pasts.append(past)
    return names, X, events, pasts


def group_probs(cols, source):
    """n x 9 group probabilities from one backend prefix, or the mean over several."""
    prefixes = source.split("+")
    mats = [np.column_stack([cols[f"{p}_group_p{c}"] for c in CODES]) for p in prefixes]
    return sum(mats) / len(mats)


def type_probs(cols, source):
    if source is None:
        return None
    return np.column_stack([cols[f"{source}_type_p{t}"] for t in SPAM_TYPES])


@dataclass
class Model:
    texts: tuple
    content_tree: lgb.Booster
    content_sigmoid: LogisticRegression
    behavior_tree: lgb.Booster
    behavior_sigmoid: LogisticRegression
    combiner: LogisticRegression          # P(spam | content score, behaviour score), for ranking
    names: tuple                          # full schema built by build_matrix
    content_names: tuple
    behavior_names: tuple
    threshold: float                      # content verdict
    review_threshold: float
    behavior_threshold: float             # advisory
    group_confidence: float
    group_extra_threshold: float
    kind: str
    flag_column: str = "tfidf_spam_logit"
    group_source: str = "tfidf"
    type_source: str | None = "tfidf"
    scale: dict = field(default_factory=dict)
    semantic: object = None

    def __setstate__(self, state):
        if "tree" in state and "content_tree" not in state:
            raise ValueError("Mô hình cũ gộp nội dung và hành vi trong một cây; cần huấn luyện lại.")
        self.__dict__.update(state)

    @property
    def stats(self):
        """The text statistics this model was trained with, read from its feature names."""
        return tuple(k for k in TEXT_STATS if k in self.names)

    @property
    def text(self):
        """The first text backend (older tools read model.text)."""
        return self.texts[0]

    def columns(self, rows):
        return backend_columns(self.texts, rows)

    def _index(self, part):
        return [self.names.index(n) for n in part]

    def content_raw(self, X):
        return tree_scores(self.content_tree, X[:, self._index(self.content_names)])

    def behavior_raw(self, X):
        return tree_scores(self.behavior_tree, X[:, self._index(self.behavior_names)])

    def probabilities(self, X):
        """Content, behaviour and combined probabilities for a full stacker matrix."""
        c, b = self.content_raw(X), self.behavior_raw(X)
        return (self.content_sigmoid.predict_proba(c[:, None])[:, 1],
                self.behavior_sigmoid.predict_proba(b[:, None])[:, 1],
                self.combiner.predict_proba(np.column_stack([c, b]))[:, 1])

    def score(self, rows, history=(), explain=False):
        """Batch scoring. History is replayed through the model before the batch."""
        session = Session(self, history)
        return session.score(rows, explain)


def _duration(seconds):
    s = int(seconds)
    if s < 60:
        return f"{s} giây"
    if s < 3600:
        return f"{s // 60} phút"
    return f"{s / 3600:.1f} giờ".replace(".", ",")


_WINDOW = {"1s": "1 giây", "1m": "1 phút", "1h": "1 giờ", "24h": "24 giờ"}
SIGNALS = {
    "user_no_history_24h": lambda v: "người gửi chưa có tin nào trong 24 giờ" if v else "người gửi đã có tin trong 24 giờ",
    "user_gap_seconds": lambda v: "chưa có tin trước của người gửi" if v < 0 else f"cách tin trước của người gửi {_duration(v)}",
    "user_exact_24h": lambda v: f"người gửi đã gửi đúng nội dung này {v:.0f} lần trong 24 giờ",
    "user_dup_ratio_24h": lambda v: f"{v:.0%} tin của người gửi trong 24 giờ là bản lặp",
    "exact_users_24h": lambda v: f"{v:.0f} người gửi khác gửi cùng nguyên văn trong 24 giờ",
    "template_users_24h": lambda v: f"{v:.0f} người gửi dùng cùng khuôn mẫu trong 24 giờ",
    "gps_missing": lambda v: "thiếu tọa độ GPS" if v else "có tọa độ GPS",
    "near_n_1h": lambda v: f"{v:.0f} tin khác trong bán kính 300 m trong 1 giờ",
    "near_users_1h": lambda v: f"{v:.0f} người gửi trong bán kính 300 m trong 1 giờ",
    "near_same_template_1h": lambda v: f"{v:.0f} tin cùng khuôn mẫu trong bán kính 300 m trong 1 giờ",
    "max_trigram_jaccard": lambda v: f"giống {v:.0%} với một tin gần đây",
    "history_limited": lambda v: "lịch sử bị cắt bớt" if v else "lịch sử đầy đủ",
    "sem_max_cos_user_24h": lambda v: f"giống nghĩa {v:.2f} với tin của người gửi trong 24 giờ",
    "sem_max_cos_near_1h": lambda v: f"giống nghĩa {v:.2f} với tin gần đó trong 1 giờ",
    "sem_para_n_24h": lambda v: f"{v:.0f} tin cùng nghĩa (diễn đạt lại) trong 24 giờ",
    "sem_para_users_24h": lambda v: f"{v:.0f} người gửi tin cùng nghĩa trong 24 giờ",
} | {f"user_n_{w}": (lambda w: lambda v: f"{v:.0f} tin trước đó của người gửi trong {_WINDOW[w]}")(w)
     for w in _WINDOW} | {f"exact_n_{w}": (lambda w: lambda v: f"{v:.0f} tin trùng nguyên văn trong {_WINDOW[w]}")(w)
                          for w in ("1h", "24h")} | {
    f"template_n_{w}": (lambda w: lambda v: f"{v:.0f} tin cùng khuôn mẫu trong {_WINDOW[w]}")(w)
    for w in ("1m", "1h", "24h")}


def describe(name, value):
    rule = SIGNALS.get(name)
    return rule(value) if rule else f"{name} = {value:g}"


ADVISORY = {
    "NONE": "Không có khuyến cáo.",
    "CONTENT_SPAM": "Nội dung giống tin rác.",
    "CONTENT_AND_BEHAVIOR": "Nội dung giống tin rác và hành vi người gửi cũng đáng ngờ.",
    "BEHAVIOR_SUSPECT": "Nội dung không giống tin rác nhưng hành vi người gửi đáng ngờ: có thể là tin rác, nên kiểm tra.",
}


def advisory_level(content_flag, behavior_flag):
    if content_flag:
        return "CONTENT_AND_BEHAVIOR" if behavior_flag else "CONTENT_SPAM"
    return "BEHAVIOR_SUSPECT" if behavior_flag else "NONE"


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
        self.store = BehaviorStore(semantic=model.semantic is not None)
        history = list(history)
        if history:
            self.score(history)

    def matrix(self, rows):
        """Backend columns, flags and the stacker matrix for rows; advances the store."""
        model = self.model
        raw = model.columns(rows)
        flags = raw[model.flag_column] > 0
        sems = model.semantic.encode(rows) if model.semantic is not None else None
        start = self.store.seq
        names, X, events, pasts = build_matrix(rows, apply_scale(raw, model.scale), flags, self.store, sems,
                                                   model.stats)
        if names != model.names:
            raise ValueError("Phiên bản đặc trưng khác với mô hình.")
        return raw, names, X, events, pasts, start

    def score(self, rows, explain=False):
        if not rows:
            return []
        model, store = self.model, self.store
        if ((store.last_ts is not None and rows[0]["timestamp"] < store.last_ts)
                or any(a["timestamp"] > b["timestamp"] for a, b in zip(rows, rows[1:]))):
            raise ValueError("Tin mới phải theo thứ tự thời gian và không sớm hơn lịch sử.")
        if (tuple(model.content_tree.feature_name()) != model.content_names
                or tuple(model.behavior_tree.feature_name()) != model.behavior_names):
            raise ValueError("Phiên bản đặc trưng khác với mô hình.")
        raw, names, X, events, pasts, start = self.matrix(rows)
        p, risk, combined = model.probabilities(X)
        flags = p >= model.threshold
        suspicious = risk >= model.behavior_threshold
        for event, flag in zip(events, flags):
            event.suspected = bool(flag)          # content verdict only; read by alerts and profiles
        groups = group_probs(raw, model.group_source)
        types = type_probs(raw, model.type_source)
        bidx = model._index(model.behavior_names)
        bcontrib = model.behavior_tree.predict(X[:, bidx], pred_contrib=True, num_threads=1)
        ccontrib = (model.content_tree.predict(X[:, model._index(model.content_names)], pred_contrib=True,
                                               num_threads=1) if explain else None)
        out = []
        for i, row in enumerate(rows):
            f = dict(zip(names, X[i].tolist()))
            flag, sus = bool(flags[i]), bool(suspicious[i])
            profile = sender_profile(pasts[i], row["timestamp"])
            main, secondary = group_output(groups[i], model.group_confidence, model.group_extra_threshold)
            near_copy = f["exact_n_24h"] or f["max_trigram_jaccard"] >= .9 or f.get("sem_para_n_24h", 0) > 0
            # Behaviour columns that raised the risk most (contributions to the raw tree score).
            up = [j for j in np.argsort(-bcontrib[i, :-1]) if bcontrib[i, j] > 0][:3]
            signals = [{"name": model.behavior_names[j], "value": f[model.behavior_names[j]],
                        "text": describe(model.behavior_names[j], f[model.behavior_names[j]]),
                        "raw_contribution": float(bcontrib[i, j])} for j in up]
            level = advisory_level(flag, sus)
            result = {
                "seq": start + i,
                "timestamp": row["timestamp"],
                "is_spam": flag,
                "spam_probability": float(p[i]),
                "decision": ("SUSPECTED_SPAM" if flag else
                             "REVIEW" if p[i] >= model.review_threshold or not row["text"] else "ACCEPT"),
                "behavior": {"risk": float(risk[i]), "suspicious": sus,
                             "signals": signals if sus or explain else []},
                "combined_probability": float(combined[i]),
                "advisory": {"level": level, "message": ADVISORY[level],
                             "reasons": [s["text"] for s in signals] if sus else []},
                "category": main,
                "categories_secondary": secondary,
                "user_stats": {k: profile[k] for k in ("1s", "1m", "1h", "24h")},
                "user_alert": alert(profile, flag),
                "duplicate_candidate": bool(row["text"] and near_copy),
                "history_limited": bool(f["history_limited"]),
                "verification_status": "UNVERIFIED",
                "model_kind": model.kind,
            }
            if types is not None:
                j = int(types[i].argmax())
                result["spam_type_guess"] = {"type": SPAM_TYPES[j], "score": float(types[i, j])}
            if explain:
                # Contributions to the raw content score, not probability percentages.
                cn = model.content_names
                top = np.argsort(-np.abs(ccontrib[i, :-1]))[:4]
                result["top_features"] = [
                    {"name": cn[j], "value": f[cn[j]], "raw_contribution": float(ccontrib[i, j])}
                    for j in top if ccontrib[i, j] != 0]
            out.append(result)
        return out
