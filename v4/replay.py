"""Read-only CPU sanity check on five synthetic examples. No training."""
import os,json,sys,csv,zipfile,hashlib
from pathlib import Path
import torch
from safetensors.torch import load
from tokenizers import Tokenizer
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pretrained'))
from probe import load as base
folder=root/'artifacts/pretrained/sms'
o=root/'artifacts/v4'
with zipfile.ZipFile(next((root/'artifacts/v3/run').glob('AntiSpam_V3*.zip'))) as z:
    m=json.loads(z.read('manifest.json'))
    raw=z.read('binary.safetensors')
    assert hashlib.sha256(raw).hexdigest()==m['hashes']['binary.safetensors']
with (folder/'model.safetensors').open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==m['models']['sms'][2]
assert hashlib.sha256((folder/'tokenizer.json').read_bytes()).hexdigest()=='b7c3dd928f1e48cb67c2af5f9f7754e20704ed2ea20e7cb0b30ada3a4140532b'
tk=Tokenizer.from_file(str(folder/'tokenizer.json'))
tk.enable_truncation(max_length=128)
_,model=base('sms')
w=load(raw)
assert set(w)=={k for k in model.state_dict() if k.startswith(('roberta.encoder.layer.11.','classifier.'))}
assert sum(p.numel() for p in model.parameters())==278045186 and sum(p.numel() for p in w.values())==7680002
model.load_state_dict(w,strict=False)
model.eval()
res={}
with torch.inference_mode(),(o/'inputs.csv').open(newline='',encoding='utf8') as f:
    for i,r in enumerate(csv.DictReader(f),1):
        if i not in (90058,90180,90471,90840,90842):continue
        ids=tk.encode(r['text'].replace('_',' ')).ids
        inputs=torch.tensor([ids])
        logits=model(input_ids=inputs,attention_mask=torch.ones_like(inputs)).logits[0]
        res[i]=dict(ids=ids,logits=logits.tolist(),margin=float(logits[1]-logits[0]),prob=float(logits.softmax(0)[1]))
        print(i,len(ids),res[i]['logits'],res[i]['margin'],flush=True)
(o/'cpu.json').write_text(json.dumps(res,indent=2))