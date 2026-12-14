"""Recompute scores, thresholds, segments and paired counts without fitting."""
from prepare import *
import sys,lightgbm as lgb
from scipy.special import expit
sys.path.insert(0,str(root))
from antispam.evaluation import metrics,choose_threshold
def read(f):
    with f.open(newline='',encoding='utf8') as a:return list(csv.DictReader(a))
def save(f,rows):
    with (out/f).open('w',newline='',encoding='utf8') as a:
        w=csv.DictWriter(a,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
def verify():
    zpath=out/'AntiSpam_V5_UserHistory.zip'
    print('zip',sha(zpath))
    assert sha(zpath)=='5ce2364e7479af8e2d4c11bb6a983d12b6bc9fd02a2a5332d78b9884318b5438'
    with zipfile.ZipFile(zpath) as z:
        m=json.loads(z.read('manifest.json'))
        assert set(m['hashes'])=={'personal.txt','stream.txt','history.txt','scores.csv','metrics.csv','calibration.json'}
        for k,h in m['hashes'].items():
            b=z.read(k)
            assert hashlib.sha256(b).hexdigest()==h
            (out/k).write_bytes(b)
    assert sha(out/'batch.npz')==m['batch_sha256']
    a=np.load(out/'batch.npz')
    X=a['X'].T
    y=a['y']
    assert np.array_equal(X[:,1:],matrix(out/'inputs.csv')[25000:])
    assert np.array_equal(y,np.loadtxt(out/'target.csv',skiprows=1)[25000:])
    conf=json.loads((out/'calibration.json').read_text())
    rec=read(out/'scores.csv')
    expected=read(out/'metrics.csv')
    g=y[-10000:]
    P={}
    H={}
    for k,c in conf.items():
        if k=='text':v=X[-20000:,0].astype(float)
        else:
            t=lgb.Booster(model_file=str(out/(k+'.txt')))
            assert t.feature_name()==c['features'] and t.num_trees()==160
            v=t.predict(X[-20000:,[NAMES.index(f) for f in c['features']]],raw_score=True,num_threads=1)
        p=expit(c['a']*v+c['b'])
        assert np.max(np.abs(p-np.array([float(s[k]) for s in rec])))<1e-12
        assert abs(choose_threshold(y[-20000:-10000],p[:10000])-c['threshold'])<1e-12
        for split,i in [('validation',0),('test',10000)]:
            r=next(r for r in expected if r['model']==k and r['split']==split)
            for f,val in metrics(y[55000+i:65000+i],p[i:i+10000],c['threshold']).items():assert abs(val-float(r[f]))<1e-10
        P[k]=p[-10000:]
        H[k]=P[k]>=c['threshold']
    D=np.loadtxt(out/'domains.csv',skiprows=1,dtype=int)[-10000:]
    ref=read(root/'artifacts/v4/scores.csv')
    assert np.max(np.abs(np.array([float(s['stream']) for s in ref])-np.array([float(s['stream']) for s in rec])))<1e-12
    masks={f'd{i}':D==i for i in range(1,8)}
    masks.update(cold=X[-10000:,23]==1,warm=X[-10000:,23]==0,own=X[-10000:,30]>0,first6=D<=6,gps=X[-10000:,5]==0,noGPS=X[-10000:,5]>0,repeat=X[-10000:,10]>0,fresh=X[-10000:,10]==0,all=D>0)
    groups=[]
    budget=[]
    pairs=[]
    for k,p in P.items():
        for title,b in masks.items():
            h=H[k]&b
            groups.append(dict(model=k,group=title,n=b.sum(),pos=g[b].sum(),neg=b.sum()-g[b].sum(),tp=g[h].sum(),fp=h.sum()-g[h].sum()))
        for n in [500,1000,1500,2000,2500,3000]:
            h=p>=np.sort(p)[-n]
            budget.append(dict(model=k,k=n,alerts=h.sum(),tp=g[h].sum(),fp=h.sum()-g[h].sum()))
        add=H['history']&~H[k]
        lost=~H['history']&H[k]
        pairs.append(dict(base=k,add_tp=g[add].sum(),lost_tp=g[lost].sum(),add_fp=(1-g[add]).sum(),lost_fp=(1-g[lost]).sum()))
    save('slices.csv',groups)
    save('budget.csv',budget)
    save('paired.csv',pairs)
    for grp in groups:
        if grp['model']=='history' or grp['group']=='first6':print(*grp.values())
    print('All checks passed')
if __name__=='__main__':verify()