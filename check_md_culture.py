"""Offline checks for mapped churches, cultural halls and memorial details."""
from check_dniester import b,geodesy,flat,verify,args,sp,np,BOUNDS,patch,mapgeom
from collections import Counter
import mdculture as md,mdmemorial as mem
from geroadart import Job
CROSS=(47.3312299,28.594066)
YARD=(47.33976636,28.76430917)
def site(i):
    _,kind,y,x,*_=next(p for p in md.data()[0] if p[0]==i)
    frame=geodesy.EnuFrame(y,x)
    return [it for it in b.tile_buildings(frame,*BOUNDS,[],flat) if it[0].md_culture==kind+'_'+str(i)]
def road(path):
    return [('test',sp._replace(cls='tertiary',width=8.),np.array([[*p,0.] for p in path]),0.)]
def detail(kind,k=1):
    return Job(kind,np.zeros(2),np.array([1.,0.]),0.,mem.SIZE[kind][0],seed=k)
def checks():
    for i in (617885915,218347979,218347976,84193388,84193424,897536665,897606389,218348008,812507268,1533915826,105242080):
        its=site(i)
        assert len(its)==1,i
        item=its[0][0]
        for mesh in [b.build(its),b.build(its,True),*b._sky_mesh(b._sky_simplify(its,copy=True))]:
            verify(mesh)
            assert len(mesh[0])<35000
        collision=b.collision_mesh(its)
        verify(collision,True)
        if i==617885915:
            axis=item.ring[1]-item.ring[0];axis/=np.linalg.norm(axis)
            p,_,tri=collision[:3]
            x=(p[:,:2]-100)@axis
            assert not np.any((x[tri].min(1)<4.5)&(x[tri].max(1)>-4.5)&(p[tri,2].min(1)<6.8))
        assert not b.collider_boxes(its,0,0)
        _,kind,y,x,*_=next(row for row in md.data()[0] if row[0]==i)
        frame=geodesy.EnuFrame(y,x)
        r=item.ring-100
        la,lo,_=frame.enu_to_geodetic(*np.vstack([r,r[0]]).T,0.)
        points=np.column_stack([lo,la]);off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array(['site']),np.array([mapgeom.POLYGON],np.uint8),
             off,off,off*len(points),points,attrs={'class':np.array(['church'])})
        layer.localize(frame)
        pieces=[]
        for l in (-100,0):pieces.extend(b.tile_buildings(frame,l,-100,l+100,100,[layer],flat))
        assert sum(it[0].md_culture==item.md_culture for it in pieces)==1
        assert all(it[0].md_culture for it in pieces)
        with patch.object(b.ps5,'MODE','off'):assert not b.tile_buildings(frame,*BOUNDS,[],flat)
        print(item.md_culture,len(b.build(its)[0]))
    for y,x,key in [(47.0260634,28.8345275,'cathedral'),(47.3029285,28.9678849,'pestera'),(47.3013653,28.9711504,'maria')]:
        here=b.tile_buildings(geodesy.EnuFrame(y,x),-10,-10,10,10,[],flat)
        assert len(here)==1 and here[0][0].md_form==key
    frame=geodesy.EnuFrame(*CROSS)
    mapped=road([(63.201,33.445),(-6.938,8.948)])
    jobs=mem.plan(frame,BOUNDS,*args(mapped))
    assert any(j.seed==5981679795 for j in jobs)
    for roads in ([],road([(-100.,0.),(100.,0.)])):
        assert not any(j.seed==5981679795 for j in mem.plan(frame,BOUNDS,*args(roads)))
    frame=geodesy.EnuFrame(*YARD)
    roads=road([(-125.,0.),(125.,0.)])
    obstacle=np.array([[-35.,-25.],[-12.,25.]])
    jobs=mem.plan(frame,BOUNDS,*args(roads,[obstacle]))
    assert jobs and all(j.kind=='graves' and abs(j.c[1])>6 for j in jobs)
    assert all(not ((j.c>obstacle[0]-1)&(j.c<obstacle[1]+1)).all() for j in jobs)
    built=mem.apply(None,frame,BOUNDS,*args(roads,[obstacle]))
    for part in built[0]:verify(part);verify(part[6])
    verify(built[2],True)
    for kind in ('stones','wayside','graves'):
        verify(mem.mesh(b,[detail(kind)],np.zeros(2)))
    assert not list(mem.candidates(geodesy.EnuFrame(45.2,27.95),BOUNDS,np.array([[45.2,27.95],[45.2004,27.95],[45.2,27.9504],[45.2,27.95]])))
    print('Cemetery',len(jobs),'groups, roadside and duplicate checks OK')
if __name__=='__main__':checks()
