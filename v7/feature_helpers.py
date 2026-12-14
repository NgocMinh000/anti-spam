from collections import deque,defaultdict
from itertools import groupby
EXTRA=['count_7d','count_30d','active_days','ratio_recent','gap_mean','gap_sd','unique_30d','same_300m','cos_last','cos_max','cos_avg','cos_90','char_sim','delta_len','added_ratio','cos_local','cos_local_other']
def additional(rows,emb):
    hist=defaultdict(deque)
    grid=defaultdict(deque)
    points=[point(r['longtitude'],r['latitude']) for r in rows]
    times=[r['timestamp'] for r in rows]
    texts=[r['text'] for r in rows]
    people=[r['userid'] for r in rows]
    Z=np.zeros((len(rows),len(EXTRA)),np.float32)
    def grams(s):return {s[k:k+3] for k in range(max(1,len(s)-2))}
    for ts,group in groupby(range(len(rows)),key=times.__getitem__):
        ids=list(group)
        for i in ids:
            u=people[i];p=points[i]
            history=hist[u]
            while history and times[history[0]]<ts-2592000:history.popleft()
            old=list(history)
            loc=[]
            if p is not None:
                x,y0,z=cell(p)
                for dx,dy,dz in OFF:
                    bucket=grid.get((x+dx,y0+dy,z+dz))
                    if not bucket:continue
                    while bucket and times[bucket[0]]<ts-3600:bucket.popleft()
                    loc.extend(j for j in bucket if close(p,points[j]))
            loc=sorted(loc,reverse=True)[:24]
            sims=[float(emb[i]@emb[j]) for j in loc]
            near=max(sims,default=-2)
            other=max([v for v,j in zip(sims,loc) if people[j]!=u],default=-2)
            if old:
                recent=old[-24:]
                cos=emb[recent]@emb[i]
                gaps=[times[l]-times[k] for k,l in zip(old,old[1:])]
                mean=sum(gaps)/len(gaps) if gaps else -1
                sd=(sum((v-mean)**2 for v in gaps)/len(gaps))**.5 if gaps else -1
                prev=texts[old[-1]]
                a0,b0=grams(texts[i]),grams(prev)
                Z[i]=[sum(times[j]>=ts-604800 for j in old),len(old),len({(times[j]+25200)//86400 for j in old}),
                  sum(times[j]>=ts-86400 for j in old)/len(old),mean,sd,len({texts[j] for j in old}),
                  sum(points[j] is not None and close(p,points[j]) for j in old) if p is not None else -1,
                  cos[-1],cos.max(),cos.mean(),(cos>=.9).mean(),len(a0&b0)/len(a0|b0),len(texts[i])-len(prev),
                  len(a0-b0)/len(a0),near,other]
            else:Z[i]=[0,0,0,0,-1,-1,0,-1,-2,-2,-2,0,-1,0,-1,near,other]
        for i in ids:
            hist[people[i]].append(i)
            if points[i] is not None:grid[cell(points[i])].append(i)
    return Z
