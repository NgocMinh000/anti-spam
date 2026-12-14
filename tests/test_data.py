import csv
import tempfile
import unittest
from pathlib import Path

from tests.fixtures import sample_rows
from antispam.data import FIELDS, load_csv, normalize, parse_row


class TestInput(unittest.TestCase):
    def setUp(self):
        self.row = dict(text=" CHÁY  NHÀ ", timestamp="2026-01-01T07:00:00",
                        longitude="", latitude="", userid=" 001a ", label="0")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cases.csv"

    def test_unicode_and_blank_fields(self):
        self.assertEqual(normalize("   CHA\u0301Y\n nhà  2!"), "cháy nhà 2!")
        parsed = parse_row(self.row)
        self.assertEqual(parsed["userid"], "001a")
        self.assertEqual(parsed["text"], "cháy nhà")
        self.assertIsNone(parsed["longitude"])
        self.assertIsNone(parsed["latitude"])
        self.assertEqual(parsed["label"], 0)
        self.assertEqual(parse_row(dict(self.row, text=""))["text"], "")
        self.assertNotIn("label", parse_row(self.row, labeled=False))
        del self.row["label"]
        self.assertNotIn("label", parse_row(self.row, labeled=False))
        with self.assertRaises(ValueError):
            parse_row(self.row)

    def test_timestamp_formats(self):
        seconds = parse_row(self.row)["timestamp"]
        for value in [seconds, str(seconds), "2026-01-01T00:00Z",
                      "2026-01-01 09:00:00+09:00", "2026-01-01T07:00:00.512+07:00"]:
            self.assertEqual(parse_row(dict(self.row, timestamp=value))["timestamp"], seconds)

    def test_reject_malformed(self):
        for changes in [
            dict(latitude="21"), dict(longitude="106"),
            dict(latitude="21", longitude="nan"), dict(latitude="91", longitude=105),
            dict(latitude=0, longitude=181), dict(userid="  "), dict(userid=None),
            dict(label="true"), dict(label="2"), dict(timestamp="2026-02-30T10:11Z"),
            dict(timestamp="2026-01-01"), dict(timestamp=1700000000000),
            dict(timestamp=""), dict(timestamp="2026-05-06T00:00+00:70")
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_row(dict(self.row, **changes))

    def test_bom_multiline_and_stable_sort(self):
        with self.path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows([self.row, dict(self.row, timestamp=1, text="A,\nB"),
                              dict(self.row, timestamp=1, text="C")])
        self.assertEqual([r["text"] for r in load_csv(self.path)], ["a, b", "c", "cháy nhà"])

    def test_no_private_content_in_diagnostics(self):
        header = ",".join(FIELDS) + "\n"
        for content, lineno in [
            (header + "text,private,,,demo,0\n", 2),
            (header + '"private",1,,,a,1\nprivate,1,,,a\n', 3),
            (header + '"private', 2),
            (header + "text,1,,,user,0\nprivate,1,,,user,3", 3),
            (header.strip() + ",userid\n", 1),
            (header.strip() + ",private\n", 1),
        ]:
            self.path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, f"Dòng {lineno}:") as exc:
                load_csv(self.path)
            self.assertNotIn("private", str(exc.exception))
        self.path.write_bytes(header.encode() + b"ok,1,,,demo,0\n\xff")
        with self.assertRaisesRegex(ValueError, "Dòng 3:"):
            load_csv(self.path)

    def test_sample_reproducible_and_mixed(self):
        data = sample_rows()
        self.assertEqual(len(data), 2400)
        self.assertEqual(data[:20], sample_rows(20))
        for i in range(0, len(data), 240):
            self.assertEqual({r["label"] for r in data[i:i + 240]}, {0, 1})
        self.assertEqual([r["timestamp"] for r in data], sorted(r["timestamp"] for r in data))
