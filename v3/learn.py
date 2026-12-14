a,b,c,d,e,f=25000,40000,55000,70000,80000,90000
N=len(rows)
y=np.array([r['label'] for r in rows])
def classes(k,names):
    return np.array([names.index(r[k]) for r in rows])
yc=classes('content',CONTENT)
yu=classes('urgency',URGENCY)
yb=classes('behavior',BEHAVIOR)
ybinary=(yb==BEHAVIOR.index('ABUSE')).astype(int)
targets=[torch.tensor(v,dtype=torch.long,device="cuda") for v in (y,yc,yu)]
old=np.zeros(N)
pc=np.zeros((N,len(CONTENT)))
pu=np.zeros((N,len(URGENCY)))
logs=[]
def batches(lo,hi,shuffle,seed):
    rng=np.random.default_rng(seed)
    order=np.arange(lo,hi)
    if shuffle:rng.shuffle(order)
    ls=lengths[lo:hi].cpu().numpy()
    chunks=[]
    for i in range(0,len(order),2048):
        sub=order[i:i+2048]
        sub=sub[np.argsort(ls[sub-lo])]
        chunks.extend(sub[j:j+128] for j in range(0,len(sub),128))
    if shuffle:rng.shuffle(chunks)
    for ids in chunks:
        ii=torch.tensor(ids,device='cuda')
        positions=torch.arange(int(ls[ids-lo].max()),device='cuda')[None,:]
        live=positions<lengths[ii,None]
        offsets=starts[ii,None]+positions*live
        yield ii,cache[offsets],live[:,None,None,:]

def new_weights(multi):
    w={k:torch.nn.Parameter(v.clone()) for k,v in initial.items()}
    if multi:
        for key,dim in [('classifier.out_proj',len(CONTENT)),('urgency',len(URGENCY))]:
            w[key+'.weight']=torch.nn.Parameter(torch.randn(dim,768,device='cuda')*.02)
            w[key+'.bias']=torch.nn.Parameter(torch.zeros(dim,device='cuda'))
    return w

def predict_heads(w,x,mask,train,multi):
    with torch.autocast('cuda',dtype=torch.float16):
        logits,cls=final_layer(x,mask,"roberta.",w,train)
        u=linear(F.dropout(cls,.1,train),'urgency',w).float() if multi else None
    return logits.float(),u

def tune(lo,hi,multi):
    name='separate' if multi else 'binary'
    torch.manual_seed(913+lo)
    w=new_weights(multi)
    optimizer=torch.optim.AdamW([dict(params=[v for k,v in w.items() if k.startswith('roberta.')],lr=3e-5),
            dict(params=[v for k,v in w.items() if not k.startswith('roberta.')],lr=1e-4)],weight_decay=.01)
    scaler=torch.amp.GradScaler('cuda',init_scale=1024)
    losses=[]
    for epoch in range(2):
        total=torch.zeros((),device='cuda')
        for ii,x,mask in batches(0,lo,True,913+epoch+lo):
            optimizer.zero_grad(set_to_none=True)
            logits,u=predict_heads(w,x,mask,True,multi)
            loss=F.cross_entropy(logits,targets[int(multi)][ii])
            if multi:loss=loss+.6*F.cross_entropy(u,targets[2][ii])
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(list(w.values()),1.)
            scaler.step(optimizer)
            scaler.update()
            total+=loss.detach()*len(ii)
        losses.append(float(total)/lo)
        print('TRAIN',name,lo,epoch+1,round(losses[-1],5),flush=True)
    with torch.no_grad():
        for ii,x,mask in batches(lo,hi,False,0):
            logits,u=predict_heads(w,x,mask,False,multi)
            ix=ii.cpu().numpy()
            if multi:
                pc[ix]=logits.softmax(-1).cpu().numpy()
                pu[ix]=u.softmax(-1).cpu().numpy()
            else: old[ix]=(logits[:,1]-logits[:,0]).cpu().numpy()
        change=max(float((v-initial[k]).abs().max()) for k,v in w.items() if k.startswith("roberta."))
        assert change>0 and np.isfinite(losses).all()
    logs.append(dict(name=name,fit_n=lo,until=hi,losses=losses,layer_change=change,
            steps=int(optimizer.state[next(iter(w.values()))]["step"])))
    if lo==d:
        save_file({k:v.detach().contiguous().cpu() for k,v in w.items()},str(OUT/(name+'.safetensors')),
                metadata={"base":REFS['sms'][1]})

for left,right in [(a,b),(b,c),(c,d),(d,N)]:
    for multi in [False,True]:
        tune(left,right,multi)
assert np.isfinite(old).all() and np.allclose(pc[a:].sum(1),1) and np.allclose(pu[a:].sum(1),1)
np.savez_compressed(OUT/'scores.npz',old=old[a:],pc=pc[a:],pu=pu[a:])
(OUT/'train.json').write_text(json.dumps(logs,indent=2))
print("TUNING COMPLETE",len(logs),"peak GB",torch.cuda.max_memory_allocated()/1e9,flush=True)
