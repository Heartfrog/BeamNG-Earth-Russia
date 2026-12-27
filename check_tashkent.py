"""Offline city fixtures exercise the real planner, collision, mesh writer and skyline."""
from check_tajikistan import b,geodesy,flat,verify,np,mapgeom,patch
from check_geroads import sp,box,line,zero
import tashkent as du

def site(key):
    lat,lon,*_=du.SITES[key]
    frame=geodesy.EnuFrame(lat,lon)
    return b.tile_buildings(frame,-128,-128,128,128,[],flat)

CITY=[('museum',3,48,31,'palace'),('government',5,65,32,'ministry'),('office',18,42,24,'glass'),
      ('apartments',14,48,20,'crown'),('hotel',11,48,22,'hotel'),('mall',3,77,32,'mall')]

def city(case):
    cls,n,w,d,form=CITY[case]
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    for i in range(120):
        at={'class':cls,'num_floors':n,'height':3.6*n,'roof_shape':'flat','seed_id':str(i)}
        s=b.plan(r,at,lat=41.3,lon=69.26)
        if du.active(s,0,0):
            assert not b.plan(r,at,lat=40.28,lon=69.63).uz_form
            assert s.uz_form==form
            return [(s,0.,0.)]
    raise AssertionError((cls,s.uz_form))

def verify_item(items):
    near=b.build(items)
    verify(near)
    verify(b.collision_mesh(items),True)
    for m in [near,b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))]:
        verify(m)
        assert du.art.MAT in {m[4][i] for i in m[3]}
        assert abs(near[0][:,2].max()-m[0][:,2].max())<.03
        uv=m[1][m[2][m[3]==m[4].index(du.art.MAT)]]
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
        assert len(m[0])<56000

def check_sites():
    for key,(lat,lon,angle,w,d,h) in du.SITES.items():
        frame=geodesy.EnuFrame(lat,lon)
        items=site(key)
        assert len(items)==1 and items[0][0].uz_form==key
        verify_item(items)
        assert abs(b.build(items)[0][:,2].max()-h)<.02
        # A stock outline split at the origin must never produce two monuments.
        r=(items[0][0].ring-128)*.85
        y,x,_=frame.enu_to_geodetic(*np.vstack((r,r[0])).T,0.)
        a=np.column_stack((x,y))
        off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*len(a),a,attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        pieces=[]
        for left in (-128,0):
            pieces.extend(b.tile_buildings(frame,left,-128,left+128,128,[layer],flat))
        assert len(pieces)==1 and pieces[0][0].uz_form==key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-128,-128,128,128,[],flat)
        scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
        assert scene and scene[0] and scene[0][0][6]
    for i in range(len(CITY)):verify_item(city(i))
    import nightwindows
    mesh=nightwindows.select(b.build(site('nest')))
    assert du.art.MAT+'_lit' in {mesh[4][i] for i in mesh[3]}
    assert 'bne_uz_mosaics' not in nightwindows.profiles()
    ring=np.array([[0.,0.],[65.,0.],[65.,30.],[0.,30.]])
    for cls,form in [('office','glass'),('hotel','hotel'),('mall','mall'),('government','ministry')]:
        at={'class':cls}
        s=b.plan(ring,at,lat=41.3,lon=69.26)
        assert s.uz_form==form,(cls,s.uz_form)
        assert not b.plan(ring,at,lat=38.53,lon=68.55).uz_form
        assert not b.plan(ring,dict(at,portal=True),lat=41.3,lon=69.26).uz_form
    for cls in ('school','industrial','mosque','house'):
        assert not b.plan(ring,{'class':cls},lat=41.3,lon=69.26).uz_form

def streets():
    urban=sp._replace(urban=True,oneway=True,dir=1,cls='primary')
    ways=[('a',urban,line,0.),('b',urban._replace(dir=-1),line+[0,24,0],0.)]
    walks=[dict(pts=line-[0,4.2,0],fid='a',side=-1,w=2.5,drives=[(50,61)])]
    def run(y=41.3,x=69.26,roads=ways,rings=(),ground=zero,walks=walks):
        frame=geodesy.EnuFrame(y,x)
        args=(frame,box,roads,walks,[],[],[],[],rings,[],[],None,ground,[],None)
        return du.plan(*args)
    jobs,trees=run()
    assert len(trees)>8 and len([j for j in jobs if j.kind=='median'])>30
    assert any(j.kind=='lamp' for j in jobs)
    assert all(not 50<t[1]<61 and t[2]<-4 for t in trees)
    assert not any(j.kind=='median' for j in run(roads=ways[:1])[0])
    assert not any(run(40.28,69.63))
    assert not any(run(rings=[np.array([[-30,-40],[300,-40],[300,40],[-30,40]])]))
    assert not any(run(ground=lambda p:p[:,0]))
    for name,point in [('square',du.SQUARE),('square',du.SQUARES[1][:2]),('fountain',du.WATER[0][:2])]:
        fixed,_=run(*point,roads=[],walks=[])
        assert any(j.kind==name for j in fixed)
        jobs+=fixed
    p=du.entries()[60]
    ent,_=run(*p,roads=[],walks=[])
    assert any(j.kind=='metro' for j in ent)
    jobs+=ent
    blocked=run(*p,roads=[],walks=[],rings=[np.array([[-22,-22],[30,-22],[30,30],[-22,30]])])[0]
    assert any(j.kind=='metro' and np.linalg.norm(j.c)<1 for j in ent)
    assert all(np.linalg.norm(j.c)>30 for j in blocked)
    import geroads
    parts=geroads.attach(None,jobs[:24],box,du.art)[0]
    assert parts and parts[0][6]
    for lite in (True,False):verify(du.art.mesh(b,jobs,np.zeros(2),lite=lite))
    print(len(trees),'trees and',len(jobs),'street and square modules')

def panels():
    from check_uzbekistan import building,uz
    from make_tashkent import mosaic
    from PIL import Image
    atlas=Image.open('textures/'+uz.ART+'.color.png')
    designs=set()
    for i in range(64):
        x,y=i%8*512,i//8*512
        tile=atlas.crop((x,y,x+512,y+512))
        assert tile.tobytes()==mosaic(i).tobytes()
        designs.add(tile.resize((24,24)).tobytes())
    assert len(designs)==64
    seen=set()
    for k in range(200):
        s=building('Tashkent',7,42,127*k+132)
        for lite in [False,True]:
            m=b.build([(s,0.,0.)],lite)
            uv=m[1][m[2][m[3]==m[4].index(uz.ART)]]
            cells=set(map(tuple,np.floor(uv.mean(1)*8).astype(int)))
            if lite:assert cells==near
            near=cells
            seen.update(cells)
    assert len(seen)>40,len(seen)
    print(len(seen),'mosaics sampled, all 64 tiles unique')
    s=building('Fergana',7,42,124)
    m=b.build([(s,0.,0.)])
    assert not np.any(m[3]==m[4].index(uz.ART))

if __name__=='__main__':
    check_sites()
    panels()
    streets()
    print('Tashkent sites, tile ownership, LODs, collisions, skyline, facade classes and street checks passed')
