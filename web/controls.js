const glossary=[
 ['Epoch','Một lượt duyệt qua tập học. Bốn cửa sổ huấn luyện riêng, mỗi cửa sổ có 10 epoch.'],
 ['Token','Đơn vị con của văn bản. Một từ có thể sinh nhiều token. Mỗi ID ánh xạ tới một vector 768 chiều.'],
 ['Logit','Điểm trước chuẩn hóa. Δ logit = điểm spam trừ điểm hợp lệ. Giá trị dương thiên về spam.'],
 ['Softmax','Biến hai logit thành hai xác suất có tổng bằng 1. P(spam) = 1 / (1 + exp(−Δ logit)).'],
 ['Sigmoid','Đưa số thực về (0, 1). Hệ số a, b của σ(a × s + b) được học trên tập hiệu chỉnh.'],
 ['Warm / Cold','Có / không có lượt gửi trước đó của cùng userid trong 24 giờ, không xét lượt trùng giây.'],
 ['TP / FP','Spam được phát hiện / tin hợp lệ bị gắn nhầm.'],
 ['TN / FN','Tin hợp lệ được giữ đúng / spam bị bỏ sót.'],
 ['Recall','TP / (TP + FN). Trong tất cả spam, bao nhiêu được phát hiện?'],
 ['Precision','TP / (TP + FP). Trong các tin bị gắn cờ, bao nhiêu là spam?'],
 ['FPR','FP / (FP + TN). Trong tất cả tin hợp lệ, bao nhiêu bị gắn nhầm? Mục tiêu dưới 0,5% tương ứng tối đa 30 trên 6.200 mẫu âm.'],
 ['F1-score','2TP / (2TP + FP + FN). Trung bình điều hòa của precision và recall.'],
 ['ROC AUC','Diện tích dưới đường TPR theo FPR. Tương ứng xác suất xếp một mẫu dương cao hơn một mẫu âm, tính nửa điểm cho cặp hòa.'],
 ['AP','Average precision. Trung bình precision có trọng số là mức tăng recall qua các ngưỡng. Càng cao càng tốt.'],
 ['Brier','Trung bình bình phương sai số giữa xác suất và nhãn 0/1. Càng thấp càng tốt.'],
 ['Log loss / CE','Cross-entropy trung bình, tức âm log xác suất gán cho nhãn đúng. Phạt mạnh dự đoán sai nhưng quá tự tin.'],
 ['SHAP','Phần đóng góp vào điểm thô của cây. Tổng đóng góp cộng giá trị cơ sở cho ra điểm trước sigmoid. Không biểu thị nguyên nhân.']]
