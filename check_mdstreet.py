"""Check placement, native fallbacks and exported meshes without running the client."""
from check_estates import np,b,verify,ground,patch,geodesy,roads,box,line
from types import SimpleNamespace as NS
from copy import deepcopy
import mdstreet as ks,mdstreetart as art

frame=geodesy.EnuFrame(47.024,28.831)
lines=[('road',roads.Spec(8.,'paved',True,'primary',False),line,None)]

def plan(kind='',y=58,k=1,props=(),rings=(),blocks=(),park=(),fr=frame,elev=ground,pins=None,**kwargs):
    if pins is None:pins=[(kind,np.array([96.,y]),k)] if kind else []
    with patch.object(ks,'nearby',return_value=pins),patch.object(ks,'avenue'):
        return ks.plan(fr,box,lines,rings,props,park,blocks,[],elev,**kwargs)[0]

def checks():
    rows=[r for group in ks.cells().values() for r in group]
    kinds={r[0] for r in rows}
    assert len(rows)>15000 and set(ks.ORDER)<=kinds<=set(ks.ORDER)
    from pathlib import Path
    from PIL import Image
    import json
    m=json.loads(Path('server/ps_assets/materials.json').read_bytes())[art.MAT]
    assert m['Stages'][0]['baseColorMap'].endswith('/'+art.MAT+'.color.png')
    with Image.open('textures/'+art.MAT+'.color.png') as atlas:assert atlas.size==(2048,4096)
    for kind in {r[0] for r in rows}:
        _,y,x,k=next(r for r in rows if r[0]==kind)
        assert any(r[2]==k for r in ks.nearby(geodesy.EnuFrame(y,x),(-50,-50,50,50)))
    assert not plan('stop',fr=geodesy.EnuFrame(43.25,76.94))
    assert not plan('stop',y=47,previous=[NS(kind='shelter',c=np.array([96.,47.]))])
    assert not plan('fuel',previous=[NS(kind='station',c=np.array([95.,56.]))])
    assert not plan('bare') and not plan('stop',y=40) and not plan('fuel',gas=False)
    assert [j.kind for j in plan('fuel',y=47)]==['pylon']
    assert not plan('fruit',elev=lambda p:p[:,0]*1.5)
    assert not plan('kiosk',existing=[np.array([[93.,55.],[99.,60.]])])
    assert plan('fruit',rings=[np.array([[94.,56.],[98.,61.]])])[0].kind=='fruit'
    assert not plan('dining',y=41) and not plan('ad',y=43)
    assert not plan('ad',park=[(96.,58.)])
    assert not plan('ad',blocks=[dict(n=[[96,52,0],[96,70,0]],w=5)])
    assert not plan('ad',walks=[dict(pts=line+[0.,18.,0.],w=2)])
    assert not plan('dining',previous=[NS(kind='cafe',c=np.array([95.,57.]))])
    assert not plan('fuel',previous=[NS(kind='fuel',c=np.array([95.,57.]))])
    assert plan('dining',rings=[np.array([[88.,51.],[101.,64.]])])[0].kind=='board'
    for name in ('ad','kiosk','pastry','fruit','fuel','bakery','auto','grocery','pharmacy','dining','bins','fountain'):

        jobs=plan(name)
        assert jobs and jobs[0].kind==name,name
        if name not in ('ad','play'):assert np.allclose(ks.kh.right(jobs[0].u),[0,-1])
    assert {ks.mural('Chișinău',k) for k in range(110)}==set(art.MURALS)
    assert {ks.advert('Codrii',k) for k in range(900)}==set(range(20,32))
    assert len(plan(pins=[('stop',np.array([96.,46.]),1),('stop',np.array([96.,47.]),2)]))==1
    assert not plan(pins=[('stop',np.array([96.,46.]),1),('bare',np.array([96.,47.]),2)])
    props=[['busshelter_wcu',96.,47.,.27,90.,1.,3.12,0.],['billboard',162.,52.,0.,10.,1.,11.95,0.]]
    native=plan('stop',y=46,props=props)
    assert len(native)==2 and native[0].kind in ('concrete','wing','glass','mosaic') and native[1].kind=='ad'
    assert abs(native[0].z)<.001 and np.allclose(ks.kh.right(native[0].u),[0,-1])
    def apply(scene):
        return ks.apply(scene,frame,box,lines,[],[],props,[],[],[],ground)
    with patch.object(ks,'nearby',return_value=[]),patch.object(ks,'avenue'):
        mesh=art.mesh(b,native,np.zeros(2))
        full=([mesh]*roads.BLD_PARTS_MAX,[],None)
        assert apply(full) is full and len(props)==2
        packed=([mesh+(mesh,)]*roads.BLD_PARTS_MAX,[],None)
        merged=apply(packed)
        assert merged is not packed and not props and len(merged[0])==roads.BLD_PARTS_MAX
        verify(merged[0][0])
        verify(merged[0][0][6])
    with patch.object(ks,'nearby',return_value=[('fruit',np.array([96.,58.]),1)]),patch.object(ks,'avenue'):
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
    with patch.object(ks,'station_seed',return_value=2):
        station=plan('fuel',fuel=fuel)
    assert [(j.kind,j.seed) for j in station]==[('fascia',2),('pylon',2)]
    assert fuel==before
    for name,(w,d,h) in art.SIZE.items():
        job=art.Job(name,np.array([120.,90.]),np.array([1.,0.]),2.,w,height=8.61 if name=='fascia' else 0,seed=1)
        scene=art.attach(None,[job],box)
        for mesh in (scene[0][0],scene[0][0][6]):
            verify(mesh)
            assert mesh[1].min()>=0 and mesh[1].max()<=1
            assert {b.MATERIALS[i] for i in mesh[3]}=={art.MAT}
        if name in art.LIGHT:assert scene[2] is None and not scene[1]
        else:verify(scene[2],True)
        if name=='fuel':
            col=art.mesh(b,[job],job.c,solid=True)
            v=col[0][col[2]]
            assert np.all((v[:,:,0].min(1)>2.2)|(v[:,:,0].max(1)<-2.2)|(v[:,:,2].min(1)>6.7))
    assert {ks.shelter('Chișinău',i) for i in range(500)}=={'wing','mosaic','concrete','glass'}
    assert plan('market')[0].kind=='market'
    assert not plan('fountain',items=[(NS(md_props=[('md_well',np.array([95.,55.]))]),0.,0.)])
    assert not plan('bins',park=[(96.,58.)])
    assert not plan('fruit',previous=[NS(kind='stall',c=np.array([96.,59.]))])
    for kind in ('wash','supply','wine'):
        assert plan(kind)[0].height==ks.signs[kind][0]
    east=plan('pharmacy',fr=geodesy.EnuFrame(46.8374,29.61))[0]
    assert east.seed>=art.EAST and plan('pharmacy')[0].seed<art.EAST
    uv=art.mesh(b,[east],east.c)[1]
    assert (uv==art.UV[art.RUSSIAN[9],0]).all(1).any() or np.isclose(uv,art.UV[art.RUSSIAN[9],0]).all(1).any()
    found=set()
    for cls in ('residential','secondary'):
        for i in range(40):
            roads_local=[(str(i),roads.Spec(8.,'paved',True,cls,False),line,None)]
            with patch.object(ks,'nearby',return_value=[]):
                jobs,_=ks.plan(frame,box,roads_local,[],[],[],[],[],ground)
            for j in jobs:
                assert abs(j.c[1]-40)>4+art.SIZE[j.kind][1]
                found.add(j.kind)
    assert {'pipe','banner','flowers','ad'}<=found,found
    import gestreet,runetwork as net,furniture as f,poleprofiles
    from check_estates import flat,fixture
    outside=geodesy.EnuFrame(42.874,74.61)
    assert poleprofiles.selector(None,outside)('a',10.,10.,0.)!=net.STYLE
    assert poleprofiles.selector(None,frame)('a',10.,10.,0.)==net.STYLE
    poles=[[net.STYLE.group,x,30.,0.,90.,1.,8.5,0.] for x in (10.,52.,94.)]
    wires=net.Network()
    net.repair(wires,poles,box,[],[],frame,flat)
    n=len(wires)
    assert n>0
    gestreet.cables(wires,outside,flat,md=True)
    assert len(wires)==n
    gestreet.cables(wires,frame,flat,md=True)
    assert len(wires)==n+8 and all(f.wire_ends(w) for w in wires)
    print('Moldova street kit passed',len(rows),len(art.SIZE),'models')
if __name__=='__main__':checks()
