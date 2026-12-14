from sklearn.metrics import average_precision_score
from scipy.special import expit,logit
from collections import Counter
prior=np.asarray(data['prior'])
diff=float(np.max(np.abs(stages['sms'][2][a:]-prior[a:])))
print('Re-trained OOF max delta',diff)
assert diff<0.001, "XLM-R rerun diverged from prior scores"
@torch.no_grad()
def reload_extra():
    h,m,p,w=encode("sms",extra=True)
    patch=load_file(OUT/"sms_layer12_head.safetensors",device="cuda:0")
    assert set(patch)==set(w)
    return margin(final_layer(h,m,p,patch)[0])
new_score=reload_extra()
N=len(rows)
extra=[dict(text=t,label=label,timestamp=rows[-1]["timestamp"]+172800+i*301,
    longitude=None,latitude=None,userid="fresh_"+str(i)) for i,(t,label,tag) in enumerate(data["challenge"])]
assert len(extra)==80 and len(set(r['text'] for r in extra))==80
all_rows=rows+extra
tags=np.array(data["tags"]+[tag for t,label,tag in data["challenge"]])
labels=np.array([r["label"] for r in all_rows])
extra_margin=tf_model.decision_function([r["text"] for r in extra])
new_names,extra_X=matrix(extra,extra_margin,Context())
assert tuple(new_names)==tuple(names)
design=np.vstack([X,extra_X])
xm=np.r_[prior,new_score]
full=np.column_stack([design,xm]).astype(np.float32)
cols=list(names)+["sms_margin"]
assert cols[0]=="text_margin"
idx=np.arange(len(labels))
v=(idx>=e)&(idx<f)
test=(idx>=f)&(idx<N)
hold=idx>=N
novel=test & np.char.startswith(tags,'new_') & (labels==1)
assert novel.sum()==27 and labels[hold].sum()==40
print('Frozen cuts',d,e,f,N,'extra',hold.sum(),'new V2',novel.sum())
