"""P4 backends: option parsing, helpers and the pluggable text backend in training.

The real SetFit/PhoBERT fits download models and need the neural group; they run only with
ANTISPAM_NEURAL_TESTS=1.
"""
import os
import unittest

import numpy as np

from antispam.neural import (EmbeddingCache, SetFitText, _targets, _unique, backend, emoji_chars, layers_of,
                             param_groups, parse_options)
from antispam.text import fit_text, group_heads, make_vectorizer
from antispam.training import train
from tests.fixtures import v9_sample


class OptionTests(unittest.TestCase):
    def test_parse_types(self):
        got = parse_options(["epochs=2", "learning-rate=3e-5", "segmented=true", "max_rows=none",
                             "body=bkai-foundation-models/vietnamese-bi-encoder"])
        self.assertEqual(got, dict(epochs=2, learning_rate=3e-5, segmented=True, max_rows=None,
                                   body="bkai-foundation-models/vietnamese-bi-encoder"))

    def test_bad_option(self):
        with self.assertRaises(ValueError):
            parse_options(["epochs"])

    def test_backend_registry(self):
        with self.assertRaises(ValueError):
            backend("bert")
        with self.assertRaises(ValueError):
            backend("tfidf", epochs=1)
        fit = backend("phobert", max_epochs=3)
        self.assertEqual((fit.backend_name, fit.backend_options, fit.prefix), ("phobert", {"max_epochs": 3}, "nn"))
        self.assertEqual(backend("visobert", prefix="vis").prefix, "vis")
        with self.assertRaises(ValueError):
            backend("visobert", prefix="Bad-Name")


class HelperTests(unittest.TestCase):
    def test_unique_restores_order(self):
        texts = ["bb", "a", "bb", "", "ccc", "a"]
        distinct, back = _unique(texts)
        self.assertEqual(len(distinct), 4)
        self.assertEqual([distinct[i] for i in back], texts)
        self.assertEqual([len(t) for t in distinct], sorted(len(t) for t in distinct))

    def test_targets_mask_groups_of_spam(self):
        Y = _targets([0, 1, 0], [(3, 7), (), ()])
        self.assertEqual(Y.tolist(), [[0, 0, 0, 1, 0, 0, 0, 1, 0, 0],
                                      [1] + [0] * 9,
                                      [0] * 10])


class TransformerHelperTests(unittest.TestCase):
    def test_emoji_chars(self):
        self.assertEqual(emoji_chars("gọi ngay ⚡📢 0912"), ["⚡", "📢"])

    def test_llrd_groups(self):
        from torch import nn

        class Body(nn.Module):
            def __init__(self):
                super().__init__()
                self.embeddings = nn.Linear(2, 2)
                self.encoder = nn.Module()
                self.encoder.layer = nn.ModuleList([nn.Linear(2, 2) for _ in range(3)])
                self.pooler = nn.Linear(2, 2)

        net = nn.Module()
        net.encoder, net.heads = Body(), nn.Linear(2, 15)
        groups = param_groups(net, lr=1.0, tau=0.5, head_lr=10.0, weight_decay=0.01)
        rates = sorted({g["lr"] for g in groups})
        # embeddings 0.5^3, layers 0.5^2, 0.5, 1 (pooler too), heads 10.
        self.assertEqual(rates, [0.125, 0.25, 0.5, 1.0, 10.0])
        self.assertTrue(any(g["weight_decay"] == 0 for g in groups))
        self.assertEqual(sum(p.numel() for g in groups for p in g["params"]),
                         sum(p.numel() for p in net.parameters()))
        self.assertEqual(len(layers_of(net.encoder)[1]), 3)


class FakeBody:
    """Deterministic stand-in for a sentence-transformer: counts what it encodes."""

    def __init__(self):
        self.encoded = 0

    def encode(self, texts, **_):
        self.encoded += len(texts)
        E = np.array([[len(t), t.count("a"), t.count(" "), 1.0] for t in texts], dtype=np.float32)
        return E / np.linalg.norm(E, axis=1, keepdims=True)


