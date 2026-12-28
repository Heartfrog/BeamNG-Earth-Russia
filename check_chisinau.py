"""Offline Chișinău placement, collision, skyline and trolleybus checks."""
from check_ashgabat import b,geodesy,flat,verify,np,mapgeom,patch,sp,box,zero
import chisinau as md

CITY=[('government',5,61,27,'limestone'),('office',12,33,18,'glass'),
      ('apartments',14,46,19,'terrace'),('apartments',8,58,15,'screen'),
      ('marketplace',2,48,26,'market'),('mall',4,55,26,'mall'),
      ('commercial',2,29,15,'merchant'),('theatre',4,46,21,'modernist')]

def city(case):
    cls,n,w,d,form=CITY[case]
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    for i in range(120):
        at={'class':cls,'num_floors':n,'height':3.5*n,'roof_shape':'flat','seed_id':str(i)}
        s=b.plan(r,at,lat=47.024,lon=28.835)
        if s.md_form==form:
            assert not b.plan(r,at,lat=47.76,lon=27.93).md_form
            return [(s,0.,0.)]
    raise AssertionError((cls,s.md_form))

def site(key):
    frame=geodesy.EnuFrame(*md.SITES[key][:2])
    return [i for i in b.tile_buildings(frame,-128,-128,128,128,[],flat) if i[0].md_form==key]

def gates():
    frame=geodesy.EnuFrame(46.97670,28.87102)
    return b.tile_buildings(frame,-220,-220,220,220,[],flat)

def check():
    for key,(lat,lon,_,w,d,h) in md.SITES.items():
        its=site(key)
        assert len(its)==1,key
        frame=geodesy.EnuFrame(lat,lon)
        verify(b.collision_mesh(its),True)
        for mesh in [b.build(its),b.build(its,True),*b._sky_mesh(b._sky_simplify(its,copy=True))]:
            verify(mesh)
            assert len(mesh[0])<56000 and md.art.MAT in {mesh[4][i] for i in mesh[3]}
            assert abs(mesh[0][:,2].max()-h)<2.5,(key,mesh[0][:,2].max())
        r=its[0][0].ring-128
        y,x,_=frame.enu_to_geodetic(*np.vstack((r,r[0])).T,0.)
        a=np.column_stack((x,y));off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*len(a),a,attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        pieces=[]
        for left in (-128,0):
            pieces.extend(b.tile_buildings(frame,left,-128,left+128,128,[layer],flat))
        assert sum(i[0].md_form==key for i in pieces)==1 and all(i[0].md_form in md.SITES or i[0].md_culture=='hall_46872895' for i in pieces),key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-128,-128,128,128,[],flat)
        print(key,flush=True)
    assert len(gates())==8
    for i in range(len(CITY)):
        its=city(i)
        for mesh in [b.build(its),b.build(its,True)]:
            verify(mesh)
            assert md.art.MAT in {mesh[4][j] for j in mesh[3]}
        verify(b.collision_mesh(its),True)
    print('Landmark placement and district profiles passed')


def street():
    import mdboulevard as av
    frame=geodesy.EnuFrame(46.97670,28.87102)
    bounds=(-165,-165,165,165)
    # Dacia is divided at the Gates. Build test roads from mapped centrelines.
    spans=list(av.spans(frame,bounds))
    assert spans
    roads=[]
    for i,(p,q,n,N,single) in enumerate(spans):
        path=np.column_stack(([p,q],[0.,0.]))
        roads.append((str(i),sp._replace(urban=True,cls='primary',width=10.,oneway=True),path,0.))
    args=(roads,[],[],[],[],[],[],[],[],None,zero,[],None)
    jobs,trees=av.plan(frame,bounds,*args)
    assert any(r>.1 for *_,r,c in jobs) and trees,(len(jobs),len(trees))
    from azinfra import clearance
    free=clearance(roads,[],[],[],None)
    assert all(free(j[0],.5) for j in jobs if j[4]>.1)
    assert all(free(t[1:3],1.25) for t in trees)
    assert all(h>5.5 and H>5.5 for p,h,q,H,r,col in jobs if r<.1)
    assert not av.plan(geodesy.EnuFrame(47.76,27.93),bounds,*args)[0]
    assert not av.plan(frame,bounds,[],*args[1:])[0]
    assert len(spans)==sum(len(list(av.spans(frame,box))) for box in ((-165,-165,0,165),(0,-165,165,165)))
    result,_=av.apply(None,frame,bounds,*args)
    verify(result[0][0])
    assert result[2] is None
    print(len(spans),'mapped spans',len(jobs),'wire and support elements',len(trees),'trees')

if __name__=='__main__':
    check()
    street()
