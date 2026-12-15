"""Text-only cross-validation on the independent holdout (5 folds grouped by sender).

Compares training on synthetic data, on the holdout itself, and on both.
Needs artifacts/v9-mid (python -m v9.data.prepare --n 20000 --days 60 --out artifacts/v9-mid).
"""
import numpy as np, json, warnings; warnings.filterwarnings("ignore")
from scipy.sparse import hstack, csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, roc_auc_score
from v9.holdout_eval import read
from antispam.data import load_csv
from antispam.text import make_vectorizer
from antispam.neural import segment, PHOBERT_OPEN
from sentence_transformers import SentenceTransformer
H=read("v9/holdout/sonnet_1000.csv")
S=load_csv("artifacts/v9-mid/inputs.csv",labels="artifacts/v9-mid/labels.csv")
rng=np.random.default_rng(0); S=[S[i] for i in rng.choice(len(S),5000,replace=False)]
body=SentenceTransformer(PHOBERT_OPEN,device="cpu"); body.max_seq_length=128
def emb(rows): return body.encode(segment([r["text"] for r in rows]),batch_size=64,normalize_embeddings=True,show_progress_bar=False)
EH,ES=emb(H),emb(S)
def feats(kind,tr,te,etr,ete):
    if kind=="emb": return etr,ete
    v=make_vectorizer().fit([r["text"] for r in tr]); a,b=v.transform([r["text"] for r in tr]),v.transform([r["text"] for r in te])
    if kind=="tfidf": return a,b
    return hstack([a,csr_matrix(etr)]).tocsr(),hstack([b,csr_matrix(ete)]).tocsr()
def run(kind,train_rows,train_e,test_rows,test_e,C=1.0):
    Xa,Xb=feats(kind,train_rows,test_rows,train_e,test_e)
    ys=np.array([r["is_spam"] for r in train_rows]); sp=LogisticRegression(C=C,max_iter=3000,class_weight="balanced").fit(Xa,ys).decision_function(Xb)
    lg=[i for i,r in enumerate(train_rows) if not r["is_spam"]]
    gm=LogisticRegression(C=C,max_iter=3000).fit(Xa[lg],[train_rows[i]["category"] for i in lg]).predict(Xb)
    return sp,gm
y=np.array([r["is_spam"] for r in H]); g=np.array([r["category"] or 0 for r in H]); users=[r["userid"] for r in H]
def score(sp,gm,tag):
    neg=np.sort(sp[y==0])[::-1]; t=neg[int(.05*len(neg))]
    ok=(gm==g)[y==0]; ins=np.array([gm[i] in H[i]["categories"] for i in range(len(H)) if not y[i]])
    print(f"{tag:42s} AP {average_precision_score(y,sp):.3f} AUC {roc_auc_score(y,sp):.3f} rec@FPR5% {(sp[y==1]>t).mean():.3f} | nhóm {ok.mean():.3f} (trong bộ nhãn {ins.mean():.3f})",flush=True)
for kind in ("tfidf","emb","hybrid"):
    sp,gm=run(kind,S,ES,H,EH); score(sp,gm,f"[mô phỏng 5k → 1000] {kind}")
    for mode in ("holdout","holdout+synth"):
        sp=np.zeros(len(H)); gm=np.zeros(len(H),int)
        for tr,te in GroupKFold(5).split(H,groups=users):
            trr=[H[i] for i in tr]; tre=EH[tr]
            if mode=="holdout+synth": trr=trr+S; tre=np.vstack([tre,ES])
            a,b=run(kind,trr,tre,[H[i] for i in te],EH[te]); sp[te]=a; gm[te]=b
        score(sp,gm,f"[CV {mode}] {kind}")
