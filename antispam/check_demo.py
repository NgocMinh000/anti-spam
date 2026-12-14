"""Replay only the small demo, one request at a time on a warm CPU."""
import json
import os
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter_ns

import joblib
import numpy as np

from .data import load_csv
from .evaluation import metrics
from .model import Session


def replay(folder):
    model = joblib.load(folder / "model.joblib")
    report = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
    if model.kind != "synthetic_demo" or report["kind"] != model.kind:
        raise ValueError("Chỉ phát lại dữ liệu demo.")
    data = load_csv(folder / "synthetic.csv")
    n = report["split_counts"]["test"]
    labels = [r.pop("label") for r in data]
    before, test = data[:-n], data[-n:]
    session = Session(model, before)
    duration, probabilities, decisions = [], [], Counter()
    for row in test:
        start = perf_counter_ns()
        out = session.score([row])[0]
        duration.append((perf_counter_ns() - start) / 1e6)
        probabilities.append(out["spam_probability"])
        decisions[out["decision"]] += 1
    expected = report["models"]["stack"]["test"]
    actual = metrics(labels[-n:], probabilities, model.threshold)
    if any(actual[k] != expected[k] for k in ("tp", "fp", "tn", "fn")):
        raise ValueError("Ma trận nhầm lẫn khi phát lại khác kết quả ban đầu.")
    batch = model.score(test, before)
    delta = float(np.max(np.abs(np.array(probabilities) - [o["spam_probability"] for o in batch])))
    if delta > 1e-8:
        raise ValueError("Kết quả theo lô khác kết quả từng tin.")
    return dict(kind=model.kind, count=n, allowed_cpus=sorted(os.sched_getaffinity(0)),
                nice=os.nice(0), max_batch_delta=delta, decisions=dict(decisions),
                timing_ms={f"p{p}":round(float(np.percentile(duration,p)),4)
                           for p in (50,95,99)}, replay=actual)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])),allow_nan=False,indent=2))
