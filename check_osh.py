"""Osh and southern Kyrgyz checks using packed sites, mapped outlines and synthetic roads."""
from check_bishkek import building,b,verify,geodesy,np,AVENUE,WALK,zero,box,SQUARE_BOX,house
from check_kyrgyzstan import tile,flat,patch
import mapgeom,osh,oshart,kyrgyzstan as kg,geroadart,kzculture
import json
from pathlib import Path
from PIL import Image

OSH=(40.528,72.795)
BAZAAR=(40.538755,72.755197)
VALLEY=(40.59,72.795)
def layer(r,cls,key='test',name='buildings'):
    off=np.arange(2,dtype=np.int64)
    return mapgeom.Features(name,np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
           off,off,off*len(r),r,attrs={'class':np.array([cls])})

def heritage():
    for fid,tag,poly in osh.data()['heritage']:
        r=np.asarray(poly)
        x,y=r.mean(0)
        assert osh.match(*r[:,::-1].T)==tag
        frame=geodesy.EnuFrame(y,x)
        f=layer(np.vstack([r,r[0]]),'yes',str(fid))
        f.localize(frame)
        items=b.tile_buildings(frame,-100,-140,156,116,[f,f],flat)
        assert len(items)==1 and items[0][0].kg_local==tag,tag
        assert not b.tile_buildings(frame,156,-140,412,116,[f],flat)
        if tag=='babur':
            with patch.object(b.ps5,'MODE','off'):
                assert not b.tile_buildings(frame,-100,-140,156,116,[f],flat)
        yield tag,items

def meshes(items,mat):
    for lite in (True,False):
        m=b.build(items,lite=lite)
        verify(m)
        assert mat in {m[4][i] for i in m[3]}
        uv=m[1][m[2][m[3]==m[4].index(mat)]]
        assert uv.min()>=0 and uv.max()<=1
    verify(b.collision_mesh(items),True)

def run(pt=VALLEY,roads=(),walks=(),bounds=box,rings=(),fields=(),ground=zero):
    return osh.plan(geodesy.EnuFrame(*pt),bounds,list(roads),list(walks),[],[],[],[],list(rings),[],[],None,
                    ground,[],None,fields)

def farm():
    frame=geodesy.EnuFrame(*VALLEY)
    p=np.array([[0.,10.],[210.,10.],[210.,80.],[0.,80.],[0.,10.]])
    y,x,_=frame.enu_to_geodetic(*p.T,0.)
    return layer(np.column_stack((x,y)),'farmland','parcel','land_use')

def test():
    data=osh.data()
    assert len(data['markets'])>=35
    assert osh.market(*BAZAAR) and not osh.market(40.539349,72.796816)
    assert Image.open('textures/'+oshart.MAT+'.color.png').size==(2048,2048)
    assert oshart.MAT in json.loads(Path('server/ps_assets/materials.json').read_bytes())
    seen=set()
    for tag,items in heritage():
        seen.add(tag)
        meshes(items,kzculture.MAT)
        for m in b._sky_mesh(items):verify(m)
    assert seen==set(osh.HERITAGE)
    for i in range(18):
        s=building('mosque',1,15,11,i,OSH)
        seen.add(s.kg_local)
    for w,d,kind in [(10,8,'village'),(40,36,'metro')]:
        s=building('mosque',1,w,d,point=OSH)
        assert s.kg_local==kind
        seen.add(kind)
        meshes([(s,0.,0.)],kzculture.MAT)
    assert seen==set(oshart.SPECIAL)
    for cls in ('church','school','industrial','house','apartments'):
        assert not building(cls,1,24,16,point=BAZAAR).kg_local
    for cls,kind in [('teahouse','tea'),('greengrocer','fruit'),('shop','shops'),('marketplace','market')]:
        s=building(cls,1,25,12,point=OSH)
        assert s.kg_local==kind
        meshes([(s,0.,0.)],oshart.MAT)
    assert building('yes',None,65,31,point=BAZAAR).kg_local=='market'
    assert not building('yes',None,65,31,point=OSH).kg_local
    s=house('South',53)
    near,far,col=tile(s,'South',True)
    assert s.ps_yard[8][0][0]=='vine'
    for m in (near,far):
        verify(m)
        assert oshart.MAT in {m[4][i] for i in m[3]}
    verify(col,True)
    assert not kg.outbuildings(s,np.zeros(2),np.array([1.,0.]),np.array([0.,1.]),16.,19.,.6,53)
    for pt in ((42.87,74.57),(42.49,78.4),(41.31,69.28),(40.78,72.34)):
        assert run(pt,AVENUE,[WALK])==([],[],[])
    jobs=run(BAZAAR,bounds=SQUARE_BOX)[2]
    assert {'aisle','stall','strip'}.issubset({j.kind for j in jobs})
    assert not run(BAZAAR,bounds=SQUARE_BOX,rings=[np.array([[-170.,-170.],[170.,170.]])])[2]
    assert not run(BAZAAR,bounds=SQUARE_BOX,ground=lambda p:p[:,1]*.6)[2]
    out=oshart.attach(None,jobs,SQUARE_BOX)
    for m in out[0]:
        verify(m);verify(m[6]);assert len(m[0])<=56000
    verify(out[2],True)
    for kind in ('tea','fruit'):
        lat,lon,_,key=next(row for row in data['stops'] if row[2]==kind and 40.49<row[0]<40.6 and 72.74<row[1]<72.85)
        jobs=run((lat,lon),[('a',AVENUE[0][1],np.array([[-48.,12.,0.],[48.,12.,0.]]),0.)],bounds=(-20,-20,20,20))[2]
        assert any(j.seed==key for j in jobs)
    jobs,trees,crops=run(roads=AVENUE,walks=[WALK],fields=[farm(),farm()])
    assert {'kz_slab','kz_aryk','kz_grate','az_irrigation'}<={j.kind for j in jobs}
    assert crops and all(j.kind=='crop' and j.c[1]>9 for j in crops)
    assert len({tuple(j.c) for j in crops})==len(crops)
    assert not run(roads=AVENUE,fields=())[2]
    for lite in (True,False):
        verify(geroadart.mesh(b,jobs,np.zeros(2),lite=lite))
        verify(oshart.mesh(b,crops,np.zeros(2),lite=lite))
    print('Osh and southern Kyrgyzstan | mapped heritage, mosques, bazaars, trellis, farmland, clearance and collision passed')

if __name__=='__main__':test()
