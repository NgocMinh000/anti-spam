"""V3 simulation. No real reports, identity data or location history."""
import csv, hashlib, json, random, re, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

CONTENT=['REPORT','ADVERTISEMENT','SCAM','TEST','GIBBERISH','INSUFFICIENT_INFO','OTHER']
BEHAVIOR=['NORMAL','LEGITIMATE_RETRY','UPDATE','DUPLICATE','ABUSE','UNKNOWN']
URGENCY=['NORMAL','URGENT','CRITICAL','UNKNOWN']
SPLITS=['train','calibration','validation','test']
BAD=set(CONTENT[1:5])
FIELDS='text timestamp longitude latitude userid domain content behavior urgency label event_id family_id split'.split()
def unaccent(s):
    return ''.join(c for c in unicodedata.normalize("NFD",s.replace("đ","d")) if not unicodedata.combining(c))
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

def render(rng,c,t):
    pick=rng.choice
    loc=pick(['khu','tổ','ngõ','xóm','cụm','khu phố','ấp','phường','dãy nhà','tuyến đường'])+' '+str(rng.randint(1,90))
    prefix=pick(['','tôi xin báo','mình phản ánh','em nhờ kiểm tra','gửi bên tiếp nhận','bà con có ý kiến','cho tôi báo việc này','nhờ anh chị xem giúp','báo giúp hàng xóm','tui muốn báo','cháu xin trình báo','xin chuyển cơ quan phụ trách'])
    if c=='REPORT':
        if rng.random()<.54:
            t=pick([loc+', '+t,t+'. vị trí '+loc,'ở '+loc+' có việc này, '+t,t+' ('+loc+')'])
        if prefix and rng.random()<.48:
            t=prefix+pick([': ',', ',' - '])+t
        if rng.random()<.35:
            t+=pick(['. mong được phản hồi','. tôi có thể bổ sung hình ảnh nếu cần','. nhiều người trong khu cũng quan tâm','. nhờ kiểm tra thông tin này giúp tôi ạ','. tôi đang báo từ xa nên vị trí máy khác chỗ xảy ra việc','. tôi chưa liên hệ được ai tại địa phương, nhờ báo bộ phận có trách nhiệm tiếp nhận và phản hồi sớm','. xin giữ kín thông tin người gửi','. xin cho biết đã nhận tin chưa','. tôi gửi qua điện thoại của người nhà'])
    elif c in ('SCAM','ADVERTISEMENT'):
        if rng.random()<.48:
            t=pick(['tin mới','xin chào','thông báo','gửi bà con','thông tin','ưu đãi','cả nhà ơi','đặc biệt'])+pick([' - ',': ',', '])+t
        if rng.random()<.43:
            t+=pick(['. áp dụng cho '+loc,' ('+loc+')',' - '+loc,' !!!',' hôm nay',' - mã '+str(rng.randrange(100,900))])
    elif rng.random()<.5:
        t=pick(['xin hỏi, ','dạ ','','em gửi: ','cho mình hỏi, ','alo, ','anh chị ơi ','bên mình ơi '])+t
    if rng.random()<.32:t+=pick([' ạ','!!!','.','...',' !','  nha',' 🙏'])
    if rng.random()<.16:t=unaccent(t)
    if rng.random()<.14:
        for f,g in [('không','ko'),('người','ng'),('được','đc'),('tôi','tui'),('mình','m'),('anh chị','a/c')]:
            if rng.random()<.6:t=re.sub(r'\b'+f+r'\b',g,t)
    return tidy(t)

