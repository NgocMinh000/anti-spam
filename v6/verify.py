"""Offline verification, no fitting. Replay exported trees and all decision rules."""
import sys,io,json,hashlib,zipfile,math,csv
from pathlib import Path
import numpy as np
import lightgbm as lgb
from scipy.special import expit
from sklearn.metrics import average_precision_score
from generate import KEYS,audit,key
from extra import EXTRA
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
from antispam.evaluation import choose_threshold
from v5.features import NAMES,matrix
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
def check(zpath):
    out=zpath.parent
    print('archive SHA',hashlib.sha256(zpath.read_bytes()).hexdigest())
    with zipfile.ZipFile(zpath) as z:
        m=json.loads(z.read('manifest.json'))
        assert m['device']=='Tesla T4' and m['id']==zpath.stem
        assert len(set(z.namelist()))==len(z.namelist())==len(m['hashes'])+1
        assert all(Path(n).name==n and not n.startswith('.') for n in z.namelist())
        for k in z.namelist():
            raw=z.read(k)
            if k!='manifest.json':assert hashlib.sha256(raw).hexdigest()==m['hashes'][k]
            if k.endswith('.safetensors'):
                header=json.loads(raw[8:8+int.from_bytes(raw[:8],'little')])
                assert header['__metadata__']['base']==m['base'][1]
                if k=='bottleneck.safetensors':
                    assert header['score.weight']['shape']==[2,32] and header['bottle.weight']['shape']==[32,128]
                else:assert header['classifier.out_proj.weight']['shape']==[2,768]
            if not k.endswith('.safetensors'):(out/k).write_bytes(raw)
    print('verified',len(m['hashes']),'files',flush=True)
    assert json.loads((out/'dataset.json').read_text())==json.loads((data/'dataset.json').read_text())
    logs=json.loads((out/'train.json').read_text())
    assert len(logs)==8 and all(x['steps']>0 and x['layer_change']>0 and np.isfinite(x['losses']).all() for x in logs)
    rows,meta,y=dataset()
    y=y[70000:]
    meta=meta[70000:]
    test=np.arange(30000)>=20000
    val=(np.arange(30000)>=10000)&~test
    cfg=json.loads((out/'config.json').read_text())
    raw=np.load(out/'raw.npz')
    feat=np.load(out/'features.npz')
    M=feat['M']
    assert M.shape==(30000,78) and np.isfinite(M).all()
    X=matrix(data/'inputs.csv')[70000:]
    assert np.array_equal(X[:,[0,1,2,3,4]+list(range(7,30))],M[:,1:29])
    assert cfg['V6.4']['columns']==[NAMES[j] for j in list(range(6))+list(range(8,31))]+['z%02d'%j for j in range(32)]+EXTRA
    warm=M[:,21]==0
    assert np.array_equal(warm,X[:,22]==0)
    def tree(k,x):
        t=lgb.Booster(model_file=str(out/(k+'.txt')))
        assert t.num_trees()==160 and t.num_feature()==x.shape[1]
        return t.predict(x,raw_score=True,num_threads=1)
    f2=tree('binary_tree',np.column_stack([feat['binary'],M[:,1:29]]))
    f3m=tree('margin_only',M[:,:29])
    f3=tree('vector_tree',M[:,:61])
    f4=tree('similarity',M)
    f5=tree('behavior',M[:,list(range(3,29))+list(range(61,78))])
    for k,v in [('V6.2',f2),('V6.2_global',f2),('V6.3_margin',f3m),('V6.3',f3),('V6.4',f4)]:
        assert np.allclose(v,raw[k][:,0],atol=1e-10,rtol=0)
    assert np.allclose(np.column_stack([M[:,0],f5,f4]),raw['V6.5'],atol=1e-10,rtol=0)
    assert np.array_equal(raw['V6.0'],raw['V6.1'])
    # Recompute frozen V5 decisions and compare domain slices.
    scores=table(out/'scores.csv')
    report={(r['model'],r['split']):r for r in table(out/'metrics.csv')}
    d=np.array([r['domain'] for r in meta])
    case=np.array([r['case'] for r in meta])
    order=np.array([r['order'] for r in meta])
    critical=np.array([r['critical'] for r in meta],bool)
    retry=(case=='retry')&(order>1)
    groups={'all':d>0,'first6':d<7,'critical':critical,'critical_retry':critical&retry,'legit_retry':retry,
        'new':~warm,'returning':warm,'missing':M[:,5]>0,'burst_early':(case=='burst')&(order<=2),
        'burst_spam':(case=='burst')&(order>2),'update_later':(case=='update')&(order>1),
        'many_later':(case=='crowd')&(order>1)}
    groups.update({'domain_'+str(j):d==j for j in range(1,8)})
    groups.update({k:case==k for k in np.unique(case)})
    stats=[]; budgets=[];pairs=[]; flags={}
    for name,c in cfg.items():
        pr=np.empty(30000)
        h=np.zeros(30000,bool)
        for group,th in c['thresholds'].items():
            g={'all':d>0,'cold':~warm,'warm':warm}[group]
            cc=c['sigmoid'].get(group,c['sigmoid'].get('all'))
            pr[g]=expit(raw[name][g]@np.array(cc['w'])+cc['b'])
            recut=choose_threshold(y[g&val],pr[g&val],.005)
            assert abs(recut-th)<1e-10,(name,group,recut,th)
            h[g]=pr[g]>=th
        assert np.allclose(pr,[float(r[name]) for r in scores],rtol=0,atol=1e-12)
        flags[name]=h
        for split,select in [('validation',val),('test',test)]:
            for label,g in groups.items():
                s=summary(y,pr,h,select&g)
                if label=='all':
                    for k in ('tp','fp','precision','recall','fpr','ap','brier'):
                        assert abs(s[k]-float(report[name,split][k]))<1e-9,(name,k)
                stats.append(dict(model=name,split=split,group=label,**s))
        for n in (500,1000,1500,2000,3000):
            top=test&(pr>=np.sort(pr[test])[-n])
            budgets.append(dict(model=name,budget=n,alerts=int(top.sum()),tp=int(y[top].sum()),fp=int((1-y[top]).sum()),critical=int(critical[top].sum())))
    for left,right in [('V6.0','V6.1'),('V6.1','V6.2'),('V6.2','V6.3_margin'),('V6.3_margin','V6.3'),('V6.3','V6.4'),('V6.4','V6.5')]:
        added=test&flags[right]&~flags[left];lost=test&~flags[right]&flags[left]
        pairs.append(dict(left=left,right=right,new_tp=int(y[added].sum()),lost_tp=int(y[lost].sum()),new_fp=int((1-y[added]).sum()),fixed_fp=int((1-y[lost]).sum())))
    save(out/'slices.csv',stats);save(out/'budget.csv',budgets);save(out/'paired.csv',pairs)
    print('Verified scores, thresholds, metrics and saved trees')
if __name__=='__main__':check(Path(sys.argv[1]))