class SetFitTextTests(unittest.TestCase):
    def test_cache_encodes_each_text_once(self):
        cache = EmbeddingCache(limit=3)
        calls = []

        def encode(texts):
            calls.append(list(texts))
            return np.eye(4, dtype=np.float32)[[len(t) % 4 for t in texts]]

        first = cache.get_many(encode, ["a", "bb", "a"])
        cache.get_many(encode, ["bb", "ccc"])
        self.assertEqual(calls, [["a", "bb"], ["ccc"]])
        np.testing.assert_array_equal(first[0], first[2])
        cache.get_many(encode, ["dddd"])
        self.assertNotIn("a", cache.items)  # oldest evicted past the limit

    def test_embedding_and_hybrid_heads(self):
        rows = v9_sample()[0][:400]
        texts = [r["text"] for r in rows]
        y = [r["is_spam"] for r in rows]
        cats = [r["categories"] for r in rows]
        for hybrid in (False, True):
            body = FakeBody()
            model = SetFitText(body, None, None, False,
                               vectorizer=make_vectorizer().fit(texts) if hybrid else None)
            model.spam, model.groups = group_heads(model.features(texts), y, cats, C=10)
            margins, groups = model.transform(texts[:50] + texts[:50])
            self.assertEqual((margins.shape, groups.shape), ((100,), (100, 9)))
            np.testing.assert_allclose(margins[:50], margins[50:])
            self.assertEqual(body.encoded, len(set(texts)))  # the 100 scored texts were cached
            cols = model.outputs(rows[:5])
            self.assertIn("setfit_group_p9", cols)
            self.assertNotIn("setfit_type_pFLOOD", cols)  # no type head was fitted here


class PluggableTrainingTests(unittest.TestCase):
    def test_custom_backend_is_used_and_reported(self):
        rows = v9_sample()[0]
        calls = []

        def fit(train_rows):
            calls.append(len(train_rows))
            model = fit_text(train_rows)
            model.info = dict(backend="probe")
            return model

        fit.backend_name, fit.backend_options = "probe", {"k": 1}
        _, report = train(rows, kind="test", text_backend=fit, tree_rounds=40)
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls, sorted(calls))
        self.assertEqual(report["text_backend"], dict(name="probe", prefix="tfidf", options={"k": 1},
                                                      info=dict(backend="probe")))
        self.assertTrue(all("seconds" in f for f in report["folds"]))


@unittest.skipUnless(os.environ.get("ANTISPAM_NEURAL_TESTS") == "1", "set ANTISPAM_NEURAL_TESTS=1")
class NeuralFitTests(unittest.TestCase):
    """Downloads models; checks shapes and that a pickled model scores identically."""

    def check(self, name, **options):
        import io
        import joblib
        rows = v9_sample()[0][:300]
        model = backend(name, **options)(rows[:200])
        cols = model.outputs(rows[200:])
        p = model.prefix
        self.assertEqual(cols[f"{p}_spam_logit"].shape, (100,))
        groups = np.column_stack([cols[f"{p}_group_p{c}"] for c in range(1, 10)])
        self.assertTrue(np.isfinite(cols[f"{p}_spam_logit"]).all() and ((groups >= 0) & (groups <= 1)).all())
        buf = io.BytesIO()
        joblib.dump(model, buf)
        buf.seek(0)
        loaded = joblib.load(buf)  # loaded models run on CPU (ANTISPAM_DEVICE unset)
        net = getattr(loaded, "net", None) or getattr(loaded, "body", None)
        self.assertEqual(next(net.parameters()).device.type, "cpu")
        again = loaded.outputs(rows[200:])
        # Trained and first scored on the GPU in float16; reloaded in float32 on the CPU.
        np.testing.assert_allclose(again[f"{p}_spam_logit"], cols[f"{p}_spam_logit"], atol=0.05)
        return model, cols

    def test_setfit(self):
        self.check("setfit", samples_per_label=4, num_iterations=1)

    def test_visobert(self):
        model, cols = self.check("visobert", max_epochs=1, max_length=48, batch_size=16)
        self.assertIn("nn_group_entropy", cols)
        self.assertIn("nn_type_pFLOOD", cols)

    def test_phobert(self):
        # vinai/phobert-* is gated; the open bkai encoder has the same architecture and pyvi input.
        self.check("phobert", model_name="bkai-foundation-models/vietnamese-bi-encoder",
                   max_epochs=1, max_length=48, batch_size=16)


if __name__ == "__main__":
    unittest.main()
