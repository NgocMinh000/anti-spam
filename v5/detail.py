"""Post-hoc diagnostics. Does not fit or change any model."""
from verify import *
a=np.load(out/'batch.npz')
X=a['X'].T[-10000:]
g=a['y'][-10000:]
D=np.loadtxt(out/'domains.csv',skiprows=1,dtype=int)[-10000:]
p=np.array([float(s['personal']) for s in read(out/'scores.csv')])
rows=[]
for cap in [0,.001,.005,.01,.02,.05,.1]:
    t=choose_threshold(a['y'][-20000:-10000],p[:10000],cap)
    h=p[10000:]>=t
    rows.append(dict(cap=cap,threshold=t,tp=g[h].sum(),fp=int(h.sum()-g[h].sum()),
                     tp_1to6=g[h&(D<7)].sum(),fp_1to6=(1-g[h&(D<7)]).sum(),
                     fp7=(1-g[h&(D==7)]).sum()))
save('sensitivity.csv',rows)
c=json.loads((out/'calibration.json').read_text())['personal']
cols=[NAMES.index(k) for k in c['features']]
model=lgb.Booster(model_file=str(out/'personal.txt'))
rows=[]
for i,obj in json.loads((root/'artifacts/v4/cpu.json').read_text()).items():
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
    if row['model']=='personal':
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
for name in ['stream','history']:
    diff=H['personal'].astype(int)-H[name]
    for mask in [g,1-g]:
        print('paired interval',name,np.percentile(100*draw(diff*mask)/draw(mask),[2.5,97.5]))
print('per-domain positives and negatives for first six',g[D<7].sum(),(1-g[D<7]).sum())
print('raw threshold ties',sum(p[10000:]==c['threshold']))

for name,conf in C.items():
    print(name, conf['a'],conf['b'],sum(conf['leaves']),conf['threshold'])
    print('gain',[(f,round(v/sum(conf['gain'].values())*100,2)) for f,v in conf['gain'].items() if f in NAMES[23:] or f=='margin'])
    h=H[name]
    print('macro',np.mean([h[(D==i)&(g==1)].mean() for i in range(1,8)]))
    for i in [90471,90840,90842,90180]:
        print(i,P[i-90001][name])
print('Tree 1 for 90471')
t=model.dump_model()['tree_info'][0]['tree_structure']
z=X[470,cols]
while 'split_index' in t:
    j=t['split_feature']
    print(t['split_index'],model.feature_name()[j],z[j],t['threshold'])
    t=t['left_child' if z[j]<=t['threshold'] else 'right_child']
print(t)
for i in [90471,90840,90842,90180]:
    print(i,X[i-90001,23:])
print('IDs',read(out/'inputs.csv')[90470])

for name in ['stream','history']:
    add=H['personal']&~H[name]
    lost=~H['personal']&H[name]
    print('paired personal vs',name,g[add].sum(),g[lost].sum(),(1-g[add]).sum(),(1-g[lost]).sum())
indices=np.flatnonzero((D<7)&H['personal']&~H['stream']&(g==1))
test=read(out/'inputs.csv')[-10000:]
for j in indices:
    if D[j] in [1,2,6] and X[j,30]>0:
        print('Example',j+90001,test[j],P[j],X[j])
        break
for k in ['stream','personal','history']:
    print(k,'per-class FPR',np.sum(H[k]&(D==7)&(g==0))/1505)
