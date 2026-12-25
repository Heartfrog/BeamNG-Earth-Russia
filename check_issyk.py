"""Eastern Kyrgyz map matching, actual mesh export and placement checks."""
from check_osh import layer,meshes
from check_bishkek import building,b,verify,geodesy,np,AVENUE,zero,SQUARE_BOX,house
from check_kyrgyzstan import flat,patch,tile
from pathlib import Path
from PIL import Image
import json,issyk,issykart as art,kyrgyzstan as kg,rusigns

RAD=(42.604,76.944)
TAMGA=(42.1767609,77.5441851)
BEACH=(42.598867,76.937234)
JYRGALAN=(42.56,79.01)

def plan(pt=TAMGA,box=SQUARE_BOX,roads=(),rings=(),ground=zero,sea=None,obstacles=()):
    return issyk.plan(geodesy.EnuFrame(*pt),box,list(roads),[],[],list(obstacles),list(rings),[],None,ground,[],sea)

def test():
    d=issyk.data()
    assert len(d['resorts'])>=65 and len(d['sites'])>=700
    assert issyk.grounds(*RAD) and not issyk.grounds(*JYRGALAN)
    assert Image.open('textures/'+art.MAT+'.color.png').size==(2048,2048)
    assert art.MAT in json.loads(Path('server/ps_assets/materials.json').read_bytes())
    # Use actual outlines and exercise the building planner, duplicated tile input and model exporter.
    seen=set()
    for fid,cls,r in d['examples']:
        a=np.asarray(r)
        x,y=a.mean(0)
        frame=geodesy.EnuFrame(y,x)
        f=layer(np.vstack([a,a[0]]),cls,str(fid));f.localize(frame)
        items=b.tile_buildings(frame,*SQUARE_BOX,[f,f],flat)
        assert len(items)==1
        spec=items[0][0]
        assert spec.kg_local in art.STAYS and not spec.kg_zone
        if fid==305662316:assert spec.kg_local=='sanatorium'
        if cls=='ger':
            assert spec.kg_local=='felt'
            for m in b._sky_mesh(items):verify(m)
        seen.add(spec.kg_local)
        meshes(items,art.MAT)
        assert len(b.build(items)[0])<56000
        assert not b.tile_buildings(frame,128,-128,384,128,[f],flat)
    assert 'felt' in seen
    for kind,cls,point in [('pavilion','yes',RAD),('lodge','alpine_hut',JYRGALAN)]:
        s=building(cls,None,13,10,point=point,roof_shape=None)
        assert s.kg_local==kind and s.kg_pitch
        meshes([(s,0.,0.)],art.MAT)
        seen.add(kind)
    for key in range(100):
        s=building('hotel',4,30,14,key,RAD)
        assert s.floors==4 and s.height==3.18*4 and not s.kg_pitch
        if s.kg_local not in seen:
            seen.add(s.kg_local)
            meshes([(s,0.,0.)],art.MAT)
    assert seen==set(art.STAYS)
    assert not building('yes',None,13,10,point=JYRGALAN).kg_local
    for cls in ('school','clinic','warehouse','church','house','industrial','garage','mosque'):
        assert not building(cls,1,13,9,point=RAD).kg_local
    for pt in ((42.87,74.57),(40.53,72.79),(43.24,76.92),(40.11,78.98)):
        assert not building('hotel',4,30,14,point=pt).kg_local
        assert not plan(pt)
    with patch.object(b.ps5,'MODE','off'):
        assert not building('hotel',4,30,14,point=RAD).kg_local
    for region in ('Karakol','Naryn','Issyk-Kul'):
        for k in range(14000,26000,43):
            s=house(region,k,2)
            if kg.choose(s,0,0)=='timber':break
        assert kg.choose(s,0,0)=='timber'
        for i,m in enumerate(tile(s,region,True)):
            verify(m,i==2)
            if i<2:assert art.MAT in {m[4][j] for j in m[3]}
    assert issyk.on_lake(np.array([[77.21,42.43]]))
    for p in (RAD,BEACH,TAMGA,JYRGALAN,(42.43,77.21)):
        assert issyk.on_lake(np.array([p[::-1]]))==bool(rusigns.in_ring(p[::-1],d['coast']))
    for pt,kind in [(TAMGA,'big'),(BEACH,'shade'),((42.4371167,78.8142657),'small')]:
        jobs=plan(pt)
        assert any(j.kind==kind for j in jobs)
        for i,j in enumerate(jobs):
            for k in jobs[:i]:assert np.linalg.norm(j.c-k.c)>(j.width+k.width)*.5
        scene=issyk.attach(None,SQUARE_BOX,jobs)
        for part in scene[0]:
            assert len(part[0])<56000
            verify(part);verify(part[6])
        verify(scene[2],True)
    a=plan(box=(-128,-128,0,128));c=plan(box=(0,-128,128,128))
    assert len(a)+len(c)==len({j.seed for j in plan()})==6
    assert not plan(ground=lambda p:p[:,0]*.55)
    assert not plan(rings=[np.array([[-50.,-50.],[50.,50.]])])
    class Water:
        def water(self,y,x,wait):return np.ones_like(y),np.ones_like(y),None
    assert not plan(sea=Water()) and not plan(BEACH,sea=Water())
    with patch.object(issyk,'camp_sites',return_value=[[42.43,77.21,12,5,[]]]):
        assert not plan((42.43,77.21))
    target=plan()[0].c
    line=np.array([[-45.,target[1],0.],[45.,target[1],0.]])
    street=AVENUE[0][1]
    jobs=plan(roads=[('a',street,line,0.)])
    assert len(jobs)<6 and all(abs(j.c[1]-target[1])>street.width/2+j.width/2 for j in jobs)
    assert len(plan(obstacles=[dict(n=line,w=3.)]))<6
    print('Issyk-Kul passed | five mapped buildings, seven styles with housing, tile seams, beach, camp, water, roads, slopes, collision')

if __name__=='__main__':test()
