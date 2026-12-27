"""Check placement, native fallbacks and exported meshes without running the client."""
from check_estates import np,b,verify,ground,patch,geodesy,roads,box,line
from types import SimpleNamespace as NS
from copy import deepcopy
import kgstreet as ks,kgstreetart as art

frame=geodesy.EnuFrame(42.874,74.61)
lines=[('road',roads.Spec(8.,'paved',True,'primary',False),line,None)]

def plan(kind='',y=58,k=1,props=(),rings=(),blocks=(),park=(),fr=frame,elev=ground,pins=None,**kwargs):
    if pins is None:pins=[(kind,np.array([96.,y]),k)] if kind else []
    with patch.object(ks,'nearby',return_value=pins):
        return ks.plan(fr,box,lines,rings,props,park,blocks,[],elev,**kwargs)[0]

def checks():
    rows=[r for group in ks.cells().values() for r in group]
    assert len(rows)>5800 and {r[0] for r in rows}==set(ks.ORDER)
    for kind in ks.ORDER:
        _,y,x,k=next(r for r in rows if r[0]==kind)
        assert any(r[2]==k for r in ks.nearby(geodesy.EnuFrame(y,x),(-50,-50,50,50)))
    assert not plan('stop',fr=geodesy.EnuFrame(43.25,76.94))
    assert not plan('bare') and not plan('stop',y=40) and not plan('fuel',gas=False)
    assert not plan('fruit',elev=lambda p:p[:,0]*1.5)
    assert not plan('kiosk',existing=[np.array([[93.,55.],[99.,60.]])])
    assert plan('fruit',rings=[np.array([[94.,56.],[98.,61.]])])[0].kind=='fruit'
    assert not plan('tea',y=41) and not plan('ad',y=43)
    assert not plan('ad',park=[(96.,58.)])
    assert not plan('ad',blocks=[dict(n=[[96,52,0],[96,70,0]],w=5)])
    assert not plan('ad',walks=[dict(pts=line+[0.,18.,0.],w=2)])
    assert not plan('tea',previous=[NS(kind='cafe',c=np.array([95.,57.]))])
    assert not plan('fuel',previous=[NS(kind='fuel',c=np.array([95.,57.]))])
    assert plan('tea',rings=[np.array([[88.,51.],[101.,64.]])])[0].kind=='board'
    for name in ('ad','kiosk','tea','fruit','fuel'):
        jobs=plan(name)
        assert jobs and jobs[0].kind==name,name
        if name!='ad':assert np.allclose(ks.kh.right(jobs[0].u),[0,-1])
    assert {ks.mural('Bishkek',k) for k in range(110)}==set(art.MURALS)
    assert {ks.advert('Batken',k) for k in range(400)}==set(range(20,32))
    assert len(plan(pins=[('stop',np.array([96.,46.]),1),('stop',np.array([96.,47.]),2)]))==1
    assert not plan(pins=[('stop',np.array([96.,46.]),1),('bare',np.array([96.,47.]),2)])
    props=[['busshelter_wcu',96.,47.,.27,90.,1.,3.12,0.],['billboard',162.,52.,0.,10.,1.,11.95,0.]]
    native=plan('stop',y=46,props=props)
    assert len(native)==2 and native[0].kind in ('mosaic','wing') and native[1].kind=='ad'
    assert abs(native[0].z)<.001 and np.allclose(ks.kh.right(native[0].u),[0,-1])
    def apply(scene):
        return ks.apply(scene,frame,box,lines,[],[],props,[],[],[],ground)
    with patch.object(ks,'nearby',return_value=[]):
        mesh=art.mesh(b,native,np.zeros(2))
        full=([mesh]*roads.BLD_PARTS_MAX,[],None)
        assert apply(full) is full and len(props)==2
        packed=([mesh+(mesh,)]*roads.BLD_PARTS_MAX,[],None)
        merged=apply(packed)
        assert merged is not packed and not props and len(merged[0])==roads.BLD_PARTS_MAX
        verify(merged[0][0])
        verify(merged[0][0][6])
    with patch.object(ks,'nearby',return_value=[('fruit',np.array([96.,58.]),1)]):
        base=([],[[93.,55.,0.,99.,61.,4.]],None)
        args=(base,frame,box,lines,[],[],[],[],[],[],ground)
        assert ks.apply(*args,base_boxes=1) is not base
        assert ks.apply(*args,base_boxes=0) is base
    fuel=[dict(id='1',areas=[dict(pos=[96.,58.,0.])],props=[
        dict(shape='levels/west/s_fuel_structure_06.dae',pos=[96.,58.,4.8],yaw=45,scale=[.9,.8,1.])])]
    before=deepcopy(fuel)
    kinds=[j.kind for j in plan('fuel',fuel=fuel)]
    assert 'fascia' in kinds and 'fuel' not in kinds and fuel==before,kinds
    assert not plan('fuel',fuel=fuel,gas=False)
    for name,(w,d,h) in art.SIZE.items():
        job=art.Job(name,np.array([120.,90.]),np.array([1.,0.]),2.,w,height=8.61 if name=='fascia' else 0,seed=1)
        scene=art.attach(None,[job],box)
        for mesh in (scene[0][0],scene[0][0][6]):
            verify(mesh)
            assert mesh[1].min()>=0 and mesh[1].max()<=1
            assert {b.MATERIALS[i] for i in mesh[3]}=={art.MAT}
        if name=='fascia':assert scene[2] is None and not scene[1]
        else:verify(scene[2],True)
        if name=='fuel':
            col=art.mesh(b,[job],job.c,solid=True)
            v=col[0][col[2]]
            assert np.all((v[:,:,0].min(1)>2.2)|(v[:,:,0].max(1)<-2.2)|(v[:,:,2].min(1)>6.7))
    print('KG street furniture placement, clearance, fallback, fuel preservation, LOD and collision passed')

if __name__=='__main__':checks()
