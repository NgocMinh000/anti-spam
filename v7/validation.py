"""Offline verification, no fitting. Replay exported trees and all decision rules."""
import sys,json,csv
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
from v6.generate import audit
from antispam.evaluation import choose_threshold
from v7.features import NAMES
data=base/'artifacts/v6'
def table(f):
    with f.open(encoding='utf8',newline='') as a:return list(csv.DictReader(a))
def save(f,rows):
    with f.open('w',encoding='utf8',newline='') as a:
        w=csv.DictWriter(a,fieldnames=rows[0].keys())
        w.writeheader();w.writerows(rows)
def dataset():
    rows=table(data/'inputs.csv')
    meta=table(data/'audit.csv')
    for r,m in zip(rows,meta,strict=True):
        for k in ('longtitude','latitude'):r[k]=float(r[k]) if r[k] else None
        r['timestamp']=int(r['timestamp'])
        for k in ('order','domain','critical','target','event'):m[k]=int(m[k])
        assert r['latitude'] is None or (-90<=r['latitude']<=90 and -180<=r['longtitude']<=180)
    info=audit(rows,meta)
    assert info==json.loads((data/'dataset.json').read_text())
    y=np.loadtxt(data/'target.csv',dtype=int,skiprows=1)
    assert np.array_equal(y,[m['target'] for m in meta])
    print('Input, labels, family, time and domain counts verified',flush=True)
    return rows,meta,y
def summary(y,p,h,m):
    tp=int(y[h&m].sum());fp=int((h&m).sum()-tp)
    pos=int(y[m].sum());neg=int(m.sum()-pos)
    return dict(n=int(m.sum()),spam=pos,legit=neg,tp=tp,fp=fp,tn=neg-fp,fn=pos-tp,
        precision=tp/max(1,tp+fp),recall=tp/pos if pos else None,fpr=fp/neg if neg else None,
        ap=float(average_precision_score(y[m],p[m])) if pos and neg else None,brier=float(np.mean((p[m]-y[m])**2)))
