def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as src:
        for buf in iter(lambda:src.read(2**20),b""):
            h.update(buf)
    return h.hexdigest()

def weights(key):
    repo, rev, sha=REFS[key]
    file=Path("/content")/(key+"_"+rev+".safetensors")
    if not file.exists() or digest(file)!=sha:
        for retry in range(3):
            try:
                url=f"https://huggingface.co/{repo}/resolve/{rev}/model.safetensors"
                with requests.get(url,stream=True,timeout=(30,150),params={"download":"true","attempt":retry}) as response:
                    if response.status_code!=200:
                        raise RuntimeError("HTTP "+str(response.status_code))
                    with file.open("wb") as dest:
                        for chunk in response.iter_content(2**20):
                            dest.write(chunk)
                if digest(file)==sha:
                    break
            except requests.RequestException as exc:
                print("Download retry",type(exc).__name__)
            time.sleep(2)
    if not file.exists() or digest(file)!=sha:
        raise RuntimeError("Không tải được checkpoint đã ghim "+repo)
    print("SHA-256 OK",repo,flush=True)
    return {k:v.cuda().float() for k,v in load_file(file).items()}

def linear(x,p,w):
    return F.linear(x,w[p+".weight"],w[p+".bias"])

def norm(x,p,w):
    return F.layer_norm(x,(768,),w[p+".weight"],w[p+".bias"],eps=1e-5)

def block(x,mask,p,w,train=False):
    bs,n,h=x.shape
    def proj(name):
        return linear(x,p+"attention.self."+name,w).reshape(bs,n,12,64).transpose(1,2)
    att=F.scaled_dot_product_attention(proj("query"),proj("key"),proj("value"),
           attn_mask=mask,dropout_p=.1 if train else 0.)
    out=linear(att.transpose(1,2).reshape(bs,n,h),p+"attention.output.dense",w)
    x=norm(x+F.dropout(out,.1,train),p+"attention.output.LayerNorm",w)
    out=linear(F.gelu(linear(x,p+"intermediate.dense",w)),p+"output.dense",w)
    return norm(x+F.dropout(out,.1,train),p+"output.LayerNorm",w)

def final_layer(x,mask,p,w,train=False):
    cls=block(x,mask,p+"encoder.layer.11.",w,train)[:,0]
    z=F.dropout(cls,.1,train)
    if "classifier.dense.weight" in w:
        z=F.dropout(torch.tanh(linear(z,"classifier.dense",w)),.1,train)
        logits=linear(z,"classifier.out_proj",w)
    else:
        logits=linear(z,"classifier",w)
    return logits,cls

@torch.no_grad()
def encode(key):
    w=weights(key)
    prefix="encoder." if key=="pho" else "roberta."
    emb=prefix+"embeddings."
    seq=data["tokens"][key]
    assert len(seq)==len(texts) and all(s[0]==0 and s[-1]==2 for s in seq)
    ids=torch.nn.utils.rnn.pad_sequence([torch.tensor(s) for s in seq],batch_first=True,padding_value=1).cuda()
    mask=(ids!=1)[:,None,None,:]
    hidden=[]
    for i in range(0,len(seq),64):
        tok=ids[i:i+64]
        pos=(tok!=1).long().cumsum(1)*(tok!=1)+1
        x=w[emb+"word_embeddings.weight"][tok]+w[emb+"token_type_embeddings.weight"][0]
        x=norm(x+w[emb+"position_embeddings.weight"][pos],emb+"LayerNorm",w)
        for j in range(11):
            x=block(x,mask[i:i+64],prefix+f"encoder.layer.{j}.",w)
        hidden.append(x)
    selected={k:v for k,v in w.items() if k.startswith((prefix+"encoder.layer.11.","classifier."))}
    return torch.cat(hidden),mask,prefix,selected
