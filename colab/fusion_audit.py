def count(mask):return int(np.sum(mask))
summary=[]
for name,flag in rules.items():
    for label,scope in [("val",v),("V2",test),("fresh",hold)]:
        target=labels[scope]
        pos=flag[scope]
        tp=count(pos&(target==1))
        fp=count(pos&(target==0))
        summary.append(dict(model=name,split=label,alerts=count(pos),tp=tp,fp=fp,
          recall=tp/count(target==1),fpr=fp/count(target==0),precision=tp/max(1,tp+fp) if tp+fp else None,
          new_tp=count(novel&flag) if label=="V2" else None,
          ap=average_precision_score(target,probs[name][scope]) if name in probs else None))
summary=pd.DataFrame(summary)
summary.to_csv(OUT/"metrics.csv",index=False)
display(summary[summary.split=="V2"].round(4))
display(summary[summary.split=="fresh"].round(4))
stack=models["stack"]
shap=stack.predict(full,pred_contrib=True,num_threads=1)
raw_score=tree_scores(stack,full)
assert np.allclose(shap.sum(axis=1),raw_score)
lost=novel & rules["xlm"] & ~rules["stack"]
gain=novel & ~rules["xlm"] & rules["stack"]
assert count(lost)==16 and not count(gain)
first=Counter(t['tree_structure'].get('split_feature') for t in stack.dump_model()['tree_info'])
g=stack.feature_importance("gain")
attrib=pd.DataFrame(dict(feature=cols,share=g/g.sum(),roots=[first[i] for i in range(D)],
      avg_lost=shap[lost,:-1].mean(axis=0),mean_abs_lost=np.abs(shap[lost,:-1]).mean(axis=0)))
attrib.sort_values('share',ascending=False).to_csv(OUT/"contributions.csv",index=False)
df=pd.DataFrame(dict(row=idx+1,split=np.select([v,test,hold],["val","V2","fresh"],default="fit"),
  tag=tags,y=labels,text=[r["text"] for r in all_rows],route=route,
  tf=full[:,0],xlm_margin=xm,logit_stack=raw_score,phi_tf=shap[:,0],phi_xlm=shap[:,-2],
  bias=shap[:,-1],phi_other=shap[:,1:-2].sum(axis=1),lost=lost))
for key,p in probs.items(): df[key]=p
for key,flag in rules.items(): df["flag_"+key]=flag
# Test-only sensitivity analysis. Training quantiles, no refit or new operating point.
for j,title in [(0,"tf"),(-1,"xlm")]:
    for q in (50,90):
        cf=full.copy()
        cf[:,j]=np.percentile(full[a:d,j],q)
        df[title+str(q)]=expit(cal['stack']['k']*tree_scores(stack,cf)+cal['stack']['b'])
for key in ["xlm","stack","no_tf","max","mean"]:
    p=probs[key]
    df["rank_"+key]=pd.Series(p[test],index=idx[test]).rank(ascending=False,method='min')
df.loc[v|test|hold].to_csv(OUT/"predictions.csv",index=False)
df.loc[novel].to_csv(OUT/"cases27.csv",index=False)
# Same workload ranking and exchange threshold diagnostics, not production settings.
diagnostics=[]
for key,p in probs.items():
    k=count(rules["xlm"]&test)
    cutoff=np.sort(p[test])[-k]
    at=p>=cutoff
    best=sorted(p[lost],reverse=True)[0]
    worst=p[lost].min()
    diagnostics.append(dict(model=key,k=k,tie_inclusive=count(test&at),new_at_k=count(at&novel),
       fp_at_k=count(test&at&(labels==0)),fp_to_recover_one=count(test&(labels==0)&(p>=best)),
       fp_to_recover_all=count(test&(labels==0)&(p>=worst)),
       new_at_05=count(novel&(p>=.5)),new_at_xlm_cut=count(novel&(p>=thresholds["xlm"]))))
pd.DataFrame(diagnostics).to_csv(OUT/"ranking.csv",index=False)
diag=[]
for scope,label in [((idx>=a)&(idx<d),"train_oof"),(v,"validation"),(test,"V2"),(novel,"novel"),(lost,"lost")]:
    for n in (0,1):
        mask=scope&(labels==n)
        if count(mask):
            diag.append(dict(scope=label,y=n,n=count(mask),tf_pos=count(mask&(full[:,0]>0)),
              tf_med=float(np.median(full[mask,0])),xm_med=float(np.median(xm[mask])),
              stack_med=float(np.median(probs["stack"][mask]))))
pd.DataFrame(diag).to_csv(OUT/"distribution.csv",index=False)
print("FUSION RESULTS",[(r.model,int(r.tp),int(r.fp),int(r.new_tp)) for r in summary[summary.split=="V2"].itertuples()])
print("FUSION AUDIT COMPLETE",run_id)
