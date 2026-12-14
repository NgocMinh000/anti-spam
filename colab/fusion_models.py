probs,thresholds,rules,models,cal={}, {}, {}, {}, {}
def add_rule(key,p):
    probs[key]=p
    th=choose_threshold(labels[v],p[v],.01)
    thresholds[key]=th
    rules[key]=p>=th
def calibrated(key,values):
    sig=LogisticRegression(max_iter=300).fit(values[d:e,None],labels[d:e])
    cal[key]=dict(k=float(sig.coef_[0,0]),b=float(sig.intercept_[0]))
    add_rule(key,sig.predict_proba(values[:,None])[:,1])
def tree_rule(key,keep,mono=False):
    Z=full[:,keep]
    header=[cols[i] for i in keep]
    if mono:
        ds=lgb.Dataset(Z[a:d],label=y[a:d],feature_name=header)
        model=lgb.train(dict(objective="binary",learning_rate=.05,num_leaves=15,max_depth=5,
            min_data_in_leaf=15,num_threads=1,deterministic=True,force_col_wise=True,
            seed=42,verbosity=-1,monotone_constraints=[int(n=="sms_margin") for n in header]),
            ds,num_boost_round=160)
    else:
        model=fit_tree(Z[a:d],y[a:d],header)
    model.save_model(str(OUT/(key+".txt")))
    models[key]=model
    calibrated(key,tree_scores(model,Z))
D=len(cols)
calibrated("xlm",xm)
tree_rule("stack",list(range(D)))
tree_rule("baseline",list(range(D-1)))
tree_rule("no_tf",list(range(1,D)))
tree_rule("tree_xlm",[D-1])
tree_rule("monotone",list(range(D)),True)
tree_rule("two_scores",[0,D-1])
for k,ref in [("xlm","tuned_sms_only"),("stack","tuned_sms")]:
    delta=float(np.max(np.abs(probs[k][test]-data["prev"][ref])))
    print("Original replay",k,delta)
    assert delta<1e-5
assert rules["xlm"][novel].sum()==17 and rules["stack"][novel].sum()==1
add_rule("mean",.5*probs["xlm"]+.5*probs["baseline"])
add_rule("max",np.maximum(probs["xlm"],probs["baseline"]))
# Independent routes. Neither can silently cancel the other.
for branch in ["xlm","baseline"]:
    bv=probs[branch]
    gate=choose_threshold(labels[v],bv[v],.005)
    thresholds["gate_"+branch]=gate
    rules["gate_"+branch]=bv>=gate
gx,gb=rules["gate_xlm"],rules["gate_baseline"]
rules["dual_review"]=gx|gb
rules["agree"]=gx&gb
rules["content_only"]=gx&~gb
rules["context_only"]=~gx&gb
assert np.mean(rules["dual_review"][v&(labels==0)])<=.01
assert np.array_equal(rules["agree"].astype(int)+rules["content_only"]+rules["context_only"],rules["dual_review"].astype(int))
route=np.select([gx&gb,gx,gb],["agree","content_only","context_only"],default="ordinary")
# Guard against using a post hoc decision threshold.
settings=dict(cal=cal,thresholds=thresholds,columns=cols,delta=diff,
  gates=["xlm","baseline"],policy="review union; separate agreement and disagreement; never reject")
(OUT/"config.json").write_text(json.dumps(settings,indent=2))
print('Thresholds',thresholds)
