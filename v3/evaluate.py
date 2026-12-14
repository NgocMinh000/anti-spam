from scipy.special import logit
def one_task(name,target,probs,classes):
    pred=probs.argmax(1)
    assert np.isfinite(probs[d:]).all()
    report=classification_report(target[f:],pred[f:],labels=list(range(len(classes))),
               target_names=classes,output_dict=True,zero_division=0)
    confusion=pd.DataFrame(confusion_matrix(target[f:],pred[f:],labels=list(range(len(classes)))),
                     index=classes,columns=classes)
    confusion.to_csv(OUT/(name+'_confusion.csv'))
    (OUT/(name+'_report.json')).write_text(json.dumps(report,indent=2))
    print('HEAD',name,'acc',round(report['accuracy'],4),'F1 macro',round(report['macro avg']['f1-score'],4))
    return np.array(classes)[pred]
print('Preparing causal features and legacy TF-IDF',flush=True)
cuts,y0,tfm,folds,names,X,tf_model=prepare_training(rows)
assert list(cuts)==[a,b,c,d,e,f] and np.array_equal(y,y0)
joblib.dump(tf_model,OUT/'tfidf.joblib',compress=1)
print("FEATURES READY",X.shape,flush=True)
# Only historical and spatial features enter the behavior classifier.
Bh=X[:,3:]
ds=lgb.Dataset(Bh[:d],label=yb[:d],feature_name=list(names[3:]))
behavior_model=lgb.train(dict(objective='multiclass',num_class=len(BEHAVIOR),num_leaves=15,max_depth=5,
    learning_rate=.05,min_data_in_leaf=15,seed=42,num_threads=2,deterministic=True,
    force_col_wise=True,verbosity=-1),ds,num_boost_round=160)
behavior_model.save_model(str(OUT/'behavior.txt'))
pb=np.zeros((N,len(BEHAVIOR)))
pb[d:]=behavior_model.predict(Bh[d:],num_threads=2)
behavior_score=pb[:,BEHAVIOR.index('ABUSE')]
bad=pc[:,1:5].sum(1)
def odds(p):return logit(np.clip(p,1e-6,1-1e-6))
def fit_stack(key,Z,cols):
    Z=Z.astype(np.float32)
    model=fit_tree(Z[a:d],y[a:d],list(cols))
    model.save_model(str(OUT/(key+'.txt')))
    return tree_scores(model,Z)
def stack_inputs(prefix,val):
    scores[prefix]=fit_stack(prefix,np.column_stack((X,val)),list(names)+['xlm_margin'])
    scores[prefix+'_no_tf']=fit_stack(prefix+'_no_tf',np.column_stack((X[:,1:],val)),list(names[1:])+['xlm_margin'])
scores={'binary_text':old,'separate_text':odds(bad)}
stack_inputs('legacy',old)
stack_inputs('multi_stack',odds(bad))
scores['separate']=odds(1-(1-bad)*(1-behavior_score))
cue=np.array([urgency_hint(r['text']) for r in rows])
critical=(yu==URGENCY.index('CRITICAL'))
pcu=pu[:,URGENCY.index('CRITICAL')]
pred_content=one_task('content',yc,pc,CONTENT)
pred_urgency=one_task('urgency',yu,pu,URGENCY)
pred_behavior=one_task('behavior',yb,pb,BEHAVIOR)
out=pd.DataFrame({k:[r[k] for r in rows[e:]] for k in ('event_id','family_id','domain','split','content','behavior','urgency','label')})
out['row']=np.arange(e+1,N+1)
out['content_pred']=pred_content[e:]
out['urgency_pred']=pred_urgency[e:]
out['behavior_pred']=pred_behavior[e:]
out['legacy_urgent_cue']=cue[e:]
out['p_bad']=bad[e:]
out['p_abuse']=behavior_score[e:]
out['p_critical']=pcu[e:]
cal={}
results=[]
for name,margin in scores.items():
    sig=LogisticRegression(max_iter=300).fit(margin[d:e,None],y[d:e])
    p=sig.predict_proba(margin[e:,None])[:,1]
    th=choose_threshold(y[e:f],p[:f-e],.01)
    cal[name]=dict(slope=float(sig.coef_[0,0]),bias=float(sig.intercept_[0]),threshold=th)
    out[name]=p
    for split,l,r in [('validation',e,f),('test',f,N)]:
        z=p[l-e:r-e]
        details=metrics(y[l:r],z,th)
        hits=z>=th
        genuine=(y[l:r]==0)
        retry=(yb[l:r]==BEHAVIOR.index('LEGITIMATE_RETRY'))&genuine
        crit=critical[l:r]&genuine
        details.update(model=name,split=split,alerts=int(hits.sum()),
                retry_fp=int(sum(hits&retry)),retry_n=int(sum(retry)),
                critical_fp=int(sum(hits&crit)),critical_n=int(sum(crit)),
                abuse_tp=int(sum(hits&(ybinary[l:r]==1))),abuse_n=int(sum(ybinary[l:r])),
                replay_tp=int(sum(hits&(ybinary[l:r]==1)&(yc[l:r]==0))),
                replay_n=int(sum((ybinary[l:r]==1)&(yc[l:r]==0))))
        results.append(details)
report=pd.DataFrame(results)
report.to_csv(OUT/'metrics.csv',index=False)
out.to_csv(OUT/'scores.csv',index=False)
(OUT/'config.json').write_text(json.dumps(dict(cal=cal,content=CONTENT,behavior=BEHAVIOR,urgency=URGENCY,
           features=list(names),fusion='logit(1-(1-p_bad)*(1-p_abuse))'),indent=2))
for m in results:
    if m['split']=='test':print('TEST',m['model'],m['tp'],m['fp'],round(m['average_precision'],4))
display(report[report.split=='test'][['model','tp','fp','recall','precision','fpr','average_precision','critical_fp','retry_fp']].round(4))
print("EVALUATION COMPLETE",run_id,flush=True)