def generate(source):
    banks=families(source)
    rng=random.Random(37019)
    choose=rng.choice
    users=[hashlib.sha256(('sim_v3_'+str(i)).encode()).hexdigest()[:20] for i in range(30000)]
    used={}
    data=[]
    global_event=0
    for b in range(20):
        part=0 if b<14 else (b-14)//2+1
        bank=banks[part]
        batch=[]
        while len(batch)<5000:
            global_event+=1
            c=rng.choices(CONTENT,[66,7,5,5,4,6,7])[0]
            d=rng.choices(range(1,8),[18,14,17,10,10,16,15])[0] if c=='REPORT' else 7
            if c=='GIBBERISH':
                u='NORMAL'
                f='noise-'+str(part)
                t=choose([''.join(rng.choices('zxvjktwqapbnmse',k=rng.randint(4,25))),
                         str(rng.randrange(1000,999999999)),choose(['asdf','kk','!?','🙃','zxcv','qwer','...','0','kak','🥲'])*rng.randint(2,10)])
            else:
                u,t,f=choose(bank[d,c])
            # Hard negative: quoting an offer in a genuine complaint.
            quoted=c in ('ADVERTISEMENT','SCAM') and rng.random()<.16
            if quoted:
                t=choose(['tôi bị làm phiền bởi tin nhắn','đề nghị xác minh tờ rơi ghi','tôi nhận được nội dung sau và muốn trình báo','ai đó đã dán trước cửa nhà tôi câu','tôi phản ánh tin rác ghi'])+' “'+t+'”'
                c='REPORT'
                u='NORMAL'
                d=7
            mode=rng.choices(['single','retry','update','crowd','abuse','unclear'],
                 [67,10,7,7,6,3] if c=='REPORT' else [83,0,0,0,14,3])[0]
            n=min(5000-len(batch),{'single':1,'unclear':1,'retry':rng.randint(2,6),
                  'update':rng.randint(2,4),'crowd':rng.randint(2,7),'abuse':rng.randint(3,9)}[mode])
            if n==1 and mode not in ('single','unclear'):mode='single'
            uid=choose(users)
            pt=choose([(105.85,21.03),(108.20,16.06),(106.68,10.77),(106.68,20.84),
                       (109.19,12.24),(105.78,10.04),(108.44,11.94)])
            lon,lat=(v+rng.uniform(-.08,.08) for v in pt)
            # Five days per block, ensure strict boundaries between blocks.
            ts=1769900400+b*432000+rng.randint(1,427000)
            missing=rng.random()<.145
            def form():
                return tidy(t) if c=='GIBBERISH' else render(rng,c,t)
            text0=form()
            campaign=choose(['same','same','shared','remote'])
            for j in range(n):
                if j: ts+=rng.randint(0,choose([20,60,180,480]))
                behavior='NORMAL'
                who=uid
                text=text0
                if mode=='abuse':
                    behavior='ABUSE'
                    if campaign=='shared' and rng.random()<.67:who=choose(users)
                    if j and rng.random()<.20:text=form()
                elif mode=='unclear':behavior='UNKNOWN'
                elif j and mode=='crowd':
                    behavior='DUPLICATE'
                    who=choose(users)
                    if rng.random()<.7:text=form()
                elif j and mode=='retry':
                    behavior='LEGITIMATE_RETRY'
                    if rng.random()<.18:text=choose(['gửi lại, ','báo lại: ','nhờ kiểm tra lại, '])+text
                elif j and mode=='update':
                    behavior='UPDATE'
                    text+=choose(['. bổ sung: tôi có ảnh hiện trường','. tôi gửi thêm vị trí cho lần báo trước','. tôi vừa có thêm thông tin từ người bên cạnh','. xin bổ sung là còn một người chứng kiến','. cập nhật: tôi có đoạn ghi hình'])
                # Disallow exact text crossing partitions, including synthetic noise.
                while text in used and used[text]!=part:
                    text=form() if c!='GIBBERISH' else ''.join(rng.choices('zvxqkbnhmw239',k=13))
                used[text]=part
                hide=(missing or rng.random()<.04)
                noise=.055 if rng.random()<(.63 if mode=='abuse' and campaign=='remote' else .10) else .0008
                x,y=(None,None) if hide else (round(lon+rng.uniform(-noise,noise),6),round(lat+rng.uniform(-noise,noise),6))
                batch.append(dict(text=text,timestamp=ts,longitude=x,latitude=y,userid=who,
                    domain=d,content=c,behavior=behavior,urgency=u,label=int(c in BAD or behavior=='ABUSE'),
                    event_id=global_event,family_id=f,split=SPLITS[part]))
        data.extend(sorted(batch,key=lambda x:x["timestamp"]))
    return data

def checksum(records):
    h=hashlib.sha256()
    for r in records:
        h.update((json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n').encode())
    return h.hexdigest()

def validate(records):
    assert len(records)==100000
    for i in (25000,40000,55000,70000,80000,90000):
        assert records[i-1]["timestamp"]<records[i]["timestamp"]
    assert all(a['timestamp']<=b['timestamp'] for a,b in zip(records,records[1:]))
    for key in ['text','family_id','event_id']:
        assert len({r[key] for r in records})==len({(r[key],r['split']) for r in records}),key
    for i,r in enumerate(records):
        assert r["split"]==SPLITS[max(0,(i-60000)//10000)]
        assert bool(r['label'])==(r['content'] in BAD or r['behavior']=='ABUSE')
        assert r['behavior']!='LEGITIMATE_RETRY' or not r['label']
        assert (r['longitude'] is None)==(r['latitude'] is None)
        assert r['longitude'] is None or (abs(r['longitude'])<=180 and abs(r['latitude'])<=90)
    info={}
    for s in SPLITS+['all']:
        sub=[r for r in records if r['split']==s or s=='all']
        for k,known in [('domain',range(1,8)),('behavior',BEHAVIOR),('content',CONTENT),('urgency',URGENCY)]:
            assert {r[k] for r in sub}==set(known)
        info[s]=dict(n=len(sub),unique_text=len(set(r['text'] for r in sub)),
            families=len(set(r['family_id'] for r in sub)),events=len(set(r['event_id'] for r in sub)),
            users=len(set(r['userid'] for r in sub)),no_gps=sum(r['longitude'] is None for r in sub),
            retry_no_gps=sum(r['longitude'] is None and r['behavior']=='LEGITIMATE_RETRY' for r in sub),
            **{k:dict(Counter(r[k] for r in sub)) for k in ['label','domain','content','urgency','behavior']})
    return info

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    src='\n'.join((root/file).read_text(encoding='utf-8').strip() for file in ('bank_a.tsv','bank_b.tsv','bank_5.tsv','aux.tsv'))
    rows=generate(src)
    info=validate(rows)
    folder=root.parent/'artifacts'/'v3'
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'reports_v3.csv').open('w',encoding='utf-8',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    result=dict(synthetic=True,sha256=checksum(rows),summary=info)
    (folder/'dataset.json').write_text(json.dumps(result,indent=2))
    print(result["sha256"],info["all"])
