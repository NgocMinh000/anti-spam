from pathlib import Path
import ast,re,csv,json,hashlib
p=Path('KIEN-TRUC-V5-USERID.md')
s=p.read_text()
s=s.replace('Ghép đặc trưng ẩn danh cùng hàng','Ghép thống kê lịch sử cùng hàng').replace('xác suất đã hiệu chỉnh của bản `text` và xác suất của `stream`','xác suất đã hiệu chỉnh của bản `text` ở V4 và xác suất của `personal`').replace('học lại ba cây ghép','học lại ba mô hình ghép').replace('cả ba cây ghép','cả ba mô hình ghép').replace('Đã nạp lại ba cây','Đã nạp lại ba mô hình cây')
for f in ['inputs.csv','batch.npz','AntiSpam_V5_UserHistory.zip']:
 assert hashlib.sha256(Path('artifacts/v5',f).read_bytes()).hexdigest() in s
for i in Path('v5').glob('*.py'):ast.parse(i.read_text())
for l in re.findall(r'\]\(([^)]+)\)',s): assert l.startswith(('https','#')) or Path(l).exists(),l
def fmt(v):return format(int(float(v)),',').replace(',','.')
for row in list(csv.DictReader(open('artifacts/v5/budget.csv'))):
 ln=next(l for l in s.split('### 9.3.')[1].splitlines() if l.startswith('| '+fmt(row['k'])+' |'))
 assert fmt(row['tp'])+' / '+fmt(row['fp'])==ln.split('|')[['stream','personal','history'].index(row['model'])+2].strip(),row
for row in list(csv.DictReader(open('artifacts/v5/metrics.csv'))):
 if row['split']=='test':assert ' | '.join(fmt(row[k]) for k in ['tp','fp','tn','fn']) in s.replace('**','')
for i in range(1,13):assert s.count(f'id="s{i}"')==1
for table in re.findall(r'(?:^\|.*\n)+',s,re.M):
 assert len(set(l.count('|') for l in table.splitlines()))==1,table
for block in re.findall(r'```json\n([^\x60]+)```',s):
 assert list(json.loads(block))==['text','longtitude','latitude','timestamp','userid']
assert s.count('mermaid')==6 and s.count(chr(96)*3)==24
print('OK',len(s.splitlines()),p.stat().st_size)
print(s[s.index('**Bước E.'):s.index('### 10.2.')])
print(s[s.index('### 1.1.'):s.index('### 1.2.')])
p.write_text(s)
r=Path('README.md')
t=r.read_text()
if p.name not in t:
 start,rest=t.split('\n',1)
 r.write_text(start+'\n\n**[V5 · Năm trường đầu vào và lịch sử theo userid]('+p.name+')** · [CSV không kèm nhãn](artifacts/v5/inputs.csv) · [Colab](https://colab.research.google.com/drive/1_x391L8OSe_SjGJHBkjpKw0DnZ6s96hX). V4 là đối chứng khi không có mã người gửi.\n'+rest)