const dialog=$('#dialog')
function pop(name,html){
 stop()
 dialog.innerHTML=`<div class="line"><h2>${name}</h2>${btn('close','','close','ghost','Đóng')}</div><div class="dialogbody">${html}</div>`
 if(!dialog.open)dialog.showModal()
 dialog.scrollTop=0
}
const jump=(k,label,text='',on=false,tail='')=>`<button class="option ${on?'current':''}" data-act="${k}"><span>${label}${text?`<small>${text}</small>`:''}</span>${tail}${ic(on?'check':'chev')}</button>`
function searchResults(t){
 const flat=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replaceAll('đ','d')
 const result=[...Object.entries(pages).map(([k,v])=>['go-'+k,v[1],'Trang']),...names.map((n,i)=>['step'+i,n,'Bước '+(i+1)]),...glossary.map(([k,d],i)=>['term'+i,k,d]),...D.records.map((r,i)=>['sample'+i,'#'+r.id+' · '+scenarios[i],r.row.text]),...D.names.map((n,i)=>['feat'+i,n,guideV7[n][0]+' · '+desc[i]])].filter(([,k,s])=>flat(k+' '+s).includes(flat(t.trim()))).slice(0,20)
 $('#results').innerHTML=result.map(([k,s,d])=>jump(k,esc(s),esc(d))).join('')||'<p>Không tìm thấy mục phù hợp. Thử “ngưỡng” hoặc “XLM-R”.</p>'
}
function saveCSV(){
 const keys=['model','split','n','spam','legit','tp','fp','tn','fn','precision','recall','fpr','f1','accuracy','auc','ap','brier','loss','neural_ap','neural_ce','train_ce','top2000','critical_fp','retry_fp','first6_tp','warm_th','cold_th']
 const lines=[keys,...D.epochs.map(q=>{const r=q[split];return keys.map(k=>k==='f1'?f1(r):k==='accuracy'?(r.tp+r.tn)/r.n:r[k])})]
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([lines.map(q=>q.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 a.download='AntiSpam-V7-'+split+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
function plot(){
 if(page==='metrics'){
 const pct=['recall','precision','fpr'].includes(metric)
 const vals=D.epochs.map(e=>e[split][metric])
 const sc=metric==='precision'?[.94,.96,.98,1]:metric==='fpr'?[0,.003,.006,.009,.012,.015]:metric==='recall'?[0,.1,.2,.3,.4,.5]:metric==='ap'?[.8,.84,.88,.92,.96]:metric==='auc'?[.8,.85,.9,.95,1]:null
 const yt=sc&&sc[0]<=Math.min(...vals)&&sc.at(-1)>=Math.max(...vals)?sc:undefined
 Charts.line($('#trend'),{labels:vals.map((_,i)=>String(i+1)),series:[{name:measures[metric],values:vals}],height:215,xAt:innerWidth<980?[0,3,6,9]:Array.from({length:10},(_,i)=>i),format:x=>metval(metric,x),tickFormat:x=>pct?pc(x,metric==='fpr'?1:0):fmt(x,2),yTicks:yt,reference:metric==='fpr'?{value:.005,label:'Mục tiêu 0,5%'}:undefined})
 }
 if(page==='training')Charts.line($('#loss'),{labels:D.epochs.map((_,i)=>String(i+1)),series:[{name:'Học',values:D.train[3].losses},{name:'Validation',values:D.epochs.map(e=>e.validation.neural_ce),colour:'#778a95'}],legend:$('#legend'),height:240,xAt:innerWidth<980?[0,3,6,9]:Array.from({length:10},(_,i)=>i),format:x=>fmt(x,4),tickFormat:x=>fmt(x,2),yTicks:[.3,.4,.5,.6,.7]})
}
function render(){
 const active=document.activeElement?.dataset?.act
 const detailsOpen=page==='flow'&&document.querySelector('.panel:last-child>details')?.open
 const prev=$('.viewport'),x=prev?.scrollLeft||0
 shell()
 $('#sheet').innerHTML=({flow,model,features,training,metrics,data,v8,cpu})[page]()
 if(page==='flow'){
   $('.viewport').scrollLeft=x
   if(detailsOpen)$('#sheet>.panel:last-child>details').open=true
   wires()
   $('.tools [data-act=less]').disabled=zoom<=.8
   $('.tools [data-act=more]').disabled=zoom>=1.8
 }
 plot()
 if(active&&document.querySelector('[data-act="'+active+'"]'))document.querySelector('[data-act="'+active+'"]').focus({preventScroll:true})
}
function stop(){
 if(timer){clearInterval(timer);timer=null
 const player=$('[data-act=play]');if(player)player.innerHTML=ic('play')+'Chạy từng bước'}
}
function route(){
 stop();full=false;zoom=1
 page=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):'flow'
 document.body.classList.remove('open','full')
 document.title=pages[page][1]+' · AntiSpam'
 render()
 window.scrollTo(0,0)
}
function go(k){if(page===k)route();else location.hash=k}
function trace(i){step=i;if(page!=='flow')go('flow');else {render();if(mobile()&&!full) $('.progress').scrollIntoView({block:'start'})}}
function action(a){
 if(!a)return
 if(a==='close'){dialog.close();return}
 if(dialog.open)dialog.close()
 if(a==='menu'){document.body.classList.toggle(innerWidth>1100?'fold':'open');wires();return}
 document.body.classList.remove('open')
 if(a==='play'){
   if(timer){stop();return}
   step=step===5?0:step+1
   if(step!==5)timer=setInterval(()=>{step++;if(step===5)stop();render()},6500)
   render();return
 }
 stop()
 if(a==='search'){pop('Tìm trong hệ thống','<input type="search" id="query" aria-label="Tìm trang, bản ghi, biến" placeholder="Tên lớp, chỉ số, mã bản ghi…"><div id="results"></div>');$('#query').focus();searchResults('');return}
 if(/^feat\d+$/.test(a))return showFeatureV7(+a.slice(4))
 if(a.startsWith('go-')){go(a.slice(3));return}
 if(a==='help')return pop('Cách khám phá mô hình',`<p>Chọn <b>Tin mẫu</b> trong Luồng xử lý để đổi tình huống. Chạm vào một nút trên sơ đồ hoặc dùng hai phím mũi tên để xem cách tính. Chọn <b>Chạy từng bước</b> để tự chuyển sau 6,5 giây.</p><p>Chọn epoch trong thanh bên để phát lại cùng bản ghi với checkpoint khác. Các con số đến từ lần chạy V7 đã lưu. Trình duyệt không tải trọng số và không gửi dữ liệu ra ngoài.</p><p>Dùng Ctrl K để tìm trang hoặc thuật ngữ. Esc đóng cửa sổ hoặc thoát toàn màn hình.</p>`+jump('go-flow','Xem luồng xử lý')+jump('terms','Tra thuật ngữ'))
 if(a==='source')return pop('Nguồn và phiên bản',`<p>Website phát lại kết quả mô phỏng đã ghi trong dự án. Muốn cập nhật cần tạo lại dữ liệu tĩnh từ kết quả mới.</p><h3>V7 · Đã đo trên Tesla T4</h3><p><code>${D.run.id}</code><br>${D.run.base[0]} · <code>${D.run.base[1]}</code></p><p>PyTorch ${D.run.versions[0]} · scikit-learn ${D.run.versions[1]} · LightGBM ${D.run.versions[2]}</p>
 <p>Câu và nhãn từ <code>artifacts/v6</code>. Điểm, cây, ngưỡng và chỉ số từ <code>artifacts/v7/run</code>. Mã bản ghi tính từ 1, không tính hàng tiêu đề. Token được tạo lại bằng tokenizer đã đối chiếu SHA-256. Không có suy luận trực tuyến.</p>
 <p><a class="accent" href="../KET-QUA-V7.md">Báo cáo V7 ↗</a> · <a class="accent" href="../artifacts/v7/run/comparison.csv" download>Tải bảng gốc</a></p>`+jump('go-cpu','Demo CPU','artifacts/demo · kết quả riêng')+jump('go-v8','V8 · chưa có kết quả','AntiSpam_V8_Recall_T4.ipynb'))
 if(a==='terms')return pop('Thuật ngữ và công thức',kv(glossary))
 if(/^term\d/.test(a)){const t=glossary[+a.slice(4)];return pop(t[0],'<p>'+t[1]+'</p>'+jump('terms','Tất cả thuật ngữ'))}
 if(a==='samples')return pop('Chọn bản ghi kiểm thử','<p>9 tình huống mô phỏng trích từ tập kiểm thử V7. Mỗi tình huống có điểm ở 10 epoch.</p>'+D.records.map((r,i)=>jump('sample'+i,'#'+r.id+' · '+scenarios[i],esc(r.row.text),record===i)).join(''))
 if(a.startsWith('sample')){record=+a.slice(6);step=0;treeNo=0;if(!['model','features','flow'].includes(page))go('flow');else render();return}
 if(a==='json'){let r=rec().row;return pop('Đầu vào #'+rec().id,'<pre>'+esc(JSON.stringify({...r,longtitude:r.longtitude?+r.longtitude:null,latitude:r.latitude?+r.latitude:null,timestamp:+r.timestamp},null,2))+'</pre><p>Năm trường đầu vào của V7. Các thông tin kiểm toán không được truyền cho mô hình.</p>')}
 if(a==='epoch')return pop('Chọn epoch V7','<p>Áp dụng cho tất cả trang V7. Số liệu dưới đây lấy từ tập kiểm thử mô phỏng.</p>'+D.epochs.map((e,i)=>jump('pick'+(i+1),'Epoch '+(i+1),'Recall '+pc(e.test.recall)+' · FPR '+pc(e.test.fpr,3),epoch===i+1,i===8?tag('Chọn theo validation'):'' )).join(''))
 if(a.startsWith('pick')){epoch=+a.slice(4);render();return}
 if(a.startsWith('step'))return trace(+a.slice(4))
 if(a.startsWith('layer'))layer=+a.slice(5)
 if(a.startsWith('split-'))split=a.slice(6)
 if(a==='next')step=(step+1)%6
 if(a==='prev')step=Math.max(0,step-1)
 if(a==='reset')step=0
 if(['more','less','scale'].includes(a))zoom=a==='scale'?1:Math.min(1.8,Math.max(.8,Math.round(zoom*10+(a==='more'?2:-2))/10))
 if(a==='full'){full=!full;document.body.classList.toggle('full',full);zoom=1}
 if(a==='csv')return saveCSV()
 render()
}
document.addEventListener('click',e=>{
 if(e.target.closest('a')){document.body.classList.remove('open');return}
 if(e.target===dialog){dialog.close();return}
 action(e.target.closest('[data-act]')?.dataset.act)
})
document.addEventListener('input',e=>{if(e.target.id==='query')searchResults(e.target.value)})
document.addEventListener('change',e=>{
 const {id,value}=e.target
 if(id==='featureV7')return showFeatureV7(+value)
 if(id==='tree')treeNo=+value
 else if(id==='examplecpu')caseCPU=value
 else if(id==='metric')metric=value
 else if(id==='slice')slice=value
 else if(id==='sort')order=value
 else return
 stop();render();$('#'+id)?.focus({preventScroll:true})
})
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();action('search');return}
 if(dialog.open){if(e.key==='Enter'&&e.target.id==='query')$('#results button')?.click();return}
 if(e.key==='Escape'){if(full)action('full');document.body.classList.remove('open')}
 if(page==='flow'&&e.target.tagName!=='SELECT'&&!e.altKey&&['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();action(e.key==='ArrowRight'?'next':'prev')}
})
window.addEventListener('hashchange',route)
window.addEventListener('resize',wires)
for(const e of D.epochs)for(const r of [e.test,e.validation]){
 console.assert(r.tp+r.fn===r.spam&&r.fp+r.tn===r.legit&&r.spam+r.legit===r.n)
 console.assert(Math.abs(r.tp/r.spam-r.recall)<1e-10&&Math.abs(r.fp/r.legit-r.fpr)<1e-10)
 for(const k of ['tp','tn','fp','fn','n'])console.assert(Object.keys(groups.domain).reduce((sum,d)=>sum+r.slices[d][k],0)===r[k])
}
for(const r of D.records)r.by.forEach((m,j)=>console.assert(Math.abs(sigmoid(m.raw*D.epochs[j].w+D.epochs[j].b)-m.p)<1e-10&&m.hit===(m.p>=D.epochs[j].th[r.history.length?'warm':'cold'])))
route()
