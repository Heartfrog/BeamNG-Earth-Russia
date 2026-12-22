import sys,os,tempfile
from pathlib import Path
sys.path.insert(0,'.runtime/server')
os.environ['BNE_PS_FLATS']='russia'
import numpy as np
import buildings as b,geodesy,sidewalks as sw,rudetail as r,cdae,streetkit as st,blockworker
from collections import Counter
for city,y,x in [('Moscow',55.75,37.62),('Yakutsk',62.03,129.73),('Sochi',43.59,39.73)]:
 rows=[['deciduous',i,1,2,30,1,8,.3] for i in range(1001)]
 keys={tuple(row[1:5]):i//2 for i,row in enumerate(rows[:-1])}
 r.plant(rows,keys,geodesy.EnuFrame(y,x),(0,0,256,256))
 assert rows[-1][0]=='deciduous' and all(rows[i][0]==rows[i+1][0] for i in range(0,1000,2))
 print(city,Counter(p[0] for p in rows))
with tempfile.TemporaryDirectory() as td:
 path=str(Path(td)/'test.cdae')
 walk=dict(pts=np.array([[3.,8.,0.],[12.,8.,0.],[22.,8.,0.]]),w=2.,side=1,caps=(True,True),ru_kerb=True)
 for surf in ('slabs','light_asphalt'):
  walk['fid']=next(i for i in range(500) if r.paving(dict(walk,fid=i))==surf)
  assert not r.paving(dict(walk,surface='brick'))
  def build(w):
   m=sw.Builder((0,0,0),collision=True)
   m.add_walk(w,2.)
   m.write_collision(path)
   return m,Path(path).read_bytes()
  old,col=build(dict(walk,ru_kerb=False))
  m,now=build(walk)
  assert col==now
  m.write(path)
  names=[a['name'] for a in cdae.read(path)['materials']]
  print(names)
  assert 'bne_eu_walk_'+surf in names
 for k in (10000,10200):
  for lite,col in ((False,False),(True,False),(False,True)):
   mesh=st.mesh([('court',np.zeros(2),np.array([1.,0]),8,0,k)],b.Mesh,b.MATERIALS,lite=lite,collision=col)
   assert np.isfinite(mesh[0]).all() and mesh[2].max()<len(mesh[0])
   b.write(path,mesh,collision_only=col)
   assert cdae.read(path)
print('Neighbourhood checks passed')
