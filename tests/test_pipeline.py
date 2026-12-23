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
        for name in ("tfidf_spam_logit", "tfidf_group_p9", "tfidf_group_max", "tfidf_type_pFLOOD", "digit_ratio"):
            self.assertIn(name, self.model.names)
        self.assertNotIn("accent_ratio", self.model.names)  # style stats are opt-in
        self.assertFalse(any(n.startswith("sem_") for n in self.model.names))
        self.assertEqual(self.report["flag_column"], "tfidf_spam_logit")
        self.assertTrue(all(f["text_ap"] is not None for f in self.report["folds"]))
        self.assertIn("text_only_tfidf", self.report["models"])
        self.assertEqual({"content", "behavior", "combined"} - set(self.report["models"]), set())
        self.assertIn("advisory", self.report)
        self.assertLessEqual(self.report["best_iteration"], 600)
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
        test = self.report["models"]["content"]["test"]
        for key in ("tp", "fp", "tn", "fn"):
            self.assertEqual(replay[key], test[key])
        out = outputs[0]
        self.assertEqual(set(out["user_stats"]), {"1s", "1m", "1h", "24h"})
        self.assertIn(out["category"]["code"], range(1, 10))
        self.assertIn(out["user_alert"]["level"], ("NONE", "WATCH", "WARN", "BLOCK_SUGGESTED"))
        self.assertEqual(out["seq"], self.idx)
        self.assertNotIn("userid", out)
        self.assertIn("top_features", out)
        self.assertIn(out["spam_type_guess"]["type"], ("ADVERTISING", "NONSENSE", "PRANK", "FLOOD", "HARASSMENT"))

    def test_content_and_behaviour_are_separate(self):
        m = self.model
        self.assertFalse(set(m.content_names) & set(m.behavior_names))
        self.assertTrue(all(n.startswith("tfidf_") for n in m.content_names))
        self.assertIn("user_n_1h", m.behavior_names)
        self.assertNotIn("tfidf_spam_logit", m.behavior_names)
        for n in ("user_text_flag_24h", "template_text_flag_24h", "length",
                  "near_n_1h", "gps_missing", "history_limited", "sin_hour"):
            self.assertNotIn(n, m.behavior_names)
            self.assertNotIn(n, m.content_names)
        self.assertIn("near_n_1h", m.names)          # still computed for the store and alerts
        # The verdict ignores the sender's history: same text, any history, same probability.
        r = dict(text="vay tiền nhanh lãi thấp 0912345678", timestamp=1_700_000_000, longitude=None,
                 latitude=None, userid="u")
        alone = Session(m).score([dict(r, timestamp=r["timestamp"] + 11)])[0]
        burst = Session(m).score([dict(r, timestamp=r["timestamp"] + k) for k in range(12)])[-1]
        self.assertAlmostEqual(alone["spam_probability"], burst["spam_probability"], places=10)
        self.assertNotEqual(alone["behavior"]["risk"], burst["behavior"]["risk"])
        self.assertIn(burst["advisory"]["level"], ("NONE", "CONTENT_SPAM", "CONTENT_AND_BEHAVIOR", "BEHAVIOR_SUSPECT"))

    def test_behaviour_suspect_advisory(self):
        # Content says clean (threshold above 1), behaviour says suspicious (threshold 0).
        m = replace(self.model, threshold=1.01, behavior_threshold=0.0)
        r = dict(text="quán karaoke hát to sau 23 giờ", timestamp=1_700_000_000, longitude=None,
                 latitude=None, userid="u")
        outs = Session(m).score([dict(r, timestamp=r["timestamp"] + k) for k in range(6)])
        out = outs[-1]
        self.assertFalse(out["is_spam"])
        self.assertEqual(out["advisory"]["level"], "BEHAVIOR_SUSPECT")
        self.assertTrue(out["advisory"]["reasons"])
        self.assertTrue(all(isinstance(t, str) for t in out["advisory"]["reasons"]))
        self.assertEqual(out["user_alert"]["level"] != "BLOCK_SUGGESTED", True)
        json.dumps(outs, allow_nan=False, ensure_ascii=False)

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


class FusionTests(unittest.TestCase):
    """Two backends, per-window scaling and fixed rounds (docs 13 § 3.1, § 3.5)."""

    def test_two_backends_scaled(self):
        from antispam.neural import backend
        rows = v9_sample()[0]
        fits = [backend("tfidf"), backend("tfidf", prefix="b")]
        model, report = train(rows, "test", text_backends=fits, standardize=["b"], tree_rounds=60,
                              style_stats=True)
        self.assertIn("upper_ratio", model.names)
        self.assertEqual([t.prefix for t in model.texts], ["tfidf", "b"])
        self.assertIn("b_spam_logit", model.names)
        self.assertIn("b_spam_logit", model.scale)
        self.assertEqual(report["n_trees"], 60)
        self.assertIn(report["groups"]["source"], ("tfidf", "b", "tfidf+b"))
        self.assertEqual(len(report["folds"]), 8)
        idx = boundaries(rows)[-1]
        clean = [{k: v for k, v in r.items() if k not in LABEL_KEYS} for r in rows]
        outputs = model.score(clean[idx:], clean[:idx])
        replay = metrics([r["is_spam"] for r in rows[idx:]], [o["spam_probability"] for o in outputs],
                         model.threshold)
        for key in ("tp", "fp", "tn", "fn"):
            self.assertEqual(replay[key], report["models"]["content"]["test"][key])

    def test_duplicate_prefix_rejected(self):
        from antispam.neural import backend
        with self.assertRaises(ValueError):
            train(v9_sample()[0], "test", text_backends=[backend("tfidf"), backend("tfidf")])

    def test_diagnose_runs(self):
        from antispam.diagnose import diagnose
        rows = v9_sample()[0]
        model, _ = train(rows, "test", tree_rounds=40)
        idx = boundaries(rows)[-1]
        out = diagnose(model, rows[idx:], repeats=2, n_boot=20, history=rows[idx - 50:idx])
        self.assertEqual(out["history_n"], 50)
        self.assertEqual(out["permutation"]["text_tfidf"]["target"], "content")
        self.assertEqual(out["permutation"]["user"]["target"], "behavior")
        self.assertEqual(set(out["metrics"]), {"content", "behavior", "combined", "text_only_tfidf"})
        self.assertIn("advisory_on_missed_spam", out["advisory"])
        json.dumps(out, allow_nan=False)
