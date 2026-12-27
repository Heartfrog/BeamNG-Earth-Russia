"""Regional profiles, shared residential rates, export, plot ownership and gate collisions."""
from check_kyrgyzstan import (b,kg,np,sample,picks,geodesy,flat,verify,Path,patch,yards,json,Image,
                              mapgeom,seed,ROAD)
import uzbekistan as uz

REGIONS={'Kyzylkum':[42.44,63.98],'Tashkent': [41.3226, 69.2225], 'Fergana': [40.391, 71.774], 'Samarkand': [39.662, 66.972], 'Bukhara': [39.779, 64.409], 'Khorezm': [41.384, 60.369], 'Karakalpakstan': [42.464, 59.619], 'South': [37.242, 67.299], 'Steppe': [40.106, 65.373], 'Foothills': [41.483, 69.59]}


def building(region,n,w,k):
    s=sample(*REGIONS[region],n,w,cls='house' if n<=2 else 'apartments',height=None,roof_shape=None)
    seed(s,k)
    s.shop=False
    return s


def model(s,yard=False):
    frame=geodesy.EnuFrame(*REGIONS[s.uz_zone])
    items=[(s,0.,0.)]
    if yard:b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
    scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
    near=scene[0][0]
    return near,near[6],b.collision_mesh(items)


def mapped():
    frame=geodesy.EnuFrame(*REGIONS['Fergana'])
    points=np.array([[58.,44.],[72.,44.],[72.,54.],[58.,54.],[58.,44.]])
    y,x,_=frame.enu_to_geodetic(*points.T,0.)
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array(['uz-sample']),np.array([mapgeom.POLYGON],np.uint8),
        off,off,off*len(x),np.column_stack((x,y)),
        attrs={'class':np.array(['house']),'num_floors':np.array([1])})
    layer.localize(frame)
    items=b.tile_buildings(frame,0,0,256,256,[layer,layer],flat)
    assert len(items)==1
    s,lo,hi=items[0]
    assert s.uz_zone=='Fergana' and uz.choose(s,lo,hi) in uz.HOUSES
    with patch.object(uz,'inside',return_value=False):
        assert not b.tile_buildings(frame,0,0,256,256,[layer],flat)[0][0].uz_zone
    with patch.object(uz,'inside',return_value=False):
        b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert not s.ps_yard


def plots():
    extras=set()
    offsets=set()
    gates=set()
    for k in range(100,1800,97):
        s=building('Fergana',1,14,k)
        near,far,col=model(s,True)
        verify(near);verify(far);verify(col,True)
        yard=s.ps_yard
        assert yard and len(yard[7])==3
        c,u,w,off,angle=yard[:5]
        offsets.add(np.sign(off))
        gates.add(uz.finish(s.uz_zone,k)[1])
        assert angle==(90 if k%5>=3 else 0)
        h=uz.wall_height(s)
        assert 2.27<h<2.71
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
    assert set(uz.REGIONS)==set(REGIONS)
    mat=json.loads(Path('server/ps_assets/materials.json').read_bytes())[uz.MAT]
    assert mat['Stages'][0]['baseColorMap'].endswith('/'+uz.MAT+'.color.png')
    with Image.open('textures/'+uz.MAT+'.color.png') as atlas:assert atlas.size==(4096,2048)
    for region,point in REGIONS.items():
        assert sample(*point).uz_zone==region
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            result=list(picks(sample(*point,n,w),uz))
            assert result==list(picks(sample(42.87,74.57,n,w),kg)) and sum(result)==rate
        assert all(picks(sample(*point,subtype='residential'),uz))
        assert all(picks(sample(*point,n=9,cls='apartments'),uz))
    for point in [(40.52,72.8),(38.56,68.77),(39.47,75.99),(36.73,68.87),(43.24,76.92)]:
        assert not sample(*point).uz_zone
    with patch.object(b.ps5,'MODE','off'):
        assert not sample(*REGIONS['Tashkent']).uz_zone
    for cls in ('garage','warehouse','school','office','church','mosque','industrial','shop'):
        assert not any(picks(sample(*REGIONS['Fergana'],cls=cls),uz)),cls
    for sub in ('commercial','religious','industrial','agricultural'):
        assert not any(picks(sample(*REGIONS['Fergana'],subtype=sub),uz))
    seen=set()
    for region in REGIONS:
        for n in (1,2,7):
            s=building(region,n,14 if n<3 else 32,1001)
            mix=[]
            for k in range(10000,80000,83):
                seed(s,k)
                kind=uz.choose(s,0,0)
                assert kind
                mix.append(kind)
                if kind in seen:continue
                seen.add(kind)
                near,far,col=model(s)
                for mesh in (near,far):
                    verify(mesh)
                    names={mesh[4][i] for i in mesh[3]}
                    assert uz.MAT in names and kg.MAT not in names
                    uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(uz.MAT)]]
                    assert uv.min()>=0 and uv.max()<=1
                verify(col,True)
            assert len(set(mix))>=4,(region,n,set(mix))
            if region=='Tashkent':assert 'aged' not in mix
            if region=='Karakalpakstan' and n==1:assert mix.count('mud')>len(mix)*.3

    assert seen==set(uz.HOUSES+uz.FLATS),seen
    s=sample(*REGIONS['Tashkent'],n=6,w=40,cls='apartments',subtype='mixed_use')
    assert uz.choose(s,0,0)=='shop'
    s.holes=[np.array([[68.,47.],[68.,51.],[83.,51.],[83.,47.]])]
    assert uz.choose(s,0,0)=='court'
    for i,mesh in enumerate(model(s)):verify(mesh,i==2)
    plots()
    streets()
    print('UZ 10 regions, 17 forms, rate parity, mixed use, scope, UVs, LODs, mahalla links and collisions passed')

