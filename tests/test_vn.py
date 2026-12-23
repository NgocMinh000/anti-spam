import random
import unittest

from antispam.vn import accent_ratio, strip_accents, strip_random, upper_ratio


class VietnameseTests(unittest.TestCase):
    def test_strip_accents(self):
        self.assertEqual(strip_accents("Quán Karaoke ĐÊM khuya ồn ào"), "Quan Karaoke DEM khuya on ao")

    def test_ratios(self):
        self.assertEqual(accent_ratio("quán karaoke hát"), 2 / 3)
        self.assertEqual(accent_ratio("quan karaoke hat"), 0.0)
        self.assertEqual(accent_ratio("0912 345"), 0.0)
        self.assertEqual(upper_ratio("VAY Tien"), 4 / 7)
        self.assertEqual(upper_ratio("123"), 0.0)

    def test_strip_random(self):
        text = "quán karaoke hát tới 2h sáng"
        self.assertEqual(strip_random(text, p=0.0), text)
        rng = random.Random(1)
        outs = {strip_random(text, p=1.0, rng=rng) for _ in range(50)}
        self.assertIn(strip_accents(text), outs)
        self.assertTrue(all(len(o.split()) == len(text.split()) for o in outs))
        self.assertGreater(len(outs), 2)


if __name__ == "__main__":
    unittest.main()
