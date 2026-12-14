"""Local verification on the small synthetic benchmark only."""
import csv
import json
import sys
from pathlib import Path
from collections import Counter
from time import perf_counter_ns

import joblib
import numpy as np
from .prepare import read_cache
from .compare import BRANCH_SETS
from .model import Session
from .frozen import Experts, BRANCHES


class Replay:
    """Share a single live pass over the held-out texts among all four models."""
    def __init__(self, enc, texts):
        self.info, self.keys = enc.info, enc.keys
        self.values = dict(zip(texts, enc.transform(texts)))

    def transform(self, texts):
        return np.array([self.values[t] for t in texts])


def check(folder):
    rows, frozen, _ = read_cache(folder)
    fit = folder / "fit"
    with (fit/"test_scores.csv").open(encoding="utf-8") as fp:
        predictions = list(csv.DictReader(fp))
    n = len(predictions)
    for row in rows:
        del row["label"]
    history, test = rows[:-n], rows[-n:]
    output = {}
    with Experts(BRANCHES) as workers:
        texts = [r["text"] for r in test]
        fresh = Replay(workers, texts)
        np.testing.assert_allclose(fresh.transform(texts), frozen[-n:], atol=1e-6)
        for title in BRANCH_SETS:
            model = joblib.load(fit/(title+".joblib"))
            stream = Session(model, history, experts=fresh)
            results = [stream.score([r])[0] for r in test]
            scores = [r["spam_probability"] for r in results]
            expected = [float(r[title+"_p"]) for r in predictions]
            flags = [int(r[title+"_flag"]) for r in predictions]
            np.testing.assert_allclose(scores, expected, rtol=0, atol=1e-9)
            np.testing.assert_array_equal([r["suspected_spam"] for r in results], flags)
            output[title] = dict(checked=n, max_delta=float(np.max(np.abs(np.subtract(scores,expected)))),
                                 actions=dict(Counter(r["decision"] for r in results)))
            if title=="both":
                live = Session(model, history, experts=workers)
                times = []
                for row, p in zip(test[:24], expected):
                    start = perf_counter_ns()
                    res = live.score([row])[0]
                    times.append((perf_counter_ns()-start)*1e-6)
                    np.testing.assert_allclose(res["spam_probability"], p, atol=1e-9)
                output[title]["warm_ms"] = dict(n=len(times),p50=float(np.median(times)),
                                                 p95=float(np.percentile(times,95)))
    print(json.dumps(output,indent=2))


if __name__=="__main__":
    check(Path(sys.argv[1]))
