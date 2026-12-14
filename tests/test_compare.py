import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import joblib
import numpy as np

from antispam.compare import BRANCH_SETS, run_comparison
from antispam.frozen import BRANCHES
from antispam.model import Session
from antispam.prepare import read_cache
from antispam.scenarios import build
from antispam.training import boundaries


class FakeExperts:
    def __init__(self, keys):
        self.keys = tuple(keys)
        self.info = {k: {"revision": "mock"} for k in keys}

    def __enter__(self):
        return self

    def __exit__(self,*args):
        pass

    def transform(self,texts):
        return np.array([[len(t), len(t.split())] for t in texts], dtype=np.float32)


class CompareTests(unittest.TestCase):
    def test_chronological_scenarios(self):
        rows, tags = build()
        self.assertEqual(len(rows),2400)
        self.assertEqual(len(tags),2400)
        f = boundaries(rows)[-1]
        self.assertFalse(any(t.startswith("new_") for t in tags[:f]))
        self.assertTrue(any(t.startswith("new_") for t in tags[f:]))
        self.assertTrue(set(r["text"] for r in rows if r["label"]) &
                        set(r["text"] for r in rows if not r["label"]))
        self.assertTrue(all("tag" not in row for row in rows))

    def test_comparison_and_replay(self):
        with TemporaryDirectory() as tmp, patch("antispam.prepare.Experts",FakeExperts):
            folder = Path(tmp)
            report = run_comparison(folder)
            rows, _, meta = read_cache(folder)
            self.assertEqual(meta["columns"],list(BRANCHES))
            with (folder/"fit/test_scores.csv").open() as fp:
                expected = list(csv.DictReader(fp))
            self.assertEqual(len(expected),report["splits"]["test"])
            f = boundaries(rows)[-1]
            self.assertEqual(f, int(expected[0]["index"])-1)
            for title, keys in BRANCH_SETS.items():
                model = joblib.load(folder/"fit"/(title+".joblib"))
                self.assertEqual(model.expert_keys,keys)
                self.assertEqual(len(model.names),24+len(keys))
                session = Session(model,rows[:f],FakeExperts(BRANCHES))
                out = session.score(rows[f:])
                np.testing.assert_allclose([r["spam_probability"] for r in out],
                                          [float(r[title+"_p"]) for r in expected],atol=1e-10)
                self.assertEqual([int(o["suspected_spam"]) for o in out],
                                 [int(r[title+"_flag"]) for r in expected])
            stale = FakeExperts(BRANCHES)
            stale.info["xlm_margin"]["revision"]="other"
            with self.assertRaises(ValueError):
                Session(model,experts=stale).score(rows[:1])
            manifest = folder/"manifest.json"
            info = json.loads(manifest.read_text())
            info["input_sha256"] = "wrong"
            manifest.write_text(json.dumps(info))
            with self.assertRaises(ValueError):
                read_cache(folder)
            with self.assertRaises(ValueError):
                run_comparison(folder)
