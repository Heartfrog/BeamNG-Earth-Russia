"""Turkmen footprint, layout, pattern, collision and cross-border regression checks."""
from check_uzbekistan import (sample,seed,picks,links,kg,b,np,patch,geodesy,flat,verify,
                              yards,Path,json,Image,mapgeom,ROAD,uz)
import turkmenistan as tm
import nightwindows
REGIONS={"Ashgabat":[37.9601,58.3261],"Arkadag":[38.056,58.063],"Mary":[37.6001,61.835],"Lebap":[39.088,63.57],"Dashoguz":[41.84,59.97],"Balkan":[39.51,54.37],"Caspian":[40.021,52.99],"Karakum":[40.26,58.44],"Kopet Dag":[38.43,56.28],"Ahal":[37.35,59.62]}

def building(region,n,w,k):
    s=sample(*REGIONS[region],n,w,cls='house' if n<=2 else 'apartments',height=None,roof_shape=None)
    seed(s,k)
    s.shop=False
    return s

def model(s,yard=False):
    frame=geodesy.EnuFrame(*REGIONS[s.tm_zone])
    items=[(s,0.,0.)]
    if yard:b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
    scene,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[])
    near=scene[0][0]
    return near,near[6],b.collision_mesh(items)

def street(lanes=ROAD,reverse=False,drives=None):
    frame=geodesy.EnuFrame(*REGIONS['Mary'])
    items=[]
    for i in range(6):
        s=building('Mary',1+i%2,13,1117+i*199)
        s.ring[:,0]+=i*19.-38
        items.append((s,0.,0.))
    if reverse:items.reverse()
    b.doors(items,lanes,0,0,drives or [],ps_frame=frame,ps_box=(0,0,256,256))
    yards.elevations(items,frame,0,0,flat)
    return items

def plots():
    for order in (False,True):
        items=street(reverse=order)
        assert sum(len(links(s)) for s,_,_ in items)==10
        def ends(s):return [c+u*w/2 for c,u,w,*_ in links(s)]
        for a,h in zip(items,items[1:]):
            assert any(np.linalg.norm(p-q)<.001 for p in ends(a[0]) for q in ends(h[0]))
        verify(b.build(items));verify(b.collision_mesh(items),True)
    cross=np.array([[36.,25.],[36.,56.]])
    for cls in ('residential','service','track','footway'):
        assert not any(links(s) for s,_,_ in street(ROAD+[(cross,1.2,cls,True)])[:2] if s.ring[0,0]<30)
    assert not links(street(drives=[dict(n=cross,w=3.)])[0][0])
    assert not any(s.ps_yard for s,_,_ in street([(*ROAD[0][:2],'trunk',True)]))
    seen=set();angles=set();gates=set()
    for k in range(110,20000,97):
        s=building('Karakum',1,14,k)
        near,far,col=model(s,True)
        verify(near);verify(far);verify(col,True)
        yard=s.ps_yard
        assert yard and len(yard[7])==3
        c,u,w,off,angle=yard[:5]
        angles.add(angle);gates.add(tm.finish(s.tm_zone,k)[1])
        h=tm.wall_height(s)
        assert 2.3<h<2.8
        solids=yards.solids(yard,0,height=h).reshape(-1,24,3)
        x=(solids[:,:,:2]-c)@u-off
        y=(solids[:,:,:2]-c)@np.array([-u[1],u[0]])
        across=(x.min(1)<1.79)&(x.max(1)>-1.79)&(y.min(1)<2)&(y.max(1)>-.5)
        assert across.any()==(angle==0)
        for kind,pos,axis,W,D,_,_ in yard[8] if len(yard)>8 else ():
            seen.add(kind)
            axis_n=np.array([-u[1],u[0]])
            depth=(pos-c)@axis_n
            assert abs((pos-c)@u)+W/2<w/2 and depth+D/2<yard[7][0][2]
            assert depth-D/2>max((s.ring-c)@axis_n)
        if len(seen)==4 and len(gates)==4 and len(angles)==2:break
    assert seen=={'vine','kitchen','tm_yurt','shed'} and len(gates)==4 and len(angles)==2,(seen,gates,angles)

