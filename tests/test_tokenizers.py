"""ViSoBERT ids built straight from SentencePiece (transformers 5 splits Vietnamese words wrongly).

Downloads the tokenizer; runs only with ANTISPAM_NEURAL_TESTS=1.
"""
import os
import pickle
import unittest


@unittest.skipUnless(os.environ.get("ANTISPAM_NEURAL_TESTS") == "1", "set ANTISPAM_NEURAL_TESTS=1")
class ViSoBERTTokenizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from antispam.neural import VISOBERT, SentencePieceTokenizer
        cls.tok = SentencePieceTokenizer.from_hub(VISOBERT)

    def test_pieces_and_ids(self):
        sp = self.tok.sp
        text = "quán karaoke hát tới 2h sáng"
        self.assertEqual(sp.encode(text, out_type=str), ["▁quán", "▁karaoke", "▁hát", "▁tới", "▁2", "h", "▁sáng"])
        ids = self.tok.encode(text, 128)
        self.assertEqual(ids[0], 0)
        self.assertEqual(ids[-1], 2)
        self.assertEqual(ids[1:-1], [i + 1 for i in sp.encode(text)])
        self.assertLessEqual(len(self.tok.encode("a " * 500, 32)), 32)

    def test_added_emoji_and_pickle(self):
        tok = pickle.loads(pickle.dumps(self.tok))
        self.assertTrue(tok.is_unknown("📢"))
        tok.add(["📢"], 15004)
        ids = tok.encode("gọi ngay 📢", 32)
        self.assertIn(15004, ids)
        again = pickle.loads(pickle.dumps(tok))
        self.assertEqual(again.encode("gọi ngay 📢", 32), ids)


if __name__ == "__main__":
    unittest.main()
