a,b,c,d,e,f=25000,40000,55000,70000,80000,90000
N=len(rows)
targets=torch.tensor(y,dtype=torch.long,device="cuda")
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

def new_weights(small):
    w={k:torch.nn.Parameter(v.clone()) for k,v in initial.items() if not small or k.startswith("roberta.")}
    if small:
        torch.manual_seed(661)
        for key,inp,dim in [('down',768,128),('bottle',128,32),('score',32,2)]:
            w[key+'.weight']=torch.nn.Parameter(torch.randn(dim,inp,device='cuda')*.02)
            w[key+'.bias']=torch.nn.Parameter(torch.zeros(dim,device='cuda'))
        w['ln.weight']=torch.nn.Parameter(torch.ones(128,device='cuda'))
        w['ln.bias']=torch.nn.Parameter(torch.zeros(128,device='cuda'))
    return w

def predict(w,x,mask,train,small):
    with torch.autocast('cuda',dtype=torch.float16):
        if small:
            cls=block(x,mask,'roberta.encoder.layer.11.',w,train)[:,0]
            h=F.gelu(linear(F.dropout(cls,.2,train),'down',w))
            h=F.layer_norm(h,(128,),w['ln.weight'],w['ln.bias'],eps=1e-5)
            z=F.gelu(linear(h,'bottle',w))
            logits=linear(F.dropout(z,.1,train),'score',w)
        else:
            logits,z=final_layer(x,mask,"roberta.",w,train)
    return logits.float(),z.float()
@torch.no_grad()
def infer(w,lo,hi,small):
    vec=np.zeros((hi-lo,33 if small else 1),np.float32)
    for ii,x,mask in batches(lo,hi,False,0):
        logits,z=predict(w,x,mask,False,small)
        ix=ii.cpu().numpy()-lo
        vec[ix,0]=(logits[:,1]-logits[:,0]).cpu().numpy()
        if small:vec[ix,1:]=z.cpu().numpy()
    assert np.isfinite(vec).all()
    return vec
def tune(lo,small):
    name='bottleneck' if small else 'binary'
    torch.manual_seed(913+lo)
    w=new_weights(small)
    torch.manual_seed(913+lo)
    optimizer=torch.optim.AdamW([dict(params=[v for k,v in w.items() if k.startswith('roberta.')],lr=3e-5),
            dict(params=[v for k,v in w.items() if not k.startswith('roberta.')],lr=1e-4)],weight_decay=.01)
    scaler=torch.amp.GradScaler('cuda',init_scale=1024)
    losses=[]
    for epoch in range(2):
        total=torch.zeros((),device='cuda')
        for ii,x,mask in batches(0,lo,True,913+epoch+lo):
            optimizer.zero_grad(set_to_none=True)
            logits,_=predict(w,x,mask,True,small)
            loss=F.cross_entropy(logits,targets[ii])
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(list(w.values()),1.)
            scaler.step(optimizer)
            scaler.update()
            total+=loss.detach()*len(ii)
        losses.append(float(total)/lo)
        print('TRAIN',name,lo,epoch+1,round(losses[-1],5),flush=True)
    change=max(float((v-initial[k]).abs().max()) for k,v in w.items() if k.startswith("roberta."))
    assert change>0 and np.isfinite(losses).all()
    logs.append(dict(name=name,fit_n=lo,losses=losses,layer_change=change,
            steps=int(optimizer.state[next(iter(w.values()))]["step"])))
    if lo==d:
        save_file({k:v.detach().contiguous().cpu() for k,v in w.items()},str(OUT/(name+'.safetensors')),
                metadata={"base":REFS['sms'][1]})
    return w
def trained(small):
    scores=np.zeros((N,33 if small else 1),np.float32)
    for lo,hi in [(a,b),(b,c),(c,d),(d,N)]:
        w=tune(lo,small)
        part=infer(w,lo,hi,small)
        if small:
            # Fix the axes of different folds using 2048 training-only anchor texts.
            anchors=infer(w,0,2048,True)[:,1:].astype(float)
            center=anchors.mean(0)
            if lo==a:ref=anchors-center
            U,_,V=np.linalg.svd((anchors-center).T@ref,full_matrices=False)
            rot=U@V
            part[:,1:]=(part[:,1:]-center)@rot
            if lo==d:np.savez(OUT/'alignment.npz',center=center,rotation=rot)
        scores[lo:hi]=part
        del w
    (OUT/'train.json').write_text(json.dumps(logs,indent=2))
    return scores
@torch.no_grad()
def frozen_embeddings():
    emb=torch.empty((N,768),dtype=torch.float32,device='cuda')
    for ii,x,mask in batches(0,N,False,0):
        weights=mask[:,0,0,:,None]
        emb[ii]=(x.float()*weights).sum(1)/lengths[ii,None]
    avg=emb[:a].mean(0)
    np.save(OUT/'sim_mean.npy',avg.cpu().numpy())
    return F.normalize(emb-avg,dim=1).cpu().numpy()
