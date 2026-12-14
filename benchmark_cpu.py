"""Synthetic CPU smoke test only. No data files or model downloads.
Sample run: uv run --no-project --with scikit-learn --with lightgbm python benchmark_cpu.py
"""
import os
for var in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","BLIS_NUM_THREADS"):
    os.environ[var]="1"
from time import perf_counter_ns
from collections import defaultdict, deque
import random, unicodedata, hashlib, math, re, platform
import numpy as np
import sklearn, lightgbm as lgb
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from scipy.sparse import hstack
rng=random.Random(912)
# Fixed synthetic stream. The labels serve only to fit models for timing.
def generate(i):
    u=rng.randrange(15000)
    a,b=rng.randrange(50),rng.randrange(50)
    y=int(rng.random()<.13)
    phrase=rng.choice(
        ["Quảng cáo cho vay tiền nhanh","Đăng ký nhận quà tặng ngay","abc test 123","Liên hệ nhận thưởng hôm nay"]
        if y else ["Có người dán quảng cáo cho vay","Đèn đường bị hỏng","Tập kết rác bên đường","Mất điện cả khu","Có xe đỗ chắn đường","Ngập sâu ở đoạn đường","Tôi thấy có khói","Cống thoát nước tắc"])
    text=phrase+f" tại khu {a}, tổ {b}, số nhà {rng.randrange(1000)}. "+rng.choice(["Xin kiểm tra giúp.","Đã kéo dài nhiều ngày.","","Mong sớm có phản hồi."])
    return (text,u,i*4,105.8+a*.002+rng.random()*.001,21+b*.002+rng.random()*.001,y)

def normalize(s):
    return " ".join(unicodedata.normalize("NFC",s).lower().split())
char=TfidfVectorizer(analyzer="char",ngram_range=(3,5),min_df=2,max_features=120000,sublinear_tf=True)
word=TfidfVectorizer(ngram_range=(1,2),token_pattern=r"(?u)\b\w+\b",min_df=2,max_features=80000,sublinear_tf=True)
def text_matrix(strings,fit=False):
    return hstack([(v.fit_transform if fit else v.transform)(strings) for v in (char,word)],format="csr")
def summarize(s):
    template=re.sub(r"\d+","#",s)
    return hashlib.blake2b(s.encode(),digest_size=16).digest(),hashlib.blake2b(template.encode(),digest_size=16).digest(),{hash(s[i:i+3]) for i in range(len(s)-2)}
# Keep bounded in-memory candidate indices. Approximate local distance for mock points.
user=defaultdict(lambda:deque(maxlen=50))
grid=defaultdict(lambda:deque(maxlen=32))
patterns=defaultdict(lambda:deque(maxlen=24))
def context(row,s,score):
    _,u,t,x,y,_=row
    exact,key,grams=summarize(s)
    cell=(int(x*500),int(y*500))
    past=user[u]
    nearby=[r for dx in (-1,0,1) for dy in (-1,0,1)
        for r in grid.get((cell[0]+dx,cell[1]+dy),())
        if 0<t-r[0]<=3600 and math.hypot((x-r[2])*104000,(y-r[3])*111000)<=300]
    template=patterns[key]
    candidates=sorted(nearby,key=lambda r:-r[0])[:12]+list(past)[-3:]+list(template)[-5:]
    sim=max((len(grams&r[5])/max(1,len(grams|r[5])) for r in candidates),default=0.)
    feat=[score,len(s),len(grams),len(past),int(not past),
          *[sum(t-r[0]<=window for r in past) for window in (60,600,3600,86400)],
          t-past[-1][0] if past else -1,len(nearby),len({r[1] for r in nearby}),
          sum(exact==r[4] for r in past),len(template),len({r[1] for r in template}),sim]
    record=(t,u,x,y,exact,grams)
    past.append(record)
    grid[cell].append(record)
    template.append(record)
    return feat
if __name__=="__main__":
    rows=[generate(i) for i in range(34000)]
    norm=[normalize(r[0]) for r in rows]
    Y=np.array([r[-1] for r in rows])
    lr=LogisticRegression(max_iter=300,random_state=1).fit(text_matrix(norm[:16000],True),Y[:16000])
    for i in range(16000):
        context(rows[i],norm[i],0.)
    scores=lr.decision_function(text_matrix(norm[16000:]))
    features=np.array([context(rows[i],norm[i],score) for i,score in enumerate(scores,16000)])
    tree=lgb.train(dict(objective="binary",num_threads=1,num_leaves=15,max_depth=5,learning_rate=.05,
                       verbosity=-1,seed=1,force_col_wise=True),lgb.Dataset(features[:14000],label=Y[16000:30000]),num_boost_round=160)
    cal=LogisticRegression().fit(tree.predict(features[14000:],raw_score=True,num_threads=1).reshape(-1,1),Y[30000:])
    # Continue indexing, without refitting, until the stream has 200k reports.
    for i in range(34000,200000):
        row=generate(i)
        context(row,normalize(row[0]),0.)
    elapsed=[]
    for i in range(200000,202100):
        row=generate(i)
        start=perf_counter_ns()
        s=normalize(row[0])
        score=lr.decision_function(text_matrix([s]))[0]
        mid=perf_counter_ns()
        f=context(row,s,score)
        end=perf_counter_ns()
        margin=tree.predict(np.array([f]),raw_score=True,num_threads=1)
        p=cal.predict_proba(margin.reshape(-1,1))[0,1]
        stop=perf_counter_ns()
        assert 0<=p<=1
        if i>=200100: elapsed.append([mid-start,end-mid,stop-end,stop-start])
    print("Python",platform.python_version(),"sklearn",sklearn.__version__,"lightgbm",lgb.__version__)
    print("vocab char,word",len(char.vocabulary_),len(word.vocabulary_),"trees",tree.num_trees(),"features",features.shape[1])
    print("n",len(elapsed),"warmup 100 | rows p50 p95 p99 max, ms | cols text, history, tree+calibration, total")
    print(np.round(np.percentile(np.asarray(elapsed)/1e6,[50,95,99,100],axis=0),4))
