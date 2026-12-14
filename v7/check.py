"""Read-only ML replay of saved trees, scores and thresholds. Does not fit models."""
import sys,hashlib,zipfile,json
from pathlib import Path
import numpy as np
import lightgbm as lgb
from scipy.special import expit
from sklearn.metrics import average_precision_score
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'v6'))
from verify import data,dataset,table,save,summary,choose_threshold,NAMES
out=root/'artifacts/v7/run'
ref=data/'run'
def load(name,where=out):return json.loads((where/name).read_text())
def check():
    path,=out.glob('AntiSpam_V7_T4_*.zip')
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(path) as archive:
        meta=json.loads(archive.read('manifest.json'))
        assert meta['id']==path.stem and meta['device']=='Tesla T4'
        assert meta['base']==load('manifest.json',ref)['base']
        assert meta['inputs']==load('dataset.json',data)['inputs']
        assert len(set(archive.namelist()))==len(archive.namelist())==len(meta['hashes'])+1
        for name in archive.namelist():
            assert Path(name).name==name and not name.startswith('.')
            raw=archive.read(name)
            if name!='manifest.json':assert hashlib.sha256(raw).hexdigest()==meta['hashes'][name]
            if name.endswith('.safetensors'):
                head=json.loads(raw[8:8+int.from_bytes(raw[:8],'little')])
                assert head['__metadata__']['base']==meta['base'][1]
                assert head['classifier.out_proj.weight']['shape']==[2,768]
                assert 'roberta.encoder.layer.11.attention.self.query.weight' in head
            else:(out/name).write_bytes(raw)
        print(path.name,len(archive.namelist()),'entries. CRC & SHA verified',sha,flush=True)
    assert load('dataset.json')==load('dataset.json',data)
    log=load('train.json')
    assert [x['fit_n'] for x in log]==[25000,40000,55000,70000]
    assert all(x['steps']>0 and x['layer_change']>0 and len(x['losses'])==10 and np.isfinite(x['losses']).all() for x in log)
    cfg=load('config.json')
    pick=load('selection.json')
    assert sorted(k.split('.')[0] for k in meta['hashes'] if k.endswith('.safetensors'))==pick['kept']
    rows,audit,y=dataset()
    y=y[70000:]
    audit=audit[70000:]
    old=np.load(ref/'features.npz')
    inputs=np.load(out/'margins.npz')
    assert np.array_equal(inputs['epochs'],np.arange(1,11))
    assert inputs['margins'].shape==(75000,10) and np.isfinite(inputs['margins']).all()
    margins=inputs['margins'][-30000:]
    ix=[*range(1,6),*range(8,31)]
    ctx=inputs['context'][:,ix]
    assert np.array_equal(ctx,old['M'][:,1:29])
    warm=inputs['context'][:,NAMES.index('no_history')]==0
    assert np.array_equal(warm,old['M'][:,21]==0)
    val=(np.arange(len(y))>=10000)&(np.arange(len(y))<20000)
    test=np.arange(len(y))>=20000
    raw=np.load(out/'raw.npz')
    scores=table(out/'scores.csv')
    stats={(r['model'],r['split']):r for r in table(out/'metrics.csv')}
    domain=np.array([m['domain'] for m in audit])
    crit=np.array([m['critical'] for m in audit],bool)
    retry=np.array([m['case']=='retry' and m['order']>1 for m in audit])
    groups={'first6':domain<=6,'critical':crit,'retry':retry,'critical_retry':crit&retry,'warm':warm,'cold':~warm}
    for i in range(1,8):groups['domain'+str(i)]=domain==i
    for case in sorted({m['case'] for m in audit}):groups['case_'+case]=np.array([m['case']==case for m in audit])
    results=[];slices=[];hits={};valid={};replay={}
    for j in range(10):
        k='E%02d'%(j+1)
        tree=lgb.Booster(model_file=str(out/(k+'.txt')))
        assert tree.num_trees()==160 and tree.feature_name()==cfg[k]['columns']==[NAMES[i] for i in [0]+ix]
        v=tree.predict(np.column_stack([margins[:,j],ctx]),raw_score=True,num_threads=1)
        np.testing.assert_allclose(v,raw[k][:,0],atol=1e-10,rtol=0)
        sig=cfg[k]['sigmoid']['all']
        p=expit(v*sig['w'][0]+sig['b'])
        np.testing.assert_allclose(p,[float(r[k]) for r in scores],atol=1e-12,rtol=0)
        th=cfg[k]['thresholds']
        for group,mask in [('warm',warm),('cold',~warm)]:
            t=choose_threshold(y[mask&val],p[mask&val],.005)
            assert abs(th[group]-t)<1e-12
        h=p>=np.where(warm,th['warm'],th['cold'])
        hits[k]=h
        if k=='E02':
            prior=np.array([float(r['V6.2']) for r in table(ref/'scores.csv')])
            oldth=load('config.json',ref)['V6.2']['thresholds']
            oldh=prior>=np.where(warm,oldth['warm'],oldth['cold'])
            replay=dict(equal_margins=int((old['binary'].ravel()==margins[:,j]).sum()),
                max_probability_difference=float(abs(prior-p).max()),changed_decisions=int((oldh!=h).sum()),
                changed_decisions_test=int(((oldh!=h)&test).sum()),equal_training_logs=all(
                orig['losses']==new['losses'][:2] for orig,new in zip(load('train.json',ref)[:4],log,strict=True)))
        for tag,mask in [('validation',val),('test',test)]:
            result=summary(y,p,h,mask)
            logits=margins[mask,j].astype(float)
            result.update(neural_ap=float(average_precision_score(y[mask],logits)),
                neural_ce=float(np.logaddexp(0,(1-2*y[mask])*logits).mean()))
            for metric,value in result.items():
                if metric in stats[k,tag]:assert abs(value-float(stats[k,tag][metric]))<1e-10
            if tag=='validation':
                valid[k]={q:result[q] for q in ['ap','tp','fp']}
                assert valid[k]==pick['validation'][k]
            ids=np.flatnonzero(mask)
            ranked=ids[np.argsort(-p[ids],kind='stable')[:2000]]
            results.append(dict(model=k,split=tag,**result,train_ce=log[-1]['losses'][j],top2000=int(y[ranked].sum()),
                critical_fp=int((crit&h&mask&(y==0)).sum()),retry_fp=int((retry&h&mask&(y==0)).sum()),
                first6_tp=int(y[h&mask&(domain<=6)].sum()),warm_th=th['warm'],cold_th=th['cold']))
            for group,m in groups.items():
                if (mask&m).any():slices.append(dict(model=k,split=tag,group=group,**summary(y,p,h,mask&m)))
    assert max(valid,key=lambda k:valid[k]['ap'])==pick['best_ap']
    assert max(valid,key=lambda k:(valid[k]['tp'],-valid[k]['fp']))==pick['best_recall']
    assert sorted({pick['best_ap'],pick['best_recall']})==pick['kept']
    save(out/'comparison.csv',results)
    save(out/'slices.csv',slices)
    ts=np.array([r['timestamp'] for r in rows[-10000:]])
    block=(ts-1780272000)//43200-180
    assert set(block)==set(range(20))
    draws=np.random.default_rng(605).integers(20,size=(3000,20))
    def sample(z):return np.bincount(block,weights=z[test])[draws].sum(1)
    paired=[]
    for k,h in hits.items():
        diff=h.astype(int)-hits['E02'].astype(int)
        for metric,m in [('recall',y==1),('fpr',y==0)]:
            lo,hi=np.quantile(sample(diff*m)/sample(m),[.025,.975])
            paired.append(dict(model=k,metric=metric,added=int(((diff>0)&m&test).sum()),
                removed=int(((diff<0)&m&test).sum()),delta=float(diff[m&test].mean()),lo=lo,hi=hi))
    save(out/'paired.csv',paired)
    replay.update(archive_sha256=sha,hashes=len(meta['hashes']),device=meta['device'])
    (out/'verification.json').write_text(json.dumps(replay,indent=2))
    print('Verified 10 models, all thresholds, 300000 scores and metrics. Validation picks',pick['kept'],replay)
if __name__=='__main__':check()
