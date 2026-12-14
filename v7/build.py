from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
import base64, zlib, textwrap, sys
sys.path.insert(0,str(root/'v6'))
from prepare import source
notebook={'nbformat': 4, 'nbformat_minor': 0, 'cells': [], 'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'accelerator': 'GPU', 'colab': {'gpuType': 'T4', 'provenance': []}}}
def packed(raw):
    txt=base64.b64encode(zlib.compress(raw.encode(),9)).decode()
    return 'zlib.decompress(base64.b64decode(\n'+'\n'.join(repr(v) for v in textwrap.wrap(txt,112))+'\n)).decode()'
def local(n):return (root/'v7'/(n+'.py')).read_text()

cells=[]
def add(what,body,**kw):
    if what=='code':compile(body,'v7','exec')
    cells.append(dict(cell_type=what,metadata=dict(id='v7step%03d'%len(cells),**kw),source=(body.strip()+'\n').splitlines(True),
            **(dict(execution_count=None,outputs=[]) if what=='code' else {})))
def md(t):add('markdown',t)
def code(t,**kw):add('code',t,**kw)

md("""# V7 · Liệu huấn luyện lâu hơn có giúp phát hiện thêm tin rác?
Đối chứng V6.2 tại epoch 2. Theo dõi từ epoch 1 đến 10 trong từng cửa sổ. Chạy tuần tự trên T4, không cần gắn Drive. Giữ nguyên năm trường đầu vào, dữ liệu mô phỏng và lịch sử. Nhãn duy nhất dùng học là spam.""")
code(local('runtime'))
code('DATA=json.loads('+packed(json.dumps(source(),ensure_ascii=False))+')',cellView='form')
md("""## 1 · Tách dữ liệu theo thời gian và theo họ câu
70k học, 10k hiệu chỉnh, 10k chọn ngưỡng, 10k kiểm thử. Lượt đầu của chuỗi phát tán dạng báo cáo chưa được coi là spam. Kiểm tra không trùng họ mẫu, sự việc và câu sau chuẩn hóa.""")
code((root/'v6/generate.py').read_text(),cellView='form')
code(local('features')+'\n'+local('feature_helpers'),cellView='form')
code(local('materialize'),cellView='form')
md('## 2 · Giữ cố định embedding và 11 khối đầu của XLM-R')
ev=(root/'antispam/evaluation.py').read_text().split('def metrics')[0]
code(ev+local('blocks')+'\n\n'+local('learn'),cellView='form')
code(local('encode'))
md("""## 3 · Fine-tune khối cuối và đầu phân loại
Mỗi cửa sổ khởi tạo lại từ cùng checkpoint. Lưu điểm trên lát thời gian tiếp theo sau từng epoch. Không reset AdamW giữa các epoch. Không dùng kết quả kiểm thử để dừng sớm.""")
code("""started=time.monotonic()
for lo,hi in [(a,b),(b,c),(c,d),(d,N)]:
    tune(lo,hi)
assert np.isfinite(margins).all()
(OUT/'train.json').write_text(json.dumps(logs,indent=2))
np.savez_compressed(OUT/'margins.npz',epochs=EPOCHS,margins=margins[a:],context=X[d:])
print('FIT COMPLETE',time.monotonic()-started,flush=True)""")
md("""## 4 · Học lại LightGBM theo từng epoch, hiệu chỉnh và chọn mô hình
45k điểm ngoài mẫu cho cây. Dùng 10k để khớp sigmoid, 10k tiếp theo để chọn ngưỡng riêng cho nhóm có và không có lịch sử 24 giờ, FPR giới hạn 0,5% mỗi nhóm. Chọn chính theo AP validation và phụ theo số spam bắt đúng, ưu tiên ít báo nhầm rồi epoch sớm nếu hòa.""")
code(local('run'))
md("""## 5 · Báo cáo kiểm thử và tải kết quả
Giữ trọng số hai lựa chọn nếu khác nhau, toàn bộ cây, điểm dự báo và cấu hình. AP của mạng dùng chênh lệch logit, AP hệ thống dùng điểm đã hiệu chỉnh.""")
code(local('export'))
dest=root/'AntiSpam_V7_Epochs_T4.ipynb'
notebook['cells']=cells
dest.write_text(json.dumps(notebook,ensure_ascii=False,indent=1))
print(dest,dest.stat().st_size,len(cells))