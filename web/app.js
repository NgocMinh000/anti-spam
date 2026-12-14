'use strict';
const $=s=>document.querySelector(s), D=window.SNAPSHOT
const icons={
flow:'M3 3h7v6H3zM14 15h7v6h-7zM6 9v7q0 2 2 2h6M14 4h6v6h-6zM10 6h4',
model:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
table:'M3 4h18v16H3zM3 10h18M9 4v16M3 15h18',
learn:'m2 9 10-5 10 5-10 5zM6 11v6q6 5 12 0v-6M22 9v7',
chart:'M3 3v18h18M7 16v-4m5 4V5m5 11V9',
db:'M4 6C4 2 20 2 20 6S4 10 4 6v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0',
cpu:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
flask:'M9 3h6m-5 0v7l-6 9q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8',
info:'M12 21a9 9 0 1 0 0-18 9 9 0 1 0 0 18m0-9v4m0-9v.5',
book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
sidebar:'M3 4h18v16H3zM9 4v16',search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
help:'M12 21a9 9 0 1 0 0-18 9 9 0 1 0 0 18M9 9a3 3 0 1 1 5 2q-2 1-2 2m0 3v.3',
down:'m6 9 6 6 6-6',chev:'m9 6 6 6-6 6',updown:'m8 9 4-4 4 4m-8 6 4 4 4-4',
play:'M6 4l13 8-13 8z',pause:'M8 5v14M16 5v14',back:'M20 12H4m7-7-7 7 7 7',next:'M4 12h16m-7-7 7 7-7 7',reset:'M3 11a9 9 0 1 1 2 7M3 4v7h7',
file:'M5 2h9l5 5v15H5zM14 2v6h5M9 12h6m-6 4h6',copy:'M8 8h12v13H8zM15 5V3H4v13h1',
close:'m6 6 12 12M6 18 18 6',plus:'M4 12h16M12 4v16',minus:'M4 12h16',
expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
check:'m4 12 5 5L20 6',history:'M3 11a9 9 0 1 1 2 7M3 4v7h7m2-4v5l3 2',branch:'M6 3v12m0 3a2 2 0 1 0 0 .1M6 14q12 0 12-6m0-4a2 2 0 1 0 0 .1',
menu:'M3 6h18M3 12h18M3 18h18',code:'m7 7-5 5 5 5m10-10 5 5-5 5m-4-13-2 16',clock:'M12 21a9 9 0 1 0 0-18 9 9 0 1 0 0 18M12 7v5l4 2',
loc:'M12 22C7 16 4 12 4 9a8 8 0 1 1 16 0c0 3-3 7-8 13m3-13a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
user:'M16 7a4 4 0 1 0-8 0 4 4 0 1 0 8 0M4 21v-2q0-5 8-5t8 5v2',msg:'M4 4h16v13H9l-5 4zM8 9h8m-8 4h5'}
const ic=i=>`<svg aria-hidden="true" viewBox="0 0 24 24" class="ico"><path d="${icons[i]}"/></svg>`
const btn=(act,label,icon,cls='',tip=label)=>`<button type="button" data-act="${act}" class="${cls} ${!label?'icon':''}" ${!label?'aria-label="'+tip+'" title="'+tip+'"':''}>${icon?ic(icon):''}${label}</button>`
const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const fmt=(n,d=0)=>n==null||!isFinite(n)?'—':Number(n).toLocaleString('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d})
const pc=(x,d=2)=>x==null||!isFinite(x)?'—':fmt(100*x,d)+'%', sigmoid=x=>1/(1+Math.exp(-x)), rate=(a,b)=>b?a/b:null
const tag=(x,c='')=>`<span class="tag ${c}">${x}</span>`
const pages={flow:['flow','Luồng xử lý'],model:['model','Cấu trúc mô hình'],features:['table','Đặc trưng đầu vào'],training:['learn','Huấn luyện'],metrics:['chart','Đánh giá mô hình'],data:['db','Bộ dữ liệu'],v8:['flask','Thử nghiệm V8'],cpu:['cpu','Bản demo CPU']}
const sections={'Kiến trúc':['flow','model','features','training'],'Phân tích':['metrics','data'],'Phiên bản khác':['v8','cpu']}
const names=['Tin đầu vào','XLM-R','Ngữ cảnh','LightGBM','Hiệu chỉnh','Quyết định']
const scenarios=['Phát tán lặp lại','Tin báo hợp lệ','Quảng cáo','Trích dẫn lời rao','Spam ngụy trang','Tin bị báo nhầm','Gửi lại hợp lệ','Gửi dồn dập','Thiếu GPS']
const domains=['Trật tự công cộng','Điều kiện ANTT cơ sở','Tệ nạn xã hội','Nghi chứa chấp, truy nã','Vũ khí, vật liệu nổ và công cụ hỗ trợ','Lừa đảo, ép giá du khách','Khác / ngoài phạm vi']
const title=(h,sub,actions='')=>`<div class="heading"><div><h1>${h}</h1><p class="sub">${sub}</p></div><div class="actions">${actions}</div></div>`
const panel=(h,body,a='',cls='')=>`<section class="panel ${cls}"><div class="line"><h2>${h}</h2>${a}</div>${body}</section>`
const panelTitle=(icon,h)=>`<span class="eyeline">${ic(icon)}${h}</span>`
const kv=list=>`<dl>${list.map(([a,b])=>`<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl>`
const tbl=(heads,rows,cls='')=>`<div class="scroll"><table class="${cls}"><thead><tr>${heads.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(t=>`<td>${t}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
let page,step=0,epoch=5,record=0,timer=null,split='test',metric='recall',slice='domain',layer=12,treeNo=0,zoom=1,full=false
const rec=()=>D.records[record],out=()=>rec().by[epoch-1],ep=()=>D.epochs[epoch-1],group=()=>rec().history.length?'warm':'cold'
function shell(){
 $('#top').innerHTML=btn('menu','','sidebar','ghost','Đóng hoặc mở thanh điều hướng')+`<span class="crumbs">Hệ thống</span><span class="crumbs">${ic('chev')}</span><span class="crumb">${pages[page][1]}</span>`+btn('search','<span>Tìm kiếm</span><kbd>Ctrl K</kbd>','search','search push')+btn('help','','help','ghost','Hướng dẫn sử dụng')
 $('#sidebar').innerHTML=`<button class="scope" data-act="epoch">${ic('model')}<span>XLM-R · V7<small>Epoch ${epoch} / 10</small></span><span class="push">${ic('updown')}</span></button>`+Object.entries(sections).map(([h,items])=>`<div class="navlabel">${h}</div>${items.map(k=>`<a class="nav ${k===page?'active':''}" ${k===page?'aria-current="page"':''} href="#${k}">${ic(pages[k][0])}${pages[k][1]}</a>`).join('')}`).join('')+`<div class="navfoot">${btn('terms','Thuật ngữ','book','nav ghost')}${btn('source','Nguồn và phiên bản','info','nav ghost')}</div>`
}

const arts=i=>{
 const el=(d,fill='none',stroke='#216777',width=1.5)=>`<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"/>`
 const dots=(p,r=3,color='#20869a')=>p.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`).join('')
 let art=[
 el('M24 12h31l8 9v34H24Z','#b3dce2')+el('M32 5h27l11 11v34H32Z','white')+el('M59 5v12h11','#c6e8eb')+el('M39 17h12m-12 8h23m-23 7h18m-18 7h21','none','#278998',2.4),
 [26,18,10,2].map((y,j)=>el(`M15 ${y+13}l33-13 33 13v5L48 ${y+31} 15 ${y+18}Z`,['#1e7586','#539daa','#7bc1ca','#b0e1e6'][j],'#1c6778',1.2)+el(`M15 ${y+13}l33 13 33-13M48 ${y+26}v5`,'none','#165568',1)).join('')+el('M32 14l16-6 16 6-16 7zM41 11l16 7m-16-1 16-6','none','#16788b',1),
 el('M14 49h68M14 36h68M14 23h68M14 10h68','none','#c5dce1',1)+[12,25,19,36,27,16,32,42,24].map((h,j)=>`<rect x="${17+7.2*j}" y="${49-h}" width="5" height="${h}" rx="1" fill="${j%3?'#80c2cb':'#197b8c'}"/>`).join('')+el('M14 49h68'),
 el('M48 8v7H27v11M48 15h21v11M27 26v10H14v13M27 36h13v13M69 26v10H56v13M69 36h13v13')+dots([[48,8],[27,26],[69,26]],5.5,'#146c7d')+dots([[14,49],[40,49],[56,49],[82,49]],5.3,'#489baa')+dots([[27,26],[69,26],[14,49],[82,49]],3.8,'#d3eff2'),
 el('M14 5v46h69M14 29h69M48 7v44','none','#b6ccd1',1.2)+el('M16 47C30 47 38 47 45 33S53 10 66 10H81','none','#147f90',3)+dots([[47,29]],4.8,'#137488')+dots([[47,29]],2,'#fff'),
 `<path d="M16 44a32 32 0 0 1 64 0" fill="none" stroke="#dbe9eb" stroke-width="7" stroke-linecap="round"/><path pathLength="100" d="M16 44a32 32 0 0 1 64 0" fill="none" stroke="#20879a" stroke-width="7" stroke-dasharray="${100*out().p} 100" stroke-linecap="round"/>`+el(`M48 44 L${48-23*Math.cos(Math.PI*out().p)} ${44-23*Math.sin(Math.PI*out().p)}`,'none','#154653',2.8)+dots([[48,44]],4.5,'#154653')
 ][i]
 return `<svg class="art" viewBox="0 0 96 60" aria-hidden="true">${art}</svg>`
}
const mobile=()=>matchMedia('(max-width:730px)').matches
function wires(){
 const box=$('.board')
 if(!box)return
 const {width:w,height:h}=box.getBoundingClientRect()
 const pt=[...box.querySelectorAll('.node')].map(el=>[el.offsetLeft,el.offsetTop])
 const vb=mobile()
 const links=[[0,1],[0,2],[1,3],[2,3],[3,4],[4,5]]
 $('.links').innerHTML=links.map(([i,j])=>{
 let [x,y]=pt[i],[u,v]=pt[j]
 let d=`M${x} ${y}L${u} ${v}`
 if(y!==v&&x!==u){
 if(vb){
 const mid=(v+y)/2,r=10*Math.sign(u-x)
 d=`M${x} ${y} V${mid-10} q0 10 ${r} 10 H${u-r} q${r} 0 ${r} 10 V${v}`
 }else{
 const m=(x+u)/2,r=Math.min(16,w*.013)*Math.sign(v-y),a=Math.abs(r)
 d=`M${x} ${y} H${m-a} q${a} 0 ${a} ${r} V${v-r} q0 ${r} ${a} ${r} H${u}`
 }}
 return `<path class="wire ${j===step?'hot':''}" d="${d}"/>${(step===i||j===step)?`<path class="pulse" d="${d}"/>`:''}`
 }).join('')
}
const exampleBtn=()=>btn('samples','#'+rec().id+' · Tin mẫu'+ic('down'),'file')
function graph(){
 const labels=['5 trường','12 khối encoder','28 đặc trưng','160 cây','Sigmoid',pc(out().p)+' spam']
 return `<section class="canvas">
 <div class="tool"><div class="inline"><h2>Sơ đồ xử lý</h2>${tag('V7 · Epoch '+epoch)}</div>
 <div class="tools">${btn('less','','minus','ghost','Thu nhỏ')}${btn('scale',fmt(zoom*100)+'%',null,'ghost scale')}${btn('more','','plus','ghost','Phóng to')}<span class="sep"></span>${btn('full','',full?'close':'expand','ghost',full?'Đóng toàn màn hình':'Toàn màn hình')}</div></div>
 <div class="viewport"><div class="board" style="width:${zoom*100}%">
 <svg class="links" aria-hidden="true"></svg>
 ${[[10,50,50,12],[30,26,26,37],[30,74,74,37],[50,50,50,62],[70,50,26,88],[90,50,74,88]].map(([x,y,mx,my],i)=>`<button data-act="step${i}" aria-pressed="${step===i}" class="node ${step===i?'selected':''}" style="--x:${x}%;--y:${y}%;--mx:${mx}%;--my:${my}%"><span class="idx">${i+1}</span>${arts(i)}<b>${names[i]}</b><small>${labels[i]}</small>${i?'<i class="port"></i>':''}${i<5?'<i class="port out"></i>':''}</button>`).join('')}
 ${[[13,22,'Văn bản'],[12,78,'Lịch sử, GPS'],[47,22,'Δ logit'],[48,78,'28 giá trị'],[60,42,'Điểm thô'],[80,42,'P(spam)']].map(([x,y,t])=>`<span class="pathmark" style="left:${x}%;top:${y}%">${t}</span>`).join('')}
 </div></div>
 <div class="progress">${btn('reset','','reset','ghost','Về bước đầu')}<strong>Bước ${step+1} / 6</strong>
 <div class="ticks">${names.map((n,i)=>btn('step'+i,'','',i<=step?'done':'',n)).join('')}</div><span class="muted">${names[step]}</span>
 <div class="inline">${btn('prev','Trước','back','ghost').replace('<button',step===0?'<button disabled':'<button')}${btn('next',step===5?'Từ đầu':'Tiếp theo',step===5?'reset':'next','next')}</div></div></section>`
}
const stamp=t=>new Date(1000*t).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour12:false})
const tokens=()=>`<div class="tokens">${rec().tokens.map((v,i)=>`<span class="token">${esc(v)}<small>${rec().ids[i]}</small></span>`).join('')}</div>`
const verdict=()=>tag(out().hit?'Nghi spam':'Không gắn cờ',out().hit?'warn':'good')
function sample(){
 const r=rec().row
 return panel(panelTitle('file','Bản ghi đầu vào'),`<div class="quote"><code>text</code>${esc(r.text)}</div>`+
 kv([['userid',`<code>${r.userid}</code>`],['timestamp',`${stamp(r.timestamp)}<br><small>${r.timestamp} · UTC+7</small>`],['longtitude',r.longtitude||'—'],['latitude',r.latitude||'—']].map(([k,v],i)=>[ic(['user','clock','loc','loc'][i])+'<code>'+k+'</code>',v])),
 btn('json','Xem JSON','code','textbtn'))
}
const outputText=()=>`<div class="line"><strong>Xác suất spam ${pc(out().p)}</strong>${verdict()}</div><div class="meter"><i style="width:${out().p*100}%"></i><em style="left:${ep().th[group()]*100}%"></em></div><div class="line meta"><span>0%</span><span>Ngưỡng ${pc(ep().th[group()],4)}</span><span>100%</span></div>`
function stage(){
 const r=rec(),m=out(),v=ep(),g=group(),t=v.th[g]
 const titles=['Tiếp nhận tin báo','Mã hóa văn bản với XLM-R','Dựng lịch sử và ngữ cảnh','Ghép điểm bằng LightGBM','Hiệu chỉnh xác suất','So sánh với ngưỡng']
 const values=[
 `<p>Hệ thống nhận 5 trường, kiểm tra định dạng rồi tách bản ghi thành hai nhánh có thể xử lý song song.</p>
 <div class="paths"><div>${ic('msg')}<div><b>Nhánh văn bản</b><p>XLM-R chỉ đọc <code>text</code>. Câu này có ${r.ctx[0]} ký tự và được tách thành ${r.ids.length} token, gồm cả hai dấu biên.</p></div></div>
 <div>${ic('history')}<div><b>Nhánh ngữ cảnh</b><p>Dùng thời gian, GPS, văn bản và mã người gửi để tính 28 đặc trưng. Có ${r.history.length} lượt gửi trước đó trong 24 giờ.</p></div></div></div>
 <div class="explain">Mã người gửi chỉ dùng để tra lịch sử. Nhãn spam, mức khẩn và lĩnh vực không đi vào mô hình.</div>`,
 `<p>Thay dấu gạch dưới bằng khoảng trắng rồi dùng tokenizer của checkpoint. Dấu ▁ đánh dấu ranh giới từ. Số bên dưới là ID trong từ điển.</p>${tokens()}
 ${kv([['Tensor qua 12 khối','1 × '+r.ids.length+' × 768'],['Vector token đầu','1 × 768'],['Chênh lệch logit spam − hợp lệ',fmt(m.margin,6)],['Softmax lớp spam',pc(sigmoid(m.margin))]])}
 <div class="explain">Với hai lớp, P(spam) = sigmoid(logit₁ − logit₀). Hệ thống truyền chênh lệch này vào cây. Xác suất cuối còn phụ thuộc vào ngữ cảnh.</div>`,
 `<p>Chỉ dùng dữ liệu trước thời điểm t. Các lượt trùng giây được cập nhật sau khi cả nhóm đã chấm xong. Vị trí là tọa độ thiết bị, có thể khác nơi xảy ra sự việc.</p>
 ${kv([[ 'Lịch sử 24 giờ',r.history.length+' lượt'],['Lượt trùng nguyên văn của người này',r.ctx[27]],['Thời gian từ lượt gần nhất',r.history.length?r.ctx[25]+' giây':'—'],['Tin trong bán kính 300 m, 1 giờ',r.ctx[16]<0?'Thiếu GPS':r.ctx[16]]])}
 ${r.history.length?`<details><summary>Xem ${r.history.length} lượt trước</summary>${r.history.map(x=>`<p><b>−${x.dt} giây · #${x.id}</b> ${esc(x.text)}</p>`).join('')}</details>`:''}
 <div class="explain">Nhóm ${g} · ${r.history.length?'có':'không có'} lịch sử 24 giờ. Ngưỡng tương ứng là ${pc(t,4)}.</div>`,
 `<p>Ghép 1 chênh lệch logit với 28 biến ngữ cảnh thành vector 29 chiều. Mỗi cây chọn một lá, rồi cộng giá trị của 160 lá để được điểm thô <b>${fmt(m.raw,6)}</b>.</p>
 ${treePanel()}<div class="explain">Tổng đóng góp của 29 biến cộng với giá trị cơ sở ${fmt(m.contrib[29],5)} khớp điểm thô. Các đóng góp không phải phần trăm.</div>`,
 `<p>Hồi quy logistic học từ 10.000 lượt hiệu chỉnh biến điểm thô của cây thành xác suất. Cùng một hàm được dùng cho cả hai nhóm lịch sử ở V7.</p>
 ${kv([['Điểm thô s',fmt(m.raw,7)],['Hệ số a',fmt(v.w,7)],['Độ lệch b',fmt(v.b,7)],['a × s + b',fmt(v.w*m.raw+v.b,7)],['1 / (1 + exp(−(a × s + b)))',pc(m.p,5)]])}
 <div class="explain">XLM-R riêng cho ${pc(sigmoid(m.margin))} spam. Khi xét cả ngữ cảnh và hiệu chỉnh, xác suất là ${pc(m.p)}.</div>`,
 `<p>Nhóm ${g} có ngưỡng ${pc(t,4)}. Quy tắc gắn cờ dùng xác suất đầy đủ trước khi làm tròn.</p>${outputText()}
 ${kv([['So sánh',pc(m.p,5)+(m.hit?' ≥ ':' < ')+pc(t,5)],['Nhãn kiểm thử (chỉ đối chiếu)',r.label?'Spam':'Hợp lệ'],['Đánh giá',m.hit===!!r.label?(r.label?'Bắt đúng (TP)':'Giữ đúng (TN)'):(r.label?'Bỏ sót (FN)':'Báo nhầm (FP)')]])}
 <div class="explain">${r.case==='burst'?'Trong kịch bản phát tán, từ lượt thứ ba được gán spam. Đây là lượt thứ '+r.order+'. ':''}Điểm chỉ hỗ trợ rà soát. Không tự xóa tin và không xác minh tính có thật của vụ việc.</div>`]
 let dest=['data','model','features','features','metrics','metrics'][step]
 return panel(tag('Bước '+(step+1),'aqua')+' '+titles[step],values[step]+`<a class="btn textbtn" href="#${dest}">${pages[dest][1]}${ic('next')}</a>`,'','stage')
}
function treePanel(){
 const [path,leaf]=out().trees[treeNo],v=[out().margin,...rec().ctx]
 return `<div class="line"><h3>Đường đi qua cây</h3><select aria-label="Chọn cây mẫu" id="tree">${[0,1,2].map(i=>`<option value="${i}" ${i===treeNo?'selected':''}>Cây ${i+1}</option>`).join('')}</select></div><ol>${path.map(([k,t])=>`<li><code>${D.names[k]}</code> · ${fmt(v[k],5)} ${v[k]<=t?'≤':'>'} ${fmt(t,5)} → ${v[k]<=t?'trái':'phải'}</li>`).join('')}<li>Giá trị lá <b>${fmt(leaf,6)}</b></li></ol>`
}
function flow(){
 return title('Kiến trúc hệ thống','Theo dõi một tin báo mô phỏng từ dữ liệu đầu vào đến quyết định gắn cờ.',exampleBtn()+btn('play',timer?'Tạm dừng':'Chạy từng bước',timer?'pause':'play','dark'))+graph()+`<div class="cols">${sample()}${stage()}</div>`+compareRecord()
}


const KP=items=>`<div class="kpis">${items.map(([k,v,c])=>`<div><span>${k}</span><b>${v}</b><small>${c}</small></div>`).join('')}</div>`
const tabs=(list,active,prefix)=>`<div class="tabs">${Object.entries(list).map(([k,n])=>btn(prefix+k,n,null,k===active?'on':'')).join('')}</div>`
const epochBtn=()=>btn('epoch','Epoch '+epoch+ic('down'),'model')
const rowSteps=rows=>`<div class="pipeline">${rows.map(([name,desc,shape])=>`<div><b>${name}</b><span>${desc}</span><code>${shape}</code></div>`).join('')}</div>`
function model(){
 const l=rec().ids.length,t='1 × '+l+' × ',s=t+'768',m=out()
 return title('Cấu trúc mô hình','XLM-R Base · Phân loại nhị phân ở epoch '+epoch+'. Kích thước tensor tính cho một tin.',exampleBtn())+
 KP([['Tham số XLM-R',fmt(D.param),'Gồm đầu phân loại'],['Được cập nhật',fmt(D.tuned),pc(D.tuned/D.param)+' tổng tham số'],['Khối Transformer','12','11 cố định, 1 tinh chỉnh'],['Đầu ra văn bản','2 logits','Hợp lệ và spam']])+
 `<div class="cols">${panel('Các tầng XLM-R',`<p>Mỗi khối giữ nguyên kích thước đầu ra. Chọn một khối để xem phép tính bên trong.</p><div class="emb">Embedding · ${s}</div>
 <div class="layers">${Array.from({length:12},(_,j)=>`<button class="${layer===j+1?'sel':''}" data-act="layer${j+1}"><span>Khối ${j+1}</span>${j===11?'Tinh chỉnh':'Cố định'}</button>`).join('')}</div><div class="emb">Token đầu → Dense → 2 logits</div>`,tag(l+' token','aqua'))}
 ${panel('Bên trong khối '+layer,rowSteps([
 ['Đầu vào',layer===1?'Vector token + vị trí + loại câu, qua LayerNorm.':'Nhận đầu ra của khối '+(layer-1)+'.',s],
 ['Chiếu Q, K, V','Ba phép chiếu riêng, mỗi phép 768 → 768. Chia 12 đầu, mỗi đầu 64 chiều.','3 × (1 × 12 × '+l+' × 64)'],
 ['Self-attention','Mỗi đầu so sánh các token. Softmax theo khóa trên QKᵀ / √64, bỏ qua padding.','1 × 12 × '+l+' × '+l],
 ['Gộp 12 đầu','Nhân với V, ghép đầu, chiếu 768 → 768, cộng kết nối tắt và chuẩn hóa.',s],
 ['Mạng truyền thẳng','Dense mở rộng chiều ẩn, kích hoạt GELU.',t+'3.072'],
 ['Đầu ra','Chiếu về 768, cộng kết nối tắt và LayerNorm. '+(layer===12?'Lấy vị trí 0 cho đầu phân loại.':'Chuyển vào khối '+(layer+1)+'.'),s]
 ])+'<div class="explain">Mỗi khối có 7.087.872 tham số. Khi học, khối 12 dùng dropout 10% cho attention và hai nhánh trước khi cộng kết nối tắt.</div>',tag(layer===12?'Tinh chỉnh':'Cố định',layer===12?'aqua':''))}</div>`+
 panel('Từ câu tiếng Việt đến ma trận đầu vào',`<p>${esc(rec().row.text)}</p>${tokens()}<p>Tokenizer có 250.002 ID. Thay dấu gạch dưới bằng khoảng trắng, thêm &lt;s&gt; (0) và &lt;/s&gt; (2), cắt tối đa 128 token. Trong lô, thêm &lt;pad&gt; (1) và che các vị trí này bằng attention mask. Mã loại câu bằng 0. Bảng vị trí có 514 hàng, token đầu mang vị trí 2. Các véc-tơ được cộng rồi chuẩn hóa với ε = 10⁻⁵.</p>`,tag('#'+rec().id))+
 panel('Đầu phân loại và đầu ra cuối',rowSteps([
 ['Pooling','Chọn vector ở token đầu &lt;s&gt; của khối 12. Không lấy trung bình.','1 × 768'],
 ['Dense + tanh','Dropout 10% trước và sau lớp tuyến tính khi học. Tắt dropout khi suy luận.','1 × 768'],
 ['Linear','Chiếu 768 → 2. Lớp 0 là hợp lệ, lớp 1 là spam. Chênh lệch z₁ − z₀ = '+fmt(m.margin,6)+'.','1 × 2'],
 ['Softmax','P(hợp lệ) = '+pc(sigmoid(-m.margin))+' · P(spam) = '+pc(sigmoid(m.margin))+'. Tính lại từ chênh lệch đã lưu.','1 × 2'],
 ['Ghép đặc trưng','Dùng Δ logit trước softmax cùng 28 biến ngữ cảnh.','1 × 29'],
 ['LightGBM','Cộng điểm lá của 160 cây. Tối đa 15 lá mỗi cây, sâu tối đa 5, tốc độ học 0,05.','s = '+fmt(m.raw,5)],
 ['Sigmoid','Học hệ số a và b trên calibration. P = σ('+fmt(ep().w,5)+' × s '+(ep().b<0?'−':'+')+' '+fmt(Math.abs(ep().b),5)+').',pc(m.p,5)],
 ['Ngưỡng '+group(),'Gắn cờ khi P ≥ '+pc(ep().th[group()],5)+'.',m.hit?'Nghi spam':'Không gắn cờ']
 ])+'<p>Hình dạng tensor được suy ra từ cấu hình và số token của mẫu, không tính padding. Bản xuất V7 chỉ giữ chênh lệch logit, không lưu hai logit riêng hay các ma trận attention.</p>',btn('step3','Xem đường đi trong cây','branch','textbtn'))
}
const desc=[
 'Chênh lệch logit spam − hợp lệ của XLM-R','Số ký tự trong văn bản','Số ký tự khác nhau / tổng số ký tự','Sin của giờ trong ngày theo UTC+7','Cos của giờ trong ngày theo UTC+7','Thiếu một hoặc cả hai tọa độ (1 = thiếu)',
 'Trùng nguyên văn trong 60 giây','Trùng nguyên văn trong 10 phút','Trùng nguyên văn trong 1 giờ','Trùng nguyên văn trong 24 giờ','Số giây từ lần trùng nguyên văn gần nhất',
 'Cùng mẫu trong 10 phút','Cùng mẫu trong 1 giờ','Cùng mẫu trong 24 giờ','Số giây từ lần trùng mẫu gần nhất',
 'Trong 300 m và 10 phút','Trong 300 m và 1 giờ','Trùng câu trong 300 m và 1 giờ','Trùng mẫu trong 300 m và 1 giờ','Số giây từ lượt gần nhất trong 300 m, tối đa 1 giờ','Trùng câu ngoài 300 m trong 1 giờ, biết GPS',
 'Không có lịch sử trong 24 giờ (1 = không có)','Cùng người gửi trong 60 giây','Cùng người gửi trong 10 phút','Cùng người gửi trong 1 giờ','Cùng người gửi trong 24 giờ','Số giây từ lượt trước của người gửi','1 − số câu riêng biệt / số lượt của người gửi trong 24 giờ','Cùng người gửi và trùng nguyên văn trong 24 giờ']
let order='index'
function features(){
 const m=out(),v=[m.margin,...rec().ctx],b=ep(),idx=v.map((_,i)=>i)
 const top=[...idx].sort((i,j)=>Math.abs(m.contrib[j])-Math.abs(m.contrib[i]))
 const gain=[...idx].sort((i,j)=>b.gain[j]-b.gain[i]),sum=b.gain.reduce((a,b)=>a+b,0)
 const list=order==='index'?idx:order==='gain'?gain:top
 return title('Đặc trưng đầu vào','LightGBM · Epoch '+epoch+' · 5 trường ban đầu tạo ra 1 điểm văn bản và 28 biến ngữ cảnh.',exampleBtn())+guidePanel()+
 `<div class="cols">${panel('Từ đặc trưng đến điểm thô',kv([['Giá trị cơ sở',fmt(m.contrib[29],6)],['Tổng đóng góp',fmt(m.raw-m.contrib[29],6)],['Điểm thô',fmt(m.raw,6)],['Sau sigmoid',pc(m.p)]])+'<p>Đóng góp SHAP dương đẩy điểm về phía spam, âm kéo điểm xuống. Đây là giải thích của cây cho một mẫu.</p>')}
 ${panel('Đóng góp lớn nhất cho bản ghi',`<div class="bars">${top.slice(0,6).map(i=>`<div><code>${D.names[i]}</code><div><i style="width:${Math.abs(m.contrib[i]/m.contrib[top[0]])*50}%;${m.contrib[i]<0?'right:50%;background:#84969d':'left:50%'}"></i></div><span>${(m.contrib[i]>0?'+':'')+fmt(m.contrib[i],4)}</span></div>`).join('')}</div><p>← Giảm điểm · Tăng điểm →</p>`)}</div>`+
 panel('Toàn bộ 29 biến',`<p>Chọn tên biến để xem cách tính và ví dụ. “Mẫu” thay mỗi chuỗi chữ số bằng #. Giá trị −1 cho biết thiếu GPS trong nhóm không gian hoặc chưa có sự kiện tương ứng với biến thời gian chờ. Gain là tỷ trọng giảm hàm mất mát khi chia nhánh trên tập học cây.</p>`+tbl(['Biến','Ý nghĩa','Giá trị','SHAP','Gain','Lần tách'],list.map(i=>[btn('feat'+i,'<code>'+D.names[i]+'</code>',null,'textbtn'),desc[i],fmt(v[i],Number.isInteger(v[i])?0:5),fmt(m.contrib[i],5),pc(b.gain[i]/sum),fmt(b.split[i])]),'texttable'),select('sort','Sắp xếp',{'index':'Thứ tự mô hình','shap':'Độ lớn SHAP','gain':'Gain giảm dần'},order))
}
function select(id,label,opts,value){return `<select id="${id}" aria-label="${label}">${Object.entries(opts).map(([k,x])=>`<option value="${k}" ${value===k?'selected':''}>${x}</option>`).join('')}</select>`}


const measures={recall:'Recall',precision:'Precision',fpr:'Báo nhầm (FPR)',ap:'AP kết hợp',auc:'ROC AUC',brier:'Brier',loss:'Log loss',neural_ap:'AP XLM-R',neural_ce:'CE XLM-R'}
const slices={domain:'Lĩnh vực',user:'Lịch sử và rủi ro',cases:'Kịch bản'}
const groups={domain:Object.fromEntries(domains.map((n,i)=>['domain'+(i+1),n])),user:{warm:'Có lịch sử 24 giờ',cold:'Thiếu lịch sử 24 giờ',first6:'Lĩnh vực 1–6',critical:'Rất khẩn',retry:'Gửi lại',critical_retry:'Gửi lại rất khẩn'},cases:{case_report:'Báo tin',case_ad:'Quảng cáo',case_burst:'Phát tán',case_crowd:'Nhiều người báo',case_disguise:'Spam ngụy trang',case_brief:'Tin ngắn',case_retry:'Chuỗi gửi lại',case_update:'Bổ sung',case_noise:'Chuỗi nhiễu',case_quoted:'Trích dẫn lời rao'}}
const f1=r=>rate(2*r.tp,2*r.tp+r.fp+r.fn)
const ispass=r=>r.legit&&r.fp*200<r.legit
const metval=(k,x)=>['recall','precision','fpr'].includes(k)?pc(x):fmt(x,4)
function cm(r){
 return `<div class="matrix"><small>Thực tế ↓</small><span>Gắn cờ</span><span>Giữ lại</span>${[['Spam','tp','fn'],['Hợp lệ','fp','tn']].map(([n,a,b])=>`<span>${n}</span>${[a,b].map(k=>`<div class="${k.startsWith('t')?'correct':''}"><small>${k.toUpperCase()}</small>${fmt(r[k])}</div>`).join('')}`).join('')}</div>`
}
function metrics(){
 const r=ep()[split], rows=D.epochs.map(e=>e[split]),base=rows[1],delta=r.tp-base.tp
 const sl=Object.entries(groups[slice]).map(([k,n])=>[n,r.slices[k]])
 const check=ispass(r),cap=Math.ceil(r.legit/200)-1
 const text=`Epoch ${epoch} bắt đúng ${fmt(r.tp)} / ${fmt(r.spam)} spam và gắn nhầm ${fmt(r.fp)} / ${fmt(r.legit)} tin hợp lệ.`
 return title('Đánh giá mô hình',text,epochBtn()+btn('csv','Tải CSV','download','dark'))+
 tabs({test:'Kiểm thử · 10.000 tin',validation:'Validation · 10.000 tin'},split,'split-')+
 KP([['Recall',pc(r.recall),delta===0?'Bằng epoch 2':(delta>0?'+':'')+fmt(delta)+' TP so với epoch 2'],['Precision',pc(r.precision),fmt(r.tp+r.fp)+' lượt gắn cờ'],['FPR',`<span class="${check?'green':'red'}">${pc(r.fpr,3)}</span>`,(check?'Đạt':'Vượt')+' mục tiêu < 0,5%'],['F1-score',pc(f1(r)),'Lớp dương là spam']])+
 `<div class="cols analytics">${panel('Ma trận nhầm lẫn',cm(r)+`<p>Ngân sách dưới 0,5% cho phép tối đa ${cap} báo nhầm. ${r.fp<=cap?'Còn dư '+(cap-r.fp)+' lượt.':'Vượt '+(r.fp-cap)+' lượt.'}</p>`,tag(split==='test'?'Kiểm thử':'Validation'))}
 ${panel('Diễn biến qua 10 epoch',`<div id="trend"></div><div class="line meta"><span>Trục ngang · epoch</span><strong class="accent">Epoch ${epoch} · ${metval(metric,r[metric])}</strong></div>`,select('metric','Chỉ số biểu đồ',measures,metric))}</div>`+
 panel('So sánh checkpoint',tbl(['Epoch','TP','FP','FN','TN','Recall','Precision','FPR','F1','AP','ROC AUC'],rows.map((q,i)=>[btn('pick'+(i+1),'Epoch '+(i+1),null,'textbtn'),...[q.tp,q.fp,q.fn,q.tn].map(x=>fmt(x)),pc(q.recall),pc(q.precision),`<span class="${ispass(q)?'':'red'}">${pc(q.fpr,3)}</span>`,pc(f1(q)),fmt(q.ap,4),fmt(q.auc,4)])).replace(`<tr><td><button type="button" data-act="pick${epoch}"`,`<tr class="picked"><td><button type="button" data-act="pick${epoch}"`)+`<p>V7 chốt epoch 9 theo validation. Epoch 5 và 6 là ứng viên được xem xét sau khi đọc test. Bảng dùng ngưỡng đã lưu của từng epoch, không chọn lại trên test.</p>`,tag('V7 · Dữ liệu mô phỏng'))+
 panel('Kết quả theo nhóm',tbl(['Nhóm','Tổng','Spam','TP','FP','FN','TN','Recall','Precision','FPR','AP'],sl.map(([n,q])=>[n,...[q.n,q.spam,q.tp,q.fp,q.fn,q.tn].map(x=>fmt(x)),pc(rate(q.tp,q.spam)),pc(rate(q.tp,q.tp+q.fp)),pc(rate(q.fp,q.legit),3),fmt(q.ap,4)]))+'<p>Dấu — biểu thị chỉ số không xác định. Các nhóm lịch sử và rủi ro có thể giao nhau.</p>',select('slice','Phân nhóm',slices,slice))+
 `<div class="cols balanced">${['roc','pr'].map(k=>panel(k==='roc'?'Đường ROC':'Precision–Recall',curve(r,k),tag((k==='roc'?'AUC '+fmt(r.auc,4):'AP '+fmt(r.ap,4)),'aqua'))).join('')}</div>`+
 `<div class="cols balanced">${panel('Các chỉ số bổ sung',kv([['Accuracy · Tỷ lệ đúng',pc((r.tp+r.tn)/r.n)],['Specificity · Độ đặc hiệu',pc(1-r.fpr)],['FNR · Tỷ lệ bỏ sót',pc(r.fn/r.spam)],['NPV · Giá trị dự báo âm',pc(rate(r.tn,r.tn+r.fn))],['Balanced accuracy',pc((r.recall+1-r.fpr)/2)],['AP của XLM-R riêng',fmt(r.neural_ap,5)],['Cross-entropy của XLM-R',fmt(r.neural_ce,5)],['Brier sau hiệu chỉnh',fmt(r.brier,5)],['Log loss sau hiệu chỉnh',fmt(r.loss,5)]]),btn('terms','Giải thích','info','textbtn'))}
 ${panel('Ngưỡng và lỗi cần xem lại',kv([['Có lịch sử 24 giờ',pc(ep().th.warm,5)],['Không có lịch sử',pc(ep().th.cold,5)],['Spam trong 2.000 điểm cao nhất',fmt(r.top2000)],['Báo nhầm tin rất khẩn',fmt(r.critical_fp)+' / '+fmt(r.slices.critical.n)],['Báo nhầm lượt gửi lại',fmt(r.retry_fp)+' / '+fmt(r.slices.retry.n)],['TP thuộc sáu lĩnh vực đầu',fmt(r.first6_tp)+' / '+fmt(r.slices.first6.spam)]])+`<div class="explain">Mô hình chỉ hỗ trợ rà soát. Các tỷ lệ phụ thuộc vào 38% spam mô phỏng và phân bố kịch bản. Chưa đo hiệu năng vận hành trên tin thật.</div>`)}</div>`+
 (split==='test'?panel('Độ bất định so với epoch 2',tbl(['Chỉ số','Phát sinh','Không còn','Chênh lệch (đpt)','Khoảng 95% (đpt)'],D.paired.filter(x=>x.model===r.model).map(q=>[q.metric==='recall'?'Recall · bắt đúng':'FPR · báo nhầm',q.added,q.removed,fmt(q.delta*100,2),fmt(q.lo*100,2)+' đến '+fmt(q.hi*100,2)]))+'<p>So quyết định trên cùng tin. Lấy mẫu lại 3.000 lần theo 20 khối 12 giờ, giữ nguyên điểm và ngưỡng. Khoảng này chưa tính biến thiên do thay seed hay nguồn dữ liệu.</p>'):'')
}
function curve(r,k){
 const roc=k==='roc',x=roc?'FPR':'Recall',y=roc?'TPR':'Precision'
 return `<div class="curve"><svg viewBox="0 0 332 173" role="img" aria-label="${y} theo ${x}"><g fill="#53626a" font-size="12">${[0,.25,.5,.75,1].map(n=>`<path d="M38 ${148-n*136}H316" stroke="#dce3e5"/><text x="31" y="${152-n*136}" text-anchor="end">${fmt(n*100)}</text><text x="${38+n*278}" y="166" text-anchor="middle">${fmt(n*100)}</text>`).join('')}</g><path stroke="#94a7ab" stroke-dasharray="4 3" d="${roc?'M38 148L316 12':'M38 96.32H316'}"/><polyline points="${r[k].map(([xx,yy])=>(38+278*xx)+','+(148-136*yy)).join(' ')}" fill="none" stroke="#16798a" stroke-width="2"/></svg></div><small>${y} (%) theo ${x} (%) · Nét đứt là mốc ngẫu nhiên. Vẽ 251 điểm từ đường cong dùng một ngưỡng chung. Chỉ số tính trên toàn bộ tập.</small>`
}


