"""Armenian street meshes, stop replacement, site clearance and fuel fixtures."""
from check_estates import b,np,verify,geodesy,flat
import amstreet as am,rutransit as ru,ruhomes,roads,gasstations as gs
import copy
box=(0,0,256,256)
origin=np.zeros(2)
fr=geodesy.EnuFrame(40.18,44.51)
ge=geodesy.EnuFrame(41.71,44.8)
def ground(p):return np.zeros(len(p))
def check(m):
    verify(m)
    assert am.MAT in {m[4][i] for i in m[3]}
    assert 'bne_ru_lettering' not in {m[4][i] for i in m[3]}
def plan(i,urban=False,park=(),boxes=(),elev=ground,cls='primary',obstacles=()):
    spec=roads.Spec(7.,'paved',urban,cls,False)
    line=np.array([[0.,128.,0.],[256.,128.,0.]])
    return am.plan(box,[(str(i),spec,line,0.)],[],park,obstacles,[],boxes,[],elev,None)

if __name__=='__main__':
    types=set()
    for i in range(48):
        for urban in (True,False):
            rows=plan(i,urban)
            for kind,q,u,w,z,k in rows:
                types.add(kind)
                assert (kind=='am_ad' or (kind=='am_kiosk')==urban)
                assert abs(q[1]-128)>8 and abs(np.linalg.norm(u)-1)<1e-6
                assert (q[1]-128)*u[0]>0
            other=plan(i,urban,park=[[*r[1],0.,0.,1] for r in rows])
            assert all(np.linalg.norm(t[1]-r[1])>5 for t in other for r in rows)
            assert not plan(i,urban,boxes=[[0,0,-1,256,256,12]])
            assert not plan(i,urban,elev=lambda p:p[:,1])
            assert not plan(i,urban,cls='motorway')
            assert not plan(i,urban,obstacles=[dict(n=np.array([[0.,128.,0.],[256.,128.,0.]]),w=25)])
    assert types=={'am_ad','am_kiosk','am_fruit'},types
    for kind in types|{'am_mosaic','am_wing'}:
        jobs=[(kind,origin,np.array([1.,0.]),6 if kind=='am_ad' else 4.,0.,k) for k in range(12)]
        for lite in (True,False):check(am.mesh(jobs,b.Mesh,b.MATERIALS,lite=lite))
        verify(am.mesh(jobs,b.Mesh,b.MATERIALS,collision=True),True)
    props=[['busshelter_it',48.,70.,.29,90.,1,3,0],['lamp',20.,20.,0.,0.]]
    def apply(f,sites):
        return ru.apply(None,props,[],f,box,flat,[],[],[],sites,context=([],ground,[],None),am_roads=[])
    assert apply(ge,[]) is None and len(props)==2
    scene=apply(fr,[])
    assert len(props)==1 and props[0][0]=='lamp'
    check(scene[0][0]);check(scene[0][0][6]);verify(scene[2],True)
    for shape in (gs._ROOF,gs.ITA_AWNING,gs.ECA_UNIT):
        for key in ('a','d'):
            sites=[dict(id=key,props=[dict(shape=shape,pos=[80.,80.,5.],scale=[1,1,1],yaw=20.)])]
            original=copy.deepcopy(sites)
            scene=apply(fr,sites)
            assert sites==original and scene[2] is None
            check(scene[0][0]);check(scene[0][0][6])
    print('Armenian roadside scenery and fuel checks passed')