def mapped():
    frame=geodesy.EnuFrame(*REGIONS['Mary'])
    ring=np.array([[58.,44.],[72.,44.],[72.,54.],[58.,54.],[58.,44.]])
    y,x,_=frame.enu_to_geodetic(*ring.T,0.)
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array(['tm-sample']),np.array([mapgeom.POLYGON],np.uint8),
        off,off,off*len(x),np.column_stack((x,y)),
        attrs={'class':np.array(['house']),'num_floors':np.array([1])})
    layer.localize(frame)
    items=b.tile_buildings(frame,0,0,256,256,[layer,layer],flat)
    assert len(items)==1 and tm.choose(*items[0]) in tm.HOUSES
    with patch.object(tm,'inside',return_value=False):
        assert not b.tile_buildings(frame,0,0,256,256,[layer],flat)[0][0].tm_zone
        b.doors(items,ROAD,0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert not items[0][0].ps_yard

def checks():
    mapped()
    assert set(tm.REGIONS)==set(REGIONS)
    assert nightwindows.profiles()[tm.MAT]==nightwindows.profiles()[uz.MAT]
    with Image.open('textures/'+tm.ART+'.color.png') as im:
        assert im.size==(4096,4096)
        tiles=[im.crop((x,y,x+512,y+1024)).resize((24,48)).tobytes()
               for y in range(0,4096,1024) for x in range(0,4096,512)]
        assert len(set(tiles))==32
    # The earlier Caspian sample sits inside the mapped refinery. Test both uses there.
    refinery=(40.02,52.96)
    assert sample(*refinery,2,40).tm_industry=='factory'
    home=sample(*refinery,2,40,subtype='residential')
    assert not home.tm_industry and home.tm_zone=='Caspian'
    for region,pt in REGIONS.items():
        assert sample(*pt).tm_zone==region and not sample(*pt).uz_zone
        for n,w in [(1,14),(2,23),(2,40),(3,15),(6,110)]:
            assert list(picks(sample(*pt,n,w),tm))==list(picks(sample(41.32,69.22,n,w),uz))
        assert all(picks(sample(*pt,subtype='residential'),tm))
    for pt in ((41.32,69.22),(38.56,68.77),(37.46,57.33),(36.73,68.87),(43.24,76.92)):
        assert not sample(*pt).tm_zone
    with patch.object(b.ps5,'MODE','off'):assert not sample(*REGIONS['Mary']).tm_zone
    for cls in ('garage','industrial','warehouse','school','mosque','office','shop'):
        assert not any(picks(sample(*REGIONS['Mary'],cls=cls),tm))
    for sub in ('religious','commercial','industrial','agricultural'):
        assert not any(picks(sample(*REGIONS['Mary'],subtype=sub),tm))
    seen=set()
    for region in REGIONS:
        for n in (1,2,6):
            s=building(region,n,14 if n<3 else 33,1001)
            # Exercise the original regional fallback even where a planned estate takes priority.
            if s.ark_group or s.tm_sea:
                near,far,col=model(s)
                verify(near);verify(far);verify(col,True)
                assert 'bne_tm_city' in {near[4][j] for j in near[3]}
                s.ark_group=s.tm_sea=None
            mix=[]
            for k in range(10000,65000,103):
                seed(s,k)
                kind=tm.choose(s,0,0)
                assert kind
                mix.append(kind)
                if kind in seen:continue
                seen.add(kind)
                near,far,col=model(s)
                for mesh in (near,far):
                    verify(mesh)
                    names={mesh[4][i] for i in mesh[3]}
                    assert tm.MAT in names and uz.MAT not in names
                    if kind=='carpet':assert tm.ART in names
                    for label in (tm.MAT,tm.ART):
                        if label not in names:continue
                        uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(label)]]
                        assert uv.min()>=0 and uv.max()<=1,label
                verify(col,True)
            assert len(set(mix))>=4,(region,set(mix))
            if region in ('Arkadag','Ashgabat'):assert 'aged' not in mix
            if region=='Karakum' and n==1:assert mix.count('mud')>len(mix)*.3
    s=sample(*REGIONS['Ashgabat'],n=6,w=40,cls='apartments',subtype='mixed_use')
    assert tm.choose(s,0,0)=='shop'
    s.holes=[np.array([[68.,47.],[68.,51.],[83.,51.],[83.,47.]])]
    assert tm.choose(s,0,0)=='court'
    for i,mesh in enumerate(model(s)):verify(mesh,i==2)
    assert seen|{'court'}==set(tm.HOUSES+tm.FLATS),seen
    plots()
    print('TM ten regions, replacement parity, 16 styles, 32 guls, both LODs, courtyard links, clearance and collision passed')

if __name__=='__main__':checks()
