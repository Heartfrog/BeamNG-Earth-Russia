"""Northern Moldova architecture, localization, street and orchard regressions."""
from check_dniester import building,b,flat,verify,geodesy,np,args,sp,patch,nightwindows
from check_uzland import cell,v,cover,build
import mdnorth as north,mdorchards as fields,moldova,mdboulevard,amland
CITY=(47.7602,27.9267)
VILLAGE=(48.16,27.30)
ORCHARD=(47.769844,27.884593)
CASES=[('industrial',2,55,25,'mill'),('industrial',2,64,26,'workshop'),
       ('warehouse',1,38,16,'depot'),('industrial',1,52,19,'hall'),
       ('shop',1,28,14,'arcade'),('commercial',2,36,15,'gallery'),('retail',3,49,26,'department')]
def city(index):
    cls,n,w,d,kind=CASES[index]
    for i in range(50):
        s=building(cls,n,w,d,i,CITY)
        if s.north_form==kind:return [(s,0.,0.)]
    raise AssertionError((s.cls,s.north_form,kind))
def home(pick,kind='porch',n=1):
    for i in range(400):
        s=building('house' if n<3 else 'apartments',n,14 if n<3 else 38,8 if n<3 else 14,i,VILLAGE if n<3 else CITY)
        k=moldova.shared.seed(s)
        if moldova.choose(s,0,0)!=kind:continue
        if n<3:
            if not north.village(s,kind,k):continue
            s.md_pitch=True
        elif k//113%3!=0:continue
        if pick==0:return [(s,0.,0.)]
        pick-=1
    raise AssertionError((pick,kind))
def orchard(busy=False,existing=(),point=ORCHARD):
    cd=cell(point,'grass');chm=cd.layers['canopy']
    mask=np.zeros_like(chm.data,bool)
    if busy:mask[81:109]=True;mask[132:167,74:134]=True
    p=fields.landscape(cd.bounds,chm,mask,cover('grass'),v._empty(),existing,lambda y,x:np.full(len(y),172.))
    return p,chm,mask
def checks():
    assert north.inside(*CITY) and north.inside(*VILLAGE)
    for pt in [(47.02,28.83),(46.83,29.48),(47.765,29.01),(48.5,27.5),(47.74,26.66)]:
        assert not north.inside(*pt),pt
        assert not building('shop',1,19,12,0,pt).north_form
    for its in [city(i) for i in range(len(CASES))]+[home(0),home(0,'brick'),home(0,'panel',5)]:
        s=its[0][0]
        verify(b.collision_mesh(its),True)
        for mesh in [b.build(its),b.build(its,True)]:
            verify(mesh)
            assert north.MAT in {mesh[4][i] for i in mesh[3]}
            assert len(mesh[0])<56000
        print(s.north_form or moldova.choose(*its[0]),len(mesh[0]))
    lit=nightwindows.select(b.build(home(0,'panel',5)))
    assert north.MAT+'_lit' in {lit[4][i] for i in lit[3]}
    pt=(47.7606331,27.9267267)
    assert north.tenancy(*pt,1146)==7
    assert building('yes',2,42,27,0,pt).north_form=='department'
    for cls in ('school','house','church','hospital','garage'):
        assert not building(cls,1,42,27,0,pt).north_form
    with patch.object(b.ps5,'MODE','off'):
        assert not building('industrial',2,36,13,0,CITY).north_form
    p,chm,mask=orchard(True)
    assert len(p)>0 and not amland.sample(chm,v._dilate(mask,2),p).any()
    assert not len(orchard(True,(p,))[0])
    assert not len(orchard(point=(47.02,28.83))[0])
    assert len(orchard()[0])>=len(p)
    with patch.object(fields,'landscape',wraps=fields.landscape) as hook:
        result=build(ORCHARD,170,'grass')
        assert hook.call_count==1 and len(result)
    import dniesterstreet as walls
    frame=geodesy.EnuFrame(47.7499,27.9019)
    bounds=(-240,-240,240,240)
    panels=walls.plan(frame,bounds,*args(),perimeter=(north.edges(),north.inside))
    assert panels and all(j.kind=='panel' for j in panels)
    verify(walls.mesh(b,panels,np.zeros(2),solid=True),True)
    assert not walls.plan(frame,bounds,*args(rings=[np.array([[-241,-241],[241,241]])]),perimeter=(north.edges(),north.inside))
    assert np.array_equal(orchard(True)[0].lon,p.lon)
    print(len(p),'supplementary trees with exclusion strips')
    frame=geodesy.EnuFrame(*CITY);box=(-600,-600,600,600)
    mapped=list(mdboulevard.spans(frame,box,balti=True))
    lines=[(str(i),sp._replace(urban=True,cls='primary'),np.column_stack(([p,q],[0.,0.])),0.)
           for i,(p,q,*_) in enumerate(mapped)]
    assert len(lines)
    result=north.overhead(None,frame,box,*args(lines))
    verify(result[0][0])
    print(len(lines),'wire spans')
if __name__=='__main__':checks()
