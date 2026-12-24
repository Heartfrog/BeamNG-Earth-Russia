"""Offline tests for Georgian courtyard clearance and residential shells."""
from check_estates import b,np,flat,verify,geodesy,box
import gehomes,geurban,gelaundry,russian,gardens
f=geodesy.EnuFrame(41.71,44.8)
def sample(k=1521,x=40.,y=40.,L=23.,D=12.,n=6,cls='apartments',lat=41.71,lon=44.8):
    r=np.array([[x,y],[x+L,y],[x+L,y+D],[x,y+D]])
    s=b.plan(r,{'class':cls,'num_floors':n,'height':n*3.1,'roof_shape':'flat'},lat=lat,lon=lon)
    s.seed=(k+.1)/1000000007;s.front=0
    return s
def building(s,relief=0):
    tile=[(s,0.,relief)]
    scene,_=b.road_tile(f,0,0,None,flat,items=tile,entries=[],radii=[])
    mesh=scene[0][0]
    for m in (mesh,mesh[6]):
        verify(m)
        assert gehomes.MAT in {m[4][i] for i in m[3]}
    verify(scene[2],True)
    return mesh
def find(kind):
    for k in range(2300,11500,13):
        s=sample(k)
        if russian.choose(s,0,0)==kind:return s
    raise AssertionError(kind)
for variant in ('screen','ribbon','unfinished','extensions'):
    s=find(variant)
    m=building(s)
    print(variant,russian.seed(s),len(m[2]),len(m[6][2]))
    if variant!='extensions':
        s.ge_year=1970
        assert russian.choose(s,0,0)!=variant
s=sample(cls='construction')
assert russian.choose(s,0,0)=='unfinished'
s=sample()
assert russian.choose(s,0,6.2)=='hillside' and not russian.choose(s,0,10)
m=building(s,6.2)
assert (m[0][:,0]>=40-.001).all() and (m[0][:,0]<=63.001).all()
assert (m[0][:,1]>=40-.001).all() and (m[0][:,1]<=52.001).all()
assert not sample(lat=55.75,lon=37.62).ge_city
for lat,lon in ((41.71,44.8),(42.26,42.7),(41.64,41.64),(41.55,45.0)):
    assert sample(lat=lat,lon=lon).ge_city
assert not sample(lat=41.94,lon=45.49).ge_city
for seed in range(60):
    a=gehomes.Kit()
    geurban.rooftop(a,s.ring,21,seed)
    assert all(40<=p[0]<=63 and 40<=p[1]<=52 and p[2]>=21 for face,_,_ in a.faces for p in face)
s=sample(1521,L=11,D=12,n=5)
t=sample(1522,x=63,L=11,D=12,n=5)
items=[(s,0.,0.),(t,0.,0.)]
def street(y):
    return [(np.array([[0.,y],[120.,y]]),3.,'residential',True)]
scene=(street(21),[],[s.ring,t.ring],[],[])
jobs=list(gelaundry.spans(items,scene,box))
assert len(jobs)==1
assert not list(gelaundry.spans(items,(street(46),[],[],[],[]),box))
assert not list(gelaundry.spans(items,(street(21),[dict(n=[[57.,32.],[57.,54.]],w=3)],[],[],[]),box))
assert not list(gelaundry.spans(items+[(sample(x=56,L=4),0.,0.)],scene,box))
line=gelaundry.mesh(items,scene,box,b.Mesh,b.MATERIALS)
verify(line)
result,_=b.road_tile(f,0,0,None,flat,items=items,entries=[],radii=[],scenery=scene)
assert any(np.array_equal(m[0],line[0]) for m in result[0])
assert not list(gelaundry.spans(items,([],[],[],[],[]),box))
assert line[0][:,2].min()>3.6
assert np.allclose(line[0][:,:2].min(0)[0],51) and np.allclose(line[0][:,:2].max(0)[0],63)
h=sample(n=2,cls='house',L=10,D=8)
h.ps_yard=(np.array([45.,36.]),np.array([1.,0.]),16.,0.,0.,8,None,[(None,None,17.)])
assert any(row[0]=='vine' for row in gardens.layout(h))
print('Georgian residential exports, slope limits, gardens and courtyard clearances passed')
