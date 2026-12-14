
def fit_tree(X, y, names):
    dataset = lgb.Dataset(X, label=y, feature_name=list(names))
    return lgb.train(dict(objective="binary", learning_rate=0.05, num_leaves=15,
                          max_depth=5, min_data_in_leaf=15, num_threads=1,
                          deterministic=True, force_col_wise=True,
                          seed=42, verbosity=-1, device_type="cpu"),
                     dataset, num_boost_round=160)


def tree_scores(tree, X):
    return tree.predict(X, raw_score=True, num_threads=1)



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
