"""B2 and B3 text encoders (docs/nghien-cuu/13-de-xuat-tang-van-ban-va-hop-nhat.md).

B2 · ``fit_transformer``: a transformer fine-tuned on three heads (spam, five spam types,
nine groups) with layer-wise learning-rate decay, a time-ordered dev window, early stopping,
averaging of the three best checkpoints and random diacritic stripping. Presets:
``visobert`` (research licence), ``phobert`` (PhoBERT-base-v2, pyvi segmentation) and ``xlmr``.

B3 · ``SemanticEncoder``: a frozen sentence encoder (no labels) projected to 128 dimensions
and quantised to int8; the behaviour store compares it with recent reports.

``setfit`` stays as an alternative text backend. Every backend is ``fit(rows) -> model`` with
``model.outputs(rows) -> {column: array}``; ``backend(name, **options)`` binds options.

Install the optional group first: ``uv sync --group neural``. A fitted model carries its weights
inside the pickle, so ``model.joblib`` loads offline.
"""
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from functools import partial
import io
import math
import os
from pathlib import Path
import random
import re
import tarfile
import tempfile
import unicodedata
import warnings

import numpy as np
from scipy import sparse
from sklearn.metrics import average_precision_score, f1_score

from .categories import CODES, SPAM_TYPES
from .data import text_raw
from .text import TypeHead, columns, fit_text, group_heads, indicator, make_vectorizer, type_index
from .vn import strip_random

# transformers 5 swaps layers for kernels downloaded from the Hub at model.train()/eval(). They
# are remote code, and some builds refuse older GPUs (V100, CUDA 7.0). Off unless asked for.
os.environ.setdefault("USE_HUB_KERNELS", "NO")

SETFIT_BODY = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
VISOBERT = "uitnlp/visobert"
PHOBERT = "vinai/phobert-base-v2"
XLMR = "FacebookAI/xlm-roberta-base"
# VinAI's checkpoints are gated (accept the terms on huggingface.co, then log in with HF_TOKEN).
# This PhoBERT-base-v2 derivative is open and uses the same tokenizer and segmentation.
PHOBERT_OPEN = "bkai-foundation-models/vietnamese-bi-encoder"
# Bodies trained on pyvi-segmented text (words joined by "_").
SEGMENTED = ("vinai/phobert", "bkai-foundation-models/vietnamese-bi-encoder")
# Repositories that ship only a SentencePiece model: transformers 5.x converts it wrongly
# ("quán" -> "▁qu" "án"), so the tokenizer is rebuilt from the .model file (docs 10 § 5).
SPM_FILES = {VISOBERT: "sentencepiece.bpe.model"}


def _torch():
    try:
        import torch
    except ImportError as exc:  # pragma: no cover - depends on the optional group
        raise ValueError("Cần cài nhóm neural: uv sync --group neural") from exc
    return torch


def _device(device):
    """Training device: the GPU when there is one. Fine-tuning on CPU is only a fallback."""
    torch = _torch()
    if device:
        return device
    if torch.cuda.is_available():
        return "cuda"
    warnings.warn("Không thấy GPU: tinh chỉnh và mã hóa sẽ chạy trên CPU, rất chậm.", RuntimeWarning)
    return "cpu"


def load_device():
    """Device for a model loaded from model.joblib (predict, diagnose): CPU unless
    ANTISPAM_DEVICE says otherwise, so serving never needs or competes for a GPU."""
    return os.environ.get("ANTISPAM_DEVICE", "cpu")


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


# Frozen (untuned) bodies give the same embedding in every fold: share one body per key.
_FROZEN = {}


def _frozen_body(body, device, max_length):
    key = (body, device, max_length)
    if key not in _FROZEN:
        from sentence_transformers import SentenceTransformer
        encoder = SentenceTransformer(body, device=device)
        encoder.max_seq_length = max_length
        _FROZEN[key] = (encoder, EmbeddingCache(limit=1_000_000))
    return _FROZEN[key]


