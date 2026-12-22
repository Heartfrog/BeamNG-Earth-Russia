import os,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,'.runtime/server')
os.environ['BNE_PS_FLATS']='russia'
import buildings as b,geodesy,rutransit as ru,poleprofiles as pp,furniture,sidewalks,cdae,blockworker
frame=geodesy.EnuFrame(55.75,37.6)
lines=[(np.array([[0.,y],[256.,y]]),3.5,'residential',town) for y,town in [(25,True),(205,False)]]
props=[['busshelter_it',35.,31.,.29,90.,1,3,0],['busshelter_it',20.,199.,.29,270.,1,3,0],['bin',125.,99.]]
jobs,ids=ru.stops(props,lines,frame,np.zeros(2))
assert [j[0] for j in jobs]==['urban','rural']
assert jobs[0][2][0]>.99 and jobs[1][2][0]<-.99
s=SimpleNamespace(ru_site=True,cls='apartments',floors=6,seed=.000000005,ring=np.array([[45.,80.],[95.,80.],[95.,93.],[45.,93.]]))
items=[(s,0,0)]
def ground(x,y):return np.zeros_like(x)
box=(0,0,256,256)
bld=ru.apply(None,props,lines,frame,box,ground,items,[s.ring],[])
assert len(props)==1 and len(bld[1])==3
assert not ru.courtyard(items,lines,np.zeros(2),np.array([256,256]),frame,ground,[],[[0,0,0,256,256,10]],[],[])
with tempfile.TemporaryDirectory() as td:
 path=str(Path(td)/'sample.cdae')
 for i,m in enumerate([bld[0][0],bld[0][0][-1],bld[2]]):
  assert np.isfinite(m[0]).all() and m[2].max()<len(m[0])
  b.write(path,m,collision_only=i==2)
  assert cdae.read(path)
  print('triangles',len(m[2]))
 packed=ru.apply((bld[0]*4,bld[1],bld[2]),[['busshelter',45.,33.,.2,90.]],lines,frame,box,ground,[],[],[])
 assert len(packed[0])==4 and len(packed[0][-1][0])>len(bld[0][0][0])
 b.write(path,packed[0][-1])
 walk=sidewalks.Builder((0,0,0),collision=True)
 walk.add_walk(dict(pts=np.array([[3.,8.,0.],[12.,8.,0.],[22.,8.,0.]]),w=2.,side=1,caps=(True,True),ru_kerb=True),2.)
 walk.write(path)
 assert 'bne_bld_fac_white' in [m['name'] for m in cdae.read(path)['materials']]
 walk.write_collision(path)
style=pp.selector(None,frame)(1,0,0,0)
assert style==pp.RU_CONCRETE
assert pp.selector(None,geodesy.EnuFrame(51.5,-.1))(1,0,0,0)==pp.STOCK
w=furniture.wire_lines([(0,0,0,0),(0,36,0,0)],style.wire_anchors,style.wire_radius)
assert len(w)==3 and all(x[:,2].min()<x[0,2] for x,r in w)
print('Transit checks passed')
