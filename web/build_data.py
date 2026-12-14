"""Build the static viewer's snapshot from checked-in research outputs. No training."""
import json,csv,math,hashlib,sys
from pathlib import Path
import numpy as np
import lightgbm as lgb
from tokenizers import Tokenizer
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss, roc_curve,precision_recall_curve
from scipy.special import expit
root=Path(__file__).resolve().parents[1]
a=root/'artifacts'
v=a/'v7/run'
def first(p):return json.loads(p.read_text())
def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def typed(r):
    def val(z):
        if z=='':return None
        try:return float(z)
        except ValueError:return z
    return {k:val(z) for k,z in r.items()}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def params(p):
    with p.open('rb') as f:
        h=json.loads(f.read(int.from_bytes(f.read(8),'little')))
    return sum(math.prod(t['shape']) for k,t in h.items() if k!='__metadata__')
cfg=first(v/'config.json')
data=np.load(v/'margins.npz')
ct=data['context'][-20000:]
M=data['margins'][-20000:]
raw=np.load(v/'raw.npz')
from bisect import bisect_left
import re
sys.path.insert(0,str(root))
from v5.features import point,close,parse,R,stream,NAMES
rows=table(a/'v6/inputs.csv')
times=[int(old['timestamp']) for old in rows]
test=rows[-10000:]
meta=table(a/'v6/audit.csv')[-20000:]
y=np.array([int(m['target']) for m in meta])
s=table(v/'scores.csv')[-20000:]
warm=ct[:,23]==0
compare={(r['model'],r['split']):typed(r) for r in table(v/'comparison.csv')}
cols=[*range(1,6),*range(8,31)]
examples=[90421,90079,90062,90006,91948,91177,90115,90610]
examples+= [90001+next(i for i,r in enumerate(test) if not r['latitude'] and len(r['text'])<100 and meta[i+10000]['domain']=='2')]
ix=np.array(examples)-90001
tok=a/'pretrained/sms/tokenizer.json'
assert sha(tok)=='b7c3dd928f1e48cb67c2af5f9f7754e20704ed2ea20e7cb0b30ada3a4140532b'
enc=Tokenizer.from_file(str(tok))
enc.enable_truncation(max_length=128)
assert [NAMES[i] for i in [0,*cols]]==cfg['E05']['columns']
def evidence(n,row,ctx):
    ts,s,x,y,uid=parse(row)
    p=point(x,y)
    template=lambda text:re.sub(r'\d+','#',text)
    template_s=template(s)
    items=[]
    start=bisect_left(times,ts-86400)
    end=bisect_left(times,ts)
    # Re-run the original past-only computation for this exact window.
    actual=np.asarray(list(stream(rows[start:end]+[row]))[-1],dtype=np.float32)
    np.testing.assert_array_equal(actual[np.array(cols)-1],ctx)
    for j in reversed(range(start,end)):
        ot,old,lon,lat,ou=parse(rows[j])
        dt=ts-ot
        q=point(lon,lat)
        near=None if p is None or q is None else close(p,q)
        if uid!=ou and template(old)!=template_s and not (near and dt<=3600):continue
        dist=None if near is None else 2*R*math.asin(math.dist(p,q)/(2*R))
        items.append(dict(id=j+1,dt=dt,text=old,user=uid==ou,near=near,dist=dist,template=template(old)==template_s))
    return items
records=[]
for i,n in zip(ix,examples):
    r=test[i];m=meta[i+10000]
    t=enc.encode(r['text'].replace('_',' '))
    prior=[{'dt':int(r['timestamp'])-int(old['timestamp']),'text':old['text'],'id':90001+j} for j,old in enumerate(test[:i]) if old['userid']==r['userid'] and 0<int(r['timestamp'])-int(old['timestamp'])<=86400]
    assert len(prior)==ct[i+10000,27]
    records.append(dict(id=n,row=r,label=int(m['target']),case=m['case'],order=int(m['order']),domain=int(m['domain']),history=prior,events=evidence(n,r,ct[i+10000,cols]),ids=t.ids,tokens=t.tokens,ctx=ct[i+10000,cols].tolist(),by=[]))
    print(n,r['text'][:35],m['target'],m['order'],len(prior))
def path(tree,row):
    result=[]
    while 'split_index' in tree:
        k=tree['split_feature'];thr=tree['threshold']
        assert tree['decision_type']=='<='
        result.append([k,thr])
        tree=tree['left_child' if row[k]<=thr else 'right_child']
    return [result,tree['leaf_value']]
