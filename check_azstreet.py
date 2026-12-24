"""Azerbaijani street kit smoke tests on the prepared runtime."""
from check_amstreet import b,np,verify,geodesy,flat,ru,ruhomes,roads,gs,copy,origin,fr,box,ground,am
from check_azerbaijan import sample
import azstreet as az,gestreet,runetwork as net,poleprofiles,furniture as f,azerbaijan as homes
import zlib
from pathlib import Path
from PIL import Image
frame=geodesy.EnuFrame(40.38,49.84)

def checks():
    assert Image.open(Path('textures')/(az.MAT+'.color.png')).size==(2048,2048)
    assert az.MAT in b.MATERIALS
    kinds=set()
    line=np.array([[0.,128.,0.],[256.,128.,0.]])
    for i in range(100):
        for urban in (True,False):
            spec=roads.Spec(7.,'paved',urban,'primary',False)
            mapped=[(str(i),spec,line,0.)]
            def plan(spans):
                return am.plan(box,mapped,[],[],[],[],spans,[],ground,None,az=True)
            for kind,c,u,w,g,k in plan([]):
                assert (c[1]-128)*u[0]>0 and abs(c[1]-128)>8
                kinds.add(kind)
            assert not plan([[0,0,-1,256,256,16]])
        local=[(str(i),spec._replace(cls='residential'),line,0.)]
        jobs=[]
        az.pipes(box,local,[],[],[],[],[],[],ground,None,jobs)
        if jobs:
            kinds.add(jobs[0][0])
            assert jobs[0][3]>=10.5 and abs(jobs[0][2][1])>.99
            more=[]
            az.pipes(box,local,[],[],[],[],[],[],lambda xy:xy[:,1],None,more)
            assert not more
    assert kinds=={'az_store','az_bakery','az_grill','az_tea','az_pipe','az_melon','az_ad','az_fruit'},kinds
    props=[['busshelter_it',float(x),31.,.29,90.,1,3,0] for x in range(20,240,9)]
    assert {j[0] for j in ru.stops(props,[],frame,origin,az=True)[0]}=={'az_mosaic','az_glass'}
    for kind in kinds|{'az_glass','az_mosaic'}:
        w=12 if kind=='az_pipe' else 6 if kind in ('az_ad','az_tea','az_grill') else 4
        jobs=[(kind,origin,np.array([1.,0.]),w,0.,k) for k in range(4)]
        for lite in (False,True):
            m=az.mesh(jobs,b.Mesh,b.MATERIALS,lite=lite)
            verify(m)
            used={m[4][i] for i in m[3]}
            assert am.MAT not in used
            if kind!='az_pipe':assert az.MAT in used
            else:assert m[0][abs(m[0][:,0])<5,2].size==0
        col=az.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
        if kind=='az_pipe':assert col is None
        else:verify(col,True)
    def apply(f,props,sites):
        return ru.apply(None,props,[],f,box,flat,[],[],[],sites,context=([],ground,[],None),az_roads=[])
    stops=props[:3]
    assert apply(fr,stops,[]) is None and len(stops)==3
    scene=apply(frame,stops,[])
    assert not stops
    verify(scene[0][0]);verify(scene[0][0][6]);verify(scene[2],True)
    for shape in (gs._ROOF,gs.ITA_AWNING,gs.ECA_UNIT):
        for i in range(3):
            key=next(str(j) for j in range(30) if zlib.crc32(str(j).encode())%3==i)
            sites=[dict(id=key,props=[dict(shape=shape,pos=[80.,80.,5.],scale=[1,1,1],yaw=20.)])]
            original=copy.deepcopy(sites)
            scene=apply(frame,[],sites)
            assert sites==original and scene[2] is None
            for m in (scene[0][0],scene[0][0][6]):
                verify(m)
                assert az.MAT in {m[4][i] for i in m[3]}
    assert poleprofiles.selector(None,frame)('a',10.,10.,0.)==net.STYLE
    poles=[[net.STYLE.group,x,30.,0.,90.,1.,8.5,0.] for x in (10.,52.)]
    wires=net.Network()
    wires.extend(f.with_ends(f.wire_lines([a[1:5] for a in poles],net.STYLE.wire_anchors,.017),*poles))
    n=len(wires)
    gestreet.cables(wires,fr,flat,az=True)
    assert len(wires)==n
    gestreet.cables(wires,frame,flat,az=True)
    assert len(wires)==n+4 and all(f.wire_ends(w) for w in wires)
    for seed in (200,236,252):
        s=sample(cls='house')
        s.ps_yard=(origin,np.array([1.,0.]),14.,0.,90,seed,None,[])
        m=b.Mesh()
        homes.courtyard(m,s,0.,False,b.MATERIALS)
        p,u,t,i,c=m.arrays()
        verify((p,u,t,i,b.MATERIALS,c))
        assert p[:,2].max()>4.3
    print('AZ trade, shelters, station triggers, gates, pipe clearance and pole bundles passed')

if __name__=='__main__':checks()
