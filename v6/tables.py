from verify import *
out=data/'run'
comp=table(out/'comparison.csv')
slices={(r['model'],r['group']):r for r in table(out/'slices.csv') if r['split']=='test'}
def pc(z):return f'{100*float(z):.2f}%'.replace('.',',')
def num(z):return f'{int(z):,}'.replace(',','.')
def dec(z):return f'{float(z):.4f}'.replace('.',',')
def line(*parts):return '| '+' | '.join(map(str,parts))+' |'
def start(*cols):return [line(*cols),line('---',*(['---:']*(len(cols)-1)))]
head=start('Mô hình','TP','FP','Bỏ lọt','Precision','Recall','FPR','AP','Nhầm rất khẩn')
for r in comp:
    head.append(line(r['model'],num(r['tp']),r['fp'],num(r['fn']),pc(r['precision']),pc(r['recall']),pc(r['fpr']),dec(r['ap']),r['critical_fp']))
names=['V6.'+str(i) for i in range(6)]
domains=start('Nhóm','Spam','Hợp lệ',*names)
for k,lbl in [('domain_1','1 · Trật tự công cộng'),('domain_2','2 · Điều kiện ANTT'),('domain_3','3 · Tệ nạn'),('domain_4','4 · Nghi chứa chấp'),('domain_5','5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ'),('domain_6','6 · Ép giá, lừa du khách'),('domain_7','7 · Khác'),('first6','Gộp 1–6'),('new','Không có lịch sử 24 giờ'),('returning','Có lịch sử 24 giờ'),('missing','Thiếu GPS')]:
    r=slices['V6.2',k]
    domains.append(line(lbl,num(r['spam']),num(r['legit']),*[slices[z,k]['tp']+' / '+slices[z,k]['fp'] for z in names]))
cases=start('Nhóm','Tổng','Đo',*names)
for k,lbl,metric in [('ad','Quảng bá, lừa đảo, thử','tp'),('disguise','Tin quảng bá ghép câu báo','tp'),('noise','Nhiễu','tp'),('burst_spam','Phát tán từ lượt thứ ba','tp'),('burst_early','Hai lượt đầu chuỗi phát tán','fp'),('report','Báo đơn','fp'),('brief','Ngắn hoặc ngoài phạm vi','fp'),('quoted','Trích dẫn quảng cáo','fp'),('legit_retry','Gửi lại sau lần đầu','fp'),('update_later','Bổ sung sau lần đầu','fp'),('many_later','Nhiều người báo sau lần đầu','fp'),('critical','Rất khẩn','fp'),('critical_retry','Rất khẩn gửi lại','fp')]:
    cases.append(line(lbl,num(slices['V6.2',k]['n']),metric.upper(),*[slices[z,k][metric] for z in names]))
print('\n'.join(head+['']+domains+['']+cases))
