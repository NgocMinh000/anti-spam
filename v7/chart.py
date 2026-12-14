"""Build an offline comparison of validation and test checkpoints."""
from pathlib import Path
import csv,json
out=Path(__file__).resolve().parents[1]/'artifacts/v7/run'
with (out/'comparison.csv').open() as f:
    records=[{k:(v if k in ['model','split'] else float(v)) for k,v in r.items()} for r in csv.DictReader(f)]
selection=json.loads((out/'selection.json').read_text())
assert len(records)==20
doc="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>V7 · Tác động của số epoch</title>
<style>
*{box-sizing:border-box}body{background:#f4f6f7;color:#172e40;font:16px/1.55 system-ui,sans-serif;margin:0}main{max-width:1160px;margin:auto;padding:36px 3%}header{border-top:4px solid #007568;padding:18px 0 8px}small,footer{color:#496074}h1{font-size:clamp(25px,3vw,40px);letter-spacing:-.03em;margin:6px 0}h2{font-size:18px;margin:0}p{margin:6px 0 16px}nav{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:16px 0}button{font:inherit;font-weight:600;color:#1d4359;border:1px solid #c0d0d8;border-radius:7px;background:white;padding:6px 11px;cursor:pointer}button[aria-pressed=true]{background:#123a52;color:white}section{display:grid;grid-template-columns:1fr 1fr;gap:14px}article,.box{min-width:0;border:1px solid #d4dfe3;padding:18px;background:white;border-radius:12px}svg{width:100%;display:block}svg text{font-size:13px;fill:#466072}svg circle{cursor:pointer}aside{background:#e1efed;border-left:4px solid #057768;padding:13px;margin:12px 0 20px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}td,th{padding:9px;text-align:right;border-bottom:1px solid #dde6ea}th{font-size:13px}tr.sel{background:#ddf4ef}tr.ref{font-weight:700}tbody tr{cursor:pointer}.box{overflow:auto;margin:16px 0}footer{font-size:14px}.val{color:#2462b2}.test{color:#007568}.train{color:#a94c18}b{font-weight:650}@media(max-width:800px){section{grid-template-columns:1fr}article{padding:10px}main{padding:20px 3%}button{padding:5px 9px}}
</style>
<main><header><small>V7 &nbsp; / &nbsp; XLM-R + LightGBM &nbsp; / &nbsp; TESLA T4</small>
<h1>Huấn luyện thêm có bắt được nhiều spam hơn?</h1>
<p>100.000 lượt mô phỏng · 7 lĩnh vực · 3.800 spam và 6.200 tin hợp lệ trong mỗi tập đánh giá.</p>
<div id="winner"></div></header>
<nav id="epochs">Chọn epoch &nbsp;</nav><aside id="detail" aria-live="polite"></aside>
<p><b class="val">● Validation</b> &nbsp; <b class="test">● Kiểm thử</b> &nbsp; <b class="train">● Huấn luyện</b> &nbsp; · &nbsp; Trục ngang là số epoch. Trục dọc thay đổi theo chỉ số.</p>
<section id="charts"></section>
<div class="box"><h2>Kết quả kiểm thử tại ngưỡng đã chốt</h2><table><thead><tr><th>Epoch</th><th>Đúng / 3.800</th><th>Nhầm / 6.200</th><th>Recall</th><th>Precision</th><th>FPR</th><th>AP</th><th>Nhầm rất khẩn</th><th>Spam top 2.000</th></tr></thead><tbody id="body"></tbody></table></div>
<footer>Hàng đậm là đối chứng epoch 2. AP đo thứ tự xếp hạng trên toàn dải ngưỡng. Recall đo tỷ lệ spam bị phát hiện, FPR đo tỷ lệ tin hợp lệ bị gắn nhầm. Đường gạch ngang đánh dấu mục tiêu FPR 0,5% trên validation. Các ngưỡng được chọn riêng cho hai nhóm lịch sử. Tập kiểm thử đã dùng ở V6, chỉ phục vụ so sánh. Chưa đánh giá trên dữ liệu thực.</footer></main>
<script>
const data=__DATA__, pick=__PICK__, get=id=>document.getElementById(id);
const val=data.filter(r=>r.split==='validation'), test=data.filter(r=>r.split==='test');
const fmt=(n,d=2)=>n.toFixed(d).replace('.',','), pct=n=>fmt(n*100)+'%', delta=n=>(n>0?'+':'')+n;
get('winner').innerHTML='Chọn theo validation &nbsp; <b>AP cao nhất ở epoch '+Number(pick.best_ap.slice(1))+'</b> &nbsp; · &nbsp; <b>Recall cao nhất ở epoch '+Number(pick.best_recall.slice(1))+'</b>';
function draw(i){
 const r=test[i],ref=test[1];
 get('epochs').innerHTML='Chọn epoch &nbsp;'+test.map((x,j)=>'<button aria-pressed="'+(i===j)+'" onclick="draw('+j+')">'+(j+1)+'</button>').join('');
 get('detail').innerHTML='<b>Epoch '+(i+1)+' so với epoch 2 trên tập kiểm thử</b><br>Spam phát hiện đúng &nbsp; <b>'+r.tp+' ('+delta(r.tp-ref.tp)+')</b> &nbsp; · &nbsp; Tin hợp lệ bị gắn nhầm &nbsp; <b>'+r.fp+' ('+delta(r.fp-ref.fp)+')</b> &nbsp; · &nbsp; Recall <b>'+pct(r.recall)+'</b> &nbsp; · &nbsp; FPR <b>'+pct(r.fpr)+'</b>';
 get('body').innerHTML=test.map((x,j)=>'<tr class="'+(i===j?'sel ':'')+(j===1?'ref':'')+'" onclick="draw('+j+')">'+[j+1,x.tp,x.fp,pct(x.recall),pct(x.precision),pct(x.fpr),fmt(x.ap,4),x.critical_fp,x.top2000].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
 function panel(title,key,pc=false){
 const lines=[[val,key,'#2462b2','Validation'],[test,key,'#007568','Kiểm thử']];
 if(key==='neural_ce')lines.push([test,'train_ce','#a94c18','Huấn luyện']);
 const vals=lines.flatMap(([arr,k])=>arr.map(x=>x[k]));
 if(key==='fpr')vals.push(.005);
 const pad=Math.max(.0001,(Math.max(...vals)-Math.min(...vals))*.12),lo=Math.max(0,Math.min(...vals)-pad),hi=Math.max(...vals)+pad;
 const X=j=>69+j*46,Y=v=>190-165*(v-lo)/(hi-lo),label=n=>pc?pct(n):fmt(n,4);
 let s='<article><h2>'+title+'</h2><svg viewBox="0 0 510 228" role="img" aria-label="'+title+'">';
 for(let j=0;j<=4;j++){const n=lo+(hi-lo)*j/4;s+='<path stroke="#e1e9ec" d="M62 '+Y(n)+' H493"/><text x="56" text-anchor="end" y="'+(Y(n)+4)+'">'+label(n)+'</text>'}
 s+='<path stroke="#cbd7db" stroke-width="12" opacity=".58" d="M'+X(i)+' 18 V194"/>';
 if(key==='fpr')s+='<path stroke="#a03030" stroke-dasharray="5 4" d="M62 '+Y(.005)+' H493"/>';
 test.forEach((x,j)=>s+='<text x="'+X(j)+'" y="213" text-anchor="middle">'+(j+1)+'</text>');
 for(const [arr,k,color,name] of lines){
 s+='<polyline stroke="'+color+'" stroke-width="2.4" fill="none" points="'+arr.map((x,j)=>X(j)+','+Y(x[k])).join(' ')+'"/>';
 arr.forEach((x,j)=>s+='<circle onclick="draw('+j+')" fill="'+color+'" cx="'+X(j)+'" cy="'+Y(x[k])+'" r="'+(i===j?5:3.6)+'"><title>'+name+' · '+(j+1)+' · '+label(x[k])+'</title></circle>');
 }
 return s+'</svg>'+lines.map(([arr,k,color,n])=>'<small style="color:'+color+'">'+n+' <b>'+label(arr[i][k])+'</b></small>').join(' &nbsp; ')+'</article>';
 }
 get('charts').innerHTML=panel('Spam được phát hiện · recall','recall',true)+panel('Tin hợp lệ bị gắn nhầm · FPR','fpr',true)+panel('AP của hệ thống kết hợp','ap')+panel('AP của XLM-R riêng','neural_ap')+panel('Cross-entropy của XLM-R · thấp hơn tốt hơn','neural_ce')+panel('Brier của hệ thống · thấp hơn tốt hơn','brier');
}
draw(Number(pick.best_ap.slice(1))-1);
</script></html>"""
(out.parent/'epochs.html').write_text(doc.replace('__DATA__',json.dumps(records)).replace('__PICK__',json.dumps(selection)))
