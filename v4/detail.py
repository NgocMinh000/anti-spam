"""Post-hoc diagnostics. Does not fit or change any model."""
from verify import *
a=np.load(out/'batch.npz')
X=a['X'].T[-10000:]
g=a['y'][-10000:]
D=np.loadtxt(out/'domains.csv',skiprows=1,dtype=int)[-10000:]
p=np.array([float(s['stream']) for s in read(out/'scores.csv')])
rows=[]
for cap in [0,.001,.005,.01,.02,.05,.1]:
    t=choose_threshold(a['y'][-20000:-10000],p[:10000],cap)
    h=p[10000:]>=t
    rows.append(dict(cap=cap,threshold=t,tp=g[h].sum(),fp=int(h.sum()-g[h].sum()),
                     tp_1to6=g[h&(D<7)].sum(),fp_1to6=(1-g[h&(D<7)]).sum(),
                     fp7=(1-g[h&(D==7)]).sum()))
save('sensitivity.csv',rows)
c=json.loads((out/'calibration.json').read_text())['stream']
cols=[NAMES.index(k) for k in c['features']]
model=lgb.Booster(model_file=str(out/'stream.txt'))
rows=[]
for i,obj in json.loads((out/'cpu.json').read_text()).items():
    j=int(i)-90001
    z=X[j,cols].copy()
    margin=z[0]
    raw=model.predict(z[None],raw_score=True,num_threads=1)[0]
    z[0]=obj['margin']
    u=model.predict(z[None],raw_score=True,num_threads=1)[0]
    score=expit(c['a']*u+c['b'])
    rows.append(dict(row=i,t4_margin=margin,cpu_margin=z[0],raw=raw,p=p[10000+j],cpu_p=score,same_flag=(score>=c['threshold'])==(p[10000+j]>=c['threshold'])))
save('replay.csv',rows)
print(rows)
print('rates')
for row in read(out/'slices.csv'):
    if row['model']=='stream':
        print(row['group'],round(100*float(row['tp'])/float(row['pos']),3),round(100*float(row['fp'])/float(row['neg']),3))
print('budget by domain')
for n in [1000,1500,2000]:
    f=p[10000:]>=np.sort(p[10000:])[-n]
    print(n,sum(f),g[f&(D<7)].sum(),(1-g[f&(D<7)]).sum())
print('mixed texts')
from collections import Counter
texts=[r['text'] for r in read(out/'inputs.csv')[-10000:]]
A=Counter(t for t,v in zip(texts,g) if v)
B=Counter(t for t,v in zip(texts,g) if not v)
print(len(A.keys()&B.keys()),sum(A[k]+B[k] for k in A.keys()&B.keys()),sum((A&B).values()))
print('time',np.bincount(a['y'][:45000]))
print('F1',[(k['model'],2*int(k['tp'])/(2*int(k['tp'])+int(k['fp'])+int(k['fn']))) for k in read(out/'metrics.csv') if k['split']=='test'])

from sklearn.metrics import average_precision_score as sklearn_ap
# Preset unsupervised duplicate alarms, no training and no use of y for the rule
f=(X[:,9]>=3)&(X[:,19]>=2)
print('rule',f.sum(),g[f].sum(),(1-g[f]).sum(),g[f&(D<7)].sum(),(1-g[f&(D<7)]).sum())
for mask in (D<7,D==7,D>0):
    print('AP/per group',sklearn_ap(g[mask],p[10000:][mask]),'prevalence',g[mask].mean())
for cap in [.01,.02,.05]:
    t=choose_threshold(a['y'][-20000:-10000],p[:10000],cap)
    h=p[10000:]>=t
    print('macro',cap,np.mean([h[(D==i)&(g==1)].mean() for i in range(1,8)]))

# Block resampling on test at fixed validation thresholds.
P=read(out/'scores.csv')[-10000:]
C=json.loads((out/'calibration.json').read_text())
H={k:np.array([float(s[k])>=r['threshold'] for s in P]) for k,r in C.items()}
T=np.array([int(r['timestamp']) for r in read(out/'inputs.csv')[-10000:]])
block=(T-1769900400)//43200-180
assert set(block)==set(range(20))
bs=np.random.default_rng(913).integers(20,size=(5000,20))
def draw(v):return np.bincount(block,weights=v)[bs].sum(1)
for name in ['single','no_gps','text']:
    diff=H['stream'].astype(int)-H[name]
    for mask in [g,1-g]:
        print('paired interval',name,np.percentile(100*draw(diff*mask)/draw(mask),[2.5,97.5]))
print('per-domain positives and negatives for first six',g[D<7].sum(),(1-g[D<7]).sum())
print('raw threshold ties',sum(p[10000:]==c['threshold']))
