"""Exploratory validation-calibrated sensitivity curves and restricted error index."""
from verify import *
out=data/'run'
cfg=json.loads((out/'config.json').read_text())
scores=table(out/'scores.csv')
meta=table(data/'audit.csv')[70000:]
y=np.array([int(m['target']) for m in meta])
crit=np.array([m['critical']=='1' for m in meta])
retry=np.array([m['case']=='retry' and int(m['order'])>1 for m in meta])
warm=np.load(out/'features.npz')['M'][:,21]==0
test=np.arange(len(y))>=20000
val=(np.arange(len(y))>=10000)&~test
records=[];wrong=[]
for name in cfg:
    p=np.array([float(s[name]) for s in scores])
    for cap in [0,.001,.0025,.005,.01,.02,.05]:
        h=np.zeros(len(y),bool)
        th={}
        for g in cfg[name]['thresholds']:
            m={'all':y>=0,'warm':warm,'cold':~warm}[g]
            th[g]=choose_threshold(y[m&val],p[m&val],cap)
            h[m]=p[m]>=th[g]
        if cap==.005:
            assert th==cfg[name]['thresholds']
            for j in np.where(h&test&(y==0))[0]:
                wrong.append(dict(model=name,row=j+70001,domain=meta[j]['domain'],case=meta[j]['case'],critical=int(crit[j]),order=meta[j]['order'],warm=int(warm[j]),p=p[j]))
        stats=summary(y,p,h,test)
        records.append(dict(model=name,cap=cap,thresholds=json.dumps(th),**stats,critical_fp=int((h&test&crit).sum()),retry_fp=int((h&test&retry).sum())))
save(out/'risk.csv',records)
save(out/'false_positive_index.csv',wrong)
for r in records:
    if r['model'] in ('V6.5','V6.2'):print(*[r[k] for k in ('model','cap','tp','fp','critical_fp','retry_fp','precision','recall')])
print([r for r in wrong if r['critical']])
