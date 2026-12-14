"""Additional fixed-score comparisons, run only after verification."""
from verify import *
out=data/'run'
cfg=json.loads((out/'config.json').read_text())
scores=table(out/'scores.csv')
meta=table(data/'audit.csv')[90000:]
y=np.array([int(m['target']) for m in meta])
critical=np.array([m['critical']=='1' for m in meta])
retry=np.array([m['case']=='retry' and int(m['order'])>1 for m in meta])
first6=np.array([m['domain']!='7' for m in meta])
warm=np.load(out/'features.npz')['M'][-10000:,21]==0
raw=np.load(out/'raw.npz')
v5=json.loads((data.parent/'v5/calibration.json').read_text())['personal']
def old():
    prob=expit(v5['a']*raw['V6.0'][-10000:,0]+v5['b'])
    return prob,prob>=v5['threshold']
def readout(k):
    t=cfg[k]['thresholds']
    p=np.array([float(r[k]) for r in scores[-10000:]])
    thresh=t['all'] if 'all' in t else np.where(warm,t['warm'],t['cold'])
    return p,p>=thresh
all_scores=dict(frozen_V5=old(),**{k:readout(k) for k in cfg})
report=[]
for k,(pr,hit) in all_scores.items():
    m=summary(y,pr,hit,np.ones(len(y),bool))
    fp=hit&(y==0)
    report.append(dict(model=k,**m,alerts=int(hit.sum()),tp_first6=int(y[hit&first6].sum()),fp_first6=int((fp&first6).sum()),
        critical_fp=int((critical&fp).sum()),retry_fp=int((fp&retry).sum()),critical_retry_fp=int((fp&critical&retry).sum())))
save(out/'comparison.csv',report)
# A paired sensitivity check by time blocks, conditional on fixed scores.
with (data/'inputs.csv').open(encoding='utf8',newline='') as f:
    ts=np.array([int(r['timestamp']) for r in csv.DictReader(f)][-10000:])
block=(ts-1780272000)//43200-180
assert set(block)==set(range(20))
bs=np.random.default_rng(605).integers(20,size=(3000,20))
def resample(v):return np.bincount(block,weights=v)[bs].sum(1)
diffs=[]
for x,z in [('V6.0','V6.1'),('V6.1','V6.2'),('V6.2_global','V6.2'),('V6.2','V6.3_margin'),('V6.3_margin','V6.3'),('V6.3','V6.4'),('V6.4','V6.5'),('V6.2','V6.5')]:
    diff=all_scores[z][1].astype(int)-all_scores[x][1]
    for name,mask in [('recall',y),('fpr',1-y)]:
        lo,hi=np.percentile(100*resample(diff*mask)/resample(mask),[2.5,97.5])
        diffs.append(dict(left=x,right=z,metric=name,delta_pp=100*float((diff*mask).sum())/mask.sum(),lower=lo,upper=hi))
save(out/'intervals.csv',diffs)
for k in cfg:
    rows=[r for r in table(out/'slices.csv') if r['model']==k and r['split']=='test']
    print(k,[(r['group'],r['tp'],r['fp']) for r in rows if r['group'] in ['ad','disguise','burst_spam','quoted','brief','update_later','many_later','critical','legit_retry']])
