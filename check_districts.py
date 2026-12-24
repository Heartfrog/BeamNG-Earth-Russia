"""Local geometry and placement regression fixtures for both sidewalk pipelines."""
import sys,tempfile
from pathlib import Path
from types import SimpleNamespace
import prepare
prepare.build()
sys.path.insert(0,'.runtime/server')
import numpy as np,geodesy,roads,sidewalks as sw,districts as ds,ruverge as rv,districtmesh as dm,cdae
def grass_ids(builder):
    grass={sw.MATERIALS[rv.LAWN],*rv.SURFACES[:2],*rv.SURFACES[4:]}
    return [i for i,name in enumerate(builder.materials) if name in grass]
box=(-10,-50,142,50)
ru=geodesy.EnuFrame(55.753,37.621)
by=geodesy.EnuFrame(53.904,27.557)
assert ds.region(geodesy.EnuFrame(52.23,21.01),box) is None
def ring(y):
    return np.array([[0.,y],[130,y],[130,y+np.sign(y)*10],[0,y+np.sign(y)*10]])
def walk(side,fid=12):
    x=np.arange(0.,131.,2.)
    return dict(fid=fid,side=side,w=2.5,pts=np.column_stack([x,side*np.full_like(x,5.25),x*.012]),
                caps=(True,True),ramps=[(38.,42.)])
def fixture(frame,walks,near=10,props=(),widen=False):
    items=[(SimpleNamespace(cls='apartments',floors=8,ring=ring(-23)-box[:2]),None,None)]
    walls=[ring(near),ring(-23)]
    lines=[(np.array([[0.,0.],[130.,0.]]),4.,'residential',True),
           (np.array([[60.,-12.],[60.,-3.]]),1.,'footway',True)]
    district=ds.District(frame,box,ds.region(frame,box),walls,items,props,lines)
    rv.prepare(walks,[dict(n=[[85,-12],[85,12]],w=5)],props,frame,district)
    if widen:rv.boulevard(walks,list(props),frame,box,lambda a,b:a*0,walls,lines)
def render(w):
    b=sw.Builder((*box[:2],0),collision=True)
    b.add_walk(w,2.5)
    for p,t,uv,m in (b.arrays(),b.col.arrays()):
        assert t.max()<len(p) and np.isfinite(p).all() and np.isfinite(uv).all()
        assert len(t)==len(m) and m.max()<len(b.materials)
    return b
for frame,cc in ((ru,'RU'),(by,'BY')):
    for sw.V2 in (True,False):
        a,b=walk(1),walk(-1)
        fixture(frame,[a,b],props=[['busshelter_it',106,-5,0]],widen=True)
        assert a['district']=='historic' and b['district']=='residential'
        assert any(lo<60<hi for lo,hi in b['ru_cuts'])
        assert any(lo<106<hi for lo,hi in b['ru_cuts'])
        assert a['district_rates'][0]==0 and a['district_paving'] in ds.PROFILES[cc].paving
        assert 'ru_extra' in a
        print(cc,sw.V2,a.get('district_seats'),a['district_paving'])
        centre=render(a)
        p,t,uv,m=centre.arrays()
        used={centre.materials[i] for i in np.unique(m)}
        print(used)
        assert dm.MATERIAL in used and 'bne_eu_walk_'+a['district_paving'] in used
        assert rv.METAL not in used and not np.isin(m,grass_ids(centre)).any()
        assert np.isclose(centre.col.arrays()[0][:,1].max(),p[:,1].max())
        assert all(abs(q-40)>=6 and abs(q-85)>6 for q,k in a['district_seats'])
        assert any(k==ds.PROFILES[cc].lamp for q,k in a['district_seats'])
        with tempfile.TemporaryDirectory() as td:
            path=str(Path(td)/'centre.cdae')
            centre.write(path)
            assert dm.MATERIAL in [v['name'] for v in cdae.read(path)['materials']]
            centre.write_collision(path)
            assert cdae.read(path)
        residential=render(b)
        rp,rt,_,rm=residential.arrays()
        assert dm.MATERIAL in residential.materials
        turf=rp[rt[np.isin(rm,grass_ids(residential))],0]+box[0]
        assert len(turf) and not ((turf.min(1)<61)&(turf.max(1)>59)).any()
        avenue=walk(1)
        fixture(frame,[avenue],near=15)
        assert avenue['district']=='avenue'
        roads.drape_walks(frame,lambda a,b:a*0,[a,b],lambda x,y:.01*x)
        for w in [a,b]:
            draped=render(w)
            pts,faces,_,material=draped.arrays()
            feet=pts[faces[material==draped.materials.index(dm.MATERIAL)]]
            assert abs((feet[:,:,2]-.01*(feet[:,:,0]+box[0])).min())<.2
        for opts in [dict(mapped=True),dict(surface='brick'),dict(median=True),dict(detached=True),dict(town_mat=13)]:
            w=dict(walk(1),**opts)
            fixture(frame,[w])
            assert 'district' not in w and rv.choice(w,2.5) is None
        blocked=walk(1)
        fixture(frame,[blocked],props=[['pole',x,4.5,0] for x in range(131)])
        assert 'district_seats' not in blocked
other=walk(1)
fixture(geodesy.EnuFrame(56.4,37.62),[other])
assert other['district']=='frontage'
print('District checks passed')
