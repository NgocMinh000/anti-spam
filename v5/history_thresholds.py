"""Exploratory replay of frozen V5 scores. No model training or online labels."""
import csv,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from antispam.evaluation import choose_threshold
from features import NAMES
out=root/'artifacts/v5'
def read(path):
    with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
p=np.array([float(r['personal']) for r in read(out/'scores.csv')])
with np.load(out/'batch.npz') as data:
    X=data['X'].T[-20000:]
    y=data['y'][-20000:]
assert len(p)==len(y)==20000
val=np.arange(len(p))<10000
warm=X[:,NAMES.index('no_history')]==0
policies={}
for cap in [.005,.01]:
    for name,groups in [('global',{'all':np.ones(len(p),bool)}),('split',{'cold':~warm,'warm':warm})]:
        thresholds={k:choose_threshold(y[val&m],p[val&m],cap) for k,m in groups.items()}
        flags=np.zeros(len(p),bool)
        for k,m in groups.items(): flags[m]=p[m]>=thresholds[k]
        policies[name,cap]=(flags,thresholds)
assert policies['global',.01][1]['all']==json.loads((out/'calibration.json').read_text())['personal']['threshold']
# Attach simulation metadata only after predictions are locked.
d=np.loadtxt(out/'domains.csv',dtype=int,skiprows=1)[-20000:]
with (root/'artifacts/v3/reports_v3.csv').open(encoding='utf8',newline='') as f:
    rows=[r for r in csv.DictReader(f) if r['split'] in ('validation','test')]
assert all(int(r['label'])==y[i] and int(r['domain'])==d[i] for i,r in enumerate(rows))
first=np.zeros(len(p),bool)
first[np.unique([r['event_id'] for r in rows],return_index=True)[1]]=True
retry=np.array([r['behavior']=='LEGITIMATE_RETRY' for r in rows])
critical=np.array([r['urgency']=='CRITICAL' for r in rows])
stats=[]
for (name,cap),(flag,thresholds) in policies.items():
    for split,mask in [('validation',val),('test',~val)]:
        for k,select in dict(all=d>0,cold=~warm,warm=warm,first6=d<7,first6_start=(d<7)&first,first6_later=(d<7)&~first,other=d==7).items():
            m=mask&select
            tp=int(y[m&flag].sum())
            fp=int((1-y[m&flag]).sum())
            pos=int(y[m].sum())
            neg=int(m.sum()-pos)
            row=dict(policy=name,cap=cap,thresholds=json.dumps(thresholds),split=split,group=k,spam=pos,legit=neg,tp=tp,fp=fp,retry_fp=int((m&flag&retry&(y==0)).sum()),critical_fp=int((m&flag&critical&(y==0)).sum()),critical_retry_fp=int((m&flag&critical&retry&(y==0)).sum()),fn=pos-tp,tn=neg-fp,
                     precision=tp/(tp+fp) if tp+fp else None,recall=tp/pos if pos else None,fpr=fp/neg if neg else None)
            stats.append(row)
            if split=='test' and (k=='all' or (name=='split' and cap==.005)):print(row)
    false_pos=np.where(~val&flag&(y==0))[0]
    print(name,cap,Counter(rows[i]['content'] for i in false_pos),Counter(rows[i]['family_id'] for i in false_pos).most_common(3))
with (out/'history_thresholds.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=stats[0].keys())
    writer.writeheader()
    writer.writerows(stats)