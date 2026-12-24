"""Exercise the Georgian planner with real road profiles, flag ranges and ribbon geometry."""
from types import SimpleNamespace as NS
from check_estates import b,verify,geodesy,np
import geroads as g,geroadart as art,roads
from geroadart import Job
GE=geodesy.EnuFrame(42.50446,44.45373)
box=(-10,-45,265,45)
sp=roads.Spec(8.,'paved',False,'trunk',False)
line=np.array([[0.,0.,0.],[250.,0.,0.]])
def plan(ground,frame=GE,flags=(),path=line,rings=(),key='trunk',walls=(),spec=sp):
    table=NS(feature=[0]*len(flags),value=flags,start=[.2]*len(flags),end=[.8]*len(flags))
    cells=[NS(ids=[key],rules={'flags':table})]
    return g.plan(frame,box,[(key,spec,path,0.)],cells,[],[],[],[],rings,walls,ground)
def slope(xy):
    x,y=xy.T
    return x*.048+np.maximum(abs(y)-6,0)*.83*np.sign(y)
def zero(xy):return xy[:,0]*0
def fixture(kind,x=0,y=0,w=5,h=0,k=0,u=(1.,0.),z=0.):
    return Job(kind,np.array([x,y],float),np.array(u),z,w,0.,h,k)
if __name__=='__main__':
    jobs=plan(slope)
    assert jobs and all(j.c[1]>4 for j in jobs if j.kind in ('wall','net'))
    assert all(j.c[1]<-4 for j in jobs if j.kind in ('block','barrier'))
    assert {'wall','net'}&{j.kind for j in jobs} and {'barrier','block'}&{j.kind for j in jobs}
    assert not plan(slope,frame=geodesy.EnuFrame(43.58,39.72))
    assert not plan(slope,spec=sp._replace(urban=True))
    assert not plan(slope,rings=[np.array([[-5.,-20.],[260.,-20.],[260.,20.]])])
    assert not plan(slope,walls=[dict(base=line[:,:2]+[0,5.56]),dict(base=line[:,:2]-[0,5.56])])
    assert not plan(lambda xy:np.full(len(xy),np.nan))
    assert any(j.kind=='drain' for j in plan(lambda xy:xy[:,0]*.066))
    galleries=[j for j in plan(slope,flags=['is_covered']) if j.kind=='gallery']
    assert galleries and all(52.5<=j.c[0]<=197.5 for j in galleries)
    for flags in ([],['is_tunnel'],['is_covered','is_bridge'],['is_covered','is_tunnel']):
        assert not any(j.kind=='gallery' for j in plan(slope,flags=flags))
    assert not any(j.kind=='gallery' for j in plan(zero,frame=geodesy.EnuFrame(41.71,44.8),flags=['is_covered']))
    tube=dict(m="asphalt",tunnel=True,deck=True,fixed=True,n=line,w=8.,portal=[True,False])
    portals=list(g.portals([tube],box))
    assert len(portals)==1 and not list(g.portals([dict(tube,portal=[False,False]),dict(tube,no_tube=True)],box))
    assert not list(g.portals([dict(tube,tunnel_h=3.2)],box))
    for group in (jobs,galleries,portals):
        scene=g.attach(None,group,box)
        for m in (scene[0][0],scene[0][0][6]):
            verify(m)
            assert 'bne_ge_roads' in {m[4][i] for i in m[3]}
            assert np.isfinite(m[0]).all() and len(m[0])<56000
        if group is not portals:verify(scene[2],True)
    coll=art.mesh(b,galleries,np.zeros(2),solid=True)
    xyz=coll[0][coll[2]]
    assert np.all((xyz[:,:,1].min(1)>5)|(xyz[:,:,1].max(1)<-5)|(xyz[:,:,2].min(1)>6))
    path=np.array([[0.,0.,0.],[55.,0.,0.],[74.,19.,0.],[80.,43.,0.]])
    assert any(j.kind=='bend' for j in plan(zero,path=path))
    stuff=set()
    for k in range(55):
        stuff.update(j.kind for j in plan(zero,key=str(k)))
        stuff.update(j.kind for j in plan(lambda p:-np.maximum(abs(p[:,1])-12,0),key=str(k)))
        if {'lookout','fruit','honey','water','shrine','cross'}<=stuff:break
    assert {'lookout','fruit','honey','water','shrine','cross'}<=stuff,stuff
    print('Georgian terrain, bends, structures, collision, map flags and rest stops passed',stuff)
