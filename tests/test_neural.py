"""P4 backends: option parsing, helpers and the pluggable text backend in training.

The real SetFit/PhoBERT fits download models and need the neural group; they run only with
ANTISPAM_NEURAL_TESTS=1.
"""
import os
import unittest

import numpy as np

from antispam.neural import _targets, _unique, backend, parse_options
from antispam.text import fit_text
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
        fit = backend("phobert", epochs=3)
        self.assertEqual((fit.backend_name, fit.backend_options), ("phobert", {"epochs": 3}))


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


class PluggableTrainingTests(unittest.TestCase):
    def test_custom_backend_is_used_and_reported(self):
        rows = v9_sample()[0]
        calls = []

        def fit(texts, is_spam, categories):
            calls.append(len(texts))
            model = fit_text(texts, is_spam, categories)
            model.info = dict(backend="probe")
            return model

        fit.backend_name, fit.backend_options = "probe", {"k": 1}
        _, report = train(rows, kind="test", text_backend=fit)
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls, sorted(calls))
        self.assertEqual(report["text_backend"], dict(name="probe", options={"k": 1},
                                                      info=dict(backend="probe")))
        self.assertTrue(all("seconds" in f for f in report["folds"]))


@unittest.skipUnless(os.environ.get("ANTISPAM_NEURAL_TESTS") == "1", "set ANTISPAM_NEURAL_TESTS=1")
class NeuralFitTests(unittest.TestCase):
    """Downloads models; checks shapes and that a pickled model scores identically."""

    def check(self, name, **options):
        import io
        import joblib
        rows = v9_sample()[0][:300]
        texts = [r["text"] for r in rows]
        y = np.array([r["is_spam"] for r in rows])
        model = backend(name, **options)(texts[:200], y[:200], [r["categories"] for r in rows[:200]])
        margins, groups = model.transform(texts[200:])
        self.assertEqual((margins.shape, groups.shape), ((100,), (100, 9)))
        self.assertTrue(np.isfinite(margins).all() and ((groups >= 0) & (groups <= 1)).all())
        buf = io.BytesIO()
        joblib.dump(model, buf)
        buf.seek(0)
        again = joblib.load(buf).transform(texts[200:])
        np.testing.assert_allclose(again[0], margins, atol=1e-5)

    def test_setfit(self):
        self.check("setfit", samples_per_label=4, num_iterations=1)

    def test_phobert(self):
        self.check("phobert", model_name="bkai-foundation-models/vietnamese-bi-encoder",
                   epochs=1, train_layers=0, max_length=48)


if __name__ == "__main__":
    unittest.main()
