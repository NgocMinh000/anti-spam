"""Point-in-time checks with small fabricated vectors, no learning."""
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
# Execute the same two feature cells as in the notebook.
exec((root/'v5/features.py').read_text())
exec((root/'v6/extra.py').read_text())
def row(t,u='aa',x=105,s='abc',lat=20):
    return dict(text=s,longtitude=x,latitude=lat,timestamp=t,userid=u)
def test():
    rows=[row(1),row(1,u='bb'),row(2),row(3,x=None,lat=None),row(86402),row(604801),row(2592001),row(2592004)]
    vectors=np.array([[1.,0.],[0.,1.]]*4,np.float32)
    z=additional(rows,vectors)
    assert np.array_equal(z[:5],additional(rows[:5],vectors[:5]))
    assert np.array_equal(z[0],z[1]) and z[2,0]==1 and z[2,8]==1 and z[2,-1]==0
    assert z[3,-1]==-2 and z[3,7]==-1 and z[4,1]==3 and z[5,0]==4 and z[6,1]==5 and z[7,1]==3
    assert np.array_equal(z,additional([dict(r,userid='uid'+r['userid']) for r in rows],vectors))
    for field in ['label','domain','case','critical','urgency','target']:
        try:parse(dict(rows[0],**{field:1}))
        except ValueError:pass
        else:raise AssertionError('Unexpected extra field')
    print('Time, ID and location tests OK')
if __name__=='__main__':test()