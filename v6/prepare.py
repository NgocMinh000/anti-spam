from generate import *
import zipfile
p=Path(__file__).resolve().parent
root=p.parent
out=root/'artifacts/v6'
from families import families
def source():
    bank=(p/'bank.tsv').read_text().strip()
    mapping={uid(s):i for i,b in enumerate(families(bank)) for vals in b.values() for u,s,f in vals}
    return dict(bank=bank,parts=mapping,topics=(p/'topics.tsv').read_text().strip(),frames=(p/'frames.tsv').read_text().strip())
def table(path,items):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]))
        w.writeheader();w.writerows(items)
if __name__=='__main__':
    out.mkdir(parents=True, exist_ok=True)
    rows,meta=generate(source())
    info=audit(rows,meta)
    table(out/'inputs.csv',rows)
    table(out/'target.csv',[dict(spam=m['target']) for m in meta])
    table(out/'audit.csv',meta)
    (out/'dataset.json').write_text(json.dumps(info,indent=2))
    print(info['stats']['all'],info['stats']['test'])
    with zipfile.ZipFile(out/'V6_100k.zip','w',zipfile.ZIP_DEFLATED) as z:
        for file in ['inputs.csv','target.csv','audit.csv','dataset.json']:z.write(out/file,file)
