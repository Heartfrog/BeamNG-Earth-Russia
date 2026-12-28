"""Offline city fixtures exercise the real planner, collision, mesh writer and skyline."""
from check_tajikistan import b,geodesy,flat,verify,np,mapgeom,patch
from check_geroads import sp,box,line,zero
import ashgabat as du

def site(key):
    lat,lon,*_=du.SITES[key]
    frame=geodesy.EnuFrame(lat,lon)
    return b.tile_buildings(frame,-128,-128,128,128,[],flat)

CITY=[('government',5,65,32,'ministry'),('office',18,42,24,'glass'),
      ('apartments',14,48,20,'crown'),('hotel',11,48,22,'hotel'),('mall',3,77,32,'mall')]

def city(case):
    cls,n,w,d,form=CITY[case]
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    for i in range(120):
        at={'class':cls,'num_floors':n,'height':3.6*n,'roof_shape':'flat','seed_id':str(i)}
        s=b.plan(r,at,lat=37.913,lon=58.378)
        if du.active(s,0,0):
            assert not b.plan(r,at,lat=40.28,lon=69.63).tm_form
            assert s.tm_form==form
            return [(s,0.,0.)]
    raise AssertionError((cls,s.tm_form))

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
        assert len(items)==1 and items[0][0].tm_form==key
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
        assert len(pieces)==1 and pieces[0][0].tm_form==key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-128,-128,128,128,[],flat)
        scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
        assert scene and scene[0] and scene[0][0][6]
    import nightwindows
    for i in range(len(CITY)):
        items=city(i)
        verify_item(items)
        lit=nightwindows.select(b.build(items))
        assert du.art.MAT+'_lit' in {lit[4][j] for j in lit[3]}
    for i in range(70):
        s=b.plan(np.array([[0.,0.],[40.,0.],[40.,16.],[0.,16.]]),
                 dict(num_floors=7,height=21,roof_shape='flat',seed_id=str(i),**{'class':'apartments'}),
                 lat=37.969,lon=58.359)
        assert not s.tm_form and du.tm.choose(s,0,0) not in ('green','gold')
    ring=np.array([[0.,0.],[65.,0.],[65.,30.],[0.,30.]])
    for cls,form in [('office','glass'),('hotel','hotel'),('mall','mall'),('government','ministry')]:
        at={'class':cls}
        s=b.plan(ring,at,lat=37.913,lon=58.378)
        assert s.tm_form==form,(cls,s.tm_form)
        assert not b.plan(ring,at,lat=38.53,lon=68.55).tm_form
        assert not b.plan(ring,dict(at,portal=True),lat=37.913,lon=58.378).tm_form
    for cls in ('school','industrial','mosque','house'):
        assert not b.plan(ring,{'class':cls},lat=37.913,lon=58.378).tm_form

def upgrade():
    from pathlib import Path
    import prepare,pavementpatch,tempfile
    src=(prepare.RUN/'server/roads.py').read_text('utf8')
    v95=src.replace("('uz88-tm94','ark95','tm99')","('uz88-tm94','ark95')").replace(
        "\n        import tmpavement\n        out=tmpavement.lanes(feats,out,inp['cols'])","").replace(
        "regional=False, fresh=False):","regional=False):").replace("osm,drive,lanes,fresh)","osm,drive,lanes)").replace(
        ", fresh=pavement_key=='new') if fid not in jinternal",") if fid not in jinternal")
    prev=v95.replace("('uz88-tm94','ark95')","('uz88-tm94',)").replace(
        "\n        import arkadag\n        out=arkadag.widths(feats,out,inp['cols'])","").replace(
        "wear,\n        own_box if roads and not left_hand and os.environ.get('BNE_PS_FLATS')=='russia' else None)","wear)")
    old=prev.replace("('uz88-tm94',)","('uz88',)").replace(
        "\n        import ashgabat\n        out=ashgabat.boulevards(feats,out,inp['cols'])","")
    fresh=old.replace("\n        if os.environ.get('BNE_PS_FLATS')=='russia':extra+=('uz88',)","").replace(
        "\n    if not left_hand and os.environ.get('BNE_PS_FLATS')=='russia':\n        import uzpavement\n        out=uzpavement.neighborhood(feats,out,inp['cols'])","")
    assert 'uzpavement.neighborhood' not in fresh
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'roads.py'
        for code in (fresh,old,prev,v95,src):
            p.write_bytes(code.encode())
            pavementpatch.uz_widths(p)
            pavementpatch.arkadag(p)
            pavementpatch.turkmenistan(p)
            assert p.read_text('utf8')==src

def widths():
    upgrade()
    import roads,inspect
    assert "ashgabat.boulevards" in inspect.getsource(roads._road_specs)
    from types import SimpleNamespace
    coords=np.array([[58.36,37.91],[58.361,37.911]])
    f=SimpleNamespace(lonlat=coords,coord_off=[0,2],ring_off=[0,1],part_off=[0,1])
    cols=dict(has_w=[False],osm_w=[np.nan],osm_lanes=[np.nan])
    road=sp._replace(urban=True,cls='primary',oneway=True,median=22.,parking=False)
    def test(s=road,**kw):return du.boulevards(f,[s],dict(cols,**kw))[0]
    with patch.object(roads,'lane_tags',return_value={}):
        assert test().width==10.5
        for row in (road._replace(lanes=2),road._replace(median=12.),road._replace(link=True)):
            assert test(row)==row
        assert test(osm_w=[8.])==test(osm_lanes=[2])==test(has_w=[True])==road
        coords[:,1]+=.06
        assert test()==road

def streets():
    widths()
    urban=sp._replace(urban=True,oneway=True,dir=1,cls='primary')
    ways=[('a',urban,line,0.),('b',urban._replace(dir=-1),line+[0,24,0],0.)]
    walks=[dict(pts=line-[0,4.2,0],fid='a',side=-1,w=2.5,drives=[(50,61)])]
    def run(y=37.913,x=58.378,roads=ways,rings=(),ground=zero,walks=walks):
        frame=geodesy.EnuFrame(y,x)
        args=(frame,box,roads,walks,[],[],[],[],rings,[],[],None,ground,[],None)
        return du.plan(*args)
    jobs,trees=run()
    assert len(trees)>8 and len([j for j in jobs if j.kind=='median'])>30
    assert any(j.kind=='lamp' for j in jobs)
    assert all(not 50<t[1]<61 and t[2]<-4 for t in trees)
    assert not any(j.kind=='median' for j in run(roads=ways[:1])[0])
    assert not any(run(40.28,69.63))
    assert not any(run(rings=[np.array([[-30,-60],[300,-60],[300,60],[-30,60]])]))
    assert not any(run(ground=lambda p:p[:,0]))
    for name,point in [('square',du.SQUARE),('fountain',du.data()['water'][0,:2]),('circle',du.data()['rings'][0,:2]),('metro',du.data()['entries'][0])]:
        fixed,_=run(*point,roads=[],walks=[])
        assert any(j.kind==name for j in fixed),(name,point,fixed)
        jobs+=fixed
    import geroads
    parts=geroads.attach(None,jobs[:24],box,du.art)[0]
    assert parts and parts[0][6]
    for lite in (True,False):verify(du.art.mesh(b,jobs,np.zeros(2),lite=lite))
    print(len(trees),'trees and',len(jobs),'street and square modules')

if __name__=='__main__':
    check_sites()
    streets()
    print('Ashgabat sites, tile ownership, LODs, collisions, skyline, facade classes and street checks passed')
