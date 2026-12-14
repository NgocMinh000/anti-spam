"""Synthetic five-field benchmark. Only binary y is used for learning."""
import csv,random,hashlib,json,unicodedata,re
from collections import defaultdict,Counter
from pathlib import Path
from itertools import groupby
SPLITS=['train','calibration','validation','test']
KEYS=['text','longtitude','latitude','timestamp','userid']
QUOTA=[(10000,5000),(10000,5000),(10000,5000),(7000,3000),(7000,3000),(10000,5000),(8000,12000)]
SEED=602137
def norm(s):
    return ' '.join(unicodedata.normalize('NFC',s.lower()).split())
def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD',norm(s).replace('đ','d')) if not unicodedata.combining(c))
def key(s):return re.sub(r'[\W_]+',' ',re.sub(r'\d+','#',plain(s))).strip()
def uid(s):return hashlib.sha256(str(s).encode()).hexdigest()[:20]
def generate(src):
    rng=random.Random(SEED)
    pick=rng.choice
    pools=defaultdict(list)
    for ln in src['bank'].splitlines():
        cols=ln.split('\t')
        if len(cols)==3:
            d,u,s=cols
            pools[int(d),u].append(norm(s))
        else:
            a,s=cols
            pools[7,a].append(norm(s))
    bank=defaultdict(list)
    for (d,u),items in sorted(pools.items()):
        # Reproduce V3 split externally supplied via family map.
        for s in items:
            part=src['parts'][uid(s)]
            bank[part,d,'report' if u in ('NORMAL','URGENT','CRITICAL','UNKNOWN') else u].append((s,u))
    topic={}
    for line in src['topics'].splitlines():
        d,nouns,examples=line.split('\t')
        topic[int(d)]=nouns.split('|')
        for i,s in enumerate(examples.split('|')):
            bank[i,int(d),'report'].append((norm(s),'UNKNOWN'))
    frames={}
    for line in src['frames'].splitlines():
        part,*sets=line.split('\t')
        frames[int(part)]=[v.split('|') for v in sets]
    cities=[(105.85,21.03),(108.20,16.06),(106.68,10.77),(106.68,20.84),(109.19,12.24),(105.78,10.04),(108.44,11.94)]
    people=[uid('V6-synthetic-'+str(i)) for i in range(23500)]
    def person():return people[rng.randrange(2300 if rng.random()<.28 else len(people))]
    home={u:(i%len(cities),rng.uniform(-.08,.08),rng.uniform(-.08,.08)) for i,u in enumerate(people)}
    rows=[];meta=[]; seen={}; event=0
    def decorate(s,loc):

        if rng.random()<.46:s=pick([loc+', '+s,s+' ('+loc+')',s+' - '+loc,'ở '+loc+' '+s])
        if rng.random()<.4:s=pick(['xin chào','bà con ơi','dạ','xin gửi','tôi muốn báo','nhờ xem giúp','tui gửi','cho em hỏi','tin mới','bên mình ơi','mình nói thật','gửi người phụ trách'])+pick([': ',', ',' - '])+s
        if rng.random()<.33:s+=pick([' ạ','!','...',' nha','. có ai thấy không','. mong hồi âm',' 🙏',' .',' lúc này',' nhé','!!!','. tôi có thể cung cấp thêm'])
        if rng.random()<.2:s=plain(s)
        if rng.random()<.18:
            for f,g in [('không','ko'),('người','ng'),('được','đc'),('tôi','tui'),('mình','m'),('anh chị','a/c'),('chưa','chua')]:
                if rng.random()<.58:s=re.sub(r'\b'+f+r'\b',g,s)
        if rng.random()<.065 and len(s)>12:
            k=rng.randrange(1,len(s)-1)
            if s[k].isalpha() and s[k+1].isalpha():s=s[:k]+s[k+1]+s[k]+s[k+2:]
        return norm(s)
    for block in range(20):
        part=max(0,(block-12)//2)
        ads,quotes,short=frames[part]
        batch=[]
        for d,(q0,q1) in enumerate(QUOTA,1):
            def root(kind):
                x=pick(topic[d])
                s,u=pick(bank[part,d,'report'])
                if kind in ('burst','disguise'):
                    while u=='CRITICAL':s,u=pick(bank[part,d,'report'])
                if kind=='brief':
                    if d==7 and rng.random()<.6:
                        s,_=pick(bank[part,d,pick(['INSUFFICIENT_INFO','OTHER'])])
                        return s,'UNKNOWN',s
                    form=pick(short)
                    return form.format(x=x),'UNKNOWN',form
                if kind in ('ad','quoted','disguise'):
                    form=pick(ads)
                    offer=form.format(x=x)
                    if d==7 and rng.random()<.62:
                        offer,_=pick(bank[part,d,pick(['ADVERTISEMENT','SCAM','TEST'])])
                        form=offer
                    if kind=='quoted':
                        return pick(quotes).format(q=pick(['“'+offer+'”',offer,': '+offer])),'UNKNOWN',form
                    if kind=='disguise':
                        return s+pick(['. ',' - ','... '])+offer,'NORMAL',form
                    return offer,'NORMAL',form
                if kind=='noise':
                    s=''.join(rng.choices('zxqmnbvkw023456789',k=rng.randint(6,23)))
                    return s,'NORMAL','noise'+str(part)
                return s,u,s
            def emit(kind,n,flags):
                nonlocal event
                event+=1
                s,u,base=root(kind)
                user=person()
                t=1780272000+block*432000+rng.randint(1,424000)
                city,dx,dy=home[user]
                lon,lat=cities[city] if rng.random()<.92 else pick(cities)
                lon+=dx+rng.uniform(-.015,.015);lat+=dy+rng.uniform(-.015,.015)
                loc=pick(['khu','ngõ','tổ','phường','đường','ấp','hẻm','dãy','xóm','cụm'])+' '+str(rng.randrange(1,140))
                hide=rng.random()<.135
                t0=decorate(s,loc)
                for j,flag in enumerate(flags):
                    if j:t+=rng.randint(3,pick([28,60,150,350,650]) if kind!='burst' else pick([28,60,150,280]))
                    who=person() if j and kind=='crowd' else user
                    if j and kind=='crowd':
                        while home[who][0]!=city or who==user:who=person()
                    txt=t0
                    if j and kind=='update':
                        txt+=pick(['. vừa có thêm người chứng kiến','. tôi gửi thêm ảnh sau','. bổ sung là tôi đang ở xa','. tôi báo thêm là bên kia đã đi rồi','. tôi vừa hỏi lại người đi cùng','. đã có người tới tiếp nhận','. xin sửa lại thời điểm là tối qua'])
                    elif j and rng.random()<{'retry':.25,'crowd':.75,'burst':.38}.get(kind,.34):
                        txt=decorate(s,loc)
                    for attempt in range(50):
                        k=key(txt)
                        if k and seen.get(k,part)==part:break
                        txt=decorate(s,loc)
                    else:raise RuntimeError((part,d,kind,s))
                    seen[k]=part
                    spread=.055 if rng.random()<.12 else .00075
                    gps=(None,None) if hide or rng.random()<.047 else (round(lon+rng.uniform(-spread,spread),6),round(lat+rng.uniform(-spread,spread),6))
                    obs=dict(zip(KEYS,[txt,*gps,t,who]))
                    note=dict(domain=d,event=event,family=uid(base),order=j+1,case=kind,critical=int(u=='CRITICAL' and not flag),target=flag,split=SPLITS[part])
                    batch.append((obs,note))
            pos=q1//20;neg=q0//20
            left=round(pos*(.25 if d==7 else .43))
            while left:
                k=min(left,rng.randint(2,7))
                emit('burst',k+2,[0,0]+[1]*k)
                pos-=k;neg-=2;left-=k
            while neg:
                kind=rng.choices(['report','retry','crowd','update','brief','quoted'],weights=[40,8,6,6,14,15])[0]
                n=min(neg,rng.randint(2,6)) if kind in ('retry','crowd','update') else 1
                if n==1 and kind in ('retry','crowd','update'):kind='report'
                emit(kind,n,[0]*n)
                neg-=n
            while pos:
                kind=rng.choices(['ad','disguise','noise'],weights=[60,30,10 if d==7 else 0])[0]
                n=min(pos,rng.randint(2,6)) if rng.random()<.22 else 1
                emit(kind,n,[1]*n);pos-=n
        assert len(batch)==5000
        batch.sort(key=lambda z:z[0]['timestamp'])
        for r,m in batch:rows.append(r);meta.append(m)
    return rows,meta
def checksum(items):
    h=hashlib.sha256()
    for r in items:h.update((json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n').encode())
    return h.hexdigest()
def audit(rows,meta):
    assert len(rows)==len(meta)==100000
    assert all(list(r)==KEYS and r['text'] and r['userid'] and ((r['latitude'] is None)==(r['longtitude'] is None)) for r in rows)
    assert all(a['timestamp']<=b['timestamp'] for a,b in zip(rows,rows[1:]))
    for k in [25000,40000,55000,70000,80000,90000]:assert rows[k-1]['timestamp']<rows[k]['timestamp']
    for field in ['event','family']:
        assert len(set(m[field] for m in meta))==len(set((m[field],m['split']) for m in meta))
    assert len({key(r['text']) for r in rows})==len({(key(r['text']),m['split']) for r,m in zip(rows,meta)})
    for i,m in enumerate(meta):
        assert m['split']==SPLITS[max(0,(i-60000)//10000)]
        if m['case']=='burst':assert m['target']==int(m['order']>=3)
        else:assert m['target']==int(m['case'] in ['ad','disguise','noise'])
    result={}
    for name in SPLITS+['all']:
        indices=[i for i,m in enumerate(meta) if name=='all' or m['split']==name]
        counts=Counter((meta[i]['domain'],meta[i]['target']) for i in indices)
        assert all(counts[d+1,j]==q[j]*len(indices)//100000 for d,q in enumerate(QUOTA) for j in (0,1))
        result[name]=dict(n=len(indices),spam=sum(meta[i]['target'] for i in indices),unique=len({rows[i]['text'] for i in indices}),users=len({rows[i]['userid'] for i in indices}),events=len({meta[i]['event'] for i in indices}),families=len({meta[i]['family'] for i in indices}),missing=sum(rows[i]['latitude'] is None for i in indices),cases=dict(Counter(meta[i]['case'] for i in indices)),critical=sum(meta[i]['critical'] for i in indices))
    return dict(inputs=checksum(rows),audit=checksum(meta),stats=result)
