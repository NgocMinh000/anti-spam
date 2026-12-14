const dist=['train','calibration','validation','test','all']
const human=['Tập học','Hiệu chỉnh','Validation','Kiểm thử','Toàn bộ']
function training(){
 return title('Huấn luyện V7','Một lần học cho mỗi cửa sổ thời gian, giữ điểm sau từng epoch.',epochBtn())+
 panel('Bốn lần huấn luyện theo thời gian',`<div class="windows">${D.train.map((r,i)=>`<div><span>${fmt(r.fit_n)} tin</span><div><b style="width:${r.fit_n/1000}%">Học</b><i style="width:${i===3?30:15}%">${i===3?'30k':'15k'}</i></div></div>`).join('')}</div><p>Thanh đậm là dữ liệu dùng để học XLM-R. Phần nhạt là các tin tiếp theo được chấm. Ba mốc đầu cho 45.000 điểm ngoài mẫu để học LightGBM. Mốc 70.000 dùng để chấm 10.000 tin hiệu chỉnh, 10.000 validation và 10.000 kiểm thử.</p>`,tag('Tesla T4'))+
 `<div class="cols balanced">${panel('Cross-entropy qua 10 epoch','<div id="loss"></div><div id="legend"></div><p>Đường học đo trên 70.000 tin có dropout. Validation đo khi tắt dropout. Loss giảm trên tập học chưa đủ để kết luận mô hình tổng quát tốt hơn.</p>')}
 ${panel('Cấu hình fine-tune',kv([['Checkpoint','bangta/Scam-detection'],['Khối cập nhật','12 và đầu phân loại'],['Bộ tối ưu','AdamW · decay 0,01'],['Tốc độ học khối 12','0,00003'],['Tốc độ học đầu ra','0,0001'],['Batch tối đa','128 tin'],['Norm gradient tối đa','1'],['Số bước sau 10 epoch',fmt(D.train[3].steps)],['Bộ nhớ GPU cấp phát đỉnh',fmt(D.run.peak_gb,3)+' GB']]))}</div>`+
 panel('Từ điểm ngoài mẫu đến ngưỡng',rowSteps([
 ['XLM-R','Khởi tạo lại mỗi mốc với seed 913 + số lượt học. Embedding và khối 1–11 được lưu đệm FP16. Tối ưu cross-entropy hai lớp.','4 cửa sổ'],
 ['LightGBM','Mỗi epoch học lại cây bằng 29 biến trên các dòng 25.001–70.000. Seed 42, binary, tối thiểu 15 mẫu mỗi lá.','160 cây'],
 ['Hiệu chỉnh','Dùng điểm thô của LightGBM làm biến duy nhất cho hồi quy logistic dùng chung cả hai nhóm.','70.001–80.000'],
 ['Chọn ngưỡng','Tối đa recall theo từng nhóm lịch sử với FPR validation ≤ 0,5%. Nếu hòa, dùng ngưỡng cao hơn.','80.001–90.000'],
 ['Chọn epoch','Tiêu chí chính là AP validation, tiêu chí phụ là TP cao nhất rồi FP thấp nhất. Cả hai chọn epoch 9.','Epoch 9'],
 ['Đánh giá','Giữ nguyên quyết định trong lúc chấm. Tập này đã dùng ở V6, nên V8 thiết kế thêm một lát kiểm thử khác.','90.001–100.000']]),`<a class="btn textbtn" href="#metrics">Xem kết quả ${ic('next')}</a>`)
}
function data(){
 const r=D.stats.all
 return title('Bộ dữ liệu V6','Dữ liệu mô phỏng dùng chung cho V6 và V7. Không chứa hồ sơ người dân thật.',exampleBtn())+
 KP([['Lượt báo tin',fmt(r.n),fmt(r.unique)+' câu khác nhau'],['Spam',pc(r.spam/r.n),fmt(r.spam)+' lượt'],['Người gửi',fmt(r.users),'Mã giả lập cố định'],['Sự việc',fmt(r.events),fmt(r.families)+' họ mẫu']])+
 panel('Phân chia theo thời gian',tbl(['Phần','Tổng','Hợp lệ','Spam','Câu khác nhau','Người gửi','Sự việc','Thiếu GPS','Rất khẩn'],dist.map((k,i)=>{const q=D.stats[k];return [human[i],...[q.n,q.n-q.spam,q.spam,q.unique,q.users,q.events,q.missing,q.critical].map(x=>fmt(x))]}))+'<p>Không giao nhau giữa các phần về sự việc, họ mẫu và câu chuẩn hóa. Một người gửi có thể xuất hiện ở nhiều phần. Tổng người gửi là số mã riêng biệt.</p>')+
 `<div class="cols balanced">${panel('Bảy lĩnh vực',tbl(['Lĩnh vực','Hợp lệ','Spam','Tổng'],domains.map((n,i)=>{const g=ep().test.slices['domain'+(i+1)];return [n,...[g.legit,g.spam,g.n].map(x=>fmt(x*10))]}),'domains')+'<p>Mỗi khối 5.000 tin có cùng tỷ trọng từng lĩnh vực và nhãn. Các thông tin này chỉ dùng để sinh dữ liệu và kiểm toán.</p>')}
 ${panel('Kịch bản mô phỏng',tbl(['Kịch bản','Số lượt','Tỷ trọng'],Object.entries(r.cases).sort((a,b)=>b[1]-a[1]).map(([k,n])=>[groups.cases['case_'+k],fmt(n),pc(n/r.n)])))}</div>`+
 panel('Quy ước gán nhãn','<p>Lời rao, quảng cáo lẫn trong phản ánh và chuỗi nhiễu được gán spam. Trong kịch bản phát tán, hai lượt đầu giữ nhãn hợp lệ và từ lượt thứ ba là spam. Các kịch bản gửi lại, bổ sung, trích dẫn để trình báo, nhiều người cùng báo vẫn hợp lệ.</p><p>Đây là quy ước của bộ sinh dữ liệu. Mô hình không biết mã sự việc, thứ tự trong sự việc, lĩnh vực hay mức khẩn. Một văn bản giống hệt nhau vẫn có thể có nhãn khác nhau. Các chỉ số trên tập mô phỏng không cho biết xác suất một vụ việc là có thật.</p>')
}
function v8(){
 return title('Thử nghiệm V8','Thiết kế trong notebook Colab T4. Chưa có kết quả huấn luyện V8 trong dự án.',`<a href="../AntiSpam_V8_Recall_T4.ipynb" download class="btn dark">${ic('download')} Notebook V8</a>`)+
 panel('Mục tiêu kiểm thử','<p>Trên cùng 10.000 lượt mô phỏng mới, phương án được chốt trước phải phát hiện nhiều spam hơn cả hai đối chứng V7 tại epoch 5 và 6, đồng thời giữ dưới 0,5% báo nhầm.</p><div class="explain">Tối đa 30 FP trên 6.200 tin hợp lệ. 31 FP bằng đúng 0,5% nên không đạt. Không dùng test để thay ngưỡng.</div>',tag('Chưa chạy','warn'))+
 panel('23 cấu hình dự kiến',tbl(['Nhánh','Thay đổi','Epoch','Seed','Số cấu hình'],[
 ['Legacy','Tái tạo kiến trúc V7, 29 biến, sigmoid chung','2, 5, 6','913',3],['Guard','Giữ điểm legacy và chọn ngưỡng dự phòng','5, 6','913',2],['Augmented','Tăng cường 1.050 cặp câu gần nghĩa, khác mục đích','5, 6','3 seed',6],['History','Mở rộng từ 29 lên 41 biến','5, 6','3 seed',6],['Stack','Logistic tách nhóm, đầu vào gồm điểm thô và Δ logit kẹp trong [−8, 8]','5, 6','3 seed',6]],'texttable'))+
 panel('Phần thay đổi so với V7',rowSteps([
 ['Dữ liệu','70.000 tin gốc cộng 2.100 câu chỉ dùng cho mạng văn bản. Nhóm 5 và 6 mỗi nhóm thêm 450 câu, các nhóm khác thêm 240.','72.100 ví dụ'],
 ['Lịch sử','Bổ sung số lần lặp mẫu trong 10, 30, 120, 300, 900 giây, khoảng cách tối thiểu và trung bình, Jaccard trigram lớn nhất, quan hệ chuỗi con, chênh lệch độ dài, số người gần đó và số mẫu riêng. Tra tối đa 24 lượt gần nhất trong 1 giờ cho nhánh bổ sung của người gửi.','+12 biến'],
 ['Ngưỡng','Trong từng nhóm, FPR gộp validation ≤ 0,35%, mỗi nửa thời gian < 0,5%. Tối đa TP trong giới hạn này.','Warm / Cold'],
 ['Ổn định','Chạy 913, 2027 và 4103. Xếp hạng theo TP thấp nhất qua ba seed, TP trung bình, FP tệ nhất thấp hơn, AP trung bình rồi epoch sớm và tên phương án.','Seed chính 913'],
 ['Tập mới','10.000 lượt, 6.811 câu khác nhau và 4.819 mã người gửi. Tách khung câu, vẫn chung cơ chế sinh hành vi. Chưa có số đo GPU từ V8.','3.800 spam']]))
}
function compareRecord(){
 const m=out(),r=rec(),top=m.contrib.slice(0,-1).map((x,i)=>[x,i]).sort((a,b)=>Math.abs(b[0])-Math.abs(a[0]))[0]
 return panel('Vì sao bản ghi #'+r.id+(m.hit?' bị gắn cờ?':' được giữ lại?'),
 `<p>Với riêng văn bản, xác suất spam là <b>${pc(sigmoid(m.margin))}</b>. Sau khi ghép ngữ cảnh và hiệu chỉnh, xác suất là <b>${pc(m.p)}</b>, ${m.hit?'đạt hoặc vượt':'thấp hơn'} ngưỡng ${pc(ep().th[group()],4)}. Biến đóng góp mạnh nhất vào điểm thô của cây là <code>${D.names[top[1]]}</code> (${desc[top[1]].toLowerCase()}). Biến này ${top[0]<0?'làm giảm':'làm tăng'} điểm thô ${fmt(Math.abs(top[0]),4)} so với phần còn lại của phân rã SHAP.</p>
 <p>Lĩnh vực kiểm toán · ${domains[r.domain-1]}. Nhãn mô phỏng · <b>${r.label?'Spam':'Hợp lệ'}</b>. ${r.case==='burst'?'Trong chuỗi phát tán này, hai lượt đầu hợp lệ. Lượt này đứng thứ '+r.order+'.':''}</p>
 <details><summary>So sánh cùng tin qua 10 epoch</summary>${tbl(['Epoch','Δ logit','XLM-R riêng','Điểm thô','Sau hiệu chỉnh','Ngưỡng','Quyết định'],r.by.map((o,i)=>[i+1,fmt(o.margin,5),pc(sigmoid(o.margin)),fmt(o.raw,5),pc(o.p,4),pc(D.epochs[i].th[group()],4),o.hit?'Nghi spam':'Giữ lại']))}</details>`,
 `<a class="btn textbtn" href="#features">Xem 29 biến ${ic('next')}</a>`)
}
