"""Armenian religious and monument selection, geometry, gate and safety checks."""
from check_geheritage import sample,b,verify,np,GE
from check_estates import geodesy,flat,roads,patch
import amculture as am,ammonuments as mon,armenia,russian
from make_am_culture import NAME,STONES
CITY=(40.18,44.51)
assert STONES==am.CARVINGS and NAME==am.MAT
assert len({am.palette(k*13)[0] for k in range(14)})==14
seen=set()
for cls,L,D in [('chapel',7,4),('church',22,8),('church',17,12),('cathedral',36,24),('monastery',46,33)]:
    for k in (13,42,71):
        s=sample(CITY,cls,L,D)
        s.seed=k/1000000007
        s.am_form=am.choose(s,b.oriented_box(s.ring),L*D)
        seen.add(s.am_form)
        items=[(s,0.,.01)]
        tile,_=b.road_tile(geodesy.EnuFrame(*CITY),0,0,None,flat,items=items,entries=[],radii=[])
        near=tile[0][0]
        for m in (near,near[6]):
            verify(m)
            assert {m[4][j] for j in m[3]}=={am.MAT}
            assert m[1].min()>=0 and m[1].max()<=1
            assert m[0][:,2].max()<=am.HEIGHTS[s.am_form]
        assert len(near[6][2])<len(near[2])
        col=tile[2]
        verify(col,True)
        if cls=='monastery':
            tri=col[0][col[2]]
            gate=tri[(tri[:,:,0].min(1)<42)&(tri[:,:,2].min(1)<4.2)]
            assert len(gate) and np.all((gate[:,:,1].min(1)>40+D/2+2.4)|(gate[:,:,1].max(1)<40+D/2-2.4))
assert seen==set(am.FORMS),seen
for cls in ('mosque','synagogue','house','school','hotel','building','place_of_worship','religious'):
    assert not sample(CITY,cls,18,12).am_form
for kw in (dict(denomination='catholic'),dict(name='Russian Orthodox Church'),dict(religion='muslim'),
           dict(_parts_drawn=True),dict(building_height=14),dict(_am_faith='exclude'),dict(ruins='yes')):
    assert not sample(CITY,'church',18,12,**kw).am_form
assert sample(CITY,'religious',10,6,name='Սուրբ մատուռ').am_form=='chapel'
assert sample(CITY,'religious',44,30,name='Հին վանք').am_form=='monastery'
assert sample(CITY,'building',16,12,_am_faith='church').am_form
assert not sample(GE,'church',16,12).am_form
with patch.object(b.ps5,'MODE','off'):assert not sample(CITY,'church',16,12).am_form
for group in ('amfaith','amstones'):
    rows,xy=am.records(group)
    assert set(russian.borders().codes_at(xy))=={'AM'}
    assert (np.diff(xy[:,0])>=0).all()
    if group=='amfaith':
        for y,x,t,node in rows:
            dy=np.array([-1,-1,1,1])*1e-7;dx=np.array([-1,1,1,-1])*1e-7
            assert am.match(y+dy,x+dx)
            assert not am.match(y+dy,x+dx+1e-6)
box=(-100,-100,100,100)
def ground(p):return np.zeros(len(p))
for kind in ('khachkar','stele','obelisk','stone'):
    y,x,_,node=next(row for row in rows if row[2]==kind)
    f=geodesy.EnuFrame(y,x)
    def plan(lines=(),park=(),rings=(),ground=ground):
        return mon.plan(f,box,lines,[],rings,[],park,ground,None)
    jobs=plan()
    assert any(j[1]==kind and np.linalg.norm(j[0])<.01 for j in jobs)
    scene=mon.attach(None,jobs,box)
    verify(scene[0][0]);verify(scene[0][0][6]);verify(scene[2],True)
    path=np.array([[-80.,0.,0.],[80.,0.,0.]])
    lines=[('main',roads.Spec(7.,'paved',True,'primary',False),path,0.)]
    for blocked in (plan(lines),plan(park=[[0.,0.,0.,90.]]),plan(rings=[path]),plan(ground=lambda p:p[:,0])):
        assert all(np.linalg.norm(j[0])>1 for j in blocked)
print('Armenian churches, palette, monastery access and mapped monuments passed')
