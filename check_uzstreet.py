"""Check placement, native fallbacks and exported meshes without running the client."""
from check_estates import np,b,verify,ground,patch,geodesy,roads,box,line
from types import SimpleNamespace as NS
from copy import deepcopy
import uzstreet as ks,uzstreetart as art

frame=geodesy.EnuFrame(41.3,69.25)
lines=[('road',roads.Spec(8.,'paved',True,'primary',False),line,None)]

def plan(kind='',y=58,k=1,props=(),rings=(),blocks=(),park=(),fr=frame,elev=ground,pins=None,**kwargs):
    if pins is None:pins=[(kind,np.array([96.,y]),k)] if kind else []
    with patch.object(ks,'nearby',return_value=pins):
        return ks.plan(fr,box,lines,rings,props,park,blocks,[],elev,**kwargs)[0]

def checks():
    rows=[r for group in ks.cells().values() for r in group]
    kinds={r[0] for r in rows}
    assert len(rows)>15000 and set(ks.ORDER)-{'melon'}<=kinds<=set(ks.ORDER)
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
    for name in ('ad','kiosk','tea','fruit','fuel','bakery','melon','textile','somsa','plov','osh','play'):

        jobs=plan(name)
        assert jobs and jobs[0].kind==name,name
        if name not in ('ad','play'):assert np.allclose(ks.kh.right(jobs[0].u),[0,-1])
    assert {ks.mural('Tashkent',k) for k in range(110)}==set(art.MURALS)
    assert {ks.advert('South',k) for k in range(400)}==set(range(20,32))|{40}
    assert len(plan(pins=[('stop',np.array([96.,46.]),1),('stop',np.array([96.,47.]),2)]))==1
    assert not plan(pins=[('stop',np.array([96.,46.]),1),('bare',np.array([96.,47.]),2)])
    props=[['busshelter_wcu',96.,47.,.27,90.,1.,3.12,0.],['billboard',162.,52.,0.,10.,1.,11.95,0.]]
    native=plan('stop',y=46,props=props)
    assert len(native)==2 and native[0].kind in ('mosaic','wing','glass') and native[1].kind=='ad'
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
    assert {ks.shelter('Tashkent',i) for i in range(100)}=={'wing','mosaic','glass'}
    assert {plan('market',k=i)[0].kind for i in range(4)}=={'fruit','bazaar'}
    cluster=plan('market',k=3,rings=[np.array([[92.,54.],[99.,62.]])])
    assert len(cluster)==2 and all(j.kind in ('melon','textile','fruit') for j in cluster),cluster
    assert not plan('somsa',y=41)
    assert not plan('market',y=43)
    assert not plan('play',park=[(96.,58.)])
    import gestreet,runetwork as net,furniture as f,poleprofiles,uzbekistan
    from check_estates import flat,fixture
    outside=geodesy.EnuFrame(42.874,74.61)
    assert poleprofiles.selector(None,outside)('a',10.,10.,0.)!=net.STYLE
    assert poleprofiles.selector(None,frame)('a',10.,10.,0.)==net.STYLE
    poles=[[net.STYLE.group,x,30.,0.,90.,1.,8.5,0.] for x in (10.,52.,94.)]
    wires=net.Network()
    net.repair(wires,poles,box,[],[],frame,flat)
    n=len(wires)
    assert n>0
    gestreet.cables(wires,outside,flat,uz=True)
    assert len(wires)==n
    gestreet.cables(wires,frame,flat,uz=True)
    assert len(wires)==n+8 and all(f.wire_ends(w) for w in wires)
    for angle in (0,90):
        s=NS(uz_zone='Fergana',ps_yard=(np.zeros(2),np.array([1.,0.]),14.,0.,angle,2,None,[]))
        m=b.Mesh()
        uzbekistan.courtyard(m,s,0.,False,b.MATERIALS)
        p,u,t,i,c=m.arrays()
        verify((p,u,t,i,b.MATERIALS,c))
        pipes=p[(c[:,:3]==[244,188,34]).all(1)]
        yellow=(c[:,:3]==[244,188,34]).all(1)
        faces=p[t[yellow[t].all(1)]]
        spans=faces[(faces[:,:,0].min(1)<-2.13)&(faces[:,:,0].max(1)>2.13)]
        assert len(pipes)>0 and len(spans)>0 and spans[:,:,2].min()>4.7
    for seed,kind in [(3,'court'),(103,'play')]:
        s=fixture(seed)
        s.uz_zone='Tashkent';s.uz_residential=True
        assert plan(items=[(s,0.,0.)],rings=[s.ring])[0].kind==kind
    streets=[(str(i),lines[0][1],line,None) for i in range(8)]
    jobs=[]
    walks=[dict(fid=f,side=1,w=2.,pts=line+[0.,5.,0.]) for f,_,_,_ in streets]
    ks.streetscape(frame,box,'Tashkent',streets,ground,None,lambda q,r:q[1]>44.5 and abs(q[0]-96)>4,jobs,[],walks)
    assert {j.kind for j in jobs}=={'bunting','rail'}
    assert all(j.c[1]>44 and abs(j.c[0]-96)>4+j.width/2 for j in jobs)
    assert any(abs(np.linalg.norm(a.c-b.c)-a.width)<.01 for a,b in zip(jobs,jobs[1:]))
    access=[dict(n=[[96.,40.,0.],[96.,69.,0.]],w=5.)]
    for road,walk in zip(streets,walks):
        placed,_=ks.plan(frame,box,[road],[],[],[],access,[],ground,walks=[walk])
        panels=[j for j in placed if j.kind in ('rail','bunting')]
        if panels:break
    assert panels and all(j.c[1]>46 and abs(j.c[0]-96)>2.5+j.width/2 for j in panels)
    assert not plan(props=[['billboard_bad',65.,49.,0.,5.,1.,7.,0.]])
    tree=['poplar',65.,49.,.18,5.1,1.,13.,0.]
    trunk,=plan(props=[tree])
    assert trunk.kind=='whitewash' and np.allclose(trunk.c,tree[1:3]) and trunk.z==tree[3]
    for gas in (True,False):
        _,y,x,k=next(r for r in rows if r[0]=='fuel' and (r[3]%3==2)==gas)
        site=geodesy.EnuFrame(y,x)
        assert ks.station_seed(site,np.zeros(2),1)==k
        assert (ks.station_seed(site,np.zeros(2),1)%3==2)==gas
    assert ks.station_seed(geodesy.EnuFrame(44.,59.),np.zeros(2),2)%3!=2
    assert not plan('fuel',previous=[NS(kind='fuel',c=np.array([15.,58.]))])
    print('UZ street furniture placement, clearance, fallback, fuel preservation, LOD and collision passed')

if __name__=='__main__':checks()
