import json
import unittest

from antispam.evaluation import choose_threshold, metrics, subgroup_metrics


class EvaluationTests(unittest.TestCase):
    def test_tied_score_group_cannot_be_split(self):
        for labels in ([1, 0, 0], [0, 1, 0]):
            self.assertGreater(choose_threshold(labels, [1, 1, 0.1], 0.49), 1)
            self.assertEqual(choose_threshold(labels, [1, 1, 0.1], 0.50), 1)

    def test_tie_in_recall_chooses_highest_threshold(self):
        y = [0, 1, 0, 1, 0]
        p = [0.7, 0.9, 0.5, 0.2, 0.1]
        self.assertEqual(choose_threshold(y, p, 1 / 3), 0.9)
        self.assertEqual(choose_threshold(y, p, 2 / 3), 0.2)

    def test_small_samples_and_absent_class(self):
        self.assertGreater(choose_threshold([0, 1], [0.9, 0.8]), 1)
        self.assertEqual(choose_threshold([1, 0], [0.9, 0.8], 0), 0.9)
        for labels in ([], [1], [0, 0]):
            p = [1.0] * len(labels)
            t = choose_threshold(labels, p)
            self.assertGreater(t, 1)
            result = metrics(labels, p, t)
            self.assertEqual(result["tp"] + result["fp"], 0)
            self.assertIsNone(result["precision"])
            self.assertIsNone(result["average_precision"])
            json.dumps(result, allow_nan=False)

    def test_probability_metrics(self):
        result = metrics([1, 0, 0, 1], [1, 0.5, 0, 0.25], 0.5)
        for key in ("tp", "fp", "tn", "fn"):
            self.assertEqual(result[key], 1)
        for key in ("precision", "recall", "fpr"):
            self.assertEqual(result[key], 0.5)
        self.assertAlmostEqual(result["average_precision"], (1 + 2 / 3) / 2)
        self.assertAlmostEqual(result["brier"], (0.25 + 0.75**2) / 4)
        json.dumps(result, allow_nan=False)

    def test_bad_inputs(self):
        for y, p in (([1], []), ([2], [0]), ([0], [float("nan")]), ([0], [1.1])):
            with self.assertRaises(ValueError):
                choose_threshold(y, p)
        with self.assertRaises(ValueError):
            choose_threshold([1, 0], [0.2, 0.1], -0.1)

    def test_slices_are_relative_to_training(self):
        train = [{"userid": "a", "text": "one"}]
        test = [
            {"userid": "b", "text": "one", "is_spam": 0},
            {"userid": "b", "text": "two", "is_spam": 1},
            {"userid": "a", "text": "three", "is_spam": 1},
        ]
        scores = subgroup_metrics(train, test, [0.8, 0.9, 0.1], 0.5)
        self.assertEqual(scores["unseen_user"]["fp"], 1)
        self.assertEqual(scores["unseen_text"]["recall"], 0.5)
        self.assertEqual(scores["unseen_both"]["n"], 1)
        self.assertEqual(scores["unseen_both"]["tp"], 1)
        self.assertIsNone(scores["unseen_both"]["fpr"])
        json.dumps(subgroup_metrics(train, [], [], 0.5), allow_nan=False)
