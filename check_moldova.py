"""Moldovan footprint, layout, pattern, collision and cross-border regression checks."""
from check_uzbekistan import (sample,seed,picks,links,kg,b,np,patch,geodesy,flat,verify,
                              yards,Path,json,Image,mapgeom,ROAD,uz)
import moldova as md
import nightwindows
REGIONS={'Chișinău':(47.01,28.86),'Bălți':(47.76,27.93),'North':(48.15,27.3),
         'Orhei':(47.308,28.972),'West':(47.214,27.806),'South':(45.905,28.196),
         'Codrii':(47.14,28.607),'Gagauzia':(46.30,28.65),'Dniester':(46.85,29.61)}

def building(region,n,w,k):
    s=sample(*REGIONS[region],n,w,cls='house' if n<=2 else 'apartments',height=None,roof_shape=None)
    seed(s,k)
    s.shop=False
    return s

def model(s,yard=False):
    frame=geodesy.EnuFrame(*REGIONS[s.md_zone])
    items=[(s,0.,0.)]
    if yard:b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
    scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
    near=scene[0][0]
    return near,near[6],b.collision_mesh(items)

def street(lanes=ROAD,reverse=False,drives=None):
    frame=geodesy.EnuFrame(*REGIONS['Orhei'])
    items=[]
    for i in range(6):
        s=building('Orhei',1+i%2,13,1117+i*199)
        s.ring[:,0]+=i*19.-38
        items.append((s,0.,0.))
    if reverse:items.reverse()
    b.doors(items,lanes,0,0,drives or [],ps_frame=frame,ps_box=(0,0,256,256))
    yards.elevations(items,frame,0,0,flat)
    return items

def mapped():
    frame=geodesy.EnuFrame(*REGIONS['Orhei'])
    ring=np.array([[58.,44.],[72.,44.],[72.,54.],[58.,54.],[58.,44.]])
    y,x,_=frame.enu_to_geodetic(*ring.T,0.)
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array(['md-sample']),np.array([mapgeom.POLYGON],np.uint8),
        off,off,off*len(x),np.column_stack((x,y)),
        attrs={'class':np.array(['house']),'num_floors':np.array([1])})
    layer.localize(frame)
    items=b.tile_buildings(frame,0,0,256,256,[layer,layer],flat)
    assert len(items)==1 and md.choose(*items[0]) in md.HOUSES
    with patch.object(md,'inside',return_value=False):
        assert not b.tile_buildings(frame,0,0,256,256,[layer],flat)[0][0].md_zone
        b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert not items[0][0].ps_yard
def checks():
    for region,point in REGIONS.items():
        assert md.zone(*point)==region,(region,md.zone(*point))
        for n,w in [(1,14),(2,23),(2,40),(3,15),(6,110)]:
            assert list(picks(sample(*point,n,w),md))==list(picks(sample(41.32,69.22,n,w),uz))
        assert all(picks(sample(*point,subtype='residential'),md))
    point=REGIONS['Chișinău']
    for loc in ((47.16,27.58),(46.48,30.72),(48.5,27.5),(44.43,26.1)):
        assert not sample(*loc).md_zone,loc
    with patch.object(b.ps5,'MODE','off'):assert not sample(*point).md_zone
    for cls in ('garage','industrial','warehouse','school','church','office','shop'):
        assert not any(picks(sample(*point,cls=cls),md))
    for sub in ('religious','commercial','industrial','agricultural'):
        assert not any(picks(sample(*point,subtype=sub),md))
    assert md.choose(sample(*point,5,27,subtype='mixed_use'),0,0)=='shop'
    seen=set()
    for n in (1,2,4,5,9,16):
        s=building('Orhei' if n<3 else 'Chișinău',n,14 if n<3 else 31,1)
        for k in range(12141,92350,97):
            seed(s,k)
            kind=md.choose(s,0,0)
            assert kind
            if kind in seen:continue
            seen.add(kind)
            near,far,col=model(s)
            verify(col,True)
            for mesh in (near,far):
                verify(mesh)
                assert md.MAT in {mesh[4][i] for i in mesh[3]}
                uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(md.MAT)]]
                assert uv.min()>=0 and uv.max()<=1
    assert set(md.HOUSES+md.FLATS)-{'court'} <=seen,seen
    print('Housing',sorted(seen))

def plots():
    for order in (False,True):
        items=street(reverse=order)
        assert sum(len(links(s)) for s,_,_ in items)==10
        verify(b.build(items));verify(b.collision_mesh(items),True)
    assert not any(s.ps_yard for s,_,_ in street([(*ROAD[0][:2],'trunk',True)]))
    cross=np.array([[36.,25.],[36.,56.]])
    # The same house can take a well by the road, but an obstruction on
    # either side of its wall must cancel that object.
    s=building('Orhei',1,14,14103)
    origin=np.zeros(2);u=np.array([1.,0.]);n=np.array([0.,1.])
    assert not md.front_objects(s,origin,u,n,15.8,7.95,-3.792,True,14103,lambda pts:False)
    assert not links(street(drives=[dict(n=cross,w=3.)])[0][0])
    seen=set();gates=set();angles=set()
    for k in range(11431,21400,73):
        s=building('Orhei',1,14,k)
        near,far,col=model(s,True)
        verify(near);verify(far);verify(col,True)
        yard=s.ps_yard
        assert yard and len(yard[7])==3
        c,u,w,off,angle=yard[:5]
        angles.add(angle);gates.add(k//71%4)
        h=md.wall_height(s)
        solids=yards.solids(yard,0,height=h).reshape(-1,24,3)
        x=(solids[:,:,:2]-c)@u-off
        y=(solids[:,:,:2]-c)@np.array([-u[1],u[0]])
        across=(x.min(1)<1.79)&(x.max(1)>-1.79)&(y.min(1)<2)&(y.max(1)>-.5)&(solids[:,:,2].min(1)<2.6)
        assert across.any()==(angle==0)
        for kind,p,axis,W,D,_,_ in yard[8] if len(yard)>8 else ():
            seen.add(kind)
            if kind=='md_well':
                assert abs((p-c)@u-off)>yards.HALF_SPAN+W/2
                assert p[1]-D/2>34
            elif kind=='md_vine':assert angle==90 and W>4
            else:assert p[1]-D/2>s.ring[:,1].max()
        if len(seen)==5 and len(gates)==4 and len(angles)==2:break
    assert seen=={'md_well','md_vine','md_cellar','kitchen','shed'} and len(gates)==4 and len(angles)==2,(seen,gates,angles)
    print('Yards and open gate clearance',sorted(seen))

if __name__=='__main__':
    mapped();checks();plots()
