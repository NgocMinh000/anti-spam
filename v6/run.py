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
prior=lgb.Booster(model_str=LEGACY)
assert prior.feature_name()==['margin']+base_cols
old_w={k:v.cuda().float() for k,v in load_bytes(prior_bytes).items()}
assert set(old_w)==set(initial)
v0=tree_scores(prior,np.column_stack([infer(old_w,d,N,False),ctx[d:]]))
stage('V6.0',v0,prior.feature_name(),False)
stage('V6.1',v0,prior.feature_name())
del old_w,prior_bytes
