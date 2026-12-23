"""Exercise the Russian building paths through the native BeamNG.Earth exporter."""
import os,sys,tempfile,copy
from pathlib import Path
import prepare
os.environ['BNE_PS_FLATS']='russia'
prepare.build()
sys.path.insert(0,'.runtime/server')
import buildings as b,ruhomes as h,numpy as np,gasstations as gs,rutransit,cdae
b.ps5.ACTIVE.set(True)
def spec(cls,f,size=(34,12),roof='flat'):
    ring=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])*size
    s=b.plan(ring,{'class':cls,'num_floors':f,'height':3*f+(2.5 if roof!='flat' else 0),'roof_shape':roof},lat=55.8,lon=37.6)
    assert s.ru_site
    s.front=0
    return s
def verify(mesh,material):
    p,u,t,m,n,c=mesh[:6]
    assert np.isfinite(p).all() and np.isfinite(u).all() and t.min()>=0 and t.max()<len(p)<57000
    assert material in {n[i] for i in m},(material,{n[i] for i in m})
    with tempfile.TemporaryDirectory() as tmp:
        file=str(Path(tmp)/'sample.cdae')
        b.write(file,mesh)
        assert cdae.read(file)
def build(s,material):
    for lite in (False,True):
        mesh=b.build([(s,0.,.1)],lite)
        verify(mesh,material)
    return mesh[0]
s=spec('school',3,(46,18))
build(s,h.MAT)
s.ru_site=False
assert b.MATERIALS.index(h.MAT) not in b.build([(s,0.,.1)])[3]
s=spec('apartments',7)
for k in range(6):
    seed=next(i for i in range(100000,500000) if i//107%100<38 and i//10007%6==k and i%100>65)
    s.seed=(seed+.1)/1000000007
    build(s,b.works.MAT)
for k in (3,4):
    for f in (4,7):
        s=spec('apartments',f)
        s.historic=2
        s.seed=(100*k+.1)/1000000007
        build(s,b.heritage.MAT)
for k in range(3):
    s=spec('house',2,(12,8),'gabled')
    seed=next(i for i in range(100000,200000) if i%100<60 and i//113%100<36 and i//12011%3==k)
    s.seed=(seed+.1)/1000000007
    p=build(s,b.village.MAT)
    assert len(np.unique(np.round(p[p[:,2]>s.height+.2,2],3)))>=3
for shape in (gs._ROOF,gs.ECA_UNIT,gs.ITA_AWNING):
    for sid in ('A','D'):
        fuel=[dict(id=sid,props=[dict(shape=shape,pos=[12,12,3],scale=[1,1,1],yaw=31)],areas=[{}])]
        old=copy.deepcopy(fuel)
        parts,boxes,col=rutransit.apply(None,[],[],None,(0,0,120,120),None,[],[],[],fuel)
        assert old==fuel
        verify(parts[0][:6],h.MAT)
        verify(parts[0][6],h.MAT)
print('School, six flat modules, four historic cases, three dachas and six station combinations passed')
