"""P4 text backends: SetFit and PhoBERT with the same interface as text.TextModel.

Each backend is fitted by ``fit(texts, is_spam, categories)`` and returns an object whose
``transform(texts)`` gives the spam margin (log-odds) and an n x 9 matrix of group
probabilities, so the behaviour features, LightGBM stack, calibration and alerts are unchanged.

Install the optional group first: ``uv sync --group neural`` (CPU) or ``pip install`` in Colab.
A fitted model carries its weights inside the pickle, so ``model.joblib`` loads offline.
"""
from collections import OrderedDict
from dataclasses import dataclass, field
from functools import partial
import io
from pathlib import Path
import random
import tarfile
import tempfile
import warnings

import numpy as np
from scipy import sparse
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

from .categories import CODES
from .text import fit_text, indicator, make_vectorizer

SETFIT_BODY = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
PHOBERT = "vinai/phobert-base-v2"
# VinAI's checkpoints are gated (accept the terms on huggingface.co, then log in with HF_TOKEN).
# This PhoBERT-base-v2 derivative is open and uses the same tokenizer and segmentation.
PHOBERT_OPEN = "bkai-foundation-models/vietnamese-bi-encoder"
# Bodies trained on pyvi-segmented text (words joined by "_").
SEGMENTED = ("vinai/phobert", "bkai-foundation-models/vietnamese-bi-encoder")


def _torch():
    try:
        import torch
    except ImportError as exc:  # pragma: no cover - depends on the optional group
        raise ValueError("Cần cài nhóm neural: uv sync --group neural") from exc
    return torch


def _device(device):
    torch = _torch()
    return device or ("cuda" if torch.cuda.is_available() else "cpu")


