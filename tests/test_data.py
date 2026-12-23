import csv
import tempfile
import unittest
from pathlib import Path

from antispam.data import INPUTS, LABELS, FIELDS, load_csv, normalize, parse_row


class TestInput(unittest.TestCase):
    def setUp(self):
        self.row = dict(text=" QUÁN  KARAOKE ", timestamp="2026-01-01T07:00:00",
                        longitude="", latitude="", userid=" 001a ", is_spam="0",
                        category="7", categories_extra="3", spam_type="")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cases.csv"

    def test_unicode_blank_fields_and_labels(self):
        self.assertEqual(normalize("   CHÁY\n nhà  2!"), "cháy nhà 2!")
        parsed = parse_row(self.row)
        self.assertEqual(parsed["userid"], "001a")
        self.assertEqual(parsed["text"], "quán karaoke")
        self.assertEqual(parsed["text_raw"].lower(), parsed["text"])
        self.assertIsNone(parsed["longitude"])
        self.assertEqual((parsed["is_spam"], parsed["category"], parsed["categories"]), (0, 7, (7, 3)))
        self.assertIsNone(parsed["spam_type"])
        self.assertNotIn("is_spam", parse_row(self.row, labeled=False))
        spam = parse_row(dict(self.row, is_spam="1", category="", categories_extra="", spam_type="flood"))
        self.assertEqual((spam["category"], spam["categories"], spam["spam_type"]), (None, (), "FLOOD"))
        self.assertEqual(parse_row(dict(self.row, categories_extra="3;8"))["categories"], (7, 3, 8))
        self.assertEqual(parse_row(dict(self.row, categories_extra="3|8"))["categories"], (7, 3, 8))

    def test_timestamp_formats(self):
        seconds = parse_row(self.row)["timestamp"]
        for value in [seconds, str(seconds), "2026-01-01T00:00Z",
                      "2026-01-01 09:00:00+09:00", "2026-01-01T07:00:00.512+07:00"]:
            self.assertEqual(parse_row(dict(self.row, timestamp=value))["timestamp"], seconds)

    def test_reject_malformed(self):
        for changes in [
            dict(latitude="21"), dict(longitude="106"),
            dict(latitude="21", longitude="nan"), dict(latitude="91", longitude=105),
            dict(userid="  "), dict(userid=None), dict(is_spam="true"), dict(is_spam="2"),
            dict(category="10"), dict(category="0"), dict(category=""), dict(categories_extra="x"),
            dict(spam_type="FLOOD"), dict(is_spam="1", category="", spam_type="other"),
            dict(timestamp="2026-02-30T10:11Z"), dict(timestamp="2026-01-01"), dict(timestamp=""),
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_row(dict(self.row, **changes))
        with self.assertRaises(ValueError):
            parse_row(dict(self.row, label="1"))

    def test_location_object(self):
        row = dict(text="Chào", timestamp=100, userid="a", location={"longitude": 105.8, "latitude": 21.0})
        self.assertEqual(parse_row(row, False)["longitude"], 105.8)
        self.assertIsNone(parse_row(dict(row, location=None), False)["latitude"])
        with self.assertRaises(ValueError):
            parse_row(dict(row, latitude=12), False)

    def write(self, path, rows, fields):
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    def test_bom_multiline_stable_sort_and_label_file(self):
        rows = [self.row, dict(self.row, timestamp=1, text="A,\nB"), dict(self.row, timestamp=1, text="C")]
        self.write(self.path, rows, FIELDS)
        self.assertEqual([r["text"] for r in load_csv(self.path)], ["a, b", "c", "quán karaoke"])
        inputs, labels = self.path.with_name("in.csv"), self.path.with_name("lab.csv")
        self.write(inputs, rows, INPUTS)
        self.write(labels, [dict(r, category=str(i + 1)) for i, r in enumerate(rows)], LABELS)
        merged = load_csv(inputs, labels=labels)
        self.assertEqual([r["category"] for r in merged], [2, 3, 1])
        self.assertEqual(len(load_csv(inputs, labeled=False)), 3)
        self.write(labels, [self.row], LABELS)
        with self.assertRaisesRegex(ValueError, "khác số dòng"):
            load_csv(inputs, labels=labels)

    def test_no_private_content_in_diagnostics(self):
        header = ",".join(FIELDS) + "\n"
        for content, lineno in [
            (header + "text,private,,,demo,0,1,,\n", 2),
            (header + '"private",1,,,a,1,,,\nprivate,1,,,a\n', 3),
            (header + '"private', 2),
            (header + "text,1,,,user,0,1,,\nprivate,1,,,user,0,12,,", 3),
            (header.strip() + ",userid\n", 1),
            (header.strip() + ",private\n", 1),
        ]:
            self.path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, f"Dòng {lineno}:") as exc:
                load_csv(self.path)
            self.assertNotIn("private", str(exc.exception))
        self.path.write_bytes(header.encode() + b"ok,1,,,demo,0,1,,\n\xff")
        with self.assertRaisesRegex(ValueError, "Dòng 3:"):
            load_csv(self.path)
