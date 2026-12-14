"""Colab only. Frozen XLM-R binary margins from the V3 T4 notebook."""
from google.colab import files
import lightgbm as lgb,sklearn,pandas as pd,zipfile
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
limits=threadpool_limits(limits=1)
run='AntiSpam_V4_FourInputs'
out=Path('/content')/run
out.mkdir(exist_ok=True)
assert X.shape==(75000,23) and y.shape==(75000,) and np.isfinite(X).all()
assert set(np.unique(y))=={0,1}
print('V4 START',X.shape,lgb.__version__,sklearn.__version__,flush=True)
models={'text': [0],'single':list(range(8)), 'no_gps':list(range(5))+list(range(8,17)),
        'stream':list(range(6))+list(range(8,23))}
hist={}
results=[]
scores={}
for name,idx in models.items():
    cols=[names[i] for i in idx]
    conf={'features':cols}
    if name=='text':
        v=X[:,0].astype(np.float64)
    else:
        M=X[:,idx].copy()
        tree=fit_tree(M[:45000],y[:45000],cols)
        tree.save_model(str(out/(name+'.txt')))
        v=tree_scores(tree,M)
        conf['gain']=dict(zip(cols,tree.feature_importance('gain').tolist()))
        conf['leaves']=[t['num_leaves'] for t in tree.dump_model()['tree_info']]
    sig=LogisticRegression(max_iter=300).fit(v[45000:55000,None],y[45000:55000])
    p=sig.predict_proba(v[55000:,None])[:,1]
    th=choose_threshold(y[55000:65000],p[:10000],.01)
    conf.update(a=float(sig.coef_[0,0]),b=float(sig.intercept_[0]),threshold=th)
    hist[name]=conf
    scores[name]=p
    for split,i in [('validation',0),('test',10000)]:
        r=metrics(y[55000+i:65000+i],p[i:i+10000],th)
        results.append(dict(model=name,split=split,**r))
    print('V4 TEST',name,r['tp'],r['fp'],r['average_precision'],flush=True)
pd.DataFrame(scores).to_csv(out/'scores.csv',index=False)
pd.DataFrame(results).to_csv(out/'metrics.csv',index=False)
(out/'calibration.json').write_text(json.dumps(hist,indent=2))
payload=['scores.csv','metrics.csv','calibration.json','single.txt','stream.txt','no_gps.txt']
manifest=dict(batch_sha256=expected,lightgbm=lgb.__version__,sklearn=sklearn.__version__,
              hashes={k:hashlib.sha256((out/k).read_bytes()).hexdigest() for k in payload})
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
dest=out.with_suffix('.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in payload+['manifest.json']:z.write(out/f,f)
print('V4 DONE',hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)
files.download(str(dest))