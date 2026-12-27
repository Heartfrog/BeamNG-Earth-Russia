"""Exercise real tile ownership, render levels and unobstructed collision passages."""
from check_tajikistan import b,geodesy,flat,verify,np,mapgeom,patch
import silkroad as sr

def scene(y,x,size=128):
    return b.tile_buildings(geodesy.EnuFrame(y,x),-size,-size,size,size,[],flat)
def site(key):
    y,x=sr.SITES[key][1:3]
    return [it for it in scene(y,x) if it[0].uz_silk==key]

def mod(city,cls,w=33,d=22,n=2,k=100):
    y,x=sr.CENTRES[city][:2]
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    s=b.plan(r,dict(num_floors=n,height=n*3.6,roof_shape='flat',seed_id=str(k),**{'class':cls}),lat=y+.001,lon=x+.001)
    return [(s,0.,0.)]

def check(items,custom=True):
    near=b.build(items)
    verify(near)
    verify(b.collision_mesh(items),True)
    for mesh in [near,b.build(items,True)]+(b._sky_mesh(b._sky_simplify(items,copy=True)) if custom else []):
        verify(mesh)
        idx=mesh[4].index(sr.art.MAT)
        assert np.any(mesh[3]==idx)
        uv=mesh[1][mesh[2][mesh[3]==idx]]
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
        assert len(mesh[0])<56000
        assert abs(mesh[0][:,2].max()-near[0][:,2].max())<.03

def lane(items,key):
    s=items[0][0];u=s.ring[1]-s.ring[0];u/=np.linalg.norm(u)
    p,_,t,*_=b.collision_mesh(items)
    xyz=p[t]
    low=xyz[:,:,2].min(1)<3.65
    axes=[u]
    if key in ('sarrofon','telpak','zargaron'):axes.append(np.array([-u[1],u[0]]))
    for axis in axes:
        local=(xyz[low,:,:2]-s.ring.mean(0))@axis
        assert not ((local.min(1)<2.5)&(local.max(1)>-2.5)).any(),key
    assert not b.collider_boxes(items,0,0)

def tests():
    for key,(fid,y,x,angle,w,d,h) in sr.SITES.items():
        items=site(key)
        assert len(items)==1,(key,len(items))
        check(items)
        if key in sr.GATES+('zargaron','telpak','sarrofon'):lane(items,key)
        frame=geodesy.EnuFrame(y,x)
        r=(items[0][0].ring-128)*.95
        lat,lon,_=frame.enu_to_geodetic(*np.vstack((r,r[0])).T,0.)
        a=np.column_stack((lon,lat))
        off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([str(fid)]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*len(a),a,attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        pieces=[]
        for left in (-128,0):pieces.extend(b.tile_buildings(frame,left,-128,left+128,128,[layer],flat))
        assert sum(s.uz_silk==key for s,l,h in pieces)==1,key
        assert all(s.uz_silk for s,l,h in pieces),key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-128,-128,128,128,[],flat)
    print(len(sr.SITES),'mapped anchors and split tiles passed')
    for city in sr.CENTRES:
        for cls,kind in [('mosque','mosque'),('madrasa','madrasa'),('caravanserai','caravan'),('marketplace','market'),('mausoleum','tomb'),('retail','shop'),('guest_house','inn')]:
            items=mod(city,cls)
            s=items[0][0]
            assert s.uz_silk==kind,(city,cls,s.uz_silk)
            check(items,kind not in sr.STREET)
        for cls in ('church','school','industrial','apartments'):assert not mod(city,cls)[0][0].uz_silk
    assert any(mod('Kokand','house',k=i)[0][0].uz_silk=='merchant' for i in range(20))
    for p in ((41.31,69.27),(40.39,71.77),(38.56,68.77),(39.82,64.45)):
        assert not sr.region(*p)
        assert not scene(*p,24)
    for y,x,style in [(41.378337,60.359904,'rampart'),(39.777789,64.410891,'arkwall')]:
        wall=[it for it in scene(y,x,550) if it[0].uz_silk==style]
        assert len(wall)>25
        check(wall[:8])
        print(style,len(wall),'sections')
    frame=geodesy.EnuFrame(*sr.REGISTAN)
    box=(-110,-110,110,110)
    zero=lambda p:np.zeros(len(p))
    jobs=sr.paving(frame,box,[],[],zero)
    assert len(jobs)==169
    assert len(sr.paving(frame,box,[],[dict(n=[[-60,0],[60,0]],w=5.)],zero))<len(jobs)
    assert not sr.paving(frame,box,[],[],lambda p:p[:,0])
    pieces,_,collision=sr.apply(None,frame,box,[],[],zero)
    assert not collision and pieces
    verify(pieces[0])
    verify(pieces[0][6])
    print('Five regions, both detail levels, skyline, collision and clear passages passed')
if __name__=='__main__':tests()
