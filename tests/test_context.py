import math
import unittest

from antispam.context import Context


def report(t, user="u", text="ngập ở đường 12", lon=105.8, lat=21.0):
    return dict(timestamp=t, userid=user, text=text, longitude=lon, latitude=lat)


class ContextTests(unittest.TestCase):
    def test_cold_missing_and_finite(self):
        ctx = Context()
        for lon, lat in [(None, None), (105.8, None), (181, 0), (0, math.nan)]:
            ctx.add(report(100, lon=lon, lat=lat))
        r = report(101, lon=None)
        f = ctx.features(r)
        self.assertEqual(f["gps_missing"], 1)
        self.assertEqual(f["user_count_24h"], 4)
        self.assertEqual(ctx.features(report(101))["nearby_count_1h"], 0)
        self.assertEqual(ctx.features(dict(r, label="spam")), f)
        self.assertTrue(all(type(x) is float and math.isfinite(x) for x in f.values()))
        cold = ctx.features(report(101, user="new"))
        self.assertEqual(list(cold), list(f))
        self.assertEqual(cold["user_no_history_24h"], 1)
        self.assertEqual(cold["user_gap_seconds"], -1)

    def test_time_order_and_ties(self):
        ctx = Context()
        ctx.add(report(100))
        before = ctx.features(report(110))
        ctx.add(report(110))
        self.assertEqual(ctx.features(report(110)), before)
        self.assertEqual(ctx.features(report(111))["user_gap_seconds"], 1)
        self.assertEqual(ctx.features(report(111))["exact_count_24h"], 2)
        with self.assertRaises(ValueError):
            ctx.features(report(101))
        with self.assertRaises(ValueError):
            ctx.add(report(101))

    def test_window_edges_and_expiry(self):
        ctx = Context()
        for t in (0, 1, 86400 - 3600, 86400 - 600, 86400 - 60, 86400):
            ctx.add(report(t))
        f = ctx.features(report(86400))
        self.assertEqual(f["user_count_1m"], 1)
        self.assertEqual(f["user_count_10m"], 2)
        self.assertEqual(f["user_count_1h"], 3)
        self.assertEqual(f["user_count_24h"], 5)
        self.assertEqual(f["nearby_count_1h"], 3)
        self.assertEqual(f["template_count_1h"], 3)
        self.assertEqual(ctx.features(report(172801)), Context().features(report(172801)))
        ctx.add(report(172801, user="z", text="other", lon=None))
        self.assertEqual(len(ctx._history), 1)
        self.assertFalse(ctx._grid)
        self.assertEqual(len(ctx._users), 1)
        self.assertEqual(len(ctx._templates), 1)

    def test_different_gps_cells_exact_distance_and_dateline(self):
        ctx = Context()
        for lon in (179.999, 179.9991, -179.9989, -179.988):
            ctx.add(report(10, lon=lon, lat=0))
        f = ctx.features(report(20, lon=-179.999, lat=0))
        self.assertEqual(f["nearby_count_1h"], 3)
        self.assertEqual(f["nearby_users_1h"], 1)
        self.assertEqual(f["nearby_same_template_1h"], 3)
        # One point either side of a 300 m radius along a meridian in Vietnam.
        ctx = Context()
        for distance in (299.9, 300.1):
            ctx.add(report(10, lat=21.0 + math.degrees(distance / 6371008.8)))
        self.assertEqual(ctx.features(report(20))["nearby_count_1h"], 1)

    def test_templates_exact_matches_and_similarity(self):
        ctx = Context()
        ctx.add(report(1))
        ctx.add(report(2))
        ctx.add(report(3, user="another", text="ngập ở đường 777"))
        f = ctx.features(report(4))
        self.assertEqual(f["user_exact_count_24h"], 2)
        self.assertEqual(f["user_duplicate_ratio"], 0.5)
        self.assertEqual(f["template_count_24h"], 3)
        self.assertEqual(f["template_users_24h"], 2)
        self.assertEqual(f["exact_count_24h"], 2)
        self.assertEqual(f["max_trigram_jaccard"], 1)
        ctx = Context()
        ctx.add(report(1, text="abcde"))
        # {abc, bcd, cde} vs {abc, bcd, cdf}
        self.assertEqual(ctx.features(report(2, text="abcdf"))["max_trigram_jaccard"], 0.5)
        ctx.add(report(3, text="ab"))
        self.assertEqual(ctx.features(report(4, text="aa"))["max_trigram_jaccard"], 0)
        self.assertEqual(ctx.features(report(4, text="ab"))["max_trigram_jaccard"], 1)

    def test_coverage_flags(self):
        ctx = Context(max_events=3, per_key_limit=2)
        for t in range(1, 5):
            ctx.add(report(t))
        f = ctx.features(report(5))
        for key in ("history_capped", "user_capped", "template_capped", "nearby_capped"):
            self.assertEqual(f[key], 1)
        for key in ("user_count_1m", "template_count_24h", "nearby_count_1h"):
            self.assertEqual(f[key], 2)
        self.assertEqual(ctx.features(report(86402))["history_capped"], 0)
        self.assertEqual(ctx.features(report(86405)), Context().features(report(86405)))
