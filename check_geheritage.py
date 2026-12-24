"""Georgian heritage mesh, location, faith and collision regression fixtures."""
from check_estates import b,box,flat,verify,np,geodesy
import geheritage as gh
TB=(41.691,44.807)
SV=(42.916,43.011)
HI=(42.69,44.59)
GE=(42.26,42.7)
def sample(location,cls,L,D,n=0,H=None,offset=0,**attrs):
    y,x=location
    p=np.array([[40.,40.],[40+L,40.],[40+L,40+D],[40.,40+D]])
    p+=np.array([offset,0])
    attrs['class']=cls
    if n:attrs['num_floors']=n
    if H:attrs['height']=H
    return b.plan(p,attrs,lat=y,lon=x)

def model(location,s):
    f=geodesy.EnuFrame(*location)
    scene,_=b.road_tile(f,0,0,None,flat,items=[(s,0.,.03)],entries=[],radii=[])
    mesh=scene[0][0]
    for m in (mesh,mesh[6]):
        verify(m)
        assert gh.MAT in {m[4][i] for i in m[3]}
        assert np.isfinite(m[0]).all()
    verify(scene[2],True)
    return mesh

def find(location,cls,L,D,n,form):
    for offset in range(140):
        s=sample(location,cls,L,D,n,offset=offset)
        if s.ge_form==form:return s
    raise AssertionError((location,form,s.ge_form,s.cls,s.height,s.roof,s.plain))
cases=[(TB,'residential',15,10,3,'balcony'),(TB,'apartments',19,11,4,'sololaki'),
       (SV,'house',15,10,2,'compound'),(SV,'house',11,8,2,'machubi'),
       (HI,'house',14,9,2,'lodge'),(GE,'chapel',10,6,1,'chapel'),
       (GE,'church',15,8,1,'basilica'),(GE,'cathedral',23,15,1,'domed'),
       (SV,'tower',5.5,5.3,0,'tower')]
if __name__=='__main__':
    for city,cls,L,D,n,form in cases:
        s=find(city,cls,L,D,n,form)
        mesh=model(city,s)
        print(form,s.height,len(mesh[2]),len(mesh[6][2]))
    for city in (HI,TB,GE,(55.75,37.62),(53.9,27.56),(50.45,30.52)):
        assert not sample(city,'tower',5,5,H=17).ge_form
    tower=sample(SV,'tower',5,5,H=17)
    assert tower.height==17 and tower.ge_form=='tower'
    assert sample(SV,'tower',5,5,n=4).height==14
    assert not sample(SV,'tower',5,5,H=5).ge_form
    assert not sample(GE,'church',15,10,religion='other').ge_form
    assert not sample(SV,'tower',5,5,H=17,name='Water Tower').ge_form
    assert not sample(TB,'house',12,8,2,_osm_year=2010).ge_form
    assert sample(GE,'place_of_worship',18,12,name='წმინდა გიორგის ეკლესია').ge_form=='domed'
    for cls,attrs in [('mosque',dict(religion='christian')),('church',dict(denomination='catholic')),('religious',{}),('synagogue',{}),('religious',dict(name='მეჩეთი',religion='christian'))]:
        assert not sample(GE,cls,18,12,**attrs).ge_form
    print('Georgian heritage checks passed')
