"""Reproduce the original partition of seed sentences used in V6."""
import random, hashlib, unicodedata
from collections import defaultdict
CONTENT=['REPORT','ADVERTISEMENT','SCAM','TEST','GIBBERISH','INSUFFICIENT_INFO','OTHER']
BEHAVIOR=['NORMAL','LEGITIMATE_RETRY','UPDATE','DUPLICATE','ABUSE','UNKNOWN']
URGENCY=['NORMAL','URGENT','CRITICAL','UNKNOWN']
SPLITS=['train','calibration','validation','test']
def tidy(s):
    return " ".join(unicodedata.normalize("NFC",s.lower()).split())

def families(source):
    pool=defaultdict(list)
    rng=random.Random(913)
    unique=set()
    for line in source.strip().splitlines():
        fields=line.split('\t')
        if len(fields)==3:
            d,u,t=fields
            c='REPORT'
            d=int(d)
        else:
            c,t=fields
            d=7
            u='UNKNOWN' if c=='INSUFFICIENT_INFO' else 'NORMAL'
        t=tidy(t)
        assert 1<=d<=7 and c in CONTENT and u in URGENCY and t and t not in unique,fields
        unique.add(t)
        pool[d,c,u].append(t)
    banks=[defaultdict(list) for _ in SPLITS]
    for (d,c,u),items in sorted(pool.items()):
        assert len(items)>=4,(d,c,u,len(items))
        rng.shuffle(items)
        k=max(1,round(.115*len(items)))
        ntest=max(1,round(.165*len(items)))
        assert 2*k+ntest<len(items)
        ids=[0]*(len(items)-2*k-ntest)+[1]*k+[2]*k+[3]*ntest
        for i,t in zip(ids,items):
            banks[i][d,c].append((u,t,hashlib.sha256(t.encode()).hexdigest()[:16]))
    return banks