def _encode_sorted(body, texts, segmented, batch_size):
    order = np.argsort([len(t) for t in texts], kind="stable")
    sorted_texts = [texts[i] for i in order]
    if segmented:
        sorted_texts = segment(sorted_texts)
    E = body.encode(sorted_texts, batch_size=batch_size, normalize_embeddings=True,
                    convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
    out = np.empty_like(E)
    out[order] = E
    return out


def _pack_sentence_transformer(body):
    return _pack(body.save)


def _unpack_sentence_transformer(blob):
    from sentence_transformers import SentenceTransformer
    return _unpack(blob, lambda d: SentenceTransformer(d, device=load_device()))


# --------------------------------------------------------------------------- tokenizers

_EMOJI_SKIP = set("‍️︎")


def emoji_chars(text):
    """Symbol characters (emoji, pictographs) of a text, without joiners and variation selectors."""
    return [c for c in text if c not in _EMOJI_SKIP and unicodedata.category(c) in ("So", "Sk", "Cs")]


class SentencePieceTokenizer:
    """XLM-R style ids straight from a SentencePiece model (what transformers 4.x does).

    <s>=0, <pad>=1, </s>=2, <unk>=3, pieces at their SentencePiece id + 1, <mask> after them.
    Added tokens (out-of-vocabulary emoji) get ids from ``first_added`` up and are split off
    before SentencePiece runs.
    """

    bos_id, pad_id, eos_id, unk_id = 0, 1, 2, 3

    def __init__(self, proto: bytes):
        self.proto = proto
        self.added = {}
        self.first_added = None
        self._load()

    def _load(self):
        import sentencepiece as spm
        self.sp = spm.SentencePieceProcessor(model_proto=self.proto)
        self._split = None

    def __getstate__(self):
        return dict(proto=self.proto, added=self.added, first_added=self.first_added)

    def __setstate__(self, state):
        self.__dict__.update(state)
        self._load()

    @classmethod
    def from_hub(cls, name):
        from huggingface_hub import hf_hub_download
        return cls(Path(hf_hub_download(name, SPM_FILES[name])).read_bytes())

    def pieces(self, text):
        return self.sp.encode(text, out_type=str)

    def _ids(self, text):
        return [self.unk_id if i == 0 else i + 1 for i in self.sp.encode(text)]

    def encode(self, text, max_length):
        if self.added:
            if self._split is None:
                self._split = re.compile("(" + "|".join(map(re.escape, self.added)) + ")")
            ids = []
            for chunk in self._split.split(text):
                if chunk in self.added:
                    ids.append(self.added[chunk])
                elif chunk.strip():
                    ids += self._ids(chunk)
        else:
            ids = self._ids(text)
        return [self.bos_id] + ids[:max_length - 2] + [self.eos_id]

    def is_unknown(self, token):
        return self.unk_id in self._ids(token)

    def add(self, tokens, first_id):
        """Give each new token an id at or after first_id (the current embedding size)."""
        if self.first_added is None:
            self.first_added = first_id
        new = [t for t in tokens if t not in self.added]
        for t in new:
            self.added[t] = self.first_added + len(self.added)
        self._split = None
        return len(new)


class HFTokenizer:
    """transformers tokenizer with optional pyvi segmentation, same interface as above."""

    def __init__(self, tokenizer, segmented):
        self.tk = tokenizer
        self.segmented = segmented
        self.pad_id = tokenizer.pad_token_id
        self.unk_id = tokenizer.unk_token_id

    def encode(self, text, max_length):
        return self.tk(text, truncation=True, max_length=max_length)["input_ids"]

    def is_unknown(self, token):
        return self.unk_id in self.tk(token, add_special_tokens=False)["input_ids"]

    def add(self, tokens, first_id):
        return self.tk.add_tokens([t for t in tokens if t not in self.tk.get_vocab()])

    def __getstate__(self):
        state = dict(self.__dict__)
        state["tk"] = _pack(self.tk.save_pretrained)
        return state

    def __setstate__(self, state):
        from transformers import AutoTokenizer
        state["tk"] = _unpack(state["tk"], AutoTokenizer.from_pretrained)
        self.__dict__.update(state)


def load_tokenizer(name, kind="auto", segmented=None):
    if kind == "spm" or (kind == "auto" and name in SPM_FILES):
        return SentencePieceTokenizer.from_hub(name)
    from transformers import AutoTokenizer
    seg = _needs_segmentation(name) if segmented is None else segmented
    return HFTokenizer(AutoTokenizer.from_pretrained(name), seg)


def _prepare(tok, texts):
    return segment(texts) if getattr(tok, "segmented", False) else list(texts)


def encode_batch(tok, texts, max_length):
    """Token id lists for texts (segmented first when the tokenizer needs it)."""
    return [tok.encode(t, max_length) for t in _prepare(tok, texts)]


def pad(ids, pad_id):
    torch = _torch()
    width = max(len(x) for x in ids)
    x = torch.full((len(ids), width), pad_id, dtype=torch.long)
    for r, seq in enumerate(ids):
        x[r, :len(seq)] = torch.tensor(seq, dtype=torch.long)
    return x, (x != pad_id).long()


# --------------------------------------------------------------------------- B2 transformer

N_OUT = 1 + len(SPAM_TYPES) + len(CODES)
TYPE_SLICE = slice(1, 1 + len(SPAM_TYPES))
GROUP_SLICE = slice(1 + len(SPAM_TYPES), N_OUT)


def _net(encoder):
    torch = _torch()

    class Net(torch.nn.Module):
        """Encoder, masked mean pooling, dropout 0.1, one linear layer for 1 + 5 + 9 logits."""

        def __init__(self):
            super().__init__()
            self.encoder = encoder
            self.dropout = torch.nn.Dropout(0.1)
            self.heads = torch.nn.Linear(encoder.config.hidden_size, N_OUT)

        def forward(self, input_ids, attention_mask):
            hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            mask = attention_mask.unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
            return self.heads(self.dropout(pooled))

    return Net()


def layers_of(encoder):
    """Embedding module and the list of transformer layers of a BERT-like encoder."""
    for path in ("encoder.layer", "layer"):
        obj = encoder
        try:
            for part in path.split("."):
                obj = getattr(obj, part)
            return encoder.embeddings, list(obj)
        except AttributeError:
            continue
    raise ValueError("Không nhận ra cấu trúc lớp của bộ mã hóa.")


def param_groups(net, lr, tau, head_lr, weight_decay):
    """Layer-wise learning-rate decay: lr * tau^(depth from the top); no decay on bias/LayerNorm."""
    embeddings, layers = layers_of(net.encoder)
    L = len(layers)
    blocks = [(embeddings, lr * tau ** L)] + [(layer, lr * tau ** (L - 1 - i)) for i, layer in enumerate(layers)]
    seen, groups = set(), []

    def add(named, rate):
        decay, plain = [], []
        for n, p in named:
            if not p.requires_grad or id(p) in seen:
                continue
            seen.add(id(p))
            (plain if p.ndim == 1 or "LayerNorm" in n or n.endswith("bias") else decay).append(p)
        if decay:
            groups.append(dict(params=decay, lr=rate, weight_decay=weight_decay))
        if plain:
            groups.append(dict(params=plain, lr=rate, weight_decay=0.0))

    for module, rate in blocks:
        add(module.named_parameters(), rate)
    add(net.heads.named_parameters(), head_lr)
    # Anything else in the encoder (pooler, final norm) trains at the top-layer rate.
    add(net.encoder.named_parameters(), lr)
    return groups


def _average(states):
    out = {}
    for k in states[0]:
        if states[0][k].is_floating_point():
            out[k] = sum(s[k] for s in states) / len(states)
        else:
            out[k] = states[0][k]
    return out


@dataclass
class TransformerText:
    """B2: multi-task fine-tuned transformer. Columns: spam logit, 5 type and 9 group
    probabilities, the largest group probability and the entropy of the group scores."""
    net: object
    tokenizer: object
    max_length: int = 128
    batch_size: int = 128
    prefix: str = "nn"
    info: dict = field(default_factory=dict)

    def logits(self, texts):
        torch = _torch()
        distinct, back = _unique(texts)
        device = next(self.net.parameters()).device
        self.net.eval()
        out = []
        with torch.inference_mode():
            for i in range(0, len(distinct), self.batch_size):
                ids = encode_batch(self.tokenizer, distinct[i:i + self.batch_size], self.max_length)
                x, att = pad(ids, self.tokenizer.pad_id)
                with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                    out.append(self.net(x.to(device), att.to(device)).float().cpu().numpy())
        if not out:
            return np.zeros((0, N_OUT))
        return np.concatenate(out)[back].astype(np.float64)

    def outputs(self, rows):
        z = self.logits([text_raw(r) for r in rows])
        t = z[:, TYPE_SLICE] - z[:, TYPE_SLICE].max(1, keepdims=True) if len(z) else z[:, TYPE_SLICE]
        types = np.exp(t) / np.exp(t).sum(1, keepdims=True) if len(z) else t
        return columns(self.prefix, z[:, 0], 1 / (1 + np.exp(-z[:, GROUP_SLICE])), types, entropy=True)

    def transform(self, texts):
        z = self.logits(list(texts))
        return z[:, 0], 1 / (1 + np.exp(-z[:, GROUP_SLICE]))

    def __getstate__(self):
        state = dict(self.__dict__)
        net = self.net
        state["net"] = dict(encoder=_pack(net.encoder.save_pretrained),
                            heads={k: v.detach().cpu() for k, v in net.heads.state_dict().items()})
        return state

    def __setstate__(self, state):
        from transformers import AutoModel
        saved = state["net"]
        encoder = _unpack(saved["encoder"], partial(AutoModel.from_pretrained, use_kernels=False))
        net = _net(encoder)
        net.heads.load_state_dict(saved["heads"])
        state["net"] = net.to(load_device()).eval()
        self.__dict__.update(state)


def _dev_score(y, z, groups_true, group_rows):
    """AP of the spam head, averaged with the group macro-F1 when there are enough group rows."""
    if y.any() and not y.all():
        score = float(average_precision_score(y, z[:, 0]))
    else:
        score = 0.0
    if len(group_rows) >= 20:
        pred = z[group_rows][:, GROUP_SLICE].argmax(1)
        f1 = float(f1_score(groups_true, pred, labels=list(range(len(CODES))), average="macro", zero_division=0))
        score = (score + f1) / 2
    return score


def fit_transformer(rows, model_name=VISOBERT, tokenizer="auto", segmented=None, max_length=128,
                    learning_rate=5e-5, tau=0.8, head_learning_rate=1e-3, weight_decay=0.01,
                    batch_size=32, max_epochs=5, patience=2, dev_frac=0.10, top_k=3, strip_p=0.3,
                    type_weight=1.0, group_weight=1.0, warmup=0.1, train_layers=None, max_rows=None,
                    emoji_min_count=50, prefix="nn", device=None, seed=42):
    """Fine-tune on past rows only (docs 13 § 2.3, § 3.2).

    The newest ``dev_frac`` of the rows is the dev window (never shuffled into training).
    Dev is scored every half epoch; training stops after ``patience`` epochs without a new
    best, and the ``top_k`` best checkpoints are averaged. ``strip_p`` is the share of training
    texts whose diacritics are randomly stripped (25/50/100% of words) each time they are read.
    ``train_layers`` keeps only the top N layers trainable (CPU runs); ``max_rows`` keeps the
    newest rows.
    """
    torch = _torch()
    from transformers import AutoModel, get_linear_schedule_with_warmup

    _seed(seed)
    rng = random.Random(seed)
    device = torch.device(_device(device))
    rows = list(rows)
    if max_rows and len(rows) > max_rows:
        rows = rows[-max_rows:]
    cut = max(1, int(round(len(rows) * (1 - dev_frac)))) if dev_frac else len(rows)
    train_rows, dev_rows = rows[:cut], rows[cut:]
    texts = [text_raw(r) for r in train_rows]
    Y = _targets([r["is_spam"] for r in train_rows], [r["categories"] for r in train_rows]).astype(np.float32)
    gmask = (Y[:, 0] == 0) & (Y[:, 1:].sum(1) > 0)
    tidx, tval = type_index(train_rows)
    types = np.full(len(train_rows), -1, dtype=np.int64)
    types[tidx] = tval

    try:
        tok = load_tokenizer(model_name, tokenizer, segmented)
        encoder = AutoModel.from_pretrained(model_name, use_kernels=False)
    except OSError as exc:
        raise ValueError(f"Không tải được {model_name}. Với vinai/phobert-*, chấp nhận điều khoản trên "
                         f"huggingface.co rồi đặt HF_TOKEN; hoặc dùng model_name={PHOBERT_OPEN}.") from exc

    # Out-of-vocabulary emoji seen often enough get their own embedding row (docs 13 § 3.6).
    counts = Counter(c for t in texts for c in set(emoji_chars(t)))
    oov = sorted(c for c, n in counts.items() if n >= emoji_min_count and tok.is_unknown(c))
    added = 0
    if oov:
        emb = encoder.get_input_embeddings()
        added = tok.add(oov, emb.num_embeddings)
        if added:
            size = (tok.first_added + len(tok.added)) if isinstance(tok, SentencePieceTokenizer) else len(tok.tk)
            mean = emb.weight.detach().mean(0)
            old = emb.num_embeddings
            encoder.resize_token_embeddings(max(size, old))
            with torch.no_grad():
                encoder.get_input_embeddings().weight[old:] = mean

    net = _net(encoder)
    # Start each output at its training prevalence, so early steps learn content, not the prior.
    p_spam = np.clip(Y[:, 0].mean(), 1e-3, 1 - 1e-3)
    p_type = (np.bincount(tval, minlength=len(SPAM_TYPES)) + 1.0) / (len(tval) + len(SPAM_TYPES))
    p_group = np.clip(Y[gmask, 1:].mean(0) if gmask.any() else np.full(len(CODES), .1), 1e-3, 1 - 1e-3)
    bias = np.r_[np.log(p_spam / (1 - p_spam)), np.log(p_type), np.log(p_group / (1 - p_group))]
    with torch.no_grad():
        net.heads.bias.copy_(torch.from_numpy(bias.astype(np.float32)))
    if train_layers is not None:
        for p in net.encoder.parameters():
            p.requires_grad = False
        _, layers = layers_of(net.encoder)
        for layer in layers[-train_layers:] if train_layers else []:
            for p in layer.parameters():
                p.requires_grad = True
    net = net.to(device)

    base_ids = encode_batch(tok, texts, max_length)
    truncated = float(np.mean([len(x) >= max_length for x in base_ids])) if base_ids else 0.0
    optimizer = torch.optim.AdamW(param_groups(net, learning_rate, tau, head_learning_rate, weight_decay))
    per_epoch = math.ceil(len(texts) / batch_size)
    total = max_epochs * per_epoch
    schedule = get_linear_schedule_with_warmup(optimizer, int(warmup * total), total)
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")
    bce = torch.nn.BCEWithLogitsLoss(reduction="none")
    ce = torch.nn.CrossEntropyLoss(reduction="none")

    dev_y = np.array([r["is_spam"] for r in dev_rows], dtype=bool)
    dev_g = [i for i, r in enumerate(dev_rows) if not r["is_spam"] and r["categories"]]
    dev_true = np.array([CODES.index(dev_rows[i]["categories"][0]) for i in dev_g], dtype=np.int64)
    dev_texts = [text_raw(r) for r in dev_rows]
    model = TransformerText(net, tok, max_length)

    def batches(order):
        for i in range(0, len(order), batch_size):
            yield order[i:i + batch_size]

    best, evals, losses, bad, step = [], [], [], 0, 0
    half = max(1, per_epoch // 2)
    stop = False
    for epoch in range(max_epochs):
        order = np.random.default_rng(seed + epoch).permutation(len(texts))
        net.train()
        for k, b in enumerate(batches(order)):
            ids = []
            for j in b:
                aug = strip_random(texts[j], strip_p, rng=rng) if strip_p else texts[j]
                ids.append(base_ids[j] if aug == texts[j] else encode_batch(tok, [aug], max_length)[0])
            x, att = pad(ids, tok.pad_id)
            x, att = x.to(device), att.to(device)
            y = torch.from_numpy(Y[b]).to(device)
            gm = torch.from_numpy(gmask[b].astype(np.float32)).to(device)
            tt = torch.from_numpy(types[b]).to(device)
            tm = (tt >= 0).float()
            with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                z = net(x, att).float()
            loss = bce(z[:, 0], y[:, 0]).mean()
            if group_weight:
                g = (bce(z[:, GROUP_SLICE], y[:, 1:]).mean(1) * gm).sum() / gm.sum().clamp(min=1)
                loss = loss + group_weight * g
            if type_weight:
                t = (ce(z[:, TYPE_SLICE], tt.clamp(min=0)) * tm).sum() / tm.sum().clamp(min=1)
                loss = loss + type_weight * t
            optimizer.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            schedule.step()
            step += 1
            losses.append(loss.item())
            last = k == per_epoch - 1
            if dev_rows and ((k + 1) == half or last):  # mid-epoch and end of epoch
                score = _dev_score(dev_y, model.logits(dev_texts), dev_true, dev_g)
                net.train()
                evals.append(dict(epoch=round(epoch + (k + 1) / per_epoch, 2), step=step, score=round(score, 5),
                                  loss=round(float(np.mean(losses[-half:])), 5)))
                if not best or score > best[0][0]:
                    bad = 0
                else:
                    bad += 1
                state = {n: v.detach().to("cpu", copy=True) for n, v in net.state_dict().items()}
                best = sorted(best + [(score, step, state)], key=lambda s: -s[0])[:top_k]
                if bad >= 2 * patience:
                    stop = True
                    break
        if stop:
            break
    if best:
        net.load_state_dict(_average([s for _, _, s in best]))
    net.eval()
    model.info = dict(backend="transformer", model=model_name, tokenizer=type(tok).__name__, rows=len(rows),
                      train_n=len(train_rows), dev_n=len(dev_rows), steps=step, epochs_run=round(step / per_epoch, 2),
                      max_length=max_length, truncated_share=round(truncated, 4), tau=tau,
                      learning_rate=learning_rate, strip_p=strip_p, added_tokens=oov if added else [],
                      averaged=[dict(score=round(s, 5), step=t) for s, t, _ in best], evals=evals,
                      train_layers=train_layers, device=device.type, seed=seed,
                      loss_first=float(np.mean(losses[:20])) if losses else None,
                      loss_last=float(np.mean(losses[-20:])) if losses else None)
    model.prefix = prefix
    return model


PRESETS = {
    "visobert": dict(model_name=VISOBERT, tokenizer="spm"),
    "phobert": dict(model_name=PHOBERT, tokenizer="auto"),
    "xlmr": dict(model_name=XLMR, tokenizer="auto"),
}


# --------------------------------------------------------------------------- SetFit (alternative)


@dataclass
class SetFitText:
    """Sentence-transformer body with logistic heads on its embeddings.

    With a TF-IDF vectorizer (hybrid), the heads read [TF-IDF | weight x embedding].
    """
    body: object
    spam: object
    groups: object
    segmented: bool
    batch_size: int = 64
    info: dict = field(default_factory=dict)
    vectorizer: object = None
    embed_weight: float = 1.0
    cache: EmbeddingCache = field(default=None, repr=False)
    types: TypeHead = None
    prefix: str = "setfit"

    def embed(self, texts):
        if self.cache is None:
            self.cache = EmbeddingCache()
        return self.cache.get_many(lambda t: _encode_sorted(self.body, t, self.segmented, self.batch_size),
                                   [str(t) for t in texts])

    def features(self, texts, E=None):
        E = self.embed(texts) if E is None else E
        if self.vectorizer is None:
            return E
        return sparse.hstack([self.vectorizer.transform(texts),
                              sparse.csr_matrix(E * self.embed_weight)], format="csr")

    def transform(self, texts):
        X = self.features(list(texts))
        return self.spam.decision_function(X), self.groups.predict_proba(X)

    def outputs(self, rows):
        X = self.features([r["text"] for r in rows])
        types = self.types.predict_proba(X) if self.types is not None else None
        return columns(self.prefix, self.spam.decision_function(X), self.groups.predict_proba(X), types)

    def __getstate__(self):
        state = dict(self.__dict__)
        state["body"] = _pack_sentence_transformer(self.body)
        state["cache"] = None
        return state

    def __setstate__(self, state):
        state["body"] = _unpack_sentence_transformer(state["body"])
        state.setdefault("vectorizer", None)
        state.setdefault("embed_weight", 1.0)
        state.setdefault("types", None)
        state.setdefault("prefix", "setfit")
        state["cache"] = None
        self.__dict__.update(state)


def _few_shot(Y, per_label, rng):
    """Up to per_label rows for each of the ten targets (rows may serve several targets)."""
    chosen = set()
    for j in range(Y.shape[1]):
        idx = np.flatnonzero(Y[:, j])
        if len(idx):
            chosen.update(rng.choice(idx, size=min(per_label, len(idx)), replace=False).tolist())
    rest = np.flatnonzero(Y.sum(1) == 0)
    if len(rest):
        chosen.update(rng.choice(rest, size=min(per_label, len(rest)), replace=False).tolist())
    return sorted(chosen)


def fit_setfit(rows, body=PHOBERT_OPEN, samples_per_label=48, num_iterations=0, epochs=1, batch_size=32,
               learning_rate=2e-5, max_length=128, segmented=None, head_c=1.0, hybrid=True,
               embed_weight=1.0, device=None, seed=42):
    """SetFit (Tunstall et al., 2022) or, with num_iterations=0, a frozen body plus TF-IDF (hybrid)."""
    from sentence_transformers import SentenceTransformer

    _seed(seed)
    segmented = _needs_segmentation(body) if segmented is None else segmented
    device = _device(device)
    rows = list(rows)
    texts = [r["text"] for r in rows]
    is_spam = [r["is_spam"] for r in rows]
    categories = [r["categories"] for r in rows]
    Y = _targets(is_spam, categories)
    picked = []
    if num_iterations:
        from datasets import Dataset
        from setfit import SetFitModel, Trainer, TrainingArguments
        model = SetFitModel(model_body=SentenceTransformer(body, device=device), multi_target_strategy="one-vs-rest")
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
        encoder, cache = _frozen_body(body, device, max_length)
    text = SetFitText(encoder, None, None, segmented, cache=cache,
                      vectorizer=make_vectorizer().fit(texts) if hybrid else None, embed_weight=embed_weight,
                      info=dict(backend="setfit", body=body, few_shot_n=len(picked), tuned=bool(num_iterations),
                                num_iterations=num_iterations, epochs=epochs, head_c=head_c,
                                hybrid=hybrid, device=device))
    X = text.features(texts)
    text.spam, text.groups = group_heads(X, is_spam, categories, max_iter=2000, C=head_c)
    text.types = TypeHead.fit(X, rows)
    return text


# --------------------------------------------------------------------------- B3 semantic context


@dataclass
class SemanticEncoder:
    """B3: frozen sentence encoder, no labels. 768 -> PCA 128 -> L2 -> int8 (docs 13 § 2.4)."""
    body: object
    segmented: bool
    mean: np.ndarray
    components: np.ndarray
    batch_size: int = 128
    info: dict = field(default_factory=dict)
    cache: EmbeddingCache = field(default=None, repr=False)

    def _project(self, texts):
        E = _encode_sorted(self.body, texts, self.segmented, self.batch_size)
        Z = (E - self.mean) @ self.components.T
        Z /= np.clip(np.linalg.norm(Z, axis=1, keepdims=True), 1e-9, None)
        return np.round(Z * 127).astype(np.int8)

    def encode(self, rows):
        if self.cache is None:
            self.cache = EmbeddingCache()
        texts = [text_raw(r) for r in rows]
        out = self.cache.get_many(self._project, texts)
        return out if out is not None else np.zeros((0, self.components.shape[0]), dtype=np.int8)

    def __getstate__(self):
        state = dict(self.__dict__)
        state["body"] = _pack_sentence_transformer(self.body)
        state["cache"] = None
        return state

    def __setstate__(self, state):
        state["body"] = _unpack_sentence_transformer(state["body"])
        state["cache"] = None
        self.__dict__.update(state)


def fit_semantic(rows, body=PHOBERT_OPEN, dim=128, max_fit=20_000, max_length=128, device=None, seed=42):
    """Fit the PCA projection on distinct texts of the given (past) rows only."""
    device = _device(device)
    segmented = _needs_segmentation(body)
    encoder, _ = _frozen_body(body, device, max_length)
    texts = list(dict.fromkeys(text_raw(r) for r in rows))
    if len(texts) > max_fit:
        texts = [texts[i] for i in sorted(np.random.default_rng(seed).choice(len(texts), max_fit, replace=False))]
    E = _encode_sorted(encoder, texts, segmented, 128)
    mean = E.mean(0)
    _, _, vt = np.linalg.svd(E - mean, full_matrices=False)
    k = min(dim, vt.shape[0])
    return SemanticEncoder(encoder, segmented, mean.astype(np.float32), vt[:k].astype(np.float32),
                           info=dict(body=body, dim=k, fit_texts=len(texts), device=device))


# --------------------------------------------------------------------------- registry

BACKENDS = {"tfidf": fit_text, "setfit": fit_setfit,
            **{name: partial(fit_transformer, **preset) for name, preset in PRESETS.items()}}
PREFIXES = {"tfidf": "tfidf", "setfit": "setfit", "visobert": "nn", "phobert": "nn", "xlmr": "nn"}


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
    """A fit(rows) callable with options bound; name and column prefix kept for reports."""
    if name not in BACKENDS:
        raise ValueError(f"Bộ mã hóa văn bản không hợp lệ: {name}. Chọn {', '.join(BACKENDS)}.")
    options = dict(options)
    prefix = options.pop("prefix", PREFIXES[name])
    if name == "tfidf" and options:
        raise ValueError("TF-IDF không nhận tùy chọn.")
    if not re.fullmatch(r"[a-z][a-z0-9]*", prefix):
        raise ValueError("Tiền tố cột chỉ gồm chữ thường và số.")
    base = partial(BACKENDS[name], **options)

    def fit(rows):
        model = base(rows)
        model.prefix = prefix
        return model

    fit.backend_name, fit.backend_options, fit.prefix = name, dict(options), prefix
    return fit
