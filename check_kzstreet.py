"""Kazakh street furniture, offline placement, native fallback, country and clearance checks."""
from check_estates import np,b,verify,flat,ground,patch,geodesy,roads,fixture,box,line
from types import SimpleNamespace
import gestreet,runetwork as net,furniture as f,poleprofiles,kzstreet as ks,kzstreetart as art,kazakhstan

frame=geodesy.EnuFrame(43.252,76.945)
outside=geodesy.EnuFrame(55.75,37.62)
lines=[('street',roads.Spec(8.,'paved',True,'residential',False),line,None)]
def plan(kind='',props=(),y=58,rings=(),items=(),blocks=(),elev=ground,fr=frame,park=()):
    pins=[(kind,np.array([96.,y]),1)] if kind else []
    with patch.object(ks,'nearby',return_value=pins):
        return ks.plan(fr,box,lines,items,rings,props,park,blocks,[],elev)[0]

def checks():
    rows=[p for r in ks.cells().values() for p in r]
    assert len(rows)>23000 and {r[0] for r in rows}==set(ks.PRIORITY)
    assert any(k=='tea' for k,p,s in ks.nearby(geodesy.EnuFrame(49.788003,73.103877),(-40,-40,40,40)))
    assert not plan() and not plan('stop',fr=outside)
    assert plan('fruit',park=[(96.,58.)])[0].kind=='board'
    assert not plan('store',elev=lambda p:p[:,0]*2)
    assert not plan('play',blocks=[dict(n=[[95,51,0],[95,78,0]],w=4)])
    assert not plan('play',y=41)
    assert not plan('ad',y=43)
    assert plan('store',rings=[np.array([[90.,52.],[99.,63.]])])[0].kind=='board'
    for name in ks.PRIORITY:
        jobs=plan(name)
        assert len(jobs)==1 and jobs[0].kind==('glass' if name=='stop' else name),name
    for kind,(width,d,h) in art.SIZE.items():
        job=art.Job(kind,np.array([120.,90.]),np.array([1.,0.]),2.,width,seed=5)
        scene=art.attach(None,[job],box)
        for mesh in (scene[0][0],scene[0][0][6]):
            verify(mesh)
            assert np.min(mesh[1])>=0 and np.max(mesh[1])<=1
            assert {b.MATERIALS[i] for i in mesh[3]}=={art.MAT}
        verify(scene[2],True)
    props=[['busshelter',96.,47.,.2,90.,1.,2.9,0.]]
    assert len(plan('stop',props,y=46))==1
    billboard=['billboard',96.,58.,.2,42.,1.,11.95,0.]
    assert len(plan('ad',[billboard]))==1 and plan('ad',[billboard])[0].seed!=1
    assert ks.shelter(False,False,21)=='remote' and ks.shelter(True,False,78)=='mosaic'
    def run(scene):return ks.apply(scene,frame,box,lines,[],[],props,[],[],[],ground)
    with patch.object(ks,'nearby',return_value=[]):
        full=([None]*roads.BLD_PARTS_MAX,[],None)
        assert run(full) is full and props
        assert run(None) and not props
    for seed,kind in [(3,'play'),(103,'court')]:
        s=fixture(seed)
        s.kz_zone='Almaty';s.kz_industry=s.kz_culture=''
        assert plan(items=[(s,0.,0.)],rings=[s.ring])[0].kind==kind
    assert poleprofiles.selector(None,frame)('a',10.,10.,0.)==net.STYLE
    poles=[[net.STYLE.group,x,30.,0.,90.,1.,8.5,0.] for x in (10.,52.,94.)]
    wires=net.Network()
    net.repair(wires,poles,box,[],[],frame,flat)
    n=len(wires)
    assert n>0
    gestreet.cables(wires,outside,flat,kz=True)
    assert len(wires)==n
    gestreet.cables(wires,frame,flat,kz=True)
    assert len(wires)==n+8 and all(f.wire_ends(w) for w in wires)
    for angle in (0,90):
        s=SimpleNamespace(kz_zone='Almaty',ps_yard=(np.zeros(2),np.array([1.,0.]),14.,0.,angle,202,None,[]))
        m=b.Mesh()
        kazakhstan.courtyard(m,s,0.,False,b.MATERIALS)
        p,u,t,i,c=m.arrays()
        verify((p,u,t,i,b.MATERIALS,c))
        assert p[:,2].max()>4.3
    print('Kazakhstan street sites, near/far and collision meshes, gate pipes and connected wiring passed')
if __name__=='__main__':checks()
