"""Caspian building and street regression fixtures. Optional --replay uses the two public extracts."""
from check_uzbekistan import b,geodesy,flat,verify,np,mapgeom,patch,Path,json
from check_geroads import sp,zero
from collections import Counter
from geroadart import Job
import tmcoast as tc,nightwindows
R=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
def building(y,x,cls,w,d,**kw):
    return b.plan(R*[w,d],{'class':cls,'seed_id':'coast',**kw},lat=y,lon=x)

def hotel(i):
    _,_,y,x,area,n=tc.data()[0][i]
    d=(area/2.6)**.5
    return building(y,x,'hotel',area/d,d)

def check():
    assert len(tc.data()[0])==29
    for i,row in enumerate(tc.data()[0]):
        s=hotel(i)
        assert tc.active(s,0,0) and s.tm_sea[1]==i,(i,row,s.tm_sea)
        if row[-1]:assert s.floors==row[-1]
    others=[building(40.003,52.958,'apartments',48,15),building(39.956,52.848,'villa',17,12),
            building(40.00467,53.01814,'yes',92,41),building(40.00563,53.02897,'warehouse',92,55),
            building(40.0048,53.03152,'yes',12,12)]
    for s in [*others,*(hotel(i) for i in (12,13,14,15))]:
        assert s.tm_sea,s.cls
        items=[(s,0.,0.)]
        near=b.build(items)
        for m in (near,b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))):
            verify(m)
            assert tc.art.MAT in {m[4][i] for i in m[3]}
            assert abs(near[0][:,2].max()-m[0][:,2].max())<.03
            assert len(m[0])<56000 and m[1].min()>=0 and m[1].max()<=1
        verify(b.collision_mesh(items),True)
        if s.tm_sea[0] in tc.MOTIFS:
            assert tc.art.SIGN in {near[4][j] for j in near[3]}
            lit=nightwindows.select(near)
            assert tc.art.MAT+'_lit' in {lit[4][i] for i in lit[3]}
    for y,x in [(37.92,58.37),(38.06,58.06),(40.09,53.),(40.37,49.85)]:
        assert not building(y,x,'hotel',75,25).tm_sea
    for cls in ['school','factory','hospital','mosque','garage']:
        assert not building(39.956,52.848,cls,45,27).tm_sea
    with patch.object(b.ps5,'MODE','off'):assert not hotel(14).tm_sea
    print('Hotel name and floor matching, 4 motifs, terminal, silos, warehouses, villa, flats, LODs and collisions passed')

def fixtures():
    data=json.loads(Path('server/data/tmcoast.json').read_bytes())
    for kind in tc.SIZES:
        i=next(i for i,v in enumerate(data['sites']) if v[0]==kind)
        _,y,x,t=data['sites'][i]
        yield i,kind,y,x

def street():
    from types import SimpleNamespace
    wet=SimpleNamespace(water=lambda y,x,wait:(np.ones_like(y),np.zeros_like(y),None))
    for i,kind,y,x in fixtures():
        frame=geodesy.EnuFrame(y,x)
        box=(-25,-25,25,25)
        def run(bounds=box,roads=[],rings=[],ground=zero,sea=None):
            return tc.plan(frame,bounds,roads,[],[],[],rings,None,ground,sea)
        jobs=run()
        assert any(j.seed==i for j in jobs),(i,kind)
        assert not run(sea=wet)
        assert not run(rings=[(R-.5)*100])
        assert not any(j.seed==i for j in run(roads=[('test',sp,np.array([[-50.,0.,0.],[50.,0.,0.]]),0.)]))
        assert not run(ground=lambda p:p[:,0]*2)
        assert sum(j.seed==i for bounds in ((-25,-25,0,25),(0,-25,25,25)) for j in run(bounds))==1
        for lite in (True,False):verify(tc.art.mesh(b,jobs,np.zeros(2),lite=lite))
        assert tc.apply(None,frame,box,[],[],[],[],[],None,zero,None)[0]
    print('Dry land, collision clearance, props, LOD and tile ownership checks passed')

def replay():
    import pack_tmcoast as pack
    e1,e2=[json.loads(Path('.runtime/'+n+'.json').read_bytes())['elements'] for n in ('tmsea96','tmcoast96')]
    hotels={row[0]:i for i,row in enumerate(tc.data()[0])}
    found=Counter()
    names=set()
    maxv=0
    samples={}
    for e in e1:
        if 'building' not in e.get('tags',{}):continue
        q=pack.geometry(e)
        if len(q)<4 or not np.allclose(q[0],q[-1]):continue
        y,x=pack.ll((q.min(0)+q.max(0))/2)
        if not tc.district(y,x):continue
        cls=e['tags']['building']
        if e['id'] not in hotels and cls not in tc.FLATS and tc.district(y,x)!='port':continue
        p=q[:-1]-q[:-1].mean(0)
        if b._area2(p)<0:p=p[::-1]
        levels=e['tags'].get('building:levels','')
        at={'class':cls,'seed_id':str(e['id'])}
        if levels.isdecimal():at['num_floors']=int(levels)
        s=b.plan(p,at,lat=y,lon=x)
        if not tc.active(s,0,0):continue
        found[s.tm_sea[0]]+=1
        if e['id'] in hotels:
            assert s.tm_sea[1]==hotels[e['id']]
            names.add(s.tm_sea[1])
        m=b.build([(s,0.,0.)])
        assert np.isfinite(m[0]).all()
        maxv=max(maxv,len(m[0]))
        if s.tm_sea[0] in tc.MOTIFS:samples[str(s.tm_sea[1])]=p.tolist()
    print('Mapped sample',found,len(names),'hotel sites, peak vertices',maxv,'missing',set(range(29))-names)
    assert len(names)==29 and maxv<56000
    Path('.runtime/tmhotel_shapes.json').write_text(json.dumps(samples))
    assert pack.bake(e1,e2)==json.loads(Path('server/data/tmcoast.json').read_bytes())
    # Replay complete hotel rings through the actual tile planner and CDAE writer.
    matched=0
    for e in e1:
        if e['id'] not in hotels:continue
        ring=pack.ll(pack.geometry(e))
        lat,lon=(ring.max(0)+ring.min(0))/2
        geo=geodesy.EnuFrame(lat,lon)
        off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([str(e['id'])]),np.array([mapgeom.POLYGON],np.uint8),
            off,off,off*len(ring),ring[:,::-1].copy(),attrs={'class':np.array([e['tags']['building']])})
        layer.localize(geo)
        items=b.tile_buildings(geo,-170,-170,170,170,[layer],flat)
        if not items or not items[0][0].tm_sea:continue
        assert items[0][0].tm_sea[1]==hotels[e['id']]
        scene,_=b.road_tile(geo,0,0,None,flat,items=items,entries=[],radii=[])
        for m in scene[0]:
            verify(m)
            assert len(m[0])<=b.MAX_MESH_VERTS and m[6]
        matched+=1
    print('Hotel footprints exported through tile planner:',matched)
    assert matched==29

if __name__=='__main__':
    import sys
    check()
    street()
    if '--replay' in sys.argv:replay()
