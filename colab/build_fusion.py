"""Package the synthetic benchmark, reference margins and the new challenge. No model fitting."""
import ast, base64, csv, hashlib, io, json, random, sys, textwrap, zipfile, zlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
R=P.parent
sys.path.insert(0,str(R/"pretrained"))
from probe import XLMRobertaTokenizerFast,sms_text
from fetch import BASE
nb=json.loads((R/"AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb").read_text())
old=nb["cells"]
cells=[]
def add(kind,body,**meta):
    body=body.strip()+"\n"
    if kind=="code": ast.parse(body)
    cells.append(dict(cell_type=kind,source=body.splitlines(True),
        metadata=dict(id="fusioncell%03d"%len(cells),**meta),
        **({"outputs":[],"execution_count":None} if kind=="code" else {})))
def md(s): add("markdown",s)
def code(s,**kw): add("code",s,**kw)
def src(i):return "".join(old[i]["source"])
def part(k):return (P/(k+".py")).read_text()
payload=ast.literal_eval(ast.parse(src(3)).body[1].value)
data=json.loads(zlib.decompress(base64.b64decode(payload)))
assert data['data_sha']=='e8390b710cf3250e1ae1948ed7b7f865caa3ad836c38b6d3fd683cfcfc1b9117'
data["tokens"].pop("pho")
arc=R/"artifacts/colab-t4/AntiSpam_T4_20261212_193611.zip"
assert hashlib.sha256(arc.read_bytes()).hexdigest()=="9987cfdc871040e27af60c5d0ac6c2d1f8d3e4136918ef9554b537421b8b012a"
with zipfile.ZipFile(arc) as z:
    data['prior']=np.load(io.BytesIO(z.read('sms_scores.npz')),allow_pickle=False)['tuned'].tolist()
    prev=list(csv.DictReader(io.StringIO(z.read('test_scores.csv').decode())))
    data['prev']={k:[float(r[k]) for r in prev] for k in ['tuned_sms','tuned_sms_only']}
tok=XLMRobertaTokenizerFast.from_pretrained(str(BASE/"sms"),local_files_only=True)
challenge=[]
for line in (P/"challenge.txt").read_text().strip().splitlines():
    if line.startswith("["):
        lab,tag=line.strip("[]").split()
    else:
        challenge.append((line,int(lab),tag))
assert len(set(t for t,_,_ in challenge))==len(challenge)==80
assert not set(t for t,_,_ in challenge).intersection(r["text"] for r in data["rows"])
random.Random(927).shuffle(challenge)
data["challenge"]=challenge
data["extra_tok"]=[tok(sms_text(t),truncation=True,max_length=128)["input_ids"] for t,_,_ in challenge]
blob=base64.b64encode(zlib.compress(json.dumps(data,ensure_ascii=False).encode(),9)).decode()
md("""# XLM-R · Kiểm tra 17/27 → 1/27 và thử ghép muộn
Dữ liệu mô phỏng V2 đã xem trước. Thêm 80 câu mô phỏng mới để kiểm tra chéo, mỗi câu một người gửi mới. Không thay ngưỡng sau khi xem kết quả. Chạy tất cả trên T4. Không cần kết nối Drive.

Giữ nguyên bốn mốc học XLM-R và 24 đặc trưng gốc. Kiểm tra sai lệch so với bản lưu trước. So sánh loại bỏ TF-IDF, ràng buộc đơn điệu, ghép muộn và tách hàng đợi duyệt. Mọi cờ chỉ dùng để đánh giá, không loại tin.""")
code(src(1).replace("AntiSpam_T4_","XLMR_Fusion_T4_"))
code(src(3).split("PAYLOAD")[0]+"PAYLOAD=(\n"+"\n".join(repr(t) for t in textwrap.wrap(blob,115))+"\n)",cellView="form")
code(src(4),cellView="form")
code(src(5))
md("""## 1 · Lặp huấn luyện trên T4
Từng mốc bắt đầu từ mô hình gốc. Tinh chỉnh khối 12 và đầu phân loại trong hai epoch. Dùng lại điểm ngoài mẫu đã lưu khi phân tích trên V2 để cô lập ảnh hưởng từ tầng ghép. Nạp lại khối đã lưu để chấm 80 câu mới.""")
code(src(7).replace("def encode(key):","def encode(key,extra=False):").replace('seq=data["tokens"][key]','seq=data["extra_tok"] if extra else data["tokens"][key]').replace('len(seq)==len(texts)','len(seq)==(80 if extra else len(texts))'))
code(src(9))
code('run_branch("sms")')
code(part("fusion_inputs"))
md("""## 2 · Các phương án so sánh
Cố định mục tiêu FPR trên validation 1%. Mỗi nhánh độc lập hiệu chỉnh tại 1.681–1.920 và chọn ngưỡng tại 1.921–2.160. Ghép muộn dùng một nửa điểm XLM-R và một nửa điểm mô hình cơ sở hoặc lấy giá trị lớn hơn. Phương án hai luồng chia ngân sách 0,5% mỗi nhánh, ưu tiên rà soát khi hai nhánh bất đồng. Ghi riêng cả phần giao và hợp. Không dùng nhãn kiểm thử để chọn trọng số.""")
code(part("fusion_models"))
md("""## 3 · Đánh giá, giải thích và xuất
So sánh cùng số lượt duyệt, kiểm tra phân bố điểm, đo mức đóng góp TreeSHAP trên logit và thay riêng một cột. Những phép thay thế chỉ khảo sát độ nhạy mô hình. Tập kiểm tra mới không chứa bối cảnh gửi lặp.""")
code(part("fusion_audit"))
code(src(15).replace("models=REFS","models={'sms':REFS['sms']}"))
nb["cells"]=cells
out=R/"XLMR_Fusion_Audit_T4.ipynb"
out.write_text(json.dumps(nb,ensure_ascii=False,indent=1))
print(out,len(cells),out.stat().st_size)
