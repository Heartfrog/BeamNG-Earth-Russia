"""Offline coverage, texture, ownership, open gateway and road clearance checks."""
from check_chisinau import b,geodesy,flat,verify,np,mapgeom,patch,sp,zero
import moldova,dniester as dn,dniesterart as art,dniesterstreet as street,mdboulevard,nightwindows
from geroadart import Job
from collections import Counter
CITY=(46.835,29.612)
BOUNDS=(-100,-100,100,100)
def site(key):
    frame=geodesy.EnuFrame(*dn.SITES[key][:2])
    return [a for a in b.tile_buildings(frame,*BOUNDS,[],flat) if a[0].dn_form==key]
def building(cls,n,w,d,seed=0,location=CITY,mixed=False):
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    attrs={'class':cls,'num_floors':n,'height':n*(5 if cls=='industrial' else 3.45),'roof_shape':'flat','seed_id':str(seed)}
    if mixed:attrs['subtype']='mixed_use'
    return b.plan(r,attrs,lat=location[0],lon=location[1])
def sample(cls,n,w,d,k=0,mixed=False):return [(building(cls,n,w,d,k,mixed=mixed),0.,0.)]
def args(roads=(),rings=(),drives=None):return (roads,[],[],[],drives or [],[],rings,[],[],None,zero,[],None)
def mesh(jobs):return street.mesh(b,jobs,np.zeros(2))
def item(kind):
    return Job(kind,np.zeros(2),np.array([1.,0.]),0.,3.1 if kind=='post' else 4.)
def check():
    assert len(dn.data()[1])==13
    assert all(dn.inside(*pt) for pt in dn.data()[1])
    assert all(dn.inside(*pt) for pt in [CITY,(46.823,29.48),(47.765,29.01),(46.85,29.61)])
    for y,x in [(46.64,29.41),(46.832,29.39),(47.023,28.83),(46.478,30.72),(47.145,29.1)]:
        assert not dn.inside(y,x),(y,x)
        assert not building('shop',1,16,10,location=(y,x)).dn_form
    for key,(lat,lon,_,w,d,h) in dn.SITES.items():
        its=site(key)
        assert len(its)==1,key
        frame=geodesy.EnuFrame(lat,lon)
        for meshdata in [b.build(its),b.build(its,True),*b._sky_mesh(b._sky_simplify(its,copy=True))]:
            verify(meshdata)
            assert len(meshdata[0])<56000 and dn.MAT in {meshdata[4][i] for i in meshdata[3]}
        collision=b.collision_mesh(its)
        verify(collision,True)
        if key=='citadel':
            assert b.collider_boxes(its,0,0)==[]
            p,_,tri=collision[:3]
            axis=its[0][0].ring[1]-its[0][0].ring[0];axis/=np.linalg.norm(axis)
            local=(p[:,:2]-100)@np.array([axis,[axis[1],-axis[0]]]).T
            for x,y in [(-5,56),(-12,84),(0,0)]:
                t=local[tri]
                assert not np.any((t[:,:,0].min(1)<x+1.85)&(t[:,:,0].max(1)>x-1.85)&
                                  (t[:,:,1].min(1)<y+1)&(t[:,:,1].max(1)>y-1)&(p[tri,2].min(1)<4))
        r=its[0][0].ring-100
        y,x,_=frame.enu_to_geodetic(*np.vstack((r,r[0])).T,0.)
        pts=np.column_stack((x,y));off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*len(pts),pts,attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        pieces=[]
        for left in (-100,0):pieces.extend(b.tile_buildings(frame,left,-100,left+100,100,[layer],flat))
        assert sum(i[0].dn_form==key for i in pieces)==1 and all(i[0].dn_form in dn.SITES or i[0].md_culture=='chapel_298349400' for i in pieces),key
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,*BOUNDS,[],flat)
        print(key,len(b.build(its)[0]),flush=True)
    for cls,n,w,d,form in [('shop',1,24,12,'store'),('office',6,36,16,'offices'),
                            ('industrial',2,54,22,'works'),('government',3,44,23,'hall')]:
        its=sample(cls,n,w,d)
        assert its[0][0].dn_form==form,(cls,its[0][0].dn_form)
        verify(b.build(its));verify(b.collision_mesh(its),True)
    mixed=sample('apartments',7,43,16,1,True)
    assert moldova.choose(*mixed[0])=='shop'
    lit=nightwindows.select(b.build(mixed))
    assert dn.MAT+'_lit' in {lit[4][i] for i in lit[3]}
    print('Apartment mix',Counter(moldova.choose(building('apartments',9,38,14,k),0,0) for k in range(160)))
    frame=geodesy.EnuFrame(46.857526,29.439995)
    path=np.array([[-125.,0.,0.],[125.,0.,0.]])
    roads=[('test',sp._replace(urban=True,cls='primary',width=10.),path,0.)]
    jobs=street.plan(frame,BOUNDS,*args(roads))
    posts=[j for j in jobs if j.kind=='post']
    assert len(posts)==1 and abs(posts[0].c[1])>7.5
    assert not any(j.kind=='post' for j in street.plan(frame,BOUNDS,*args()))
    obstacle=np.array([[-60.,-60.],[60.,60.]])
    assert not street.plan(frame,BOUNDS,*args(roads,[obstacle]))
    attached=street.apply(None,frame,BOUNDS,*args(roads))
    verify(attached[0][0]);verify(attached[2],True)
    frame=geodesy.EnuFrame(*dn.SITES['suvorov'][:2])
    plaza=street.plan(frame,BOUNDS,*args())
    assert any(j.kind=='paving' for j in plaza) and any(j.kind=='banner' for j in plaza)
    verify(mesh(plaza))
    frame=geodesy.EnuFrame(*CITY)
    box=(-310,-310,310,310)
    spans=list(mdboulevard.spans(frame,box,True))
    assert spans
    roads=[(str(i),sp._replace(urban=True,cls='primary'),np.column_stack(([p,q],[0.,0.])),0.)
           for i,(p,q,*_) in enumerate(spans)]
    wires,_=mdboulevard.plan(frame,box,*args(roads),east=True)
    assert any(j[4]==.156 for j in wires)
    assert all(j[1]>5.4 for j in wires if j[4]<.1)
    frame=geodesy.EnuFrame(*dn.data()[2][0].mean(0))
    jobs=street.plan(frame,BOUNDS,*args())
    assert any(j.kind=='panel' for j in jobs)
    verify(mesh(jobs))
    print(len(spans),'wire spans',len(jobs),'perimeter sections',len(dn.data()[1]),'checkpoint nodes')

if __name__=='__main__':check()
