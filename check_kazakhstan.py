"""Regional routing, density, meshes and gate clearance."""
from check_estates import b,verify,flat,np,geodesy,patch,Path
import kazakhstan as az,armenia as am,yards,json
from PIL import Image

def sample(y=51.16,x=71.43,n=2,w=14,cls='yes',**kw):
    r=np.array([[58.,44.],[58+w,44.],[58+w,54.],[58.,54.]])
    s=b.plan(r,{'class':cls,'num_floors':n,'height':3.2*n,'roof_shape':'flat',**kw},lat=y,lon=x)
    s.front=0
    return s

def picks(s,mod):
    for i in range(100):
        s.seed=(i+.25)/1000000007
        yield bool(mod.choose(s,0,0))

def checks():
    asset=json.loads(Path('server/ps_assets/materials.json').read_bytes())[az.MAT]
    assert asset['Stages'][0]['baseColorMap'].endswith('/'+az.MAT+'.color.png')
    assert Image.open('textures/'+az.MAT+'.color.png').size==(2048,2048)
    cities=dict(Astana=(51.16,71.43),Almaty=(43.24,76.92),Caspian=(43.65,51.16),
                North=(54.87,69.15),South=(42.32,69.59),East=(49.97,82.62),
                Steppe=(49.8,73.1),West=(47.11,51.92))
    for name,(y,x) in cities.items():
        assert sample(y,x).kz_zone==name,(name,sample(y,x).kz_zone)
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            result=list(picks(sample(y,x,n,w),az))
            assert result==list(picks(sample(40.18,44.51,n,w),am)) and sum(result)==rate
        assert all(picks(sample(y,x,subtype='residential'),az))
    for y,x in [(40.4,49.85),(42.87,74.57),(55.16,61.4),(41.3,69.25),(40.18,44.51),(41.71,44.8),(38.08,46.29),(42.98,47.5)]:
        assert not sample(y,x).kz_zone
    for cls in ('garage','warehouse','school','office','church','mosque','industrial','shop'):
        assert not any(picks(sample(cls=cls),az)),cls
    with patch.object(b.ps5,'MODE','off'):
        assert not sample().kz_zone
    frame=geodesy.EnuFrame(*cities['North'])
    seen=set()
    for n in (1,2,7):
        s=sample(*cities["North"],n=n,w=14 if n<=2 else 25,cls='house' if n<=2 else 'apartments')
        for k in range(10000,40000,41):
            s.seed=(k+.25)/1000000007
            kind=az.choose(s,0,0)
            if kind in seen:continue
            seen.add(kind)
            items=[(s,0.,0.)]
            tile,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
            near=tile[0][0]
            for mesh in (near,near[6]):
                verify(mesh)
                used={mesh[4][i] for i in mesh[3]}
                assert az.MAT in used and am.MAT not in used
                uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(az.MAT)]]
                assert uv.min()>=0 and uv.max()<=1
            verify(b.collision_mesh(items),True)
    seen.discard('')
    assert seen==set(az.FLATS+az.HOUSES),seen
    for k in (12,53,105,178):
        s=sample(*cities['North'],cls='house',height=None,roof_shape=None)
        s.seed=(k+.25)/1000000007
        s.shop=False
        items=[(s,0.,0.)]
        lines=[(np.array([[0.,30.],[180.,30.]]),3.,'residential',True)]
        b.doors(items,lines,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert s.ps_yard and len(s.ps_yard[7])==3,(k,s.ps_yard)
        tile,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
        verify(tile[0][0])
        verify(b.collision_mesh(items),True)
        c,u,w,off,angle=s.ps_yard[:5]
        assert angle==(90 if k%5>=3 else 0)
        x=(yards.solids(s.ps_yard[:7],0).reshape(-1,24,3)[:,:,:2]-c)@u-off
        assert bool(((x.min(1)<1.87)&(x.max(1)>-1.87)).any())==(angle==0)
    s=sample(*cities['East'],n=1,cls='house')
    assert s.kz_rural
    assert b.plan(s.ring,{'class':'house'},lat=49.97,lon=82.62,town=True,cover=.04).kz_rural
    assert not b.plan(s.ring,{'class':'house'},lat=49.97,lon=82.62,cover=.25).kz_rural
    c,u,n=np.zeros(2),np.array([1.,0.]),np.array([0.,1.])
    for seed,kind in [(1,'yurt'),(1100,'shed')]:
        obj=az.outbuildings(s,c,u,n,16,20,5,seed)[0]
        assert obj[0]==kind
        for lite in (True,False):
            m=b.Mesh()
            a=az.Kit(lite)
            az.annex(a,*obj,0.)
            a.flush(m,b.MATERIALS,az.palette('lime',seed))
            verify((*m.arrays()[:4],b.MATERIALS,m.arrays()[4]))
    assert not az.outbuildings(s,c,u,n,16,20,1,1)
    frame=geodesy.EnuFrame(*cities['East'])
    for seed,expected in [(1,'yurt'),(1100,'shed')]:
        s=sample(*cities['East'],n=1,cls='house')
        s.seed=(seed+.25)/1000000007
        s.shop=False
        items=[(s,0.,0.)]
        b.doors(items,lines,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        tile,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
        assert s.ps_yard[8][0][0]==expected
        verify(tile[0][0])
        verify(tile[0][0][6])
        verify(b.collision_mesh(items),True)
    s=sample(n=8,w=40,cls='apartments')
    s.holes=[np.array([[68.,47.],[68.,51.],[83.,51.],[83.,47.]])]
    assert az.choose(s,0,0)=='court'
    verify(b.build([(s,0.,0.)]))
    verify(b.collision_mesh([(s,0.,0.)]),True)
    print('Kazakh homes, Armenian density parity, regions and drive-through gates passed')

if __name__=='__main__':checks()
