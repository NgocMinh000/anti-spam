import random, csv, glob, hashlib, datetime, collections
random.seed(20260301)
lines=[]
for f in sorted(glob.glob('/tmp/claude-0/s/076830226431/scratchpad/holdout/parts/p?.txt')):
    for l in open(f,encoding='utf-8'):
        l=l.rstrip('\n')
        if not l.strip(): continue
        code,text=l.split('@@',1)
        lines.append((code,text))
assert len(lines)==1000,len(lines)
VN=datetime.timezone(datetime.timedelta(hours=7))
day0=datetime.datetime(2026,3,1,tzinfo=VN)
def uid(): return ''.join(random.choice('0123456789abcdef') for _ in range(20))
hotspots=[(105.8012,21.0285),(105.8342,21.0245),(105.7840,21.0330),(105.8200,21.0050),(105.8430,20.9980),(105.7960,21.0720),(105.8100,20.9830),(105.8500,21.0400),(105.7650,21.0000),(105.8260,21.0140),(105.8700,21.0100),(105.8330,21.0380)]
class U: pass
def mkuser(spam=False):
    u=U(); u.id=uid(); h=random.choice(hotspots)
    u.home=(h[0]+random.gauss(0,0.008),h[1]+random.gauss(0,0.006))
    u.noloc=random.random()<(0.18 if not spam else 0.3)
    return u
valid_users=[mkuser() for _ in range(330)]
w=[1/(i+3)**0.9 for i in range(len(valid_users))]
spam_users=[mkuser(True) for _ in range(95)]
def coord(u):
    if u.noloc: return '',''
    lon=u.home[0]+random.gauss(0,0.0025); lat=u.home[1]+random.gauss(0,0.002)
    return round(min(max(lon,105.74),105.92),6), round(min(max(lat,20.95),21.10),6)
night={3,7,5,1}
def hour_for(cat,spamtype):
    if spamtype in ('ADV',): ws=[1,0,0,0,0,0,1,3,5,6,6,5,4,5,6,6,5,4,4,3,2,1,1,1]
    elif spamtype: ws=[2]*6+[2,3,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4][:18]
    elif cat in night: ws=[8,7,6,5,3,1,0.5,0.5,0.5,0.5,0.5,0.5,0.7,0.7,0.7,0.7,1,1.5,2,3,4,6,9,10]
    elif cat==4: ws=[0.5]*6+[1,2,3,4,4,3,3,4,4,4,4,4,4,4,3,3,2,1][:18]
    else: ws=[0.3,0.2,0.2,0.1,0.1,0.2,0.5,1.5,3,4,4,3,3,3,4,4,4,3,3,3,3,2,1,0.6]
    ws=(ws+[1]*24)[:24]
    return random.choices(range(24),ws)[0]
def pick_ts(cat,spamtype):
    d=random.choices(range(14),[1,1,1,1,1.2,1.5,1.3,1,1,1,1,1.2,1.7,1.5])[0]
    h=hour_for(cat,spamtype)
    base=day0+datetime.timedelta(days=d,hours=h,minutes=random.randrange(60),seconds=random.randrange(60))
    if h>=0 and cat in night and h<5 and random.random()<0.0: pass
    return int(base.timestamp())
rows=[]
flood={}
used_spam=collections.Counter()
for code,text in lines:
    if code.startswith('S:'):
        parts=code.split(':'); st=parts[1]
        if st=='FLOOD':
            g=parts[2]
            if g not in flood:
                u=mkuser(True); u.noloc=random.random()<0.2
                flood[g]=(u,pick_ts(None,'FLOOD'))
            u,t=flood[g]; t=t+random.randint(8,150); flood[g]=(u,t)
            lon,lat=coord(u); rows.append((text,t,lon,lat,u.id,1,'','',st)); continue
        if random.random()<0.25 and used_spam: u=random.choice([s for s in spam_users if used_spam[s.id]])
        else: u=random.choice(spam_users)
        used_spam[u.id]+=1
        lon,lat=coord(u)
        if st=='ADV' and random.random()<0.5: lon,lat='',''
        rows.append((text,pick_ts(None,st),lon,lat,u.id,1,'','',st)); continue
    cats=code.split('|'); main=cats[0]; extra='|'.join(cats[1:])
    u=random.choices(valid_users,w)[0]; lon,lat=coord(u)
    rows.append((text,pick_ts(int(main),''),lon,lat,u.id,0,int(main),extra,''))
rows.sort(key=lambda r:r[1])
with open('/tmp/claude-0/s/076830226431/scratchpad/holdout/sonnet_1000.csv','w',encoding='utf-8',newline='') as f:
    wr=csv.writer(f); wr.writerow(['text','timestamp','longitude','latitude','userid','is_spam','category','categories_extra','spam_type'])
    for r in rows: wr.writerow(r)
