"""Build an offline-source, Colab-only experiment. No fitting or inference."""
from pathlib import Path
import ast,base64,json,textwrap,zlib
p=Path(__file__).resolve().parent
root=p.parent
def get(folder,file):
    return (root/folder/(file+'.py')).read_text()
def local(file):return get("v3",file)
def colab(file):return get("colab",file)
src='\n'.join((p/f).read_text().strip() for f in ('bank_a.tsv','bank_b.tsv','bank_5.tsv','aux.tsv'))
digest=json.loads((root/'artifacts/v3/dataset.json').read_text())['sha256']
refs=json.loads((root/'artifacts/fusion-t4/manifest.json').read_text())['models']
nb=json.loads((root/'AntiSpam_V2_PhoBERT_XLMR_3_stages_T4.ipynb').read_text())
helpers=''.join(nb['cells'][4]['source'])
mod=get('antispam','model')
helpers+='\nimport unicodedata\n'+mod[mod.index('_URGENT ='):mod.index('@dataclass')]
cells=[]
def add(kind,body,**kw):
    body=body.strip()+'\n'
    if kind=='code':compile(body,'colab','exec')
    cells.append(dict(cell_type=kind,source=body.splitlines(True),metadata=dict(id='V3run%03d'%len(cells),**kw),
         **(dict(outputs=[],execution_count=None) if kind=='code' else {})))
def md(t):add('markdown',t)
def code(t,**kw):add('code',t,**kw)
md("""# Anti-spam V3 · 100.000 lượt mô phỏng · XLM-R trên T4
Bảy lĩnh vực, bảy loại nội dung, sáu hành vi và bốn mức khẩn. Đối chứng nhị phân cũ và mô hình tách nhãn học trên cùng các cửa sổ thời gian. Chỉ dùng các đầu vào văn bản, thời điểm, tọa độ thiết bị và mã người gửi. Không có tin thật. Tất cả các lượt gắn cờ chỉ để đánh giá.
  
Chạy tất cả trên T4. Không cần gắn Google Drive. Tệp ZIP cuối chứa phần trọng số thay đổi, mô hình, dự đoán và thước đo. Hệ thống dùng checkpoint gốc đã ghim để phục hồi.""")
code(colab('runtime').replace("AntiSpam_T4_","AntiSpam_V3_T4_")+f"\nREFS={refs!r}\nTOKEN_SHA='b7c3dd928f1e48cb67c2af5f9f7754e20704ed2ea20e7cb0b30ada3a4140532b'\nEXPECTED={digest!r}")
md("""## 1 · Tái tạo dữ liệu và đối chiếu SHA-256
70.000 lượt đầu cho học, sau đó 10.000 hiệu chỉnh, 10.000 chọn ngưỡng và 10.000 kiểm thử. Không giao nhau về sự việc, mã mẫu gốc hay văn bản chính xác giữa bốn phần. Người gửi có thể quay lại. Bộ sinh và các quy tắc biến đổi dùng chung.""")
blob=base64.b64encode(zlib.compress(src.encode(),9)).decode()
code('BANK=(\n'+'\n'.join(repr(t) for t in textwrap.wrap(blob,108))+'\n)',cellView='form')
code(local('generate').split("if __name__==")[0],cellView='form')
code("""rows=generate(zlib.decompress(base64.b64decode(BANK)).decode())
info=validate(rows)
assert checksum(rows)==EXPECTED
(OUT/'dataset.json').write_text(json.dumps(dict(synthetic=True,sha256=EXPECTED,summary=info),indent=2))
print('V3 DATA MATCH',EXPECTED,info['all'],flush=True)""")
md("""## 2 · Mã hóa XLM-R
Nạp tokenizer và safetensors theo SHA-256. Dùng PyTorch với phép toán RoBERTa và lưu đầu ra 11 khối đầu dạng FP16. Ghép theo độ dài nhằm tiết kiệm VRAM. Không học tham số ở bước này.""")
code(helpers,cellView='form')
code(colab('encoder').split('@torch.no_grad()')[0])
code(local('encode'))
md("""## 3 · Hai mô hình, bốn mốc thời gian
Hai nhánh khởi tạo lại từ cùng checkpoint tại 25k, 40k, 55k, 70k. Fine-tune khối 12 và đầu phân loại trong hai epoch, batch tối đa 128. Nhánh cũ học nhãn spam tổng hợp. Nhánh mới học nội dung và khẩn cấp với hai đầu ra riêng. Lưu các điểm ngoài mẫu cho cây. Chỉ lưu trọng số của lượt 70k.""")
code(local('learn'))
md("""## 4 · So sánh các phương án
Điểm đối chứng gồm mô hình văn bản và ghép với 24 cột gốc. Thử bỏ điểm TF-IDF ở cả hai nhánh. Phương án tách riêng học hành vi từ 21 cột lịch sử và vị trí, kết hợp điểm nội dung và lạm dụng rồi hiệu chỉnh sigmoid. Không đưa nhãn khẩn hoặc lĩnh vực vào điểm spam. Mỗi mô hình có ngưỡng chốt trên validation với FPR tối đa 1%. Đánh giá khẩn cấp riêng.""")
code(local('evaluate'))
md("""## 5 · Xuất mô hình và kết quả
Trong scores.npz, phần tử đầu tiên tương ứng dòng 25.001. Trong scores.csv, dòng dữ liệu đầu tương ứng lượt 80.001. Tệp xuất chỉ dành cho thực nghiệm, không chặn tin.""")
code("data={'data_sha':EXPECTED}\nhistories=logs\n"+colab('export'))
nb['cells']=cells
dest=root/'AntiSpam_V3_100k_XLMR_T4.ipynb'
dest.write_text(json.dumps(nb,indent=1,ensure_ascii=False))
print(dest,len(cells),dest.stat().st_size)
