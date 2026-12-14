"""Pseudonymous point-in-time features. No model fitting."""
import csv,re,math
from collections import defaultdict,deque
from itertools import groupby,product
from pathlib import Path
import numpy as np

KEYS=['text','longtitude','latitude','timestamp','userid']
NAMES=['margin','length','diversity','sin_hour','cos_hour','missing','lon_01','lat_01',
       'exact_60','exact_600','exact_3600','exact_86400','gap_exact',
       'template_600','template_3600','template_86400','gap_template',
       'near_600','near_3600','near_exact_3600','near_template_3600','gap_near','far_exact_3600',
       'no_history','user_60','user_600','user_3600','user_86400','user_gap','user_dup','user_exact','near_users','template_users']
R=6371008.8
S=300
LIMIT=(2*R*math.sin(S/(2*R)))**2
OFF=list(product([-1,0,1],repeat=3))
def parse(row):
    if set(row)!=set(KEYS):raise ValueError("Expected exactly five fields")
    uid=row['userid']
    if not isinstance(uid,str) or not uid.strip():raise ValueError('userid')
    s=row['text']
    if not isinstance(s,str) or not s.strip():raise ValueError('empty')
    ts=row['timestamp']
    if not re.fullmatch(r'[0-9]+',str(ts)):raise ValueError('timestamp')
    x,y=row['longtitude'],row['latitude']
    if x in (None,'') or y in (None,''):return int(ts),s,None,None,uid
    x,y=float(x),float(y)
    if not (-180<=x<=180 and -90<=y<=90):raise ValueError('GPS')
    return int(ts),s,x,y,uid
def point(x,y):
    if x is None:return None
    a,b=math.radians(x),math.radians(y)
    return R*math.cos(b)*math.cos(a),R*math.cos(b)*math.sin(a),R*math.sin(b)
def cell(p):return tuple(math.floor(v/S) for v in p)
def close(p,q):return sum((a-b)**2 for a,b in zip(p,q))<=LIMIT
def stream(rows):
    exact,templ,grid,users=[defaultdict(deque) for _ in range(4)]
    history=deque()
    prev=-1
    for t,batch in groupby(map(parse,rows),lambda r:r[0]):
        if t<=prev:raise ValueError('sort by timestamp')
        prev=t
        while history and history[0][0]<t-86400:
            _,keys=history.popleft()
            for table,key in keys:
                table[key].popleft()
                if not table[key]:del table[key]
        pending=[]
        for _,s,x,y,uid in batch:
            k=re.sub(r'\d+','#',s)
            p=point(x,y)
            e=exact.get(s,())
            q=templ.get(k,())
            def count(seq,w):return sum(v[0]>=t-w for v in seq)
            def gap(seq):return t-seq[-1][0] if seq else -1
            a=2*math.pi*((t+25200)%86400)/86400
            z=[len(s),len(set(s))/len(s),math.sin(a),math.cos(a),int(p is None),
                -999 if p is None else round(x,1),-999 if p is None else round(y,1),
                count(e,60),count(e,600),count(e,3600),len(e),gap(e),count(q,600),count(q,3600),len(q),gap(q)]
            keys=[(exact,s),(templ,k),(users,uid)]
            if p is None:z.extend([-1]*6)
            else:
                i,j,l=cell(p)
                keys.append((grid,(i,j,l)))
                near=[r for u,v,w in OFF for r in grid.get((i+u,j+v,l+w),()) if r[0]>=t-3600 and close(p,r[3])]
                z.extend([count(near,600),len(near),sum(r[1]==s for r in near),sum(r[2]==k for r in near),
                          min((t-r[0] for r in near),default=-1),
                          sum(r[0]>=t-3600 and r[3] is not None and not close(p,r[3]) for r in e)])
            past=users.get(uid,())
            z.extend([int(not past),count(past,60),count(past,600),count(past,3600),len(past),gap(past),
                      1-len({r[1] for r in past})/len(past) if past else 0,
                      sum(r[1]==s for r in past),-1 if p is None else len({r[4] for r in near}),len({r[4] for r in q})])
            pending.append(((t,s,k,p,uid),keys))
            yield z
        for event,keys in pending:
            for table,key in keys:table[key].append(event)
            history.append((t,keys))
def matrix(path):
    with Path(path).open(encoding='utf8',newline='') as f:
        rows=csv.DictReader(f)
        assert rows.fieldnames==KEYS
        return np.asarray(list(stream(rows)),dtype=np.float32)
