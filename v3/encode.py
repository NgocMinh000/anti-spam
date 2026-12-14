import tokenizers
from sklearn.metrics import classification_report,confusion_matrix,f1_score,average_precision_score
from threadpoolctl import threadpool_limits
torch.set_num_threads(2)
os.environ['TOKENIZERS_PARALLELISM']='false'
thread_limits=threadpool_limits(limits=2)
def tokenizer():
    repo,rev,_=REFS['sms']
    target=Path('/content/v3_tokenizer.json')
    for retry in range(3):
        try:
            res=requests.get(f"https://huggingface.co/{repo}/resolve/{rev}/tokenizer.json",
                  timeout=90,params={"download":"true","attempt":retry})
            res.raise_for_status()
            target.write_bytes(res.content)
            if digest(target)==TOKEN_SHA: break
        except requests.RequestException:
            time.sleep(2)
    assert digest(target)==TOKEN_SHA
    tk=tokenizers.Tokenizer.from_file(str(target))
    tk.enable_truncation(max_length=128)
    assert tk.encode("xin chào").ids==[0,21928,113480,2]
    return tk

@torch.no_grad()
def cached_hidden():
    tk=tokenizer()
    texts=list(dict.fromkeys(r['text'] for r in rows))
    inverse={t:i for i,t in enumerate(texts)}
    ids=[tk.encode(t.replace('_',' ')).ids for t in texts]
    lens=np.array([len(s) for s in ids])
    print('TOKENS',len(ids),lens.max(),sum(lens==128),int(lens.sum()),flush=True)
    w=weights('sms')
    prefix="roberta."
    emb=prefix+"embeddings."
    ids_order=np.argsort(lens)
    # Packed GPU cache. Each unique text has one frozen representation.
    starts=np.zeros(len(ids),dtype=np.int64)
    starts[ids_order]=np.cumsum(lens[ids_order])-lens[ids_order]
    cache=torch.empty((int(lens.sum()),768),dtype=torch.float16,device='cuda')
    for it,left in enumerate(range(0,len(ids),128)):
        inds=ids_order[left:left+128]
        tok=torch.nn.utils.rnn.pad_sequence([torch.tensor(ids[i]) for i in inds],batch_first=True,padding_value=1).cuda()
        live=tok!=1
        mask=live[:,None,None,:]
        pos=live.long().cumsum(1)*live+1
        x=w[emb+"word_embeddings.weight"][tok]+w[emb+"token_type_embeddings.weight"][0]
        x=norm(x+w[emb+"position_embeddings.weight"][pos],emb+"LayerNorm",w)
        with torch.autocast('cuda',dtype=torch.float16):
            for j in range(11): x=block(x,mask,prefix+f"encoder.layer.{j}.",w)
        first=int(starts[inds[0]])
        cache[first:first+int(lens[inds].sum())]=x[live].half()
        if it%100==0:print("ENCODE",left,len(ids),flush=True)
    assert torch.isfinite(cache[:1024]).all()
    subset={k:v for k,v in w.items() if k.startswith((prefix+"encoder.layer.11.","classifier."))}
    take=np.array([inverse[r['text']] for r in rows])
    return cache,torch.tensor(starts[take],device='cuda'),torch.tensor(lens[take],device='cuda'),subset

cache,starts,lengths,initial=cached_hidden()
gc.collect()
torch.cuda.empty_cache()
print('CACHE READY',round(torch.cuda.memory_allocated()/1e9,3),'GB',flush=True)
