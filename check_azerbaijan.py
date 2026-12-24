"""Regional routing, density, meshes and gate clearance."""
from check_estates import b,verify,flat,np,geodesy,patch,Path
import azerbaijan as az,armenia as am,yards,json
from PIL import Image

def sample(y=40.4,x=49.85,n=2,w=14,cls='yes',**kw):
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
    cities=dict(Baku=(40.4,49.85),Absheron=(40.45,50.08),Sumqayit=(40.59,49.67),
                Ganja=(40.68,46.36),North=(41.19,47.17),Caspian=(38.75,48.848),
                Nakhchivan=(39.21,45.41),Plains=(40.62,47.15))
    for name,(y,x) in cities.items():
        assert sample(y,x).az_zone==name,(name,sample(y,x).az_zone)
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            result=list(picks(sample(y,x,n,w),az))
            assert result==list(picks(sample(40.18,44.51,n,w),am)) and sum(result)==rate
        assert all(picks(sample(y,x,subtype='residential'),az))
    for y,x in [(40.18,44.51),(41.71,44.8),(38.08,46.29),(42.98,47.5)]:
        assert not sample(y,x).az_zone
    for cls in ('garage','warehouse','school','office','church','mosque','industrial','shop'):
        assert not any(picks(sample(cls=cls),az)),cls
    with patch.object(b.ps5,'MODE','off'):
        assert not sample().az_zone
    frame=geodesy.EnuFrame(*cities['Baku'])
    seen=set()
    for n in (2,7):
        s=sample(n=n,w=14 if n==2 else 25,cls='house' if n==2 else 'apartments')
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
    assert seen==set(az.FLATS+az.HOUSES),seen
    for k in (12,53,105,178):
        s=sample(cls='house',height=None,roof_shape=None)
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
    print('Azerbaijani homes, Armenian density parity, regions and drive-through gates passed')

if __name__=='__main__':checks()
