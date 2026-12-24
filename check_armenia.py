"""Armenian residential integration and regional isolation."""
from check_estates import b,verify,flat,np,geodesy,patch,Path
import armenia as am,json
from PIL import Image
from make_am_homes import NAME
assert NAME==am.MAT
asset=json.loads(Path('server/ps_assets/materials.json').read_bytes())[NAME]
assert asset['Stages'][0]['baseColorMap'].endswith('/'+NAME+'.color.png')
assert Image.open('textures/'+NAME+'.color.png').size==(2048,2048)
cities={'Yerevan':(40.18,44.51),'North':(40.74,44.86),'Shirak':(40.79,43.85),
        'Valley':(39.95,44.55),'South':(39.51,46.34),'Sevan':(40.54,44.96)}
def sample(y,x,n,cls=None,**kw):
    w=14. if n<=2 else 25.
    r=np.array([[20.,20.],[20+w,20.],[20+w,30.],[20.,30.]])
    attrs={'class':cls or ('house' if n<=2 else 'apartments'),'num_floors':n,
           'height':3.15*n+(2.2 if n<=2 else 0),'roof_shape':'gabled' if n<=2 else 'flat'}
    s=b.plan(r,{**attrs,**kw},lat=y,lon=x)
    s.front=0
    return s

seen=set();tones=set()
for z,(y,x) in cities.items():
    assert am.zone(y,x)==z
    frame=geodesy.EnuFrame(y,x)
    for n in (2,5,9,15):
        s=sample(y,x,n)
        assert not s.ru_site and s.am_zone==z
        for k in range(11,6010,53):
            s.seed=k/1000000007
            kind=am.choose(s,0,0)
            assert kind,(z,n)
            tones.add(am.finish(z,kind,am.seed(s))[0])
            if kind in seen:continue
            seen.add(kind)
            items=[(s,0.,0.)]
            tile,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
            near=tile[0][0]
            for mesh in (near,near[6]):
                verify(mesh)
                assert am.MAT in {mesh[4][i] for i in mesh[3]}
                uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(am.MAT)]]
                assert uv.min()>=0 and uv.max()<=1
            assert len(near[6][0])<len(near[0])
            verify(b.collision_mesh(items),True)
            assert am.choose(s,0,0)==kind
assert seen==set(am.FLATS+am.HOUSES) and len(tones)==len(am.TUFF),(seen,tones)
for y,x in [(41.71,44.80),(40.78,43.1),(40.4,47.1),(39.05,45.5),(40.14,46.4)]:
    assert not sample(y,x,5).am_zone,(y,x)
for cls in ('warehouse','office','school','church','industrial'):
    assert not am.choose(sample(40.18,44.51,4,cls),0,0)
assert not sample(40.18,44.51,4,'building',subtype='civic').am_zone
assert am.choose(sample(40.18,44.51,4,'building',subtype='residential'),0,0)
assert am.choose(sample(40.18,44.51,2,height=6.3),0,0)
with patch.object(b.ps5,'MODE','off'):
    assert not sample(40.18,44.51,5).am_zone
print(len(seen),'Armenian families and',len(tones),'stone colors passed')
