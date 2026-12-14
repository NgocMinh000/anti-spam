from scipy.special import expit
from safetensors.torch import load as load_bytes
def tree(name,features,cols):
    assert np.isfinite(features).all()
    tree=fit_tree(features[a:d],y[a:d],cols)
    tree.save_model(str(OUT/(name+'.txt')))
    assert tree.num_trees()==160
    return tree_scores(tree,features[d:])
def logistic(v,mask):
    mod=LogisticRegression(max_iter=500).fit(v[mask],y[d:][mask])
    return dict(w=mod.coef_[0].tolist(),b=float(mod.intercept_[0]))
warm=X[d:,NAMES.index('no_history')]==0
configs={}
pred={}
raws={}
cal=np.arange(N-d)<10000
val=(np.arange(N-d)>=10000)&(np.arange(N-d)<20000)
def stage(name,v,cols,split=True,gate=False):
    if v.ndim==1:v=v[:,None]
    groups={'cold':~warm,'warm':warm} if split else {'all':np.ones(len(warm),bool)}
    cfg={'columns':cols,'sigmoid':{},'thresholds':{}}
    probs=np.empty(N-d)
    if not gate:cfg['sigmoid']['all']=logistic(v,cal)
    for g,m in groups.items():
        if gate:cfg['sigmoid'][g]=logistic(v,m&cal)
        co=cfg['sigmoid'][g if gate else 'all']
        probs[m]=expit(v[m]@np.array(co['w'])+co['b'])
        cfg['thresholds'][g]=choose_threshold(y[d:][m&val],probs[m&val],.005)
    assert np.isfinite(probs).all()
    configs[name]=cfg
    pred[name]=probs
    raws[name]=v
    print('LOCKED',name,cfg['thresholds'],flush=True)
base_idx=list(range(1,6))+list(range(8,31))
base_cols=[NAMES[k] for k in base_idx]
ctx=X[:,base_idx]
def join(z):return np.column_stack([z[:,0],ctx,z[:,1:]]).astype(np.float32)

cols7=['margin']+base_cols
for jj,ep in enumerate(EPOCHS):
    model='E%02d'%ep
    stage(model,tree(model,join(margins[:,jj:jj+1]),cols7),cols7)
def selection_metric(model):
    probs=pred[model][val]
    truth=y[e:f]
    th=configs[model]['thresholds']
    hit=probs>=np.where(warm[val],th['warm'],th['cold'])
    return dict(ap=float(average_precision_score(truth,probs)),tp=int(truth[hit].sum()),fp=int(hit.sum()-truth[hit].sum()))
valid={key:selection_metric(key) for key in pred}
winner=max(valid,key=lambda k:valid[k]['ap'])
operating=max(valid,key=lambda k:(valid[k]['tp'],-valid[k]['fp']))
import shutil
kept=sorted({winner,operating})
for ckpt in kept:
    shutil.copyfile(OUT.parent/(run_id+'_'+ckpt+'.safetensors'),OUT/(ckpt+'.safetensors'))
(OUT/'selection.json').write_text(json.dumps(dict(best_ap=winner,best_recall=operating,validation=valid,kept=kept),indent=2))
print('SELECTED',winner,operating,flush=True)