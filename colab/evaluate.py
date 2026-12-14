from scipy.special import expit
from sklearn.metrics import f1_score
import warnings
table=[]
pred=pd.DataFrame({"row":np.arange(f+1,len(rows)+1),"y":y[f:],"tag":data["tags"][f:]})
reserved=pred.tag.str.startswith("new_").values
def evaluate(name,scores,extra=None):
    sig=LogisticRegression(max_iter=300).fit(scores[d:e,None],y[d:e])
    proba=sig.predict_proba(scores[e:,None])[:,1]
    valid,final=proba[:f-e],proba[f-e:]
    th=choose_threshold(y[e:f],valid,.01)
    test=metrics(y[f:],final,th)
    test.update(model=name,validation_fpr=metrics(y[e:f],valid,th)["fpr"],
                new_tp=metrics(y[f:][reserved],final[reserved],th)["tp"],
                f1=float(f1_score(y[f:],final>=th,zero_division=0)))
    table.append(test)
    pred[name]=final
    if extra is not None:
        extra.update(sigmoid_slope=float(sig.coef_[0,0]),sigmoid_intercept=float(sig.intercept_[0]),threshold=th)
        (OUT/(name+".json")).write_text(json.dumps(extra))

def fusion(name,keys,stage):
    design=np.column_stack([X]+[stages[k][stage] for k in keys]).astype(np.float32)
    cols=list(names)+[k+"_margin" for k in keys]
    tree=fit_tree(design[a:d],y[a:d],cols)
    tree.save_model(str(OUT/(name+".txt")))
    evaluate(name,tree_scores(tree,design),dict(features=cols,stage=stage+1 if keys else 0))
fusion("baseline",[],0)
for j,title in enumerate(["raw","embed","tuned"]):
    for k in ["pho","sms"]:
        evaluate(title+"_"+k+"_only",stages[k][j])
        fusion(title+"_"+k,[k],j)
    fusion(title+"_both",["pho","sms"],j)
report=pd.DataFrame(table)
report.to_csv(OUT/"metrics.csv",index=False)
pred.to_csv(OUT/"test_scores.csv",index=False)
display(report[["model","tp","fp","fn","recall","precision","fpr","average_precision","new_tp"]].round(4))
print("RESULTS: name | TP | FP | AP")
for v in table:
    print(v["model"],v["tp"],v["fp"],round(v["average_precision"],4))
print("T4 TRAINING COMPLETE",run_id)
