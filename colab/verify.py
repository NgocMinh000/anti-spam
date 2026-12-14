"""Audit exported results without loading models or fitting anything."""
import csv
import hashlib
import io
import json
import math
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score

root = Path(__file__).resolve().parents[1] / "artifacts"
inputs = root / "parallel-v2"
outputs = root / "colab-t4"
path = outputs / "AntiSpam_T4_20261212_193611.zip"
with path.open("rb") as file:
    assert hashlib.file_digest(file,"sha256").hexdigest() == "9987cfdc871040e27af60c5d0ac6c2d1f8d3e4136918ef9554b537421b8b012a"

with zipfile.ZipFile(path) as z:
    manifest = json.loads(z.read("manifest.json"))
    assert manifest["device"] == "Tesla T4" and manifest["synthetic"]
    assert len(z.namelist()) == len(set(z.namelist())) == len(manifest["hashes"]) + 1
    for name, sha in manifest["hashes"].items():
        assert hashlib.sha256(z.read(name)).hexdigest() == sha
        if name.endswith((".csv", ".json")):
            assert z.read(name) == (outputs/name).read_bytes()
    assert z.read("manifest.json") == (outputs/"manifest.json").read_bytes()
    frozen = np.load(inputs/"frozen.npy",allow_pickle=False)
    for i,key in enumerate(("pho","sms")):
        with np.load(io.BytesIO(z.read(key+"_scores.npz")),allow_pickle=False) as scores:
            err = np.max(np.abs(scores["raw"]-frozen[:,i]))
            print(key,"max delta vs V2 on 2400 rows",err)
            assert err < .01
            for stage in ("embedding", "tuned"):
                assert np.isfinite(scores[stage][600:]).all()
        with z.open(key+"_layer12_head.safetensors") as file:
            header = json.loads(file.read(int.from_bytes(file.read(8),"little")))
            assert header.pop("__metadata__")["base"] == manifest["models"][key][1]
            assert any("encoder.layer.11." in k for k in header)
            assert any(k.startswith("classifier.") for k in header)
            assert all("encoder.layer.11." in k or k.startswith("classifier.") for k in header)
            print(key,"params",sum(math.prod(v["shape"]) for v in header.values()))
        logs = manifest["history"][key]["folds"]
        assert [v["train_n"] for v in logs] == [600,960,1320,1680]
        assert all(v["layer_delta"] > 0 and v["steps"] == 2*math.ceil(v["train_n"]/32) for v in logs)

def read_csv(p):
    with p.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))

test = read_csv(inputs/"synthetic.csv")[2160:]
tags = json.loads((inputs/"tags.json").read_text())[2160:]
results = read_csv(outputs/"metrics.csv")
pred = read_csv(outputs/"test_scores.csv")
assert len(test) == len(pred) == len(tags) == 240 and len(results) == 16
for i,r in enumerate(pred):
    assert int(r["row"]) == 2161+i and r["y"] == test[i]["label"] and r["tag"] == tags[i]
y = np.array([int(r["y"]) for r in pred])
new = np.array([t.startswith("new_") for t in tags])
assert y.sum() == 95 and y[new].sum() == 27
for row in results:
    name = row["model"]
    p = np.array([float(r[name]) for r in pred])
    sel = p >= float(row["threshold"])
    assert 0 <= float(row["validation_fpr"]) <= .01
    for field,mask in dict(tp=sel & (y==1), fp=sel & (y==0), fn=~sel & (y==1),
                           tn=~sel & (y==0), new_tp=sel & new & (y==1)).items():
        assert mask.sum() == int(row[field]), (name,field)
    assert math.isclose(average_precision_score(y,p),float(row["average_precision"]))
    fp = np.where(sel & (y==0))[0]
    print(name, "FP",Counter(tags[i] for i in fp),"misses",Counter(tags[i] for i in np.where(~sel & (y==1))[0]))
    if name=="tuned_pho":
        print([(i+2161,test[i]["text"]) for i in fp])
print("OK. Verified 16 configurations, 240 test rows and all exported hashes.")
