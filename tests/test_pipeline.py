import json
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np

from tests.fixtures import sample_rows
from antispam.data import parse_row
from antispam.evaluation import metrics
from antispam.model import Session, urgency_hint
from antispam.training import train, boundaries


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(map(parse_row, sample_rows(700)))
        cls.model, cls.report = train(cls.rows, "synthetic_demo")
        cls.idx = boundaries(cls.rows)[-1]

    def test_time_folds(self):
        for fold in self.report["folds"]:
            self.assertLess(fold["last_fit_ts"], fold["first_score_ts"])
        self.assertEqual(len(self.model.names),24)
        self.assertNotIn("userid",self.model.names)
        self.assertNotIn("label",self.model.names)
        self.assertNotIn("timestamp",self.model.names)
        json.dumps(self.report, allow_nan=False)
        tied = [dict(r, timestamp=i//3) for i,r in enumerate(self.rows)]
        for j in boundaries(tied):
            self.assertLess(tied[j-1]["timestamp"], tied[j]["timestamp"])

    def test_saved_model_replays_holdout_without_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "tiny.joblib"
            joblib.dump(self.model,p)
            model = joblib.load(p)
        clean = [{k:v for k,v in r.items() if k!="label"} for r in self.rows]
        history, batch = clean[:self.idx], clean[self.idx:]
        outputs = model.score(batch, history, explain=True)
        session = Session(model,history)
        scores = [session.score([r])[0]["spam_probability"] for r in batch]
        np.testing.assert_allclose(scores, [o["spam_probability"] for o in outputs], atol=1e-10)
        y = [r["label"] for r in self.rows[self.idx:]]
        replay = metrics(y,scores,model.threshold)
        for key in ("tp","fp","tn","fn","brier","average_precision"):
            self.assertAlmostEqual(replay[key],self.report["models"]["stack"]["test"][key])
        self.assertIn("top_features", outputs[0])
        self.assertNotIn("userid",outputs[0])

    def test_continuous_stream_ties_and_late_arrival(self):
        r = dict(self.rows[0], text="rác trên phố", timestamp=999)
        session = Session(self.model)
        a = session.score([r])[0]
        b = session.score([r])[0]
        self.assertEqual(a,b)
        self.assertFalse(a["duplicate_candidate"])
        with self.assertRaises(ValueError):
            session.score([dict(r,timestamp=998)])
        self.assertTrue(session.score([dict(r,timestamp=1000)])[0]["duplicate_candidate"])
        with self.assertRaises(ValueError):
            self.model.score([r],history=[r])

    def test_urgency_overrides_spam_even_without_gps(self):
        from dataclasses import replace
        model = replace(self.model, threshold=0)
        r = dict(self.rows[0], text="cháy nhà, cứu với!", longitude=None, latitude=None)
        out = model.score([r])[0]
        self.assertTrue(out["suspected_spam"])
        self.assertEqual(out["decision"], "PRIORITY_REVIEW")
        self.assertTrue(urgency_hint("CỨU TÔI"))
        self.assertFalse(urgency_hint("cần sửa vỉa hè"))

    def test_degenerate_training(self):
        with self.assertRaises(ValueError):
            train([dict(r,label=0) for r in self.rows])
        with self.assertRaises(ValueError):
            boundaries([dict(r,timestamp=0) for r in self.rows])

    def test_location_object_and_missing_point(self):
        row = dict(text="Chào", timestamp=100, userid="a",
                   location={"longitude":105.8, "latitude":21.0})
        self.assertEqual(parse_row(row,False)["longitude"],105.8)
        self.assertIsNone(parse_row(dict(row,location=None),False)["latitude"])
        with self.assertRaises(ValueError):
            parse_row(dict(row,latitude=12),False)
