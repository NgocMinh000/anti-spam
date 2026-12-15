"""Small V9 synthetic stream for CPU unit tests only."""
from functools import lru_cache

from antispam.data import parse_labels, parse_row
from v9.data.generate import generate


@lru_cache(maxsize=4)
def v9_sample(n=4000, seed=7):
    """Return (parsed rows in arrival order, audit records)."""
    inputs, labels, audit = generate(n=n, seed=seed, days=30)
    rows = []
    for raw, lab in zip(inputs, labels):
        row = parse_row(raw, labeled=False)
        row.update(parse_labels(lab))
        rows.append(row)
    return rows, audit
