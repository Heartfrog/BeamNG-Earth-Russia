"""Export real village tiles, including distant meshes, collision and turf."""
from check_estates import b,np,geodesy,flat,box,verify
import derelict as d,ruverge as rv,sidewalks as sw

def home(y,x):
    return b.plan(np.array([[40.,40.],[50.,40.],[50.,47.],[40.,47.]]),
        {'class':'house','num_floors':1,'height':3.8,'roof_shape':'gabled'},lat=y,lon=x)

def sample(y,x,style):
    s=home(y,x)
    for k in range(1,20000):
        s.seed=k/1000000007
        if d.pick(s)==style:break
    s.front=0
    return s

for y,x,zone in [(48.3,24.56,'Carpathians'),(45.6,39.3,'South'),(53.35,26.4,'Belarus'),(56.8,40.1,'')]:
    f=geodesy.EnuFrame(y,x)
    for variant in (0,1):
        s=sample(y,x,variant)
        assert s.ru_zone==zone,(s.ru_zone,y,x)
        tile=[(s,0.,0.)]
        result,_=b.road_tile(f,0,0,None,flat,items=tile,entries=[],radii=[])
        assert s.decay==variant,(zone,s.decay,s.height,s.floors,s.cls,s.roof)
        mesh=result[0][0]
        for model in (mesh,mesh[6]):
            verify(model)
            assert d.MAT in {model[4][j] for j in model[3]}
        verify(b.collision_mesh(tile),True)
        d.prepare(tile*46,f,box)
        assert s.decay is None
    n=0
    for k in range(50000):
        s.seed=k/1000000007
        n+=d.pick(s) is not None
    print(zone,n/500,'%')
    assert abs(n/50-d.RATES.get(zone,7))<2
    other=sample(y,x,0)
    d.prepare(tile+[(other,0.,0.)],f,box)
    assert sum(o.decay is not None for o in (s,other))==1
for y,x in [(55.75,37.62),(53.9,27.56),(50.45,30.52),(52.23,21.01)]:
    s=sample(y,x,0)
    d.prepare([(s,0.,0.)],geodesy.EnuFrame(y,x),box)
    assert s.decay is None
for sw.V2 in (False,True):
    for grass in (5,6):
        w=dict(fid=1,side=1,w=2.5,pts=np.array([[0.,0.,0.],[55.,0.,0.]]),
               caps=(True,True),ramps=[],ru_kerb=True,ru_style=(grass,4,1))
        w['fid']=next(i for i in range(100) if rv.choice(dict(w,fid=i),2.5))
        q=sw.Builder((0,0,0),collision=True)
        q.add_walk(w,2.5)
        p,t,u,m=q.arrays()
        assert rv.SURFACES[grass-1] in {q.materials[i] for i in m}
        assert np.isfinite(u).all()
print('Derelict houses and both turf materials passed')
