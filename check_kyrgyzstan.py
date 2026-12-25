"""Real mesh export, housing mix, shared selection, territory and gate clearance."""
from check_kazakhstan import sample,picks,b,np,geodesy,flat,verify,Path,patch,yards,json,Image
import kyrgyzstan as kg
import kazakhstan as kz
import mapgeom

REGIONS={'Bishkek':(42.87,74.57),'Chuy':(42.83,75.29),'Talas':(42.52,72.24),
         'South':(40.52,72.80),'Batken':(40.06,70.82),'Naryn':(41.43,76.00),
         'Issyk-Kul':(42.65,77.08),'Karakol':(42.49,78.40)}
ROAD=[(np.array([[0.,30.],[180.,30.]]),3.,'residential',True)]

def seed(s,k):
    s.seed=(k+.25)/1000000007

def house(region,k,n=1):
    s=sample(*REGIONS[region],n=n,cls='house',height=None,roof_shape=None)
    seed(s,k)
    s.shop=False
    return s

def tile(s,region,yard=False):
    frame=geodesy.EnuFrame(*REGIONS[region])
    items=[(s,0.,0.)]
    if yard:b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
    scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
    near=scene[0][0]
    return near,near[6],b.collision_mesh(items)

def mapped_house():
    frame=geodesy.EnuFrame(*REGIONS['Chuy'])
    points=np.array([[58.,44.],[72.,44.],[72.,54.],[58.,54.],[58.,44.]])
    y,x,_=frame.enu_to_geodetic(*points.T,0.)
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array(['kg-test']),np.array([mapgeom.POLYGON],np.uint8),
        off,off,off*len(x),np.column_stack((x,y)),
        attrs={'class':np.array(['house']),'num_floors':np.array([1])})
    layer.localize(frame)
    items=b.tile_buildings(frame,0,0,256,256,[layer,layer],flat)
    assert len(items)==1
    s,lo,hi=items[0]
    assert s.kg_zone=='Chuy' and kg.choose(s,lo,hi) in kg.HOUSES
    with patch.object(kg,'inside',return_value=False):
        items=b.tile_buildings(frame,0,0,256,256,[layer],flat)
        assert not items[0][0].kg_zone
    with patch.object(b.azerbaijan,'in_country',return_value=False):
        b.doors([(s,lo,hi)],ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert not s.ps_yard

def checks():
    mapped_house()
    asset=json.loads(Path('server/ps_assets/materials.json').read_bytes())[kg.MAT]
    assert asset['Stages'][0]['baseColorMap'].endswith('/'+kg.MAT+'.color.png')
    assert Image.open('textures/'+kg.MAT+'.color.png').size==(2048,2048)
    assert set(kg.REGIONS)==set(REGIONS)
    for region,point in REGIONS.items():
        assert sample(*point).kg_zone==region
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            result=list(picks(sample(*point,n,w),kg))
            assert result==list(picks(sample(51.16,71.43,n,w),kz)) and sum(result)==rate
        assert all(picks(sample(*point,subtype='residential'),kg))
        assert all(picks(sample(*point,n=9,cls='apartments'),kg))
    for point in [(43.24,76.92),(41.31,69.28),(39.47,75.99),(40.28,69.63),(51.16,71.43)]:
        assert not sample(*point).kg_zone
    assert not kg.inside([42.87,43.24],[74.57,76.92])
    assert kg.inside([42.87,42.88],[74.57,74.57])
    with patch.object(b.ps5,'MODE','off'):
        assert not sample(*REGIONS['Bishkek']).kg_zone
    for cls in ('garage','warehouse','school','office','church','mosque','industrial','shop'):
        assert not any(picks(sample(*REGIONS['South'],cls=cls),kg)),cls
    for sub in ('commercial','religious','industrial','agricultural'):
        assert not any(picks(sample(*REGIONS['Chuy'],subtype=sub),kg))
    seen=set()
    for region in ('Karakol','Naryn','Bishkek','South'):
        for n in (1,2,7):
            s=sample(*REGIONS[region],n=n,w=14 if n<=2 else 29,cls='house' if n<=2 else 'apartments')
            mix=[]
            for k in range(10000,80000,83):
                seed(s,k)
                kind=kg.choose(s,0,0)
                assert kind
                mix.append(kind)
                if kind in seen:continue
                seen.add(kind)
                near,far,collision=tile(s,region)
                for mesh in (near,far):
                    verify(mesh)
                    used={mesh[4][i] for i in mesh[3]}
                    assert kg.MAT in used and kz.MAT not in used
                    uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(kg.MAT)]]
                    assert uv.min()>=0 and uv.max()<=1
                verify(collision,True)
            assert len(set(mix))>=4
            if n==1 and region=='Karakol':assert mix.count('timber')>len(mix)*.4
            if n==1 and region=='Bishkek':assert not {'timber','farm','adobe'}.intersection(mix)
    assert seen==set(kg.FLATS+kg.HOUSES),seen
    assert len({kg.finish('Chuy',i)[1] for i in range(300)})==6
    offsets=set()
    for k in (1,53,105,149,203,264,1100):
        s=house('Naryn',k)
        near,far,collision=tile(s,'Naryn',True)
        assert s.ps_yard and len(s.ps_yard[7])==3
        if k in (1,1100):assert s.ps_yard[8][0][0]==('yurt' if k==1 else 'shed')
        verify(near)
        verify(far)
        verify(collision,True)
        c,u,w,off,angle=s.ps_yard[:5]
        offsets.add(int(np.sign(off)))
        assert angle==(90 if k%5>=3 else 0)
        x=(yards.solids(s.ps_yard[:7],0).reshape(-1,24,3)[:,:,:2]-c)@u-off
        assert bool(((x.min(1)<1.87)&(x.max(1)>-1.87)).any())==(angle==0)
        assert not kg.outbuildings(s,c,u,np.array([0.,1.]),w,20,1,k)
    assert offsets=={-1,0,1}
    s=house('Bishkek',1)
    tile(s,'Bishkek',True)
    assert len(s.ps_yard)==8
    s=sample(*REGIONS['Bishkek'],n=6,w=40,cls='apartments')
    s.holes=[np.array([[68.,47.],[68.,51.],[83.,51.],[83.,47.]])]
    assert kg.choose(s,0,0)=='court'
    for i,mesh in enumerate(tile(s,'Bishkek')):verify(mesh,i==2)
    print('KG passed | 8 regions, 16 forms, KZ rate parity, border checks, near/far, gates and collision')

if __name__=='__main__':checks()
