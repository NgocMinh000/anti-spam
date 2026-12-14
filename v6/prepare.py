from generate import *
import sys,zipfile
p=Path(__file__).resolve().parent
root=p.parent
out=root/'artifacts/v6'
old=root/'v3'
sys.path.insert(0,str(root))
from v3.generate import families
def source():
    bank='\n'.join((old/f).read_text().strip() for f in ['bank_a.tsv','bank_b.tsv','bank_5.tsv','aux.tsv'])
    mapping={uid(s):i for i,b in enumerate(families(bank)) for vals in b.values() for u,s,f in vals}
    return dict(bank=bank,parts=mapping,topics=(p/'topics.tsv').read_text().strip(),frames=(p/'frames.tsv').read_text().strip())
def table(path,items):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]))
        w.writeheader();w.writerows(items)
if __name__=='__main__':
    rows,meta=generate(source())
    info=audit(rows,meta)
    table(out/'inputs.csv',rows)
    table(out/'target.csv',[dict(spam=m['target']) for m in meta])
    table(out/'audit.csv',meta)
    (out/'dataset.json').write_text(json.dumps(info,indent=2))
    with zipfile.ZipFile(root/'artifacts/v3/run/AntiSpam_V3_T4_20261213_090939.zip') as z:
        b=z.read('binary.safetensors')
        assert hashlib.sha256(b).hexdigest()=='f35e9768f1b43f7af959ac3b73c6ab2fbcafb34ba5678709cb7df01a7991d905'
        (out/'V5_binary.safetensors').write_bytes(b)
    print(info['stats']['all'],info['stats']['test'])
    with zipfile.ZipFile(out/'V6_100k.zip','w',zipfile.ZIP_DEFLATED) as z:
        for file in ['inputs.csv','target.csv','audit.csv','dataset.json']:z.write(out/file,file)
