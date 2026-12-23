import math
import unittest

import numpy as np

from antispam.alerts import alert
from antispam.behavior import SEM_FEATURES, BehaviorStore, sender_profile, template_key


def report(t, user="u", text="karaoke số 12 ồn quá", lon=105.8, lat=21.0):
    return dict(timestamp=t, userid=user, text=text, longitude=lon, latitude=lat)


class BehaviourTests(unittest.TestCase):
    def test_windows_are_inclusive_and_exclude_current(self):
        s = BehaviorStore()
        for t in (0, 1, 2, 2, 62, 3602, 86402):
            f, _, past = s.observe(report(t))
        # At 86402 the window starts at 2, inclusive: 2, 2, 62 and 3602 remain.
        self.assertEqual(f["user_n_24h"], 4)
        s2 = BehaviorStore()
        stats = [s2.observe(report(t))[0] for t in (100, 100, 100, 101, 102)]
        self.assertEqual([x["user_n_1s"] for x in stats], [0, 1, 2, 3, 1])
        self.assertEqual(stats[0]["user_no_history_24h"], 1)
        self.assertEqual(stats[1]["user_gap_seconds"], 0)
        self.assertEqual(stats[4]["user_gap_seconds"], 1)
        s3 = BehaviorStore()
        for t in (0, 60, 61, 3600, 3660):
            f = s3.observe(report(t))[0]
        self.assertEqual((f["user_n_1m"], f["user_n_1h"], f["user_n_24h"]), (1, 3, 4))

    def test_flags_profiles_and_order(self):
        s = BehaviorStore()
        events = []
        for t, flag in ((10, True), (10, False), (11, True)):
            _, e, past = s.observe(report(t), flag)
            events.append(e)
        for e, sus in zip(events, (True, True, False)):
            e.suspected = sus
        f, _, past = s.observe(report(12))
        self.assertEqual(f["user_text_flag_1h"], 2)
        profile = sender_profile(past, 12)
        self.assertEqual(profile["1s"], {"total": 1, "suspected_spam": 0})
        self.assertEqual(profile["1h"], {"total": 3, "suspected_spam": 2})
        self.assertEqual([e.seq for e in past], [2, 1, 0])
        with self.assertRaises(ValueError):
            s.observe(report(11))

    def test_text_and_place_signals(self):
        s = BehaviorStore()
        s.observe(report(0, "a", "vay tiền 0912345678"))
        s.observe(report(5, "b", "Vay tien 0987654321", lon=105.8001))
        f = s.observe(report(9, "c", "vay tiền 0912345678", lon=105.8002))[0]
        self.assertEqual(template_key("Vay tiền 09"), template_key("vay tien 12"))
        self.assertEqual((f["exact_n_24h"], f["template_n_24h"], f["template_users_24h"]), (1, 2, 2))
        self.assertEqual((f["near_n_1h"], f["near_users_1h"]), (2, 2))
        self.assertEqual(f["max_trigram_jaccard"], 1.0)
        far = s.observe(report(10, "d", "khác", lon=105.81))[0]
        self.assertEqual(far["near_n_1h"], 0)
        gone = s.observe(report(10, "e", "khác", lon=None))[0]
        self.assertEqual((gone["gps_missing"], gone["near_n_1h"]), (1, 0))
        self.assertTrue(all(type(v) is float and math.isfinite(v) for v in gone.values()))

    def test_limits(self):
        s = BehaviorStore(max_events=3, per_key_limit=2)
        for t in range(5):
            f = s.observe(report(t))[0]
        self.assertEqual(f["user_n_24h"], 2)
        self.assertEqual(f["history_limited"], 1)
        with self.assertRaises(ValueError):
            BehaviorStore(max_events=0)


class AlertTests(unittest.TestCase):
    def profile(self, **counts):
        p = {w: {"total": 0, "suspected_spam": 0} for w in ("1s", "1m", "1h", "24h")}
        for key, (total, bad) in counts.items():
            p[key.replace("w", "")] = {"total": total, "suspected_spam": bad}
        return p

    def test_levels(self):
        self.assertEqual(alert(self.profile(), False), {"level": "NONE", "reasons": []})
        self.assertEqual(alert(self.profile(w1s=(1, 0)), False)["level"], "WATCH")
        warn = alert(self.profile(w1h=(4, 2), w24h=(4, 2)), True)
        self.assertEqual(warn["level"], "WARN")
        self.assertIn("3 tin bị nghi rác trong 1 giờ", warn["reasons"])
        self.assertEqual(alert(self.profile(w1h=(19, 0), w24h=(19, 0)), False)["level"], "BLOCK_SUGGESTED")
        self.assertEqual(alert(self.profile(w24h=(2, 0)), True)["level"], "NONE")


class SemanticTests(unittest.TestCase):
    def vec(self, *v):
        v = np.array(v, dtype=float)
        return np.round(v / np.linalg.norm(v) * 127).astype(np.int8)

    def test_paraphrase_counts(self):
        s = BehaviorStore(semantic=True)
        a, b = self.vec(1, 0, 0), self.vec(0.99, 0.1, 0)
        f0 = s.observe(report(0, user="u1", text="quán hát to quá"), sem=a)[0]
        self.assertEqual(f0["sem_para_n_24h"], 0)
        self.assertEqual(f0["sem_max_cos_user_24h"], -1.0)
        # Another sender, same place, different words: a paraphrase within the hour.
        f1 = s.observe(report(10, user="u2", text="karaoke ầm ĩ lắm"), sem=b)[0]
        self.assertEqual((f1["sem_para_n_24h"], f1["sem_para_users_24h"]), (1, 1))
        self.assertGreater(f1["sem_max_cos_near_1h"], 0.92)
        f2 = s.observe(report(20, user="u1", text="cửa hàng cầm đồ"), sem=self.vec(0, 0, 1))[0]
        self.assertEqual(f2["sem_para_n_24h"], 0)
        self.assertLess(f2["sem_max_cos_user_24h"], 0.1)

    def test_plain_store_has_no_sem_features(self):
        f = BehaviorStore().observe(report(0))[0]
        self.assertFalse(set(SEM_FEATURES) & set(f))
        g = BehaviorStore(semantic=True).observe(report(0))[0]
        self.assertTrue(set(SEM_FEATURES) <= set(g))
