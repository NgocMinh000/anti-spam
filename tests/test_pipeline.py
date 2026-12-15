import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import joblib
import numpy as np

from tests.fixtures import v9_sample
from antispam.evaluation import metrics
from antispam.model import Session
from antispam.training import boundaries, train

LABEL_KEYS = ("is_spam", "category", "categories", "spam_type")


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.audit = v9_sample()
        cls.model, cls.report = train(cls.rows, "synthetic_v9_test")
        cls.idx = boundaries(cls.rows)[-1]

    def test_time_folds_and_report(self):
        for fold in self.report["folds"]:
            self.assertLess(fold["last_fit_ts"], fold["first_score_ts"])
        for banned in ("userid", "is_spam", "category", "timestamp", "seq"):
            self.assertNotIn(banned, self.model.names)
        self.assertIn("user_n_1s", self.model.names)
        self.assertIn("group_p9", self.model.names)
        json.dumps(self.report, allow_nan=False)
        groups = self.report["groups"]["test"]
        self.assertEqual(len(groups["f1_per_group"]), 9)
        self.assertGreater(groups["accuracy"], 0.5)

    def test_saved_model_replays_holdout_without_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "tiny.joblib"
            joblib.dump(self.model, p)
            model = joblib.load(p)
        clean = [{k: v for k, v in r.items() if k not in LABEL_KEYS} for r in self.rows]
        history, batch = clean[:self.idx], clean[self.idx:]
        outputs = model.score(batch, history, explain=True)
        session = Session(model, history)
        one_by_one = [session.score([r])[0] for r in batch]
        np.testing.assert_allclose([o["spam_probability"] for o in one_by_one],
                                   [o["spam_probability"] for o in outputs], atol=1e-10)
        self.assertEqual([o["user_stats"] for o in one_by_one], [o["user_stats"] for o in outputs])
        # Replay through history matches the training stream exactly.
        y = [r["is_spam"] for r in self.rows[self.idx:]]
        replay = metrics(y, [o["spam_probability"] for o in outputs], model.threshold)
        test = self.report["models"]["stack"]["test"]
        for key in ("tp", "fp", "tn", "fn"):
            self.assertEqual(replay[key], test[key])
        out = outputs[0]
        self.assertEqual(set(out["user_stats"]), {"1s", "1m", "1h", "24h"})
        self.assertIn(out["category"]["code"], range(1, 10))
        self.assertIn(out["user_alert"]["level"], ("NONE", "WATCH", "WARN", "BLOCK_SUGGESTED"))
        self.assertEqual(out["seq"], self.idx)
        self.assertNotIn("userid", out)
        self.assertIn("top_features", out)

    def test_profile_counts_and_same_second(self):
        model = replace(self.model, threshold=0.0)
        r = dict(text="vay tiền nhanh 0912345678", timestamp=5_000_000_000 % 4_000_000_000,
                 longitude=None, latitude=None, userid="x")
        session = Session(model)
        outs = session.score([r, r, r])
        self.assertEqual([o["user_stats"]["1s"]["total"] for o in outs], [0, 1, 2])
        self.assertEqual(outs[2]["user_stats"]["1s"]["suspected_spam"], 2)
        self.assertEqual(outs[0]["user_alert"]["level"], "NONE")
        self.assertEqual(outs[1]["user_alert"]["level"], "WATCH")
        self.assertEqual(outs[2]["user_alert"]["level"], "WARN")
        self.assertTrue(outs[1]["duplicate_candidate"])
        later = session.score([dict(r, timestamp=r["timestamp"] + 3600)])[0]
        self.assertEqual(later["user_stats"]["1h"]["total"], 3)
        self.assertEqual(later["user_stats"]["1s"]["total"], 0)
        with self.assertRaises(ValueError):
            session.score([r])

    def test_group_always_assigned(self):
        out = self.model.score([dict(text="", timestamp=1, longitude=None, latitude=None, userid="z")])[0]
        self.assertIn(out["category"]["code"], range(1, 10))
        self.assertEqual(out["decision"] in ("REVIEW", "SUSPECTED_SPAM"), True)

    def test_degenerate_training(self):
        with self.assertRaises(ValueError):
            train([dict(r, is_spam=0) for r in self.rows])
        with self.assertRaises(ValueError):
            boundaries([dict(r, timestamp=0) for r in self.rows])