def _seed(seed):
    torch = _torch()
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def segment(texts):
    """Vietnamese word segmentation (pyvi), needed by PhoBERT-based bodies."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        from pyvi import ViTokenizer
    return [ViTokenizer.tokenize(t) if t else "" for t in texts]


def _needs_segmentation(name):
    return any(name.startswith(p) for p in SEGMENTED)


def _unique(texts):
    """Distinct texts sorted by length (less padding) and the index back to the input order."""
    distinct, inverse = np.unique(np.asarray(texts, dtype=object).astype(str), return_inverse=True)
    order = np.argsort([len(t) for t in distinct], kind="stable")
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    return [distinct[i] for i in order], rank[inverse]


def _pack(save):
    """Run save(dir) and return the directory as tar bytes, so pickles stay self-contained."""
    with tempfile.TemporaryDirectory() as tmp:
        save(tmp)
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for path in sorted(Path(tmp).rglob("*")):
                tar.add(path, arcname=str(path.relative_to(tmp)), recursive=False)
        return buf.getvalue()


def _unpack(blob, load):
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            tar.extractall(tmp, filter="data")
        return load(tmp)


def _targets(is_spam, categories):
    """Ten columns: spam, then the nine groups of non-spam rows."""
    Y = np.zeros((len(is_spam), 1 + len(CODES)), dtype=np.int8)
    Y[:, 0] = np.asarray(is_spam, dtype=np.int8)
    Y[:, 1:] = indicator(categories)
    Y[Y[:, 0] == 1, 1:] = 0
    return Y


def _heads(E, is_spam, categories, C=1.0):
    spam = LogisticRegression(max_iter=2000, alpha=1 / C, random_state=42).fit(E, is_spam)
    has = [i for i, c in enumerate(categories) if c]
    if not has:
        raise ValueError("Không có tin nào có nhóm vi phạm để học.")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        groups = OneVsRestClassifier(LogisticRegression(max_iter=2000, alpha=1 / C, random_state=42), n_jobs=1)
        groups.fit(E[has], indicator([categories[i] for i in has]))
    return spam, groups


class EmbeddingCache:
    """Bounded text -> embedding memo. Floods and replays repeat the same texts many times."""

    def __init__(self, limit=200_000):
        self.limit, self.items = limit, OrderedDict()

    def get_many(self, encode, texts):
        missing = [t for t in dict.fromkeys(texts) if t not in self.items]
        if missing:
            for t, e in zip(missing, encode(missing)):
                self.items[t] = e
            while len(self.items) > self.limit:
                self.items.popitem(last=False)
        return np.stack([self.items[t] for t in texts]) if texts else None


# Frozen (untuned) bodies give the same embedding in every fold: share one cache per body.
_FROZEN = {}


# --------------------------------------------------------------------------- SetFit


@dataclass
class SetFitText:
    """Contrastively tuned sentence-transformer body with logistic heads on its embeddings.

    With a TF-IDF vectorizer (hybrid), the heads read [TF-IDF | weight x embedding].
    """
    body: object
    spam: LogisticRegression
    groups: OneVsRestClassifier
    segmented: bool
    batch_size: int = 64
    info: dict = field(default_factory=dict)
    vectorizer: object = None
    embed_weight: float = 1.0
    cache: EmbeddingCache = field(default=None, repr=False)

    def _encode(self, texts):
        order = np.argsort([len(t) for t in texts], kind="stable")
        sorted_texts = [texts[i] for i in order]
        if self.segmented:
            sorted_texts = segment(sorted_texts)
        E = self.body.encode(sorted_texts, batch_size=self.batch_size, normalize_embeddings=True,
                             convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
        out = np.empty_like(E)
        out[order] = E
        return out

    def embed(self, texts):
        if self.cache is None:
            self.cache = EmbeddingCache()
        return self.cache.get_many(self._encode, [str(t) for t in texts])

    def features(self, texts, E=None):
        E = self.embed(texts) if E is None else E
        if self.vectorizer is None:
            return E
        return sparse.hstack([self.vectorizer.transform(texts),
                              sparse.csr_matrix(E * self.embed_weight)], format="csr")

    def transform(self, texts):
        X = self.features(list(texts))
        return self.spam.decision_function(X), self.groups.predict_proba(X)

    def __getstate__(self):
        state = dict(self.__dict__)
        state["body"] = _pack(self.body.save)
        state["cache"] = None
        return state

    def __setstate__(self, state):
        from sentence_transformers import SentenceTransformer
        state["body"] = _unpack(state["body"], lambda d: SentenceTransformer(d, device=_device(None)))
        state.setdefault("vectorizer", None)
        state.setdefault("embed_weight", 1.0)
        state["cache"] = None
        self.__dict__.update(state)


def _few_shot(Y, per_label, rng):
    """Up to per_label rows for each of the ten targets (rows may serve several targets)."""
    chosen = set()
    for j in range(Y.shape[1]):
        idx = np.flatnonzero(Y[:, j])
        if len(idx):
            chosen.update(rng.choice(idx, size=min(per_label, len(idx)), replace=False).tolist())
    # Uncategorised legitimate rows (allowed by the label schema) join as plain negatives.
    rest = np.flatnonzero(Y.sum(1) == 0)
    if len(rest):
        chosen.update(rng.choice(rest, size=min(per_label, len(rest)), replace=False).tolist())
    return sorted(chosen)


def fit_setfit(texts, is_spam, categories, body=PHOBERT_OPEN, samples_per_label=48,
               num_iterations=0, epochs=1, batch_size=32, learning_rate=2e-5, max_length=128,
               segmented=None, head_c=1.0, hybrid=True, embed_weight=1.0, device=None, seed=42):
    """SetFit (Tunstall et al., 2022): contrastive fine-tuning on a balanced few-shot sample.

    Pairs share a label when two reports are both spam or share a violation group, which keeps
    one body for both tasks. Heads are then fitted on embeddings of every training row.
    num_iterations=0 skips the tuning (frozen body). hybrid=True adds the TF-IDF features
    to the heads' input. head_c is the inverse regularisation of both logistic heads.

    Defaults follow v9/setfit_study.py on 20k synthetic reports: a frozen Vietnamese body plus
    TF-IDF (hybrid) was the best text model and runs on CPU; on a GPU add num_iterations=20.
    Embedding-only heads (hybrid=False) lost to TF-IDF, mostly on text typed without accents.
    """
    from datasets import Dataset
    from sentence_transformers import SentenceTransformer
    from setfit import SetFitModel, Trainer, TrainingArguments

    _seed(seed)
    segmented = _needs_segmentation(body) if segmented is None else segmented
    device = _device(device)
    texts = [str(t) for t in texts]
    Y = _targets(is_spam, categories)
    picked = []
    key = (body, segmented, max_length, device)
    if num_iterations:
        model = SetFitModel(model_body=SentenceTransformer(body, device=device),
                            multi_target_strategy="one-vs-rest")
        model.model_body.max_seq_length = max_length
        picked = _few_shot(Y, samples_per_label, np.random.default_rng(seed))
        sample = [texts[i] for i in picked]
        if segmented:
            sample = segment(sample)
        args = TrainingArguments(batch_size=batch_size, num_epochs=epochs, num_iterations=num_iterations,
                                 body_learning_rate=learning_rate, max_length=max_length, seed=seed,
                                 report_to="none", save_strategy="no", show_progress_bar=False,
                                 use_amp=device == "cuda")
        dataset = Dataset.from_dict({"text": sample, "label": Y[picked].tolist()})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            trainer = Trainer(model=model, args=args, train_dataset=dataset)
            trainer.train_embeddings(sample, Y[picked].tolist(), args=args)
        encoder, cache = model.model_body, EmbeddingCache()
    else:
        if key not in _FROZEN:
            encoder = SentenceTransformer(body, device=device)
            encoder.max_seq_length = max_length
            _FROZEN[key] = (encoder, EmbeddingCache(limit=1_000_000))
        encoder, cache = _FROZEN[key]
    text = SetFitText(encoder, None, None, segmented, cache=cache,
                      vectorizer=make_vectorizer().fit(texts) if hybrid else None,
                      embed_weight=embed_weight,
                      info=dict(backend="setfit", body=body, few_shot_n=len(picked), tuned=bool(num_iterations),
                                num_iterations=num_iterations, epochs=epochs, head_c=head_c,
                                hybrid=hybrid, device=device))
    text.spam, text.groups = _heads(text.features(texts), is_spam, categories, C=head_c)
    return text


# --------------------------------------------------------------------------- PhoBERT


def _phobert_net(encoder, n_out):
    torch = _torch()

    class Net(torch.nn.Module):
        """Encoder, masked mean pooling, dropout and one linear layer: spam + nine groups."""

        def __init__(self):
            super().__init__()
            self.encoder = encoder
            self.dropout = torch.nn.Dropout(0.1)
            self.head = torch.nn.Linear(encoder.config.hidden_size, n_out)

        def forward(self, input_ids, attention_mask):
            hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            mask = attention_mask.unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
            return self.head(self.dropout(pooled))

    return Net()


@dataclass
class PhoBERTText:
    """Multi-task fine-tuned PhoBERT. Margin is the spam logit, groups are sigmoids."""
    net: object
    tokenizer: object
    max_length: int = 96
    batch_size: int = 64
    info: dict = field(default_factory=dict)

    def logits(self, texts):
        torch = _torch()
        distinct, back = _unique(texts)
        distinct = segment(distinct)
        device = next(self.net.parameters()).device
        self.net.eval()
        out = []
        with torch.inference_mode():
            for i in range(0, len(distinct), self.batch_size):
                enc = self.tokenizer(distinct[i:i + self.batch_size], padding=True, truncation=True,
                                     max_length=self.max_length, return_tensors="pt").to(device)
                with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                    out.append(self.net(enc["input_ids"], enc["attention_mask"]).float().cpu().numpy())
        if not out:
            return np.zeros((0, 1 + len(CODES)))
        return np.concatenate(out)[back].astype(np.float64)

    def transform(self, texts):
        z = self.logits(texts)
        return z[:, 0], 1 / (1 + np.exp(-z[:, 1:]))

    def __getstate__(self):
        state = dict(self.__dict__)
        net, tok = self.net, self.tokenizer

        def save(d):
            net.encoder.save_pretrained(d)
            tok.save_pretrained(d)

        state["net"] = dict(encoder=_pack(save), head={k: v.detach().cpu() for k, v in net.head.state_dict().items()})
        state["tokenizer"] = None
        return state

    def __setstate__(self, state):
        from transformers import AutoModel, AutoTokenizer
        saved = state["net"]

        def load(d):
            return AutoModel.from_pretrained(d), AutoTokenizer.from_pretrained(d)

        encoder, tokenizer = _unpack(saved["encoder"], load)
        net = _phobert_net(encoder, len(saved["head"]["bias"]))
        net.head.load_state_dict(saved["head"])
        state.update(net=net.to(_device(None)).eval(), tokenizer=tokenizer)
        self.__dict__.update(state)


def fit_phobert(texts, is_spam, categories, model_name=PHOBERT, epochs=2, batch_size=32,
                learning_rate=3e-5, head_learning_rate=1e-3, max_length=96, train_layers=None,
                max_rows=None, group_weight=1.0, warmup=0.1, device=None, seed=42):
    """Fine-tune PhoBERT on segmented text with BCE for spam and masked BCE for the groups.

    train_layers keeps only the top N transformer layers trainable (CPU runs); max_rows caps
    the rows per fit with the most recent ones (each fold still sees only the past).
    """
    torch = _torch()
    from transformers import AutoModel, AutoTokenizer, get_linear_schedule_with_warmup

    _seed(seed)
    device = torch.device(_device(device))
    texts = list(texts)
    Y = _targets(is_spam, categories).astype(np.float32)
    if max_rows and len(texts) > max_rows:
        texts, Y = texts[-max_rows:], Y[-max_rows:]
    # Group loss only where the report has a category (non-spam with at least one group).
    mask = (Y[:, 0] == 0) & (Y[:, 1:].sum(1) > 0)
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        encoder = AutoModel.from_pretrained(model_name)
    except OSError as exc:
        raise ValueError(f"Không tải được {model_name}. Với vinai/phobert-*, chấp nhận điều khoản trên "
                         f"huggingface.co rồi đặt HF_TOKEN; hoặc dùng model_name={PHOBERT_OPEN}.") from exc
    net = _phobert_net(encoder, Y.shape[1])
    # Start each output at its training prevalence, so early steps learn content, not the prior.
    prior = np.r_[Y[:, 0].mean(), Y[mask, 1:].mean(0) if mask.any() else np.full(Y.shape[1] - 1, .1)]
    prior = np.clip(prior, 1e-3, 1 - 1e-3)
    with torch.no_grad():
        net.head.bias.copy_(torch.from_numpy(np.log(prior / (1 - prior)).astype(np.float32)))
    net = net.to(device)
    if train_layers is not None:
        for p in net.encoder.parameters():
            p.requires_grad = False
        for layer in net.encoder.encoder.layer[-train_layers:] if train_layers else []:
            for p in layer.parameters():
                p.requires_grad = True

    seg = segment(texts)
    enc = tokenizer(seg, truncation=True, max_length=max_length)
    ids = enc["input_ids"]
    pad = tokenizer.pad_token_id
    body = [p for p in net.encoder.parameters() if p.requires_grad]
    groups = [dict(params=list(net.head.parameters()), lr=head_learning_rate)]
    if body:
        groups.insert(0, dict(params=body, lr=learning_rate))
    optimizer = torch.optim.AdamW(groups, weight_decay=0.01)
    steps = epochs * ((len(ids) + batch_size - 1) // batch_size)
    schedule = get_linear_schedule_with_warmup(optimizer, int(warmup * steps), steps)
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")
    bce = torch.nn.BCEWithLogitsLoss(reduction="none")
    rng = np.random.default_rng(seed)
    losses = []
    net.train()
    for _ in range(epochs):
        order = rng.permutation(len(ids))
        for i in range(0, len(order), batch_size):
            b = order[i:i + batch_size]
            width = max(len(ids[j]) for j in b)
            x = torch.full((len(b), width), pad, dtype=torch.long)
            for r, j in enumerate(b):
                x[r, :len(ids[j])] = torch.tensor(ids[j])
            att = (x != pad).long()
            x, att = x.to(device), att.to(device)
            y = torch.from_numpy(Y[b]).to(device)
            m = torch.from_numpy(mask[b].astype(np.float32)).to(device)
            with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                z = net(x, att).float()
            spam_loss = bce(z[:, 0], y[:, 0]).mean()
            group_loss = (bce(z[:, 1:], y[:, 1:]).mean(1) * m).sum() / m.sum().clamp(min=1)
            loss = spam_loss + group_weight * group_loss
            optimizer.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            schedule.step()
            losses.append(loss.item())
    net.eval()
    return PhoBERTText(net, tokenizer, max_length, info=dict(
        backend="phobert", model=model_name, rows=len(ids), epochs=epochs, steps=steps,
        train_layers=train_layers, device=device.type,
        loss_first=float(np.mean(losses[:20])) if losses else None,
        loss_last=float(np.mean(losses[-20:])) if losses else None))


# --------------------------------------------------------------------------- registry

BACKENDS = {"tfidf": fit_text, "setfit": fit_setfit, "phobert": fit_phobert}


def parse_options(pairs):
    """["epochs=2", "body=x/y", "segmented=true"] to typed keyword arguments."""
    options = {}
    for pair in pairs or ():
        key, sep, raw = pair.partition("=")
        if not sep or not key:
            raise ValueError(f"Tùy chọn cần dạng khóa=giá_trị: {pair}")
        low = raw.lower()
        if low in ("true", "false"):
            value = low == "true"
        elif low in ("none", "null"):
            value = None
        else:
            try:
                value = int(raw)
            except ValueError:
                try:
                    value = float(raw)
                except ValueError:
                    value = raw
        options[key.replace("-", "_")] = value
    return options


def backend(name="tfidf", **options):
    """A fit(texts, is_spam, categories) callable with options bound; name kept for reports."""
    if name not in BACKENDS:
        raise ValueError(f"Bộ mã hóa văn bản không hợp lệ: {name}. Chọn {', '.join(BACKENDS)}.")
    if name == "tfidf" and options:
        raise ValueError("TF-IDF không nhận tùy chọn.")
    fit = partial(BACKENDS[name], **options)
    fit.backend_name, fit.backend_options = name, dict(options)
    return fit
