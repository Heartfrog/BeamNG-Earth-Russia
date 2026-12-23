"""Run offline with the same native road specs and sign writer as BeamNG.Earth."""
import sys,tempfile,json
from pathlib import Path
import prepare
prepare.build()
sys.path.insert(0,'.runtime/server')
import numpy as np,roads,geodesy,signmesh,cdae,highwaydetail as hd

RU=geodesy.EnuFrame(55.75,37.62)
BY=geodesy.EnuFrame(53.9,27.56)
NORTH=geodesy.EnuFrame(62.,129.7)
box=(-10,-30,1010,35)
base=roads.Spec(8.,'paved',False,'trunk',False)
line=np.array([[0.,0.,0.],[1000.,0.,0.]])
def plan(frame=RU,bounds=box,spec=base,path=line,props=(),rails=(),decks=(),more=(),ground=lambda xy:xy[:,0]*.01):
    return hd.plan(frame,bounds,[('stretch',spec,path,None),*more],props,rails,decks,[],ground)
def coords(jobs):
    return sorted(tuple(p) for _,p,*_ in jobs)
a=plan()
print('Straight road',len(a))
assert 38<=len(a)<=42
assert all(np.isclose(p[2],p[0]*.01) and p[1]*d[0]<0 for _,p,d,*_ in a)
assert coords(a)==coords(plan(path=line[::-1]))
assert coords(a)==coords(plan(bounds=(-10,-30,500,35))+plan(bounds=(500,-30,1010,35)))
for frame,cc in [(RU,'RU'),(BY,'BY')]:
    assert plan(frame) and all(k==hd.PROFILES[cc] for _,_,_,k,_ in plan(frame))
for lat,lon in [(52.23,21.01),(54.69,25.28),(47.01,28.86)]:
    assert not plan(geodesy.EnuFrame(lat,lon))
for params in [dict(urban=True),dict(cls='residential'),dict(link=True),dict(kind='gravel'),dict(kmh=40),dict(oneway=True,dir=0)]:
    assert not plan(spec=base._replace(**params))
for direction in (1,-1):
    sp=base._replace(cls='motorway',oneway=True,dir=direction)
    jobs=plan(spec=sp)
    assert len(jobs)*2==len(a)
    assert all(p[1]*direction<0 for _,p,*_ in jobs)
snow=plan(NORTH)
assert any(k=='snow' for k,*_ in snow)
x,y,z=a[0][1]
rail=[0,x,y,z,0,1,1,0,1,0,0,0,1,0,0,0,1]
assert len(plan(rails=[rail]))==len(a)-1
assert len(plan(props=[['eu_marker_red_black',x,y,z]]))<len(a)
crossing=np.array([[x,-100,0],[x,100,0]])
assert len(plan(more=[('junction',base._replace(cls='service'),crossing,None)]))==len(a)-2
assert len(plan(decks=[dict(n=crossing,w=7)]))==len(a)-2
assert not plan(ground=lambda q:np.full(len(q),np.nan))
assert not plan(ground=lambda q:q[:,1]*2)
theta=np.linspace(0,1.5,55)
curve=np.column_stack([90*np.sin(theta),90*(1-np.cos(theta)),theta*0])
bends=plan(path=curve,bounds=(-10,-30,150,150))
assert any(k=='bend' for k,*_ in bends)
assert all(d[0]*p[0]+d[1]*(p[1]-90)<2 for k,p,d,*_ in bends)
old=signmesh.Mesh((*box[:2],0))
old.box(signmesh.METAL,[0.,0.,0.],[.1,.1,1.])
prior=list(old.t)
records=[{'original':True}]
batch=hd.append([(old,records)],a+snow+bends+plan(BY),box)
assert batch[0][1]==records and old.t[:len(prior)]==prior
assert len(old.p)<60000 and max(map(max,old.t))<len(old.p)
with tempfile.TemporaryDirectory() as td:
    batch=hd.append(None,a,roads.tile_bbox(0,0))
    name,_=roads.write_tile(td,'/tiles','sample',0,0,[],signs=batch)
    tile=json.loads((Path(td)/Path(name).name).read_bytes())
    assert (Path(td)/Path(tile['signs']['shape']).name).is_file()
    assert tile['regionalSigns']==[]
    for m in (old,hd.append(None,a,box)[0][0]):
        path=str(Path(td)/'signs.cdae')
        assert m.write(path)
        assert hd.MATERIAL in [row['name'] for row in cdae.read(path)['materials']]
print('Highway coverage, country, direction, ground, exclusion, batching and export passed')
