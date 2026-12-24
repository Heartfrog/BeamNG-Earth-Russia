"""Historical placement, materials, LOD and collision in the Armenian cores."""
from check_estates import b,verify,flat,np,geodesy,patch,Path
import amheritage as hist,armenia,json
from make_am_heritage import NAME,SHOPS
from PIL import Image
assert NAME==hist.MAT and len(set(SHOPS))==16
assert Image.open('textures/'+NAME+'.color.png').size==(2048,2048)
assert NAME in json.loads(Path('server/ps_assets/materials.json').read_bytes())
assert hist.UV.shape==(44,4,2) and 0<=hist.UV.min()<hist.UV.max()<=1
def sample(y,x,n,cls,year=None,subtype=None):
    r=np.array([[40.,55.],[62.,55.],[62.,67.],[40.,67.]])
    return b.plan(r,{'class':cls,'subtype':subtype,'num_floors':n,'height':3.5*n,
                     'roof_shape':'flat','_year':year},lat=y,lon=x)
cities=[(40.181,44.514,1956,5),(40.786,43.841,1905,2)]
seen=set()
for y,x,year,n in cities:
    frame=geodesy.EnuFrame(y,x)
    for cls in ('apartments','retail'):
        s=sample(y,x,n,cls,year,'commercial' if cls=='retail' else 'residential')
        assert s.am_core=='dated'
        for i in range(7):
            s.seed=(i*103+6)/1000000007
            style=hist.choose(s,0,0)
            assert style
            if style in seen:continue
            seen.add(style)
            items=[(s,0.,0.)]
            lines=[(np.array([[0.,50.],[256.,50.]]),3.5,'residential',True)]
            b.doors(items,lines,0,0,ps_frame=frame,ps_box=(0,0,256,256))
            assert s.front==0
            tile,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
            near=tile[0][0]
            assert len(near[6][0])<len(near[0])
            for mesh in (near,near[6]):
                verify(mesh)
                mats={mesh[4][j] for j in mesh[3]}
                assert {hist.MAT,armenia.MAT}<=mats
                ids=mesh[2][mesh[3]==mesh[4].index(hist.MAT)]
                assert bool(np.any(mesh[1][ids][:,:,1]>.75))==(cls=='retail')
            verify(b.collision_mesh(items),True)
            assert hist.choose(s,0,0)==style
    for cls in ('school','warehouse','church','industrial','office'):
        assert not hist.choose(sample(y,x,n,cls,year),0,0)
    assert not hist.choose(sample(y,x,n,'apartments',2022),0,0)
    assert not hist.choose(sample(y,x,n,'retail',year),0,4)
    s=sample(y,x,n,'apartments')
    results=set()
    for k in range(100):
        s.seed=k/1000000007
        results.add(bool(hist.choose(s,0,0)))
    assert results=={False,True}
    s=sample(y,x,2,'building',year,'commercial')
    assert hist.choose(s,0,0) and not armenia.choose(s,0,0)
assert seen==set(hist.STYLES),seen
for y,x in [(40.23,44.51),(40.83,43.85),(41.71,44.8),(39.51,46.34)]:
    assert not hist.choose(sample(y,x,2,'retail',1900),0,0)
with patch.object(b.ps5,'MODE','off'):
    assert not hist.choose(sample(40.181,44.514,5,'retail',1930),0,0)
print('Eight historic Armenian styles, retail lettering, region and year filters passed')
