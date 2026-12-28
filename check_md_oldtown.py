"""Centru selection, preservation of special uses, detail levels and collision."""
from check_chisinau import b,md,np,verify,patch
CENTER=(47.02264,28.83444)

def sample(form,n,w,d,seed=0):
    r=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    cls='retail' if form in ('arcade','brick_store','emporium') else 'yes'
    for j in range(seed,seed+150):
        at=dict(seed_id=str(j),height=3.65*n,num_floors=n,roof_shape='flat',_year=1905)
        at['class']=cls
        if form in ('brick_store','brick_house'):
            at.update(roof_shape='hipped',height=3.65*n+2.4,roof_height=2.4)
        s=b.plan(r,at,lat=CENTER[0],lon=CENTER[1])
        if s.md_form==form:return [(s,0.,0.)]
    raise AssertionError(form)

CASES=[('manor',1,19,10),('rose',2,21,11),('arcade',2,28,13),
       ('brick_store',2,24,11),('loggia',4,32,16),('emporium',3,27,15),('brick_house',3,23,12)]

def mesh(its):
    verify(b.collision_mesh(its),True)
    near,far=b.build(its),b.build(its,True)
    for m in (near,far):
        verify(m)
        assert md.art.MAT in {m[4][j] for j in m[3]}
    assert len(far[0])<len(near[0])
    for m in b._sky_mesh(b._sky_simplify(its,copy=True)):verify(m)
    return len(near[0]),len(far[0])

def check():
    assert set(v[0] for v in CASES)==md.art.OLD_TOWN
    for case in CASES:
        its=sample(*case)
        print(case[0],mesh(its))
    r=np.array([[0.,0.],[62.,0.],[62.,22.],[33.,22.],[33.,41.],[0.,41.]])
    def pick(cls='yes',xy=CENTER,**extra):
        at={'class':cls,'seed_id':'2047','num_floors':2,'height':7.,**extra}
        return b.plan(r,at,lat=xy[0],lon=xy[1])
    for cls in ('yes','',None,'unknown','building','commercial','mixed_use','residential'):
        s=pick(cls)
        assert s.md_form in md.art.OLD_TOWN and s.md_form==pick(cls).md_form
        assert md.active(s,0,1) and not md.active(s,0,6)
    for cls in ('school','church','factory','garage','hospital','warehouse','hotel_tower','construction','university'):
        assert pick(cls).md_form not in md.art.OLD_TOWN
    for at in ({'portal':True},{'_land':'industrial'},{'_year':1984},{'_osm_year':2023},
               {'subtype':'religious'},{'subtype':'education'},{'subtype':'medical'},{'subtype':'industrial'}):
        assert pick(**at).md_form not in md.art.OLD_TOWN
    for pt in ((47.005,28.871),(46.9773,28.872),(47.76,27.93),(46.84,29.62),(47.16,27.58)):
        assert pick(xy=pt).md_form not in md.art.OLD_TOWN,pt
    with patch.object(b.ps5,'MODE','off'):assert not pick().md_form
    hole=np.array([[5.,5.],[5.,15.],[15.,15.],[15.,5.]])
    s=pick(_holes=[hole],roof_shape='flat')
    s.holes=[hole]
    assert md.active(s,0,0)
    mesh([(s,0.,0.)])
    p=sample('brick_house',3,23,12)[0][0]
    assert p.roof=='hipped' and md.active(p,0,0)
    mesh([(p,0.,0.)])
    print('Chișinău old town passed')

if __name__=='__main__':check()
