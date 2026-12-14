"""Markdown tables from verified Colab artifacts."""
from pathlib import Path
import csv,json
out=Path(__file__).resolve().parents[1]/'artifacts/v7/run'
def read(file):
    with (out/file).open() as f:return list(csv.DictReader(f))
def num(x,n=4):return f'{float(x):.{n}f}'.replace('.',',')
def pct(x):return num(100*float(x),2)+'%'
rows=read('comparison.csv')
pick=json.loads((out/'selection.json').read_text())
validation={r['model']:r for r in rows if r['split']=='validation'}
test={r['model']:r for r in rows if r['split']=='test'}
slices={(r['model'],r['group']):r for r in read('slices.csv') if r['split']=='test'}
paired=read('paired.csv')
def table(headers,vals):
    return '\n'.join(['| '+' | '.join(map(str,x))+' |' for x in [headers,['---']+['---:']*(len(headers)-1),*vals]])
def epoch(k):return str(int(k[1:]))
def marks(k):
    tags=[]
    if k=='E02':tags.append('đối chứng')
    if k==pick['best_ap']:tags.append('AP')
    if k==pick['best_recall']:tags.append('recall')
    return epoch(k)+(' · '+', '.join(tags) if tags else '')
def tables():
    indicators=[]
    test_rows=[]
    for k,r in test.items():
        v=validation[k]
        indicators.append([epoch(k),num(r['train_ce']),num(v['neural_ce']),num(v['neural_ap']),num(v['ap']),
            pct(v['recall']),pct(v['fpr']),num(v['warm_th']),num(v['cold_th'])])
        test_rows.append([marks(k),r['tp'],r['fp'],pct(r['recall']),pct(r['precision']),pct(r['fpr']),
            num(r['ap']),r['top2000'],r['critical_fp']])
    first=table(['Epoch','CE học','CE val','AP XLM-R','AP kết hợp','Recall','FPR','Ngưỡng có LS','Ngưỡng thiếu LS'],indicators)
    second=table(['Epoch','TP','FP','Recall','Precision','FPR','AP','Top 2.000','FP rất khẩn'],test_rows)
    keys=list(dict.fromkeys(['E02','E05','E06',*pick['kept'],'E10']))
    groups=[('domain'+str(i+1),t) for i,t in enumerate(['1 · Trật tự công cộng','2 · Điều kiện ANTT cơ sở','3 · Tệ nạn xã hội',
        '4 · Nghi chứa chấp, truy nã','5 · Vũ khí, vật liệu nổ, công cụ hỗ trợ','6 · Lừa đảo, ép giá du khách','7 · Khác'])]
    groups.extend([('first6','Gộp 1–6'),('warm','Có lịch sử 24 giờ'),('cold','Thiếu lịch sử 24 giờ'),
        ('critical','Rất khẩn'),('retry','Gửi lại sau lần đầu'),('critical_retry','Gửi lại rất khẩn')])
    def counts(r):return r['tp']+' / '+r['fp']
    domains=table(['Nhóm','Spam','Hợp lệ']+['Epoch '+epoch(k) for k in keys],
        [[label,slices['E02',g]['spam'],slices['E02',g]['legit']]+[counts(slices[k,g]) for k in keys] for g,label in groups])
    diff=table(['Epoch','So với epoch 2','Thêm','Mất','Chênh lệch (đpt)','Khoảng 95% (đpt)'],
        [[epoch(x['model']),x['metric'].upper(),x['added'],x['removed'],num(float(x['delta'])*100,2),
          '['+num(float(x['lo'])*100,2)+' đến '+num(float(x['hi'])*100,2)+']'] for x in paired if x['model'] in keys and x['model']!='E02'])
    return first,second,domains,diff
if __name__=='__main__':print('\n\n'.join(tables()))
