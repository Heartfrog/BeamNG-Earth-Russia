"""Offline tests for mapped Sughd buildings, public markets and farms."""
from check_osh import b,osh,layer,meshes,geodesy,AVENUE,WALK,box,SQUARE_BOX,verify,zero,flat,patch,np
from check_tajikistan import building,model
import sughd as sg

KH=(40.282,69.624)
FARM=(40.237,69.706)
POINT=(39.4988271,67.6153881)

def scene(key):
    _,y,x,*_=sg.SITES[key]
    frame=geodesy.EnuFrame(y,x)
    return [i for i in b.tile_buildings(frame,-128,-128,128,128,[],flat) if i[0].tj_north==key]

def sample(cls,w=30,d=14,n=1,point=KH,**extra):
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    at={'class':cls,'num_floors':n,'height':n*3.88,'roof_shape':'flat','seed_id':'sughd-sample',**extra}
    return b.plan(r,at,lat=point[0],lon=point[1])

def village():
    for k in range(44031,65000,23):
        s=building('Sughd',1,14,k)
        if sg.tj.choose(s,0,0) not in ('brick','veranda'):continue
        near,far,col=model(s,True)
        if sg.art.MAT in {near[4][i] for i in near[3]}:return near,far,col
    raise AssertionError('no arch')

def placement():
    for key,(_,y,x,*_) in sg.SITES.items():
        frame=geodesy.EnuFrame(y,x)
        items=scene(key)
        assert len(items)==1,key
        meshes(items,sg.art.MAT)
        near=b.build(items)
        for m in [b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))]:
            verify(m)
            assert abs(m[0][:,2].max()-near[0][:,2].max())<.02
        assert len(near[0])<56000
        r=(items[0][0].ring-128)*.9
        lat,lon,_=frame.enu_to_geodetic(*np.vstack([r,r[0]]).T,0.)
        f=layer(np.column_stack([lon,lat]),'yes',key);f.localize(frame)
        pieces=[]
        for left in (-128,0):
            pieces.extend(b.tile_buildings(frame,left,-128,left+128,128,[f],flat))
        assert len([s for s,_,_ in pieces if s.tj_north==key])==1
        assert all(s.tj_north in sg.SITES for s,_,_ in pieces),key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-128,-128,128,128,[],flat)
        if key in ('mug','citadel'):
            s=items[0][0];c=s.ring.mean(0);u=s.ring[1]-s.ring[0];u=u/np.linalg.norm(u)
            p,_,tri=b.collision_mesh(items)[:3]
            xx=((p[:,:2]-c)@u)[tri]
            assert not np.any((xx.min(1)<2)&(xx.max(1)>-2)&(p[:,2][tri].min(1)<4.2))
    print('Nine anchors, tile ownership, skyline and open fortress gates passed')

def run(point,roads=(),walks=(),bounds=SQUARE_BOX,fields=(),rings=(),ground=zero):
    f=geodesy.EnuFrame(*point)
    return osh.plan(f,bounds,list(roads),list(walks),[],[],[],[],list(rings),[],[],None,ground,[],None,fields,region=sg)

def checks():
    placement()
    for cls,k in [('teahouse','tea'),('marketplace','market'),('shop','shops'),('greengrocer','fruit'),
                  ('mosque','mosque'),('mausoleum','shrine'),('madrasa','madrasa')]:
        s=sample(cls)
        assert s.tj_north==k
        meshes([(s,0.,0.)],sg.art.MAT)
        assert not sample(cls,point=(38.56,68.77)).tj_north
        assert not sample(cls,point=(40.53,72.79)).tj_north
    for cls in ('church','school','hospital','apartments','office','house'):
        assert not sample(cls).tj_north
    assert not sample('place_of_worship',religion='christian').tj_north
    assert not sample('yes',subtype='residential',_sughd='market').tj_north
    assert sg.market(*POINT)
    for m in village()[:2]:verify(m)
    for pt in [(38.56,68.77),(40.53,72.79),(41.31,69.28)]:assert run(pt)==([],[],[])
    for pt,kind in [(POINT,'aisle'),((40.286,69.61622),'wall')]:
        jobs=run(pt)[2]
        assert any(j.kind==kind for j in jobs)
        out=sg.art.attach(None,jobs,SQUARE_BOX)
        for m in out[0]:
            verify(m);verify(m[6])
        verify(out[2],True)
        assert not run(pt,rings=[np.array([[-250.,-250.],[250.,250.]])])[2]
    f=geodesy.EnuFrame(*FARM)
    p=np.array([[0.,10.],[210.,10.],[210.,80.],[0.,80.],[0.,10.]])
    y,x,_=f.enu_to_geodetic(*p.T,0.)
    field=layer(np.column_stack((x,y)),'farmland','farm','land_use')
    water,trees,jobs=run(FARM,AVENUE,[WALK],box,[field,field])
    crops=[j for j in jobs if j.kind=='crop']
    assert crops and len({tuple(j.c) for j in crops})==len(crops)
    assert any(j.kind=='az_irrigation' for j in water)
    verify(sg.art.mesh(b,crops,np.zeros(2)))
    print('Sughd market, village, mapped farmland and worship checks passed')

if __name__=='__main__':checks()
