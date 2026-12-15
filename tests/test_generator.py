import unittest

from v9.data.generate import INPUT_FIELDS, generate, summary
from tests.fixtures import v9_sample


class GeneratorTests(unittest.TestCase):
    def test_deterministic_schema_and_order(self):
        a = generate(n=600, seed=3, days=10)
        self.assertEqual(a, generate(n=600, seed=3, days=10))
        inputs, labels, audit = a
        self.assertTrue(all(tuple(r) == INPUT_FIELDS for r in inputs))
        self.assertEqual([x["seq"] for x in audit], list(range(len(inputs))))
        ts = [r["timestamp"] for r in inputs]
        self.assertEqual(ts, sorted(ts))
        for lab in labels:
            self.assertEqual(lab["is_spam"], int(bool(lab["spam_type"])))
            if not lab["is_spam"]:
                self.assertIn(lab["category"], range(1, 10))

    def test_mix_and_split_hygiene(self):
        rows, audit = v9_sample()
        info = summary(*generate(n=4000, seed=7, days=30))
        # Only a flood burst straddling a split boundary may share its text.
        self.assertLessEqual(info["families_shared_across_splits"], info["families"] // 100)
        spam = sum(r["is_spam"] for r in rows) / len(rows)
        self.assertTrue(0.08 < spam < 0.25, spam)
        self.assertEqual({r["category"] for r in rows if not r["is_spam"]}, set(range(1, 10)))
        self.assertTrue({"citizen", "group", "repeat", "bot", "spammer"} <= {a["persona"] for a in audit})
        # Bots send several reports inside one second at least once.
        same = sum(a["timestamp"] == b["timestamp"] and a["userid"] == b["userid"]
                   for a, b in zip(rows, rows[1:]))
        self.assertGreater(same, 0)