def street(n=6,spacing=19.,lanes=ROAD,reverse=False,drives=None):
    frame=geodesy.EnuFrame(*REGIONS['Fergana'])
    items=[]
    for i in range(n):
        s=building('Fergana',1+i%2,13,1117+i*199)
        s.ring[:,0]+=i*spacing-38
        items.append((s,0.,0.))
    if reverse:items.reverse()
    b.doors(items,lanes,0,0,drives or [],ps_frame=frame,ps_box=(0,0,256,256))
    yards.elevations(items,frame,0,0,flat)
    return items


def links(s):
    if not s.ps_yard:return []
    runs=s.ps_yard[7]
    return runs[3:] if len(runs)>=3 else runs


def streets():
    for order in (False,True):
        row=street(reverse=order)
        assert all(s.ps_yard for s,_,_ in row)
        assert sum(len(links(s)) for s,_,_ in row)==10
        for mesh in (b.build(row),b.build(row,True),b.collision_mesh(row)):verify(mesh,mesh[1] is None)
        ordered=sorted((s for s,_,_ in row),key=lambda s:s.ring[:,0].mean())
        def ends(s):
            return [c+u*w/2 for c,u,w,*_ in links(s)]
        for a,h in zip(ordered,ordered[1:]):
            assert any(np.linalg.norm(p-q)<.001 for p in ends(a) for q in ends(h))
    cross=np.array([[36.,25.],[36.,56.]])
    for kind in ('residential','service','track','footway'):
        row=street(2,lanes=ROAD+[(cross,1.2,kind,True)])
        assert not any(links(s) for s,_,_ in row)
    assert not any(links(s) for s,_,_ in street(2,drives=[dict(n=cross,w=3.)]))
    assert not any(links(s) for s,_,_ in street(2,spacing=38))
    assert not any(s.ps_yard for s,_,_ in street(2,lanes=[(*ROAD[0][:2],'trunk',True)]))
    # The two sides of a tile edge independently reach the same point.
    frame=geodesy.EnuFrame(*REGIONS['Fergana'])
    (a,_,_),(h,_,_)=street(2)
    seam=[]
    for s,other,x in ((a,h,0),(h,a,36)):
        s.ps_yard=None
        ring=other.ring.copy()
        if s is h:s.ring[:,0]-=x
        b.doors([(s,0.,0.)],ROAD,x,0,[],ps_frame=frame,ps_box=(x,0,36 if x==0 else 256,256),
                uz_neighbours=[(ring,True)])
        assert len(links(s))==1
        c,u,w,*_=links(s)[0]
        seam.append(c+u*w/2+[x,0])
    assert np.allclose(*seam)

if __name__=='__main__':checks()
