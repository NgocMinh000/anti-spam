"""Project the original corpus once. Only the binary target is used for supervision."""
import numpy as np,csv,hashlib,io,json,zipfile
from pathlib import Path
from features import KEYS,NAMES,matrix
root=Path(__file__).resolve().parents[1]
src=root/'artifacts/v3'
out=root/'artifacts/v5'
out.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build():
    archive=next((src/'run').glob('AntiSpam_V3_T4_20261213_090939.zip'))
    assert sha(archive)=='c91f64897ed0ddf41da513a408a02e180eb36826ee34a9411f2824ee35f62899'
    with zipfile.ZipFile(archive) as z:
        raw=z.read('scores.npz')
        assert hashlib.sha256(raw).hexdigest()==json.loads(z.read('manifest.json'))['hashes']['scores.npz']
        margin=np.load(io.BytesIO(raw))['old']
    with (src/'reports_v3.csv').open(newline='',encoding='utf8') as f,(out/'inputs.csv').open('w',newline='',encoding='utf8') as a,(out/'target.csv').open('w',newline='') as b,(out/'domains.csv').open('w',newline='') as c:
        wa,wb,wc=map(csv.writer,(a,b,c))
        wa.writerow(KEYS)
        wb.writerow(['spam'])
        wc.writerow(['domain'])
        h=hashlib.sha256()
        for r in csv.DictReader(f):
            wa.writerow([r['text'],r['longitude'],r['latitude'],r['timestamp'],r['userid']])
            wb.writerow([r['label']])
            wc.writerow([r['domain']])
            for k in ('label','timestamp','event_id','domain'):r[k]=int(r[k])
            for k in ('latitude','longitude'):r[k]=float(r[k]) if r[k] else None
            h.update((json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n').encode())
        assert h.hexdigest()=='8ac3e9ee86943df43354c77b3621ef07dee987d33bd713ef77597a47809c98e5'
    X=matrix(out/'inputs.csv')
    y=np.loadtxt(out/'target.csv',skiprows=1,dtype=np.uint8)
    assert X.shape==(100000,len(NAMES)-1) and margin.shape==(75000,) and y.shape==(100000,)
    assert np.all(np.isfinite(X)) and np.all(np.isfinite(margin))
    A=np.column_stack([margin.astype(np.float32),X[25000:]])
    assert np.array_equal(A[:,0],margin)
    ref=np.load(root/'artifacts/v4/batch.npz')
    assert np.array_equal(A[:,:23],ref['X'].T) and np.array_equal(y[25000:],ref['y'])
    np.savez_compressed(out/'batch.npz',X=np.ascontiguousarray(A.T),y=y[25000:])
    print(A.shape,sha(out/'inputs.csv'),sha(out/'batch.npz'),(out/'batch.npz').stat().st_size)
if __name__=='__main__':build()