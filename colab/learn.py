stages, histories = {}, {}
def margin(z):
    return (z[:,1]-z[:,0]).detach().cpu().numpy()

def run_branch(key):
    start=time.time()
    x,mask,p,base=encode(key)
    gpu_y=torch.as_tensor(y,dtype=torch.long,device="cuda")
    with torch.no_grad():
        raw,cls=final_layer(x,mask,p,base)
        original=margin(raw)[take]
        emb=F.normalize(cls,dim=1).cpu().numpy()[take]
    assert emb.shape==(2400,768)
    expected=np.array(data["ref_logits"][key])
    err=float(abs(original[:len(expected)]-expected).max())
    print("Đối chiếu đầu ra",key,"max delta",err,flush=True)
    assert err < .01
    stack_embed=np.zeros(len(rows))
    tuned=np.zeros(len(rows))
    logs=[]
    for cutoff,right in splits:
        torch.manual_seed(SEED+cutoff)
        head=LogisticRegression(C=10,max_iter=600).fit(emb[:cutoff],y[:cutoff])
        stack_embed[cutoff:right]=head.decision_function(emb[cutoff:right])
        w={k:torch.nn.Parameter(v.clone()) for k,v in base.items()}
        opt=torch.optim.AdamW([{'params':[v for k,v in w.items() if not k.startswith("classifier.")],"lr":3e-5},
                               {'params':[v for k,v in w.items() if k.startswith("classifier.")],"lr":1e-4}],
                              weight_decay=.01)
        index=torch.tensor(take[:cutoff],device="cuda")
        losses=[]
        for epoch in range(2):
            total=0.
            for batch in torch.randperm(cutoff,device="cuda").split(32):
                opt.zero_grad(set_to_none=True)
                idx=index[batch]
                logits,_=final_layer(x[idx],mask[idx],p,w,True)
                loss=F.cross_entropy(logits,gpu_y[batch])
                loss.backward()
                torch.nn.utils.clip_grad_norm_(list(w.values()),1.,error_if_nonfinite=True)
                opt.step()
                total+=loss.item()*len(batch)
            losses.append(total/cutoff)
        with torch.no_grad():
            z,_=final_layer(x,mask,p,w)
            tuned[cutoff:right]=margin(z)[take[cutoff:right]]
            delta=max(float((v-base[k]).abs().max()) for k,v in w.items() if "encoder.layer" in k)
            assert delta>0 and np.isfinite(losses).all()
        logs.append(dict(train_n=cutoff,loss=losses,layer_delta=delta,steps=int(opt.state[next(iter(w.values()))]["step"])))
        print(key,cutoff,"loss",np.round(losses,4),"max_update",round(delta,6),flush=True)
        if cutoff==d:
            joblib.dump(head,OUT/(key+"_embedding_lr.joblib"))
            save_file({k:v.detach().contiguous().cpu() for k,v in w.items()},
                      str(OUT/(key+"_layer12_head.safetensors")),metadata={"base":REFS[key][1]})
    np.savez(OUT/(key+"_scores.npz"),raw=original,embedding=stack_embed,tuned=tuned)
    histories[key]=dict(folds=logs,raw_max_error=err,seconds=time.time()-start)
    stages[key]=[original,stack_embed,tuned]
    print("TRAINED",key,round(time.time()-start,2),"s",flush=True)
