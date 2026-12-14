from v7.features import *
import unittest
def row(ts,x=105,y=20,s='abc 123'):
    return dict(userid='a',text=s,longtitude=x,latitude=y,timestamp=ts)
def check():
    for k in ['domain','content','behavior','urgency','label','event_id','family_id','split']:
        try:parse(dict(row(0),**{k:1}))
        except ValueError:pass
        else:raise AssertionError(k)
    rows=[row(0),row(0),row(60),row(61,s='abc 4'),row(600,106),row(601,None),row(3600),row(86400),row(86401)]
    F=lambda rows:[dict(zip(NAMES[1:],f,strict=True)) for f in stream(rows)]
    a=F(rows)
    assert a[:5]==F(rows[:5]) and a[0]==a[1] and a[1]['near_600']==0
    assert a[2]['exact_60']==2 and a[2]['gap_exact']==60 and a[3]['exact_600']==0 and a[3]['template_600']==3
    assert a[4]['near_600']==0 and a[4]['far_exact_3600']==3
    assert a[5]['missing']==1 and a[5]['near_600']==-1 and a[5]['exact_600']==2
    assert a[6]['near_3600']==4 and a[7]['exact_86400']==6 and a[8]['exact_86400']==5
    assert close(point(0,0),point(0,.0026)) and not close(point(0,0),point(0,.0028))
    b=F([row(0),dict(row(0),userid='b'),row(10),row(12),dict(row(20),userid='z'),row(86413)])
    assert b[0]==b[1] and b[2]['user_exact']==1 and b[2]['user_60']==1
    assert b[2]['near_users']==b[2]['template_users']==2
    assert b[3]['user_dup']==.5 and b[3]['user_gap']==2
    assert b[4]['no_history']==1 and b[4]['template_users']==2
    assert b[5]['no_history']==1 and b[5]['user_gap']==-1
    assert F([dict(r,userid='other') for r in rows])==a
    for bad in ['',None,'  ']:
        try:parse(dict(row(0),userid=bad))
        except ValueError:pass
        else:raise AssertionError('blank userid')
    print('schema / same second / future / template / time boundaries / missing / distance OK')
class Features(unittest.TestCase):
    def test_stream(self):
        check()
