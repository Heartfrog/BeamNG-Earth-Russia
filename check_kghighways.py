"""Offline geometry and placement checks using actual Kyrgyz road-pass data."""
from unittest.mock import patch
from check_geroads import b,verify,geodesy,np,NS,roads,Job,slope
import kghighways as kg,kghighart as art

frame=geodesy.EnuFrame(41.8402222,75.7415558)
box=(-130,-95,130,95)
sp=roads.Spec(8.,'paved',False,'trunk',False,mountain=True)
line=np.array([[-120.,0.,0.],[120.,0.,0.]])
def flat(p):return np.full(len(p),3038.)
def run(ground=flat,f=frame,path=line,flags=(),chunks=(),spec=sp,key='main',fuel=()):
    table=NS(feature=[0]*len(flags),value=flags,start=[.2]*len(flags),end=[.8]*len(flags))
    cells=[NS(ids=[key],rules={'flags':table})]
    return kg.plan(f,box,[(key,spec,path,75.7)],cells,chunks,[],[],[],[],[],ground,fuel=fuel)

if __name__=='__main__':
    group=run()
    signs=[j for j in group if j.kind=='pass']
    assert len(signs)==2 and all(kg.data()['passes'][j.seed]==['ДОЛОН',3038] for j in signs)
    assert all(j.c[0]*j.c[1]>0 and j.u[1]*j.c[0]>0 for j in signs)
    assert any(j.kind=='snow' for j in group)
    assert not run(f=geodesy.EnuFrame(43.23,76.88)) and not run(spec=sp._replace(urban=True))
    assert not any(j.kind=='gallery' for j in run(flags=['is_covered']))
    sheds=[j for j in run(flags=['avalanche_protector']) if j.kind=='gallery']
    assert sheds and all(abs(j.c[0])<=69.5 for j in sheds)
    col=art.mesh(b,sheds,np.zeros(2),solid=True)
    xyz=col[0][col[2]]
    assert np.all((xyz[:,:,1].min(1)>5)|(xyz[:,:,1].max(1)<-5)|(xyz[:,:,2].min(1)>6))
    tube=dict(m='asphalt',tunnel=True,deck=True,fixed=True,n=line,w=8.,portal=[True,False])
    assert any(j.kind=='portal' for j in run(chunks=[tube]))
    gallery=geodesy.EnuFrame(*kg.data()['galleries'][0][0])
    jobs=kg.plan(gallery,box,[],[],[dict(tube,n=line+[120,0,0])],[],[],[],[],[],flat)
    assert [j.kind for j in jobs]==['shed_portal']
    parts={j.kind:j for j in group+sheds+jobs+run(chunks=[tube])}
    with patch.object(kg,'sites',return_value=[]):
        for i in range(12):
            parts.update((j.kind,j) for j in run(lambda p:3000+slope(p),key=str(i)))
        for grade in (0,.066):
            parts.update((j.kind,j) for j in run(lambda p:1250+grade*p[:,0]))
        path=np.array([[-86.,0.,0.],[-31.,0.,0.],[-12.,19.,0.],[-6.,43.,0.]])
        parts.update((j.kind,j) for j in run(path=path))
    for k in ('herd','cafe','fuel','memorial','lookout','bay'):
        with patch.object(kg,'sites',return_value=[(k,np.array([0.,19.]),8)]):
            if k=='bay':
                edge=dict(layer='edge',m=roads.EDGE_DECAL['m'],n=[[-45,4.85,0],[45,4.85,0]],w=1.)
                pads=kg.surfaces(frame,box,[('main',sp,line,0.)],[edge],[],[],[],flat,None)
                assert pads and edge['m']==('bne_edge_gravel' if roads.SURFACE_V2 else 'bne_dirt_gravel') and pads[0]['m']=='bne_dirt_gravel'
                continue
            found=[j for j in run() if j.kind==k]
            assert found,k
            parts[k]=found[0]
            if k=='fuel':assert not any(j.kind==k for j in run(fuel=[1]))
            if k in ('cafe','fuel'):assert not any(j.kind==k for j in run(lambda p:flat(p)*.25))
    assert set(art.SIZE)<=parts.keys(),set(art.SIZE)-parts.keys()
    scene=kg.attach(None,list(parts.values()),box)
    for m in (scene[0][0],scene[0][0][6]):
        verify(m)
        assert art.MAT in {m[4][i] for i in m[3]}
    verify(scene[2],True)
    print('Kyrgyz road, terrain, sign orientation, gallery clearance, LOD and collision checks passed',sorted(parts))
