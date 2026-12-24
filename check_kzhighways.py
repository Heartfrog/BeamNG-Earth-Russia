"""Exercise the Kazakh rural pass with actual game road specs and the offline site index."""
from check_estates import np,b,verify,patch,geodesy,roads
from types import SimpleNamespace as NS
import kzhighways as kh,kzhighart as art,highwaydetail as hd,blockworker

frame=geodesy.EnuFrame(48.65,67.16)
box=(-128.,-128.,128.,128.)
ground=lambda p:np.zeros(len(p))
spec=roads.Spec(8.,'paved',False,'trunk',False)
line=np.array([[-500.,0.,0.],[500.,0.,0.]])
def rows(sp=spec):return [('steppe',sp,line,None)]
def plan(pins,sp=spec,limits=box,terrain=ground,extras=(),park=(),fuel=(),rings=(),sea=None,f=frame,props=()):
    with patch.object(kh,'nearby',return_value=pins):
        return kh.plan(f,limits,rows(sp),rings,props,[],extras,park,fuel,terrain,None,sea)
def surfaces(pins,sp=spec,blocks=(),f=frame):
    with patch.object(kh,'nearby',return_value=pins):
        return kh.surfaces(f,box,rows(sp),[],[],blocks,ground,None)
def pin(kind,x=0,y=34,seed=55):
    return [(kind,np.array([float(x),float(y)]),None,seed)]

def checks():
    raw=[r for rs in kh.cells().values() for r in rs]
    assert {r[0] for r in raw}==set(kh.LINEAR+kh.SERVICES+('rail','track','farm','culvert'))
    assert len(raw)>29000
    assert not plan(pin('rest'),props=[['pylon',6.,43.,0.]])
    drift=plan([],f=geodesy.EnuFrame(51.4824182,71.2220762))
    assert len(drift)==8 and all(j.kind=='drift' for j in drift)
    assert not plan([]) and not surfaces([])
    assert not plan(pin('cafe'),spec._replace(urban=True))
    assert not plan(pin('fuel'),f=geodesy.EnuFrame(55.75,37.62))
    assert not plan(pin('motel'),terrain=lambda p:np.full(len(p),np.nan))
    assert not plan(pin('truck'),sea=NS(water=lambda a,b,wait:(np.ones(len(a)),np.ones(len(a)),True)))
    assert not plan(pin('rest'),terrain=lambda p:p[:,0])
    for kind in kh.SERVICES:
        pins=pin(kind)
        pads=surfaces(pins)
        jobs=plan(pins,extras=pads)
        assert kind in {j.kind for j in jobs},(kind,jobs)
        assert all(j.c[1]>4.9 for j in jobs)
        if kind in ('truck','rest'):
            assert len(pads)==1 and pads[0]['m']=='bne_dirt_gravel'
        if kind=='truck':
            assert len([j for j in jobs if j.kind=='lorry'])==1
            assert not any(j.kind=='lorry' for j in plan(pins,extras=pads,park=[[0,38,0]]))
    assert [j.kind for j in plan(pin('fuel'),fuel=[{'props':[dict(pos=[0,34,0])]}])]==['pylon']
    assert [j.kind for j in plan(pin('cafe'),rings=[np.array([[-7,27],[7,40]])])]==['cafe_sign']
    assert len(plan(pin('cafe')+pin('motel',x=57)))==1
    for kind in ('farm','track'):
        pins=pin(kind) if kind=='farm' else [(kind,np.zeros(2),np.array([0.,32.]),2)]
        assert not surfaces(pins)
        minor=spec._replace(cls='secondary')
        spur=surfaces(pins,minor)
        assert len(spur)==1 and 3.7<spur[0]['n'][0][1]<4.1
        assert not surfaces(pins,minor,spur)
        if kind=='farm':assert len(surfaces(pins+pin('farm',x=32,y=41),minor))==1
    assert not surfaces(pin('truck'),blocks=[dict(n=[[0,20,0],[0,50,0]],w=5)])
    for kind in kh.LINEAR:
        pins=[(kind,np.array([-6.,14.]),np.array([6.,14.]),23)]
        jobs=plan(pins,terrain=lambda p:p[:,0]*.03)
        assert len(jobs)==1 and np.isclose(jobs[0].rise,.36)
        assert not plan(pins,extras=[{'n':[[0,5,0],[0,32,0]],'w':3.5}])
        assert not plan(pins,props=[['pylon',0.,14.,0.]])
    pins=[('culvert',np.array([0.,-9]),np.array([0.,9]),44)]
    jobs=plan(pins)
    assert sum(j.kind=='culvert' for j in jobs)==2
    assert all(abs(j.c[1])>5 for j in jobs)
    assert not plan([('culvert',np.array([0.,7]),np.array([0.,20]),42)])
    pins=pin('rail',y=0)
    left=plan(pins,limits=(-200.,-128.,0.,128.))
    right=plan(pins,limits=(0.,-128.,200.,128.))
    assert len(left)==len(right)==3 and {j.seed for j in left}=={1,2,3}
    assert all(abs(j.c[0])==48*j.seed and abs(j.c[1])>5 for j in left+right)
    assert len(plan(pins,spec._replace(oneway=True,dir=1),limits=(-200,-120,200,120)))==3
    for kind in art.SIZE:
        job=art.Job(kind,np.array([64.,87.]),np.array([.8,.6]),.03,art.SIZE[kind][0],seed=2)
        pieces,guards,col=kh.attach(None,[job],box)
        assert len(guards)==1
        for m in (pieces[0],pieces[0][6]):
            verify(m)
            assert {m[4][i] for i in m[3]}=={art.MAT}
            assert 0<=m[1].min()<=m[1].max()<=1
        if col is not None:verify(col,True)
        else:assert kind in ('truck','pylon','advance','cafe_sign','motel_sign')
    for v2 in (False,True):
        edge=dict(layer='edge',m=roads.EDGE_DECAL['m'],w=1.6,n=[[0,4.8,0],[80,4.8,0]])
        far=dict(edge,n=[[0,60,0],[80,60,0]])
        with patch.object(roads,'SURFACE_V2',v2):
            kh.shoulders([edge,far],rows())
            assert edge['m']==('bne_edge_gravel' if v2 else 'bne_dirt_gravel')
            assert far['m']==roads.EDGE_DECAL['m']
    # Ten kilometres of straight highway with no site records, sampled across tile boundaries.
    ln=np.array([[0.,0.,0.],[10000.,0.,0.]])
    road=[('steppe',spec,ln,None)]
    counts=[]
    for f in (frame,geodesy.EnuFrame(52.13,67.17)):
        with patch.object(hd.kmplates,'candidates',return_value=[]):
            markers=[j for i in range(40) for j in hd.plan(f,(i*250,-50,i*250+250,50),road,[],[],[],[],ground)]
        assert 156<len(markers)<200
        assert len({tuple(j[1]) for j in markers})==len(markers)
        counts.append(sum(j[0]=='snow' for j in markers))
    assert not counts[0] and counts[1]>15
    print('Kazakhstan rural scenery:',len(raw),'mapped candidates, snow extensions per 10 km',counts)
if __name__=='__main__':checks()
