"""Build the T4 notebook locally. Does not construct, train, or run a model."""
import ast
import base64
import csv
import hashlib
import json
import sys
import textwrap
import zlib
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"pretrained"))
from fetch import MODELS, BASE
from probe import PhobertTokenizer, XLMRobertaTokenizerFast, sms_text

DATA = ROOT/"artifacts/parallel-v2"
assert json.loads((DATA/"manifest.json").read_text())["kind"] == "synthetic_demo"
rows = list(csv.DictReader((DATA/"synthetic.csv").open(encoding="utf8")))
for row in rows:
    row.update(label=int(row["label"]),timestamp=int(row["timestamp"]))
    for k in ("longitude","latitude"):
        row[k] = float(row[k]) if row[k] else None
assert len(rows)==2400
h=hashlib.sha256()
for r in rows:
    h.update(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()+b"\n")
assert h.hexdigest()=="e8390b710cf3250e1ae1948ed7b7f865caa3ad836c38b6d3fd683cfcfc1b9117"
texts=list(dict.fromkeys(r["text"] for r in rows))
pack=dict(rows=rows,tags=json.loads((DATA/"tags.json").read_text()),tokens={},data_sha=h.hexdigest())
refs={}
scores=np.load(DATA/"frozen.npy",allow_pickle=False)
pack["ref_logits"]={"pho":scores[:32,0].tolist(),"sms":scores[:32,1].tolist()}
for key,cls in (("pho",PhobertTokenizer),("sms",XLMRobertaTokenizerFast)):
    tok=cls.from_pretrained(str(BASE/key),local_files_only=True)
    pack["tokens"][key]=[tok(sms_text(t) if key=='sms' else t,truncation=True,
                             max_length=128 if key=='sms' else 256)["input_ids"] for t in texts]
    with (BASE/key/"model.safetensors").open("rb") as file:
        refs[key]=[ *MODELS[key][:2],hashlib.file_digest(file,"sha256").hexdigest()]
blob=base64.b64encode(zlib.compress(json.dumps(pack,ensure_ascii=False).encode(),9)).decode()
cells=[]
def cell(kind,body,**meta):
    source=body.strip()+"\n"
    if kind=="code":
        ast.parse(source)
    cells.append(dict(cell_type=kind,metadata=dict(id="asT4cell%03d"%len(cells),**meta),
        source=source.splitlines(True),**(dict(outputs=[],execution_count=None) if kind=="code" else {})))
def md(s):cell("markdown",s)
def code(s,**kw):cell("code",s,**kw)
def src(name):
    return (ROOT/"antispam"/(name+".py")).read_text()
def funcs(module,*names):
    s=src(module)
    return "\n\n".join(ast.get_source_segment(s,node) for node in ast.parse(s).body
                         if isinstance(node,ast.FunctionDef) and node.name in names)
def part(name):
    return Path(__file__).with_name(name+".py").read_text()

md("""# Tin báo tiếng Việt · PhoBERT v2 và XLM-R
**Ba giai đoạn trên T4** · V2 mô phỏng · 2.400 bản tin · không chứa dữ liệu dân gửi.

1. Dùng nguyên điểm của hai bộ phân loại pretrained.
2. Cố định encoder, trích CLS 768 chiều rồi học hồi quy logistic mới.
3. Fine-tune trực tiếp khối attention + FFN cuối và đầu phân loại trên GPU. Giữ cố định 11 khối đầu.

Mỗi giai đoạn ghép đặc trưng với TF-IDF, lịch sử người gửi, vị trí, độ lặp, LightGBM và hiệu chỉnh xác suất. Chạy lần lượt cả hai mạng trong một session để giới hạn VRAM. Mỗi lần chạy tạo tệp ZIP mới. Không cần gắn Drive. Chạy tất cả từ đầu trên Colab T4.""")
code(part("runtime"))
md("""## 1 · Dữ liệu và đặc trưng theo thời gian
Dữ liệu và ID token được đóng gói từ tập mô phỏng V2, đã kiểm tra hàm băm. Mỗi câu được mã hóa một lần bằng tokenizer của đúng checkpoint. Chỉ dùng nhãn quá khứ để học. 600 tin đầu khởi động, tiếp theo là 1.080 tin học cây, 240 hiệu chỉnh, 240 chọn ngưỡng và 240 kiểm thử. Tập kiểm thử từng được xem ở thí nghiệm trước nên kết quả chỉ phục vụ thử quy trình.""")
code('REFS='+repr(refs)+'\nPAYLOAD = (\n'+'\n'.join(repr(line) for line in textwrap.wrap(blob,115))+'\n)',cellView="form")
code(src("context")+"\n\n"+src("evaluation")+"\n\n"+funcs("model","fit_text","fit_tree","tree_scores","feature_row","signals","matrix")+"\n\n"+funcs("training","boundaries","prepare_training"),cellView="form")
code(part("inputs"))
md("""## 2 · Nạp hai checkpoint và kiểm tra phép tính
Trọng số safetensors tải từ kho công khai theo mã phiên bản cố định, kiểm tra SHA-256. Chỉ thực thi mã trong notebook. Dùng PyTorch theo cấu trúc RoBERTa của từng checkpoint. Đối chiếu điểm gốc với kết quả đã đo ở bước trước để phát hiện sai vị trí token hay sai đầu phân loại.""")
code(part("encoder"))
md("""## 3 · Điểm gốc, embedding và tinh chỉnh trực tiếp
Giai đoạn 2 và 3 học lại độc lập ở từng mốc 600, 960, 1.320 và 1.680. Mỗi lượt fine-tune khởi tạo lại từ trọng số gốc. Mỗi lượt chỉ cập nhật khối thứ 12 và đầu phân loại qua hai epoch. Chỉ lưu trọng số thay đổi của lượt cuối kèm mã phiên bản gốc. Không dùng nhãn các tập sau để chọn epoch.""")
code(part("learn"))
code('run_branch("pho")')
code('run_branch("sms")')
md("""## 4 · Đánh giá theo cặp
Mỗi cấu hình có cây, hiệu chỉnh sigmoid và ngưỡng riêng. Trần FPR 1% dùng ở tập chọn ngưỡng. Kiểm tra lại số báo nhầm, bỏ sót và AP ở tập cuối và nhóm mẫu mới. AP cao hơn phản ánh chất lượng xếp hạng. Các kết quả trên dữ liệu mô phỏng chưa đủ để chọn mô hình vận hành.""")
code(part("evaluate"))
md("""## 5 · Xuất kết quả
Tệp ZIP gồm trọng số cập nhật, mô hình embedding, cây, TF-IDF, hiệu chỉnh, điểm ngoài mẫu, số liệu và lịch sử học. Cần bộ trọng số gốc theo đúng SHA trong manifest để khôi phục. Có thể chạy riêng ô này để tải lại trong cùng phiên.""")
code(part("export"))
nb=dict(nbformat=4,nbformat_minor=0,metadata=dict(accelerator="GPU",colab=dict(gpuType="T4",provenance=[]),
    kernelspec=dict(display_name="Python 3",name="python3",language="python")),cells=cells)
dest=ROOT/"AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb"
dest.write_text(json.dumps(nb,ensure_ascii=False,indent=1))
print(dest,dest.stat().st_size, len(cells))
