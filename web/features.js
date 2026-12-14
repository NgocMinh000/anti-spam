'use strict'
// Indices match the ordered LightGBM feature names in V7 config.json.
let selectedFeature=0
const sectionsV7=[
 [0,'Nội dung'],[3,'Thời điểm và GPS'],[6,'Trùng nguyên văn'],[11,'Trùng mẫu'],[15,'Vị trí lân cận'],[21,'Người gửi']
]
const sectionOf=i=>sectionsV7.findLastIndex(([start])=>start<=i)
const numV7=x=>fmt(x,Number.isInteger(x)?0:5)
const guideV7={
 margin:['Điểm spam từ văn bản','XLM-R đọc riêng nội dung và trả về hai điểm trước softmax. Hiệu dương nghiêng về spam, hiệu âm nghiêng về tin hợp lệ. LightGBM nhận trực tiếp hiệu này.','Δ = logit(spam) − logit(hợp lệ)','Nếu hai điểm là 1,5 cho spam và 0,5 cho hợp lệ thì Δ = 1. Xác suất spam riêng từ văn bản là 73,11%.'],
 length:['Độ dài tin báo','Đếm ký tự Unicode của toàn bộ chuỗi gốc, kể cả dấu câu và khoảng trắng. Một từ có thể chứa nhiều ký tự. Việc cắt chuỗi token của XLM-R không làm giảm số này.','length = len(text)','“A 12!” có 1 chữ cái, 1 khoảng trắng, 2 chữ số và 1 dấu câu. Tổng là 5 ký tự.'],
 diversity:['Mức đa dạng ký tự','Đo tỷ lệ ký tự khác nhau trong tin. Mỗi ký tự chỉ được tính một lần ở tử số. Chữ hoa và chữ thường khác nhau. Tỷ lệ thấp có thể do lặp ký tự hoặc do câu dài.','diversity = số ký tự phân biệt / độ dài','“aaba” có 2 ký tự khác nhau là a và b, trên tổng số 4. Giá trị bằng 2 / 4 = 0,5.'],
 sin_hour:['Thời điểm gửi · thành phần sin','Mã hóa thời điểm trong ngày trên một vòng tròn 24 giờ, theo UTC+7 và chính xác tới giây. Hai thời điểm sát nửa đêm gần nhau trên vòng tròn. Dùng cùng cos_hour để phân biệt các giờ có cùng sin.','sin(2π × số giây từ 0 giờ / 86.400)','Lúc 06:00, góc là π/2 nên sin = 1. Lúc 18:00, góc là 3π/2 nên sin = −1.'],
 cos_hour:['Thời điểm gửi · thành phần cos','Thành phần thứ hai của cùng vòng tròn thời gian. Cặp sin và cos giúp phân biệt nửa đêm với giữa trưa, khi cả hai thời điểm đều có sin bằng 0.','cos(2π × số giây từ 0 giờ / 86.400)','Lúc 00:00, cos = 1. Lúc 12:00, cos = −1. Tại 06:00 và 18:00, cos đều bằng 0.'],
 missing:['Cờ thiếu tọa độ','Chỉ cần thiếu kinh độ hoặc vĩ độ là không thể tính khoảng cách. Khi đó cả 6 biến vị trí từ 16 đến 21 nhận −1. Tọa độ vượt phạm vi hợp lệ bị từ chối khi kiểm tra đầu vào.','1 nếu thiếu ít nhất một tọa độ, 0 nếu đủ','Kinh độ 108,21 và vĩ độ trống cho missing = 1. Nếu vĩ độ là 16,06 thì missing = 0. Tọa độ bằng 0 vẫn có giá trị.'],
 exact_60:['Trùng câu trong 1 phút','Đếm các lượt có văn bản giống hệt tin hiện tại trên toàn hệ thống. So từng ký tự, kể cả hoa thường, khoảng trắng, số và dấu câu. Đếm lượt, kể cả nhiều lượt từ cùng một người.','text cũ = text mới · 1 đến 60 giây','Cùng câu “Đường bị ngập” xuất hiện cách đây 12, 60 và 61 giây. Hai lượt đầu được tính, nên kết quả là 2.'],
 exact_600:['Trùng câu trong 10 phút','Đo số lần lặp nguyên văn trong một đợt gửi ngắn, bất kể vị trí và người gửi. Đã bao gồm các lượt trong exact_60.','text cũ = text mới · 1 đến 600 giây','Có 3 bản giống hệt cách đây 30 giây, 7 phút và 11 phút. Chỉ 2 bản nằm trong 10 phút.'],
 exact_3600:['Trùng câu trong 1 giờ','Đếm tin trùng nguyên văn trong một giờ ở mọi nơi, kể cả những lượt thiếu GPS. Dùng để xem một câu còn lặp sau khi đợt gửi ngắn kết thúc hay không.','text cũ = text mới · 1 đến 3.600 giây','Các bản trùng cách đây 5, 45, 60 và 65 phút cho kết quả 3. Bản cách đúng 60 phút vẫn được tính.'],
 exact_86400:['Trùng câu trong 24 giờ','Đếm tất cả bản trùng trong 24 giờ liên tục tính ngược từ tin hiện tại, kể cả các lượt trước nửa đêm. Đây là cửa sổ dài nhất của V7.','text cũ = text mới · 1 đến 86.400 giây','Khi nhận tin lúc 08:00 hôm nay, hai bản trùng lúc 08:00 và 23:00 hôm qua đều được tính. Bản lúc 07:59 hôm qua bị loại. Kết quả là 2.'],
 gap_exact:['Thời gian từ lần trùng câu gần nhất','Tìm tin trùng nguyên văn mới nhất của bất kỳ người nào trong 24 giờ. Thời gian ngắn cho biết câu vừa xuất hiện. Giá trị −1 nghĩa là không tìm thấy lượt phù hợp.','min(t − thời điểm trùng câu) · giây','Hai bản giống hệt cách đây 15 và 200 giây. Biến này nhận 15, còn exact_600 nhận 2.'],
 template_600:['Trùng mẫu trong 10 phút','Thay từng dãy chữ số liên tiếp bằng một dấu # trước khi so sánh. Các chữ, dấu câu và khoảng trắng vẫn được giữ. Cách này gom những tin chỉ đổi số nhà, mã hoặc số liên hệ.','mẫu cũ = mẫu mới · 1 đến 600 giây','Tin mới “Ngập ở số 12” và tin cũ “Ngập ở số 357” cách 4 phút cùng thành “Ngập ở số #”. Khi chỉ có tin cũ này, template_600 = 1 và exact_600 = 0.'],
 template_3600:['Trùng mẫu trong 1 giờ','Đếm mọi lượt cùng mẫu trong giờ qua, bao gồm lượt trùng nguyên văn. Một tin khớp cả hai điều kiện vẫn chỉ được đếm một lần trong biến này.','mẫu cũ = mẫu mới · 1 đến 3.600 giây','Tin mới “Xe 23 đỗ sai”. Trong giờ có “Xe 23 đỗ sai”, “Xe 7 đỗ sai” và “Xe 7 đỗ đúng”. Hai tin đầu cùng mẫu nên kết quả là 2.'],
 template_86400:['Trùng mẫu trong 24 giờ','Đếm lượt dùng lại cùng khung câu trong ngày qua trên toàn hệ thống. Một mẫu có thể xuất hiện nhiều lần do người dân dùng chung cách diễn đạt.','mẫu cũ = mẫu mới · 1 đến 86.400 giây','Với tin “Tắc ở ngõ 15”, các bản “Tắc ở ngõ 2” cách 2 giờ và “Tắc ở ngõ 9” cách 23 giờ đều khớp. Một bản cách 25 giờ bị loại. Kết quả là 2.'],
 gap_template:['Thời gian từ lần trùng mẫu gần nhất','Tìm lượt gần nhất có cùng mẫu sau khi thay dãy số. Có thể tìm được mẫu dù chưa có tin trùng nguyên văn. Trả về −1 nếu 24 giờ qua không có lượt phù hợp.','min(t − thời điểm trùng mẫu) · giây','“Mất điện khu 1” đến trước “Mất điện khu 2” đúng 90 giây. Nếu đây là tin cũ duy nhất thì gap_template = 90 và gap_exact = −1.'],
 near_600:['Lượt gửi gần đây trong 10 phút','Đếm mọi nội dung từ thiết bị cách vị trí gửi hiện tại tối đa 300 m. Dùng khoảng cách trên mặt cầu từ hai cặp tọa độ. Vị trí thiết bị có thể khác nơi xảy ra sự việc.','khoảng cách ≤ 300 m · 1 đến 600 giây','Ba tin trong 10 phút ở cách 80, 300 và 301 m. Hai tin đầu được tính. Nếu tin hiện tại thiếu GPS, kết quả là −1.'],
 near_3600:['Lượt gửi lân cận trong 1 giờ','Đo lượng tin quanh thiết bị trong giờ qua, kể cả tin khác nội dung và tin của chính người gửi. Một người gửi ba tin sẽ đóng góp ba lượt.','khoảng cách ≤ 300 m · 1 đến 3.600 giây','Cùng trong bán kính 200 m có 2 tin cách đây 5 phút và 1 tin cách đây 50 phút. near_3600 = 3 và near_600 = 2.'],
 near_exact_3600:['Trùng câu trong bán kính 300 m','Đếm lượt vừa gần về vị trí vừa trùng nguyên văn trong một giờ. Nhiều lượt có thể do gửi lại cùng một sự việc. Biến này không xác định có bao nhiêu người khác nhau.','khoảng cách ≤ 300 m · trùng nguyên văn · 1 giờ','Có hai tin trùng câu ở cách 100 và 450 m cùng một tin khác câu ở cách 50 m. Chỉ tin cách 100 m thỏa cả hai điều kiện, nên kết quả là 1.'],
 near_template_3600:['Trùng mẫu trong bán kính 300 m','So mẫu đã thay dãy số giữa tin hiện tại và các tin lân cận trong một giờ. Bao gồm các tin giống hệt và những tin chỉ khác dãy số.','khoảng cách ≤ 300 m · cùng mẫu · 1 giờ','Tin mới “Ngập ở số 9”. Hai tin “Ngập ở số 8” và “Ngập ở số 9” cách 100 m trong giờ qua cho giá trị 2. Trong đó chỉ 1 tin trùng nguyên văn.'],
 gap_near:['Thời gian từ lượt gần nhất quanh đây','Tính thời gian từ lượt gửi gần nhất trong bán kính 300 m, dù nội dung khác. Trả về −1 nếu không biết vị trí hiện tại hoặc không tìm được lượt lân cận trong một giờ.','min(t − thời điểm gửi trong 300 m) · giây','Một tin cách 50 m đến trước 40 giây và một tin cách 500 m đến trước 5 giây. Lượt mới hơn ở quá xa nên kết quả là 40.'],
 far_exact_3600:['Trùng câu ngoài bán kính 300 m','Đếm lượt trùng nguyên văn ở xa hơn 300 m trong một giờ. Bỏ qua tin cũ thiếu GPS vì không thể xác định xa hay gần. Nếu tin mới thiếu GPS, giá trị là −1.','khoảng cách > 300 m · trùng nguyên văn · 1 giờ','Bốn bản trùng trong giờ qua ở cách 300 m, 420 m, 2 km và một vị trí chưa biết. Chỉ hai bản ở 420 m và 2 km được tính.'],
 no_history:['Cờ thiếu lịch sử người gửi','Tra mã userid trong 24 giờ qua. Cờ 1 chỉ có nghĩa là không có lượt trong cửa sổ này. V7 còn dùng cờ này để chọn ngưỡng quyết định cho nhóm cold hoặc warm.','1 nếu user_86400 = 0, ngược lại bằng 0','Một tài khoản từng gửi tin cách đây 25 giờ và im lặng sau đó thuộc nhóm cold (1). Nếu có thêm một tin cách đây 2 giờ thì chuyển sang warm (0).'],
 user_60:['Số lượt người này gửi trong 1 phút','Đếm mọi tin của cùng userid trong phút gần nhất, dù thay đổi nội dung hay vị trí. Thể hiện nhịp gửi rất ngắn.','cùng userid · 1 đến 60 giây','Người gửi đã gửi tin cách đây 10, 50 và 70 giây. Chỉ hai lượt đầu nằm trong cửa sổ nên kết quả là 2.'],
 user_600:['Số lượt người này gửi trong 10 phút','Đếm tin của riêng người gửi trong 10 phút, bao gồm các lượt trong user_60. So hai cửa sổ để phân biệt các lượt gửi dồn với những lượt rải ra nhiều phút.','cùng userid · 1 đến 600 giây','Có 1 lượt cách đây 20 giây và 3 lượt cách đây 2, 4, 8 phút. user_600 = 4 và user_60 = 1.'],
 user_3600:['Số lượt người này gửi trong 1 giờ','Đo lượng tin của cùng người gửi trong giờ qua. Các tin cùng chủ đề hay khác chủ đề đều được tính. Người gửi khác ở cùng vị trí không làm tăng biến này.','cùng userid · 1 đến 3.600 giây','Trong giờ qua, tài khoản A gửi 3 lượt và tài khoản B gửi 5 lượt. Tin mới của A nhận giá trị 3, kể cả khi hai tài khoản ở cùng địa điểm.'],
 user_86400:['Số lượt người này gửi trong 24 giờ','Tổng số lượt trước đó của cùng userid trong một ngày tính lùi. Đây là mẫu số để tính tỷ lệ lặp user_dup và là cơ sở để xác định có lịch sử hay không.','cùng userid · 1 đến 86.400 giây','Có 1 tin cách 30 phút, 2 tin cách 3 giờ và 3 tin cách 12 giờ. Giá trị là 6. Tin đang xét là lượt thứ 7 và chưa được cộng vào.'],
 user_gap:['Thời gian từ lần gửi trước','Khoảng cách thời gian đến tin gần nhất của cùng userid trong 24 giờ, bất kể nội dung. Nếu không có lịch sử phù hợp thì trả về −1.','min(t − thời điểm cùng người gửi) · giây','Tin vừa đến lúc 10:00:00. Tin liền trước của người này lúc 09:59:26, nên user_gap = 34 giây.'],
 user_dup:['Tỷ lệ lặp trong lịch sử','Đếm số văn bản phân biệt trong các lượt trước của cùng người gửi. Mỗi văn bản chỉ được coi là mới ở lần đầu. Tin hiện tại chưa tham gia phép tính. Khi không có lịch sử, quy ước giá trị bằng 0.','1 − số văn bản phân biệt / số lượt trong 24 giờ','Sáu lượt cũ gồm A, A, B, A, B, A. Chỉ có 2 câu khác nhau. Tỷ lệ lặp là 1 − 2 / 6 = 66,67%, kể cả khi tin mới là C.'],
 user_exact:['Số lượt người này từng gửi đúng câu hiện tại','Đếm tin cũ của cùng userid có nội dung giống hệt tin mới trong 24 giờ. Biến này so với câu hiện tại, còn user_dup chỉ so các câu cũ với nhau.','cùng userid · trùng nguyên văn · 24 giờ','Lịch sử A, A, B, A, B, A cho user_exact = 4 nếu tin mới là A, bằng 2 nếu là B và bằng 0 nếu là C.']
}
const windowsV7=[0,0,0,0,0,0,60,600,3600,86400,86400,600,3600,86400,86400,600,3600,3600,3600,3600,3600,86400,60,600,3600,86400,86400,86400,86400]
function matchedV7(i,r){
 return r.events.filter(e=>{
   if(e.dt>windowsV7[i])return false
   const same=e.text===r.row.text
   if(i<=10)return same
   if(i<=14)return e.template
   if(i<=19)return e.near&&(i===17?same:i===18?e.template:true)
   if(i===20)return e.near===false&&same
   return e.user&&(i!==28||same)
 })
}
function calcV7(i,v,items){
 const r=rec(),s=r.row.text, count=items.length, clock=(Number(r.row.timestamp)+25200)%86400
 if(i===0)return `Ở epoch ${epoch}, Δ = ${numV7(v)}. Áp dụng sigmoid cho Δ được ${pc(sigmoid(v))} spam từ riêng văn bản. Sau khi kết hợp ngữ cảnh và hiệu chỉnh, kết quả là ${pc(out().p)}. Tệp V7 chỉ lưu hiệu hai logit.`
 if(i===1)return `Đếm toàn bộ câu được ${[...s].length} ký tự, trong đó có ${[...s].filter(x=>x===' ').length} dấu cách. XLM-R nhận ${r.ids.length} token kể cả hai token biên.`
 if(i===2)return `Có ${new Set(s).size} ký tự khác nhau trong ${[...s].length} ký tự. Tỷ lệ = ${new Set(s).size} / ${[...s].length} ≈ ${pc(v)}.`
 if(i<5)return `${stamp(r.row.timestamp)} (UTC+7) tương ứng ${fmt(clock)} giây kể từ nửa đêm. ${i===3?'sin':'cos'}(2π × ${fmt(clock)} / 86.400) ≈ ${numV7(v)}.`
 if(i===5)return `Kinh độ ${esc(r.row.longtitude||'trống')}, vĩ độ ${esc(r.row.latitude||'trống')}. ${v?'Thiếu vị trí nên cả sáu biến không gian nhận −1.':'Có đủ tọa độ để đối chiếu với vị trí thiết bị của các lượt trước.'}`
 if(i>=15&&i<=20&&r.ctx[4])return 'Thiếu GPS của tin hiện tại nên kết quả là −1. Không thể kết luận khu vực này có bao nhiêu lượt gửi.'
 if(i===21)return `Có ${count} lượt gửi trước trong 24 giờ. Cờ bằng ${v}, thuộc nhóm ${group()} với ngưỡng ${pc(ep().th[group()],4)} tại epoch ${epoch}.`
 if(i===27)return count?`Trong ${count} lượt cũ có ${new Set(items.map(e=>e.text)).size} câu khác nhau. Tỷ lệ lặp = 1 − ${new Set(items.map(e=>e.text)).size} / ${count} ≈ ${pc(v)}.`:'Không có lượt gửi trước trong 24 giờ. V7 gán 0 để tránh chia cho 0.'
 if([10,14,19,26].includes(i))return count?`Trong ${count} lượt phù hợp, lượt gần nhất là #${items[0].id}. Lấy ${r.row.timestamp} − ${r.row.timestamp-items[0].dt} = ${fmt(items[0].dt)} giây.`:'Không có lượt phù hợp trong khoảng thời gian xét. V7 ghi −1 vì không tính được thời gian chờ.'
 const pattern=[11,12,13,18].includes(i)?`Mẫu đang so sánh là “${esc(s.replace(/\p{Nd}+/gu,'#'))}”. `:''
 return pattern+`Trong ${windowsV7[i]===86400?'24 giờ':windowsV7[i]===3600?'1 giờ':windowsV7[i]===600?'10 phút':'1 phút'} trước tin này, ${count?'có '+count+' lượt thỏa điều kiện':'không có lượt nào thỏa điều kiện'}. Giá trị đưa vào cây là ${v}.`
}
function guidePanel(){
 const i=selectedFeature,k=D.names[i],g=sectionOf(i),r=rec(),m=out(),vs=[m.margin,...r.ctx],v=vs[i],items=matchedV7(i,r)
 const [label,why,rule,example]=guideV7[k], n=m.contrib[i]
 const note=`${g===0?'Một điểm từ XLM-R, độ dài văn bản và tỷ lệ ký tự khác nhau.':g===1?'Thời gian theo UTC+7. V7 dùng GPS để tính khoảng cách, không đưa tọa độ thô vào cây.':(g===5?'Chỉ xét cùng userid. ':g===4?'Xét mọi người gửi. Chỉ tính lượt cũ có GPS. Nếu tin mới thiếu GPS, cả nhóm bằng −1. ':'Xét mọi người gửi. ')+'Tính cả lượt ở đúng đầu cửa sổ, loại mọi lượt cùng giây với tin đang xét. Mỗi lượt chỉ được tính một lần trong từng biến.'}`
 const tabs=sectionsV7.map(([start,name],j)=>`<button data-act="feat${start}" aria-pressed="${g===j}">${name}</button>`).join('')
 const list=D.names.map((key,j)=>sectionOf(j)===g?`<button aria-pressed="${i===j}" data-act="feat${j}"><span>${j+1}</span><code>${key}</code><b>${numV7(vs[j])}</b></button>`:'').join('')
 const detail=items.length?`<details><summary>Xem ${items.length} lượt phù hợp, gần nhất trước</summary>${items.map(e=>`<div class="eventV7"><b>#${e.id} · Trước ${fmt(e.dt)} giây</b> · ${e.user?'Cùng':'Khác'} người gửi · ${e.dist===null?'Thiếu GPS':fmt(e.dist,2)+' m'}<div>${esc(e.text)}</div></div>`).join('')}</details>`:''
 return `<section class="panel guide" id="guideV7">
 <div class="line"><h2>Giải thích 29 đặc trưng</h2><div class="guide-nav"><button data-act="feat${i-1}" aria-label="Biến trước" ${i?'':'disabled'}>${ic('back')}</button><span>${i+1} / 29</span><button data-act="feat${i+1}" aria-label="Biến tiếp theo" ${i===28?'disabled':''}>${ic('next')}</button></div></div>
 <div class="guide-tabs">${tabs}</div>
 <div class="guide-body"><div class="guide-list">${list}
 <div class="guide-note">${note}</div></div>
 <div class="guide-mobile">${select('featureV7','Chọn đặc trưng',Object.fromEntries(D.names.map((key,j)=>[String(j),(j+1)+'. '+key])),String(i))}<div class="guide-note">${note}</div></div>
 <article aria-live="polite"><div class="guide-head"><div><code>${k}</code><h3>${label}</h3></div><strong>${numV7(v)}</strong></div>
 <p>${why}</p><div class="guide-rule"><code>${rule}</code></div>
 <h4>Ví dụ minh họa</h4><p>${example}</p>
 <div class="guide-case"><b>Áp dụng cho tin #${r.id} · Epoch ${epoch}</b><p>“${esc(r.row.text)}”</p>
 <p>${calcV7(i,v,items)}</p>${detail}</div>
 <p class="guide-shap">SHAP = <b>${n>0?'+':''}${fmt(n,5)}</b> · ${n===0?'Đóng góp bằng 0 ở tin này.':'Biến này góp phần làm '+(n>0?'tăng':'giảm')+' điểm thô của cây cho tin này.'} SHAP dùng đơn vị điểm thô trước hiệu chỉnh.</p>
 </article></div></section>`
}
function showFeatureV7(i){
 selectedFeature=i
 if(page!=='features'){go('features');return}
 const y=$('#guideV7').getBoundingClientRect().top
 $('#guideV7').outerHTML=guidePanel()
 if(y<45||y>180)$('#guideV7').scrollIntoView({block:'start'})
 const el=innerWidth<=730?$('#featureV7'):$('.guide-list [aria-pressed=true]')
 el?.focus({preventScroll:true})
}
