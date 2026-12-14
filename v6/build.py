from prepare import *
import base64,zlib,textwrap
def read(name):return (root/name).read_text()
def local(name):return read('v6/'+name+'.py')
def packed(raw):
    txt=base64.b64encode(zlib.compress(raw.encode(),9)).decode()
    return 'zlib.decompress(base64.b64decode(\n'+'\n'.join(repr(v) for v in textwrap.wrap(txt,112))+'\n)).decode()'
cells=[]
def add(what,body,**kw):
    if what=='code':compile(body,'v6','exec')
    cells.append(dict(cell_type=what,metadata=dict(id='v6step%03d'%len(cells),**kw),source=(body.strip()+'\n').splitlines(True),
            **(dict(execution_count=None,outputs=[]) if what=='code' else {})))
def md(t):add('markdown',t)
def code(t,**kw):add('code',t,**kw)
md("""# V6 · 100.000 tin mô phỏng · 6 thử nghiệm theo thời gian
Dùng T4. Chọn tệp V5_binary.safetensors khi được hỏi để đối chiếu đúng mô hình V5. Không cần gắn Drive. Dữ liệu tái tạo từ bộ sinh và kiểm tra SHA-256. Chỉ dùng năm trường quan sát và đích spam tách riêng. Các cột kịch bản chỉ dùng để kiểm toán.
""")
refs=json.loads(read('artifacts/v3/run/manifest.json'))['models']
info=json.loads(read('artifacts/v6/dataset.json'))
code(read('colab/runtime.py').replace('AntiSpam_T4_','AntiSpam_V6_T4_')+f"\nREFS={refs!r}\nEXPECTED={info['inputs']!r}\nAUDIT={info['audit']!r}\nTOKEN_SHA='b7c3dd928f1e48cb67c2af5f9f7754e20704ed2ea20e7cb0b30ada3a4140532b'\n")
code("""print('Chọn V5_binary.safetensors',flush=True)
payload=files.upload()
assert len(payload)==1
prior_bytes=next(iter(payload.values()))
assert hashlib.sha256(prior_bytes).hexdigest()=='f35e9768f1b43f7af959ac3b73c6ab2fbcafb34ba5678709cb7df01a7991d905'
del payload
print('BASELINE OK',flush=True)""")
code('DATA=json.loads('+packed(json.dumps(source(),ensure_ascii=False))+')\nLEGACY='+packed(read('artifacts/v5/personal.txt')),cellView='form')
md("""## 1 · Tách dữ liệu theo thời gian và theo họ câu
70k học, 10k hiệu chỉnh, 10k chọn ngưỡng, 10k kiểm thử. Lượt đầu của chuỗi phát tán dạng báo cáo chưa được coi là spam. Kiểm tra không trùng họ mẫu, sự việc và câu sau chuẩn hóa.""")
code(local('generate'),cellView='form')
code(read('v5/features.py')+'\n'+local('extra'),cellView='form')
code("""rows,meta=generate(DATA)
info=audit(rows,meta)
assert info['inputs']==EXPECTED and info['audit']==AUDIT
(OUT/'dataset.json').write_text(json.dumps(info,indent=2))
y=np.array([r['target'] for r in meta],dtype=np.int64)
del meta
assert all(list(r)==KEYS for r in rows)
print('DATA OK',info['stats']['all'],flush=True)
X=np.column_stack([np.zeros(len(rows),dtype=np.float32),np.asarray(list(stream(rows)),dtype=np.float32)])
assert X.shape==(100000,33) and np.isfinite(X).all()
print('FEATURES OK',X.shape,flush=True)""")
md("""## 2 · XLM-R trên T4
Cố định 11 khối, tính một lần cho mỗi chuỗi. Dùng hai epoch ở bốn mốc 25k, 40k, 55k, 70k cho từng kiến trúc.""")
m=read('antispam/model.py')
ev=read('antispam/evaluation.py')
code(ev.split('def metrics')[0]+'\n'+m[m.index('def fit_tree'):m.index('def feature_row')]+'\n'+read('colab/encoder.py').split('@torch.no_grad()')[0]+'\n'+local('learn'),cellView='form')
code(read('v3/encode.py'))
md("""## V6.0 và V6.1 · Đối chứng V5
Giữ nguyên XLM-R và cây V5. Hiệu chỉnh lại trên tập V6. So ngưỡng chung và ngưỡng phân theo lịch sử 24 giờ. Giới hạn FPR trên validation là 0,5% cho mỗi nhóm. Không dùng test để thay ngưỡng.""")
code(local('run'))
steps=local('stages').split('# 6.')[1:]
for s,title in zip(steps,['Huấn luyện lại trên dữ liệu mới, giữ cấu trúc V5','Đầu 768 → 128 → 32 → 2, đối chiếu có và không có vector','Bổ sung tương đồng ngữ nghĩa và lịch sử 7/30 ngày','Ghép ba chuyên gia bằng logistic riêng theo tình trạng lịch sử'],strict=True):
    md('## V6.'+s[0]+' · '+title)
    code(s[1:].strip())
md('## Kiểm thử và xuất kết quả\nChỉ tính báo cáo sau khi cố định mọi ngưỡng. Lưu trọng số thay đổi, cây, cấu hình và các điểm để kiểm tra độc lập.')
code(local('export'))
nb=dict(nbformat=4,nbformat_minor=0,cells=cells,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3'),accelerator='GPU',colab=dict(gpuType='T4',provenance=[])))
dest=root/'AntiSpam_V6_SixStages_T4.ipynb'
dest.write_text(json.dumps(nb,ensure_ascii=False,indent=1))
print(dest,dest.stat().st_size,len(cells))