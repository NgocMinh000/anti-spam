"""Train on artifacts/v9, replay the whole stream as in deployment, summarise the test split.

    python -m v9.data.prepare && python -m v9.evaluate

Writes artifacts/v9/run/{model.joblib, metrics.json, evaluation.json}. Synthetic
data only: the numbers check the mechanics, not real-world accuracy.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np

from antispam.data import load_csv
from antispam.evaluation import metrics
from antispam.model import Session
from antispam.neural import BACKENDS, backend, parse_options
from antispam.training import boundaries, train

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=ROOT / "artifacts/v9")
    p.add_argument("--out", type=Path, default=ROOT / "artifacts/v9/run")
    p.add_argument("--max-fpr", type=float, default=0.01)
    p.add_argument("--text", choices=sorted(BACKENDS), default="tfidf")
    p.add_argument("--text-option", action="append", metavar="KEY=VALUE")
    p.add_argument("--latency-n", type=int, default=2000, help="Single-report calls timed on a warm session")
    a = p.parse_args()
    rows = load_csv(a.data / "inputs.csv", labels=a.data / "labels.csv")
    with (a.data / "audit.csv").open(encoding="utf-8") as f:
        audit = list(csv.DictReader(f))
    # load_csv sorts stably; the generator already wrote arrival order, so audit aligns.
    assert [r["timestamp"] for r in rows] == sorted(r["timestamp"] for r in rows)

    fit = backend(a.text, **parse_options(a.text_option))
    model, report = train(rows, kind="synthetic_v9", max_fpr=a.max_fpr, ablate=True, text_backend=fit)
    a.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, a.out / "model.joblib", compress=2)
    (a.out / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    labels = ("is_spam", "category", "categories", "spam_type")
    clean = [{k: v for k, v in r.items() if k not in labels} for r in rows]
    start = perf_counter()
    outputs = Session(model).score(clean)
    replay_seconds = perf_counter() - start
    f = boundaries(rows)[-1]
    test = range(f, len(rows))
    y = np.array([rows[i]["is_spam"] for i in test])
    p_test = np.array([outputs[i]["spam_probability"] for i in test])
    flagged = p_test >= model.threshold

    by_type = defaultdict(lambda: [0, 0])
    for i, hit in zip(test, flagged):
        t = rows[i]["spam_type"]
        if t:
            by_type[t][0] += 1
            by_type[t][1] += int(hit)
    personas = defaultdict(Counter)
    for i in test:
        personas[audit[i]["persona"]][outputs[i]["user_alert"]["level"]] += 1

    # Single-report latency on a warm session, as in a stream.
    session = Session(model, clean[:f])
    start = perf_counter()
    timed = clean[f:f + a.latency_n]
    for r in timed:
        session.score([r])
    latency_ms = (perf_counter() - start) / max(len(timed), 1) * 1000

    evaluation = dict(
        n=len(rows), test_n=len(test),
        replay=dict(seconds=round(replay_seconds, 1), test=metrics(y, p_test, model.threshold)),
        recall_by_spam_type={t: dict(n=n, caught=c, recall=c / n) for t, (n, c) in sorted(by_type.items())},
        alerts_by_persona={k: dict(sorted(v.items())) for k, v in sorted(personas.items())},
        decisions=dict(Counter(outputs[i]["decision"] for i in test)),
        group_confidence=Counter(outputs[i]["category"]["confidence"] for i in test),
        latency_ms_per_report=round(latency_ms, 2),
    )
    (a.out / "evaluation.json").write_text(json.dumps(evaluation, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(evaluation, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
