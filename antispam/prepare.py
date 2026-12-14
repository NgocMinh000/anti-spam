"""Build chronological input and cache the two immutable text signals."""
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from .data import FIELDS, load_csv
from .frozen import BRANCHES, Experts
from .scenarios import build


def signature(rows):
    h = hashlib.sha256()
    for r in rows:
        h.update(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()+b"\n")
    return h.hexdigest()


def prepare(folder, csv_path=None, mixed=True):
    if folder.exists() and any(folder.iterdir()):
        raise ValueError("Thư mục kết quả phải mới hoặc trống.")
    folder.mkdir(parents=True,exist_ok=True)
    start = perf_counter()
    if csv_path is None:
        rows, tags = build(mixed=mixed)
        with (folder/"synthetic.csv").open("x",encoding="utf8",newline="") as file:
            w = csv.DictWriter(file,fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        (folder/"tags.json").write_text(json.dumps(tags))
    else:
        rows = load_csv(csv_path)
    with Experts(BRANCHES) as enc:
        print(f"Scoring {len(rows)} rows in parallel on CPU", flush=True)
        values = enc.transform([r["text"] for r in rows])
        info = enc.info
    np.save(folder/"frozen.npy",values,allow_pickle=False)
    manifest = dict(kind="synthetic_demo" if csv_path is None else "user_csv",
                    scenario=("mixed" if mixed else "simple") if csv_path is None else None,
                    rows=len(rows), input_sha256=signature(rows),
                    columns=list(BRANCHES),workers=info,
                    feature_sha256=hashlib.sha256(values.tobytes()).hexdigest(),
                    elapsed=perf_counter()-start)
    (folder/"manifest.json").write_text(json.dumps(manifest, indent=2))
    return rows, values, manifest


def read_cache(folder, csv_path=None):
    manifest = json.loads((folder/"manifest.json").read_text())
    if (csv_path is None) != (manifest["kind"] == "synthetic_demo"):
        raise ValueError("Sai nguồn dữ liệu của lần chạy.")
    rows = load_csv(csv_path or folder/"synthetic.csv")
    frozen = np.load(folder/"frozen.npy",allow_pickle=False)
    if (manifest["columns"] != list(BRANCHES) or signature(rows) != manifest["input_sha256"]
        or frozen.shape != (len(rows), len(BRANCHES)) or not np.isfinite(frozen).all()
        or hashlib.sha256(frozen.tobytes()).hexdigest() != manifest["feature_sha256"]):
        raise ValueError("Dữ liệu hoặc điểm mô hình đã thay đổi.")
    return rows, frozen, manifest
