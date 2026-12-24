"""Exercise field placement and draped access roads with an offline client."""
from check_estates import b,verify,np,geodesy,patch,os
import azoil as oil,azoilart as art,blockworker
from types import SimpleNamespace
from make_az_industry import NAME
assert NAME==art.MAT

def checks():
    rows=oil.records()['jobs'][0]
    assert set(j[2] for j in rows)==set(art.SIZES)|{'pipe','fence'}
    box=(-128.,-128.,128.,128.)
    frame=geodesy.EnuFrame(40.328404,49.827599)
    def run(lines=(),ground=lambda pts:np.zeros(len(pts)),rings=(),wells=(),sea=None,f=frame):
        return oil.prepare(f,box,lines,[],rings,[],[],[],ground,None,wells,sea)
    near=lambda jobs:[j for j in jobs if np.linalg.norm(j[1])<2.]
    jobs,_=run()
    assert near(jobs)[0][0]=='jack'
    assert not near(run(wells=[[0,0,0,0]])[0])
    assert not near(run(rings=[np.array([[-9.,-9.],[9.,9.]])])[0])
    assert not run(ground=lambda p:np.full(len(p),np.nan))[0]
    assert not run(sea=SimpleNamespace(water=lambda y,x,wait:(np.ones(len(x)),np.zeros(len(x)),True)))[0]
    assert not run(f=geodesy.EnuFrame(40.18,44.51))[0]
    line=np.array([[-130.,-24.],[130.,-24.]])
    assert not run(lines=[(line,3.,'motorway',False)])[1]
    jobs,drives=run(lines=[(line,2.,'service',False)])
    assert drives and all(d['m']=='bne_dirt_gravel' for d in drives)
    assert all(abs(j[1][1]+24)>2. for j in jobs)
    with patch.dict(os.environ,BNE_AZ_PUMP_ANIMATION='1'):
        wells=[]
        oil.attach(None,jobs,box,wells,[])
        assert len(wells)==sum(j[0]=='jack' for j in jobs) and all(len(w)==4 for w in wells)
    with patch.dict(os.environ,BNE_AZ_PUMP_ANIMATION='0'):
        for kind in set(art.SIZES)|{'pipe','fence'}:
            job=(kind,np.zeros(2),np.array([1.,0.]),2.,215,10 if kind in ('pipe','fence') else 0,.3)
            wells=[]
            parts,guards,collision=oil.attach(None,[job],box,wells,[])
            assert len(guards)==1 and not wells
            for m in (parts[0],parts[0][6]):
                verify(m)
                assert {m[4][i] for i in m[3]}=={art.MAT}
                assert m[1].min()>=0 and m[1].max()<=1
            verify(collision,True)
    for name,y,x in [('shed',40.4,49.85),('tank',*oil.records()['tanks'][0][100][:2])]:
        t=np.arange(16)*np.pi/8
        r=np.array([[-16.,-8.],[16.,-8.],[16.,8.],[-16.,8.]]) if name=='shed' else np.column_stack([np.cos(t),np.sin(t)])*9
        attrs={'class':'industrial','num_floors':1,'roof_shape':'flat','height':8}
        s=b.plan(r,attrs,lat=y,lon=x)
        assert s.az_industry==name,(name,s.az_industry)
        verify(b.build([(s,0.,0.)]))
        verify(b.collision_mesh([(s,0.,0.)]),True)
        assert not b.plan(r,attrs,lat=40.18,lon=44.51).az_industry
        with patch.object(b.ps5,'MODE','off'):
            assert not b.plan(r,attrs,lat=y,lon=x).az_industry
    print('Industrial near/far meshes, collisions, country scope, pump rows and gravel access passed')
if __name__=='__main__':checks()
