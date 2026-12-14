from pathlib import Path
import hashlib,json,re,zipfile
root=Path(__file__).resolve().parents[1]
out=root/'artifacts/v7/run'
def header(raw):
    length=int.from_bytes(raw[:8],'little')
    head=json.loads(raw[8:length+8])
    assert max(v['data_offsets'][1] for k,v in head.items() if k!='__metadata__')==len(raw)-length-8
    return head
with zipfile.ZipFile(next(out.glob('AntiSpam_V7_*.zip'))) as z:
    ref=header(z.read('E09.safetensors'))
hashes={}
for f in out.glob('E*.safetensors'):
    raw=f.read_bytes()
    assert header(raw)==ref
    hashes[f.name]=hashlib.sha256(raw).hexdigest()
assert 'E05.safetensors' in hashes
(out/'extras.json').write_text(json.dumps(hashes,indent=2))
print(hashes)
doc=(root/'KET-QUA-V7.md').read_text()
links=re.findall(r'\]\(([^)]+)\)',doc)
for url in links:
    if not url.startswith('https:'):assert (root/url).is_file(),url
print(len(links),'references, local files verified')
p=root/'README.md'
s=p.read_text()
if 'KET-QUA-V7.md' not in s:
    title,body=s.split('\n',1)
    p.write_text(title+'\n\n**[V7 · Thử nghiệm từ 1 đến 10 epoch trên Colab T4](KET-QUA-V7.md)** · [Biểu đồ tương tác](artifacts/v7/epochs.html) · [Bảng kết quả](artifacts/v7/run/comparison.csv) · [Notebook](AntiSpam_V7_Epochs_T4.ipynb)\n'+body)
