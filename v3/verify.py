"""Verify a downloaded Colab run, then calculate matched and subgroup indicators. No fitting."""
import csv,hashlib,io,json,sys,zipfile
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.metrics import f1_score,average_precision_score
from generate import validate,checksum
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from antispam.evaluation import choose_threshold,metrics

def table(file):
    with file.open(encoding='utf-8',newline='') as fp:
        return list(csv.DictReader(fp))

def write_csv(file,rows):
    with file.open('w',encoding='utf-8',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def verify(path,sha):
    out=path.parent
    with path.open('rb') as fp:
        assert hashlib.file_digest(fp,'sha256').hexdigest()==sha
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(z.read('manifest.json'))
        assert manifest['device']=='Tesla T4' and manifest['synthetic'] and manifest['run']==path.stem
        assert len(z.namelist())==len(manifest['hashes'])+1
        assert len(set(z.namelist()))==len(z.namelist())
        for name in z.namelist():
            assert Path(name).name==name and not name.startswith('.')
            blob=z.read(name)
            if name!='manifest.json':assert hashlib.sha256(blob).hexdigest()==manifest['hashes'][name]
            if name.endswith(('.csv','.json')):
                if not (out/name).exists():(out/name).write_bytes(blob)
                assert blob==(out/name).read_bytes()
            if name.endswith('.safetensors'):
                header=json.loads(blob[8:8+int.from_bytes(blob[:8],'little')])
                assert header['__metadata__']['base']==manifest['models']['sms'][1]
                assert header['classifier.out_proj.weight']['shape']==([7,768] if name=='separate.safetensors' else [2,768])
                assert 'roberta.encoder.layer.11.attention.self.query.weight' in header
                if name=='separate.safetensors':assert header['urgency.weight']['shape']==[4,768]
        logs=manifest['history']
        assert len(logs)==8 and all(r['layer_change']>0 and r['steps']>0 and len(r['losses'])==2 for r in logs)
        print('Verified',len(manifest['hashes']),'hashes and 8 fine-tunes')
    data=table(root/'artifacts/v3/reports_v3.csv')
    for r in data:
        for k in ('label','timestamp','event_id','domain'): r[k]=int(r[k])
        for k in ('latitude','longitude'):r[k]=float(r[k]) if r[k] else None
    assert checksum(data)==manifest['data_sha256']
    assert json.loads(json.dumps(validate(data)))==json.loads((out/'dataset.json').read_text())['summary']
    scores=table(out/'scores.csv')
    assert len(scores)==20000
    for i,(s,r) in enumerate(zip(scores,data[80000:],strict=True),80001):
        assert int(s['row'])==i
        assert all(str(r[k])==s[k] for k in ('label','content','urgency','behavior','split','family_id','event_id','domain'))
    settings=json.loads((out/'config.json').read_text())
    stats={(r['model'],r['split']):r for r in table(out/'metrics.csv')}
    y=np.array([int(s['label']) for s in scores])
    test=scores[10000:]
    def arr(k):return np.array([s[k] for s in test])
    for name in ['content','behavior','urgency']:
        score=f1_score(arr(name),arr(name+'_pred'),average='macro')
        assert abs(score-json.loads((out/(name+'_report.json')).read_text())['macro avg']['f1-score'])<1e-9
        print(name,'macro F1',score)
    gt=y[10000:]
    crit=arr('urgency')=='CRITICAL'
    severe=crit&(gt==0)
    cue=arr('legacy_urgent_cue')=='True'
    learned=arr('urgency_pred')=='CRITICAL'
    slices=dict(all=gt>=0,critical=crit,legit_retry=arr('behavior')=='LEGITIMATE_RETRY',
          retry_missing=(arr('behavior')=='LEGITIMATE_RETRY')&np.array([r['longitude'] is None for r in data[90000:]]),
          duplicate=arr('behavior')=='DUPLICATE',update=arr('behavior')=='UPDATE',
          missing=np.array([r['longitude'] is None for r in data[90000:]]),
          abuse=arr('behavior')=='ABUSE',replayed_report=(arr('behavior')=='ABUSE')&(arr('content')=='REPORT'))
    slices.update({'domain_'+str(i):arr('domain')==str(i) for i in range(1,8)})
    slices.update({'content_'+k:arr('content')==k for k in settings['content']})
    _,first=np.unique(arr('event_id'),return_index=True)
    starts=np.zeros(len(test),dtype=bool)
    starts[first]=True
    slices['abuse_first']=starts&slices['abuse']
    slices['abuse_after_first']=~starts&slices['abuse']
    slices['critical_genuine']=severe
    slices['critical_or_urgent']=np.isin(arr('urgency'),['CRITICAL','URGENT'])
    detail=[]; matched=[]; masks={}
    for name,conf in settings['cal'].items():
        p=np.array([float(s[name]) for s in scores])
        assert choose_threshold(y[:10000],p[:10000],.01)==conf['threshold']
        for split,ss in [('validation',slice(0,10000)),('test',slice(10000,None))]:
            m=metrics(y[ss],p[ss],conf['threshold'])
            for k,v in m.items():
                if v is not None:assert abs(v-float(stats[name,split][k]))<1e-8,(name,k)
        pp=p[10000:]
        flags=pp>=conf['threshold']
        masks[name]=flags
        for k,mask in slices.items():
            tp=int((mask&flags&(gt==1)).sum())
            fp=int((mask&flags&(gt==0)).sum())
            pos=int(gt[mask].sum()); neg=int(mask.sum())-pos
            detail.append(dict(model=name,group=k,n=int(mask.sum()),positives=pos,negatives=neg,
                   tp=tp,fp=fp,recall=tp/pos if pos else None,fpr=fp/neg if neg else None))
        for budget in (500,1000,1500,2000,2500,3000):
            top=pp>=np.sort(pp)[-budget]
            matched.append(dict(model=name,target=budget,with_ties=int(top.sum()),
              spam=int(gt[top].sum()),legitimate=int((1-gt[top]).sum()),legitimate_critical=int((top&severe).sum())))
    write_csv(out/'slices.csv',detail)
    write_csv(out/'budget.csv',matched)
    pairs=[]
    old=masks['legacy']
    for model,mask in masks.items():
        for k,group in slices.items():
            extra=(~old)&mask&group
            removed=old&(~mask)&group
            pairs.append(dict(model=model,group=k,added_tp=int(gt[extra].sum()),
                lost_tp=int(gt[removed].sum()),added_fp=int((1-gt[extra]).sum()),
                fixed_fp=int((1-gt[removed]).sum())))
    write_csv(out/'paired.csv',pairs)
    critical=[]
    for k,mask in [('legacy_regex',cue),('critical_head',learned),('union',cue|learned),
                   ('critical_or_urgent',np.isin(arr('urgency_pred'),['CRITICAL','URGENT']))]:
        critical.append(dict(rule=k,critical=int(crit.sum()),caught=int((mask&crit).sum()),flagged=int(mask.sum()),
                genuine_critical=int(severe.sum()),genuine_caught=int((mask&severe).sum()),
                unguarded_legacy=int((severe&masks['legacy']&~mask).sum()),
                unguarded_separate=int((severe&masks['separate']&~mask).sum())))
    write_csv(out/'priority.csv',critical)
    print('Verified data, 20k scores, thresholds and all test metrics')
    print(critical)
if __name__=='__main__':verify(Path(sys.argv[1]),sys.argv[2])
