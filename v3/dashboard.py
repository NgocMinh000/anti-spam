"""Offline comparison. Native HTML controls, no services or external scripts."""
import csv,json
from pathlib import Path
from html import escape

p=Path(__file__).resolve().parents[1]/'artifacts'/'v3'/'run'
def read(name):
    with (p/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def pct(x):
    return ('%.2f%%'%(float(x)*100)).replace('.',',') if x!='' else '—'
groups={'all':'Toàn bộ kiểm thử','domain_1':'1 · Gây rối trật tự công cộng','domain_2':'2 · Điều kiện ANTT của cơ sở','domain_3':'3 · Tệ nạn xã hội','domain_4':'4 · Nghi chứa chấp tội phạm, người bị truy nã','domain_5':'5 · Vũ khí, vật liệu nổ và công cụ hỗ trợ','domain_6':'6 · Lừa đảo, ép giá du khách','domain_7':'7 · Khác hoặc ngoài phạm vi','legit_retry':'Báo lại hợp lệ','retry_missing':'Báo lại hợp lệ thiếu GPS','duplicate':'Nhiều người cùng báo','update':'Bổ sung thông tin','missing':'Thiếu GPS','critical_genuine':'Tin rất khẩn hợp lệ','abuse_first':'Lượt đầu chiến dịch lạm dụng','abuse_after_first':'Các lượt lạm dụng tiếp sau','replayed_report':'Phát tán lại nội dung báo tin'}
names={'legacy':'Cũ · Nhị phân + cây','separate':'Tách nội dung, hành vi','binary_text':'XLM-R nhị phân','separate_text':'XLM-R đa nhiệm','legacy_no_tf':'Cũ bỏ TF-IDF','multi_stack':'Đa nhiệm + cây','multi_stack_no_tf':'Đa nhiệm + cây bỏ TF-IDF'}
slices={(r['group'],r['model']):r for r in read('slices')}
def row(m,r):
    scale=float(r['recall'] or 0)*100
    cls='high' if m=='separate' else 'base' if m=='legacy' else ''
    return f"""<tr class="{cls}"><th>{names[m]}</th><td>{r['tp']}</td><td><div class="line"><i style="width:{scale}%"></i></div>{pct(r['recall'])}</td><td>{r['fp']}</td><td>{pct(r['fpr'])}</td></tr>"""
def panel(k,title):
    r=slices[k,'legacy']
    content=''.join(row(m,slices[k,m]) for m in names)
    op='open' if k=='all' else ''
    return f"""<details {op}><summary>{title} <span>{r['positives']} spam · {r['negatives']} hợp lệ</span></summary>
    <div class="scroll"><table><thead><tr><th>Cấu hình</th><th>Bắt đúng</th><th>Recall</th><th>Nhầm</th><th>FPR</th></tr></thead><tbody>{content}</tbody></table></div></details>"""
def task(k,t):
    values=json.loads((p/(k+'_report.json')).read_text())
    items=''.join(f"<tr><th>{escape(name)}</th><td>{int(v['support'])}</td><td>{pct(v['precision'])}</td><td>{pct(v['recall'])}</td><td>{pct(v['f1-score'])}</td></tr>" for name,v in values.items() if name!='accuracy')
    return f"""<details><summary>{t}<span>Macro F1 · {pct(values['macro avg']['f1-score'])}</span></summary><div class="scroll"><table><thead><tr><th>Nhãn</th><th>Số tin</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead><tbody>{items}</tbody></table></div></details>"""
html="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>V3 · So sánh mô hình trên 10.000 lượt</title><style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;background:#f2f5f6;color:#142d40;margin:0}main{width:min(1020px,96%);margin:38px auto 72px}header{background:#102f42;color:white;padding:32px 38px;border-radius:16px}p{max-width:80ch}header p{color:#cbe1ed}small{letter-spacing:.09em;color:#90ddc4;font-weight:700}h1{font-size:clamp(25px,4vw,39px);line-height:1.2;margin:16px 0}h2{font-size:22px;margin:32px 0 6px}details{background:white;border:1px solid #d8e4e9;border-radius:10px;margin:9px 0;overflow:hidden}summary{font-weight:650;cursor:pointer;padding:15px 20px}summary:hover{background:#e7f1f3}span{font-size:14px;color:#496477;float:right;font-weight:500}.scroll{overflow:auto}table{min-width:680px;width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:10px 18px;border-top:1px solid #e5edf0}th:first-child{text-align:left}thead{background:#f4f7f9;color:#4a6273}.high{background:#ddf6ee}.base{background:#fef2e5}.line{height:8px;background:#e3eaed;display:inline-block;width:100px;margin-right:14px}.line i{height:100%;display:block;background:#6488ac}.high i{background:#008165}.base i{background:#ce7829}footer{margin-top:26px;color:#41596d;font-size:14px}@media(max-width:680px){span{float:none;display:block}header{padding:24px}summary{font-size:15px}}
</style><main><header><small>V3 &nbsp; / &nbsp; XLM-R &nbsp; / &nbsp; TESLA T4</small><h1>So sánh trên 10.000 lượt kiểm thử</h1>
<p>100.000 lượt mô phỏng · 7 lĩnh vực · 3 nhóm nhãn. Từng mô hình dùng ngưỡng riêng chọn trên 10.000 lượt validation với mục tiêu FPR tối đa 1%.</p></header>
<h2>Phát hiện spam</h2><p>Mở từng dòng để xem kết quả. Recall là tỷ lệ spam phát hiện được. FPR là tỷ lệ tin hợp lệ bị gắn nhầm. Dấu gạch ngang chỉ tỷ lệ không có mẫu để tính.</p>"""
html+=''.join(panel(k,t) for k,t in list(groups.items())[:8])
html+='<h2>Nhóm dễ nhầm</h2><p>Các nhóm bên dưới có thể chồng lấp. Số liệu được tính trước khi ưu tiên xử lý khẩn.</p>'
html+=''.join(panel(k,t) for k,t in list(groups.items())[8:])
html+='<h2>Ba nhiệm vụ phân loại</h2>'+''.join(task(k,t) for k,t in [('content','Nội dung'),('behavior','Hành vi'),('urgency','Mức khẩn')])
html+='<footer>Tất cả dữ liệu do chương trình mô phỏng. Mức khẩn được đánh giá riêng. Chưa đo trên tin thật. Miền 7 tập hợp cả các tin ngoài sáu lĩnh vực và mọi văn bản không phải REPORT. Các nhãn không được dùng làm đầu vào khi dự đoán.</footer></main></html>'
assert html.count('<details')==len(groups)+3
(p.parent/'so-sanh-v3.html').write_text(html,encoding='utf-8')