epochs=[]
for e,k in enumerate(cfg):
    conf=cfg[k];b=lgb.Booster(model_file=str(v/(k+'.txt')))
    assert b.feature_name()==conf['columns']
    x=np.column_stack([M[:,e],ct[:,cols]])
    z=raw[k][-20000:,0]
    np.testing.assert_allclose(b.predict(x[ix+10000],raw_score=True,num_threads=1),z[ix+10000],atol=1e-10)
    w=conf['sigmoid']['all']['w'][0];bias=conf['sigmoid']['all']['b']
    p=expit(z*w+bias)
    np.testing.assert_allclose(p,[float(r[k]) for r in s],atol=1e-13,rtol=0)
    th=conf['thresholds']
    hit=p>=np.where(warm,th['warm'],th['cold'])
    t=b.dump_model()['tree_info']
    shap=b.predict(x[ix+10000],pred_contrib=True,num_threads=1)
    for j,i in enumerate(ix+10000):
        leaves=[path(tree['tree_structure'],x[i]) for tree in t]
        assert abs(sum(l[1] for l in leaves)-z[i])<1e-10 and abs(shap[j].sum()-z[i])<1e-8
        records[j]['by'].append(dict(margin=float(M[i,e]),raw=float(z[i]),p=float(p[i]),hit=bool(hit[i]),contrib=shap[j].tolist(),trees=leaves[:3]))
    obj=dict(w=w,b=bias,th=th,gain=b.feature_importance('gain').tolist(),split=b.feature_importance('split').tolist())
    for tag,sl in [('test',slice(10000,None)),('validation',slice(0,10000))]:
        yy=y[sl];pp=p[sl];hh=hit[sl]
        r=compare[k,tag]
        assert r['tp']==sum(yy[hh]) and r['fp']==sum(1-yy[hh]) and abs(average_precision_score(yy,pp)-r['ap'])<1e-10
        r.update(auc=roc_auc_score(yy,pp),loss=log_loss(yy,pp))
        r['slices']={q['group']:typed(q) for q in table(v/'slices.csv') if q['model']==k and q['split']==tag}
        for kind,(xx,zz) in [('roc',roc_curve(yy,pp)[:2]),('pr',precision_recall_curve(yy,pp)[:2][::-1])]:
            indices=np.linspace(0,len(xx)-1,251).astype(int)
            r[kind]=[[round(xx[j],6),round(zz[j],6)] for j in indices]
        obj[tag]=r
    epochs.append(obj)
cpu=a/'demo'
import joblib
sys.path.insert(0,str(root))
demo=joblib.load(cpu/'model.joblib')
from antispam.data import load_csv
from antispam.model import matrix
from antispam.context import Context
inputs=load_csv(cpu/'synthetic.csv')
truth=[r.pop('label') for r in inputs]
vec=demo.text.steps[0][1].transform([r['text'] for r in inputs])
margin=demo.text.steps[-1][1].decision_function(vec)
nms,xx=matrix(inputs,margin,Context())
assert tuple(nms)==tuple(demo.names)
testcpu=demo.score(inputs[-240:],inputs[:-240],explain=True)
rawcpu=demo.tree.predict(xx[-240:],raw_score=True,num_threads=1)
sig=[float(demo.sigmoid.coef_[0,0]),float(demo.sigmoid.intercept_[0])]
cases={}
for j,entry in enumerate(testcpu):
    assert abs(expit(sig[0]*rawcpu[j]+sig[1])-entry['spam_probability'])<1e-10
    if entry['decision'] not in cases:
        cases[entry['decision']]=dict(row=inputs[j-240],label=truth[j-240],x=xx[j-240].tolist(),nnz=int(vec[j-240].nnz),
           raw=float(rawcpu[j]),prob=entry['spam_probability'],urgent=entry['urgency_hint'],dup=entry['duplicate_candidate'])
print([(k,v['row']['text']) for k,v in cases.items()])
obj=dict(cpu_examples=cases,cpu_sig=sig,epochs=epochs,records=records,names=cfg['E05']['columns'],run=first(v/'manifest.json'),paired=list(map(typed,table(v/'paired.csv'))),stats=first(a/'v6/dataset.json')['stats'],
        train=first(v/'train.json'),cpu=first(cpu/'metrics.json'),replay=first(cpu/'replay.json'),review=demo.review_threshold,cpu_dim=int(demo.text.steps[-1][1].n_features_in_),
        param=params(a/'pretrained/sms/model.safetensors'),tuned=params(v/'E05.safetensors'))
print(obj['param'],obj['tuned'],obj['cpu_dim'],obj['review'])
Path(__file__).with_name('data.js').write_text('window.SNAPSHOT='+json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n')
