import sys,os,math
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,'.runtime/server')
os.environ['BNE_PS_FLATS']='russia'
import buildings as b,runetwork as net,geodesy,furniture as f,rutransit as ru,metro,russian
frame=geodesy.EnuFrame(55.75,37.6)
def ground(lat,lon):return np.zeros_like(lat)
def pole(x):return [net.STYLE.group,x,30.,0.,90.,1.,8.5,0.]
def work(w,rows,box=(0,0,256,256),rings=(),decks=(),elev=ground):
 net.repair(w,rows,box,rings,decks,frame,elev)
def span(a,c):
 return f.with_ends(f.wire_lines([a[1:5],c[1:5]],net.STYLE.wire_anchors,.017),a,c)
rows=[pole(x) for x in (10,50,90,130,210,250,290,330,370,410,450,490)]
pairs=[]
for i in range(2):
 box=(256*i,0,256*i+256,256)
 w=net.Network()
 for r in rows:w.remember(r,box)
 owned=rows[6*i:6*i+6]
 w.extend(span(*owned[:2]))
 w.extend(span(*owned[-2:]))
 work(w,owned,box)
 assert len(w)%3==0
 for wire in w[::3]:
  a,c=f.wire_ends(wire)
  pairs.append(tuple(sorted([a[1],c[1]])))
print('original spans 4, new',len(pairs),pairs)
assert sorted(pairs)==[(a[1],c[1]) for a,c in zip(rows,rows[1:])]
w=net.Network()
w.extend(span(*rows[:2]))
work(w,rows[:1])
assert not w
work(w,rows[:2],rings=[np.array([[20.,20.],[35.,40.]])])
assert not w
work(w,rows[:2],decks=[dict(n=[[25,0,0],[25,60,0]],w=5)])
assert not w
work(w,rows[:2],elev=lambda lat,lon:ground(lat,lon)+4)
assert not w
w.incoming.add(((10,30),(50,30)))
work(w,rows[:2])
assert not w
for y,x,r in russian.HUBS:assert not russian.older_area(y,x)
def spec(y,x):
 return b.plan(np.array([[45.,80.],[95.,80.],[95.,93.],[45.,93.]]),{'class':'apartments','num_floors':9,'height':27,'roof_shape':'flat'},lat=y,lon=x)
s=spec(56.86,35.91)
assert s.ru_older and not spec(55.75,37.62).ru_older and not spec(52.52,13.4).ru_older
assert b.ps5.eligible(s,0,.1)
def count(s):
 rng=np.random.default_rng(123)
 result=0
 for seed in rng.random(5000):
  s.seed=seed
  result+=metro.choose(s) is not None
 return result
town=count(s)
city=count(spec(55.75,37.62))
print('Modern 9 storey choices in Tver and Moscow',town,city)
assert 0.28<town/city<.42
def sample(module):
 counts=[0,0]
 for k in range(100):
  s.seed=(k+.1)/1000000007
  jobs=module.courtyard([(s,0,0)],[],np.zeros(2),np.full(2,256),frame,ground,[],[],[],[])
  counts[0]+=len(jobs)
  counts[1]+=sum(bool(j[-1]%4) for j in jobs)
 return counts
assert sample(ru)==[54,30]
import copy
s.seed=5.1/1000000007
s2=copy.deepcopy(s)
s2.ring+=100
jobs=ru.courtyard([(s,0,0),(s2,0,0)],[],np.zeros(2),np.full(2,256),frame,ground,[],[],[],[])
assert len(jobs)==2 and not jobs[1][-1]%4
from unittest.mock import patch
import mappedpoles
def mapped(xs,with_line,wood=False):
 lat,lon,_=frame.enu_to_geodetic(np.array(xs,dtype=float),np.full(len(xs),30.),0.)
 pts=np.column_stack((lon,lat))
 features=SimpleNamespace(kind=[1]*len(xs)+[2],attrs={},parts=lambda i:[[pts if i==len(xs) else pts[i:i+1]]])
 records=[(str(i),features,i,'power_pole',{'material':'wood'} if wood and i==0 else {}) for i in range(len(xs))]
 if with_line:records.append(('line',features,len(xs),'minor_line',{}))
 w=net.Network()
 placed=[]
 box=(0,0,256,256)
 with patch.object(mappedpoles,'_records',return_value=records):
  mappedpoles.place(frame,box,[],ground,placed,w,None,everywhere=True)
 work(w,placed)
 return len(w)
assert mapped([20,140],True)==3
assert mapped([20,140],True,True)==3
assert mapped([20,60,100,140],False)==9
print('Mapped long spans, mixed supports and unmarked directions passed')
