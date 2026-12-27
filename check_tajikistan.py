"""Regional profiles, shared residential rates, export, plot ownership and gate collisions."""
from check_kyrgyzstan import (b,kg,np,sample,picks,geodesy,flat,verify,Path,patch,yards,json,Image,
                              mapgeom,seed,ROAD)
import tajikistan as tj

REGIONS={'Dushanbe':(38.56,68.77),'Hisor':(38.53,68.55),'Sughd':(40.28,69.63),
         'Khatlon':(37.83,68.78),'Zeravshan':(39.49,67.61),'Rasht':(39.02,70.36),
         'West Pamir':(37.49,71.55),'East Pamir':(38.17,73.97)}


def building(region,n,w,k):
    s=sample(*REGIONS[region],n,w,cls='house' if n<=2 else 'apartments',height=None,roof_shape=None)
    seed(s,k)
    s.shop=False
    return s


def model(s,yard=False):
    frame=geodesy.EnuFrame(*REGIONS[s.tj_zone])
    items=[(s,0.,0.)]
    if yard:b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
    scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
    near=scene[0][0]
    return near,near[6],b.collision_mesh(items)


def mapped():
    frame=geodesy.EnuFrame(*REGIONS['Hisor'])
    points=np.array([[58.,44.],[72.,44.],[72.,54.],[58.,54.],[58.,44.]])
    y,x,_=frame.enu_to_geodetic(*points.T,0.)
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array(['tj-sample']),np.array([mapgeom.POLYGON],np.uint8),
        off,off,off*len(x),np.column_stack((x,y)),
        attrs={'class':np.array(['house']),'num_floors':np.array([1])})
    layer.localize(frame)
    items=b.tile_buildings(frame,0,0,256,256,[layer,layer],flat)
    assert len(items)==1
    s,lo,hi=items[0]
    assert s.tj_zone=='Hisor' and tj.choose(s,lo,hi) in tj.HOUSES
    with patch.object(tj,'inside',return_value=False):
        assert not b.tile_buildings(frame,0,0,256,256,[layer],flat)[0][0].tj_zone
    with patch.object(b.azerbaijan,'in_country',return_value=False):
        b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert not s.ps_yard


def plots():
    extras=set()
    offsets=set()
    gates=set()
    for k in range(100,1800,97):
        s=building('Hisor',1,14,k)
        near,far,col=model(s,True)
        verify(near);verify(far);verify(col,True)
        yard=s.ps_yard
        assert yard and len(yard[7])==3
        c,u,w,off,angle=yard[:5]
        offsets.add(np.sign(off))
        gates.add(tj.finish(s.tj_zone,k)[1])
        assert angle==(90 if k%5>=3 else 0)
        h=tj.wall_height(s)
        assert 2.09<h<2.5
        solids=yards.solids(yard,0,height=h).reshape(-1,24,3)
        assert abs(solids[:,:,2].max()-h-.33)<.01
        x=(solids[:,:,:2]-c)@u-off
        y=(solids[:,:,:2]-c)@np.array([-u[1],u[0]])
        across=(x.min(1)<1.79)&(x.max(1)>-1.79)&(y.min(1)<2)&(y.max(1)>-.5)
        assert across.any()==(angle==0)
        if len(yard)>8:
            intervals=[]
            for name,pos,axis,W,D,_,_ in yard[8]:
                extras.add(name)
                d=(pos-c)@np.array([-u[1],u[0]])
                assert abs((pos-c)@u)+W/2<w/2 and d+D/2<yard[7][0][2]
                assert d-D/2>max((s.ring-c)@np.array([-u[1],u[0]]))
                intervals.append(((pos-c)@u-W/2,(pos-c)@u+W/2))
            if len(intervals)>1:assert sorted(intervals)[0][1]<sorted(intervals)[1][0]
    assert extras=={'vine','kitchen'} and len(offsets)==3 and len(gates)==4,(extras,offsets,gates)


def checks():
    mapped()
    assert set(tj.REGIONS)==set(REGIONS)
    mat=json.loads(Path('server/ps_assets/materials.json').read_bytes())[tj.MAT]
    assert mat['Stages'][0]['baseColorMap'].endswith('/'+tj.MAT+'.color.png')
    with Image.open('textures/'+tj.MAT+'.color.png') as atlas:assert atlas.size==(4096,2048)
    for region,point in REGIONS.items():
        assert sample(*point).tj_zone==region
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            result=list(picks(sample(*point,n,w),tj))
            assert result==list(picks(sample(42.87,74.57,n,w),kg)) and sum(result)==rate
        assert all(picks(sample(*point,subtype='residential'),tj))
        assert all(picks(sample(*point,n=9,cls='apartments'),tj))
    for point in [(40.52,72.8),(41.31,69.28),(39.47,75.99),(36.73,68.87),(43.24,76.92)]:
        assert not sample(*point).tj_zone
    with patch.object(b.ps5,'MODE','off'):
        assert not sample(*REGIONS['Dushanbe']).tj_zone
    for cls in ('garage','warehouse','school','office','church','mosque','industrial','shop'):
        assert not any(picks(sample(*REGIONS['Hisor'],cls=cls),tj)),cls
    for sub in ('commercial','religious','industrial','agricultural'):
        assert not any(picks(sample(*REGIONS['Hisor'],subtype=sub),tj))
    seen=set()
    for region in REGIONS:
        for n in (1,2,7):
            s=building(region,n,14 if n<3 else 32,1001)
            mix=[]
            for k in range(10000,80000,83):
                seed(s,k)
                kind=tj.choose(s,0,0)
                assert kind
                mix.append(kind)
                if kind in seen:continue
                seen.add(kind)
                near,far,col=model(s)
                for mesh in (near,far):
                    verify(mesh)
                    names={mesh[4][i] for i in mesh[3]}
                    assert tj.MAT in names and kg.MAT not in names
                    uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(tj.MAT)]]
                    assert uv.min()>=0 and uv.max()<=1
                verify(col,True)
            assert len(set(mix))>=4,(region,n,set(mix))
            if region=='Dushanbe':assert 'aged' not in mix
            if region=='Khatlon' and n==1:assert mix.count('mud')>len(mix)*.3
            if region in tj.PAMIR:assert 'manor' not in mix
    assert seen==set(tj.HOUSES+tj.FLATS),seen
    s=sample(*REGIONS['Dushanbe'],n=6,w=40,cls='apartments',subtype='mixed_use')
    assert tj.choose(s,0,0)=='shop'
    s.holes=[np.array([[68.,47.],[68.,51.],[83.,51.],[83.,47.]])]
    assert tj.choose(s,0,0)=='court'
    for i,mesh in enumerate(model(s)):verify(mesh,i==2)
    plots()
    print('TJ passed | 8 regions, 17 forms, KG rate parity, scope, UVs, LODs, driveways and rear plots')


if __name__=='__main__':checks()
