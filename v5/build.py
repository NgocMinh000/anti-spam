from prepare import *
import base64,textwrap
cells=[]
def add(src,kind='code',**kw):
    if kind=='code':compile(src,'v4','exec')
    cells.append(dict(cell_type=kind,metadata=dict(id='four%05d'%len(cells),**kw),source=(src.strip()+'\n').splitlines(True),
                **(dict(execution_count=None,outputs=[]) if kind=='code' else {})))
add("""# V5 · Năm trường đầu vào · Đánh giá spam nhị phân
Dữ liệu mô phỏng. Dùng lại chênh lệch logit XLM-R nhị phân từ Colab T4 V3. Mỗi hàng được tạo từ text, longtitude, latitude, timestamp, userid. Chỉ dùng thống kê tổng hợp từ mã người gửi. Không có ID, lĩnh vực hay nhãn phụ trong ma trận. Đích y chỉ dùng khi học và đánh giá. Ba cây mới chạy trên Colab CPU. Không cần gắn Drive hay tải mô hình. Mã tạo đặc trưng nằm ở ô sau.
""",'markdown')
add((root/'v5/features.py').read_text(),cellView='form')
add("import base64,hashlib,io,json\nchunks=[]")
b64=base64.b64encode((out/'batch.npz').read_bytes()).decode()
for j in range(0,len(b64),250000):
    add('# @title Dữ liệu nén · phần '+str(j//250000+1)+'\nchunks.append(\n'+'\n'.join(repr(t) for t in textwrap.wrap(b64[j:j+250000],160))+'\n)',cellView='form')
add(f"""expected='{sha(out/'batch.npz')}'
raw=base64.b64decode(''.join(chunks))
assert hashlib.sha256(raw).hexdigest()==expected
with np.load(io.BytesIO(raw)) as data:
    X=data['X'].T
    y=data['y']
names=NAMES
print('Verified',X.shape)""")
m=(root/'antispam/model.py').read_text()
ev=(root/'antispam/evaluation.py').read_text()
add(ev.split('def ')[0]+ev[ev.index('def '):ev.index('def metrics')]+ev[ev.index('def metrics'):].split('\n\ndef ')[0]+'\n'+m[m.index('def fit_tree'):m.index('def feature_row')])
add("""## So sánh
45.000 điểm ngoài mẫu học cây, 10.000 hiệu chỉnh, 10.000 chọn ngưỡng, 10.000 kiểm thử. stream giữ nguyên 21 cột V4. personal thêm 8 cột lịch sử cá nhân. history thêm 2 cột số người gửi khác nhau. Mỗi mô hình được hiệu chỉnh riêng.""",'markdown')
add((root/'v5/colab.py').read_text())
nb=dict(nbformat=4,nbformat_minor=0,cells=cells,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3'),colab=dict(provenance=[])))
dest=root/'AntiSpam_V5_UserHistory.ipynb'
dest.write_text(json.dumps(nb,ensure_ascii=False))
print(dest,dest.stat().st_size,len(cells))