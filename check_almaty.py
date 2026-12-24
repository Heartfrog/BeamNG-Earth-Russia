"""Southern housing and real mapped market, tunnel and orchard data."""
from check_geroads import b,verify,geodesy,np,box,sp,line,zero,art
import almaty as al,azinfra,kazakhstan as kz

def building(cls,w,d,n,y=43.25,x=76.94,seed=1):
    ring=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    s=b.plan(ring,{'class':cls,'height':n*3.35,'num_floors':n,'roof_shape':'flat','seed_id':str(seed)},lat=y,lon=x)
    s.front=0
    return s

def checks():
    forms=set()
    for cls,n,w in [('school',4,62),('marketplace',1,41),('shop',1,13)]:
        for k in range(70):
            s=building(cls,w,14,n,seed=k)
            if s.kz_local in forms:continue
            forms.add(s.kz_local)
            for lite in (False,True):
                m=b.build([(s,0.,0.)],lite=lite)
                verify(m)
                assert al.MAT in {m[4][i] for i in m[3]}
            verify(b.collision_mesh([(s,0.,0.)]),True)
    assert forms==set(al.PUBLIC+al.SHOPS+al.BAZAARS),forms
    assert not building('shop',10,7,1,51.13,71.43).kz_local
    assert not building('shop',10,7,1,42.87,74.57).kz_local
    assert building('bakery',10,7,1,42.32,69.59).kz_local=='bakery'
    d=al.data()
    assert len(d['entries'])>100 and len(d['plots'])>30
    for ring in d['markets']:
        x,y=ring.mean(0)
        if al.market(y,x):
            assert building('retail',24,18,1,y,x).kz_local in al.BAZAARS
            break
    else:raise AssertionError('No mapped markets')
    s=building('apartments',31,12,6,43.19,76.93)
    assert s.kz_foothill
    for k in range(120):
        s.seed=(k*201+.25)/1000000007
        if kz.choose(s,0,0)=='panel':break
    m=b.build([(s,0.,0.)])
    assert m[0][:,1].min()<-1.25 and al.MAT in {m[4][i] for i in m[3]}
    verify(m)
    f=geodesy.EnuFrame(43.24,76.92)
    roads=[('a',sp._replace(cls='primary',urban=True),line,0.)]
    walk=dict(fid='a',pts=line+[0,5.25,0],side=1,w=2.5,drives=[(30,34)],ramps=[(100,102)])
    def plan(frame=f,walks=[walk],ground=zero,items=[],rings=[],ways=roads):
        return al.plan(frame,box,ways,walks,[],[],[],[],rings,[],[],None,ground,items)
    s=building('house',12,10,1)
    s.ring+=np.array([60.,15.])-box[:2]
    s.door=(0,6.)
    jobs,trees=plan(items=[(s,0.,0.)])
    assert len(trees)>15
    assert all(p[2]>8 and p[6]>9 for p in trees)
    assert all(abs(p[1]-66)>2 for p in trees)
    for x,kind in [(32,'kz_slab'),(101,'kz_grate'),(66,'kz_grate'),(130,'kz_aryk')]:
        assert any(j.kind==kind and abs(j.c[0]-x)<j.width/2+.01 for j in jobs),x
    for lite in (False,True):verify(art.mesh(b,jobs,np.zeros(2),lite=lite))
    assert plan(geodesy.EnuFrame(51.13,71.43))==([],[])
    assert plan(ways=[])==([],[])
    assert plan(rings=[np.array([[-4,-4],[260,-4],[260,20],[-4,20]])])==([],[])
    assert any(j.kind=='wall' for j in plan(ground=lambda p:np.maximum(p[:,1]-8.6,0)*.57)[0])
    y,x,Y,X=d['entries'][0]
    frame=geodesy.EnuFrame(y,x)
    p=np.array(frame.geodetic_to_enu(Y,X,0.)[:2])
    u=p/np.linalg.norm(p);v=np.array([-u[1],u[0]])
    r=[('a',roads[0][1],np.column_stack(([u*10-v*60,u*10+v*60],[0.,0.])),0.)]
    assert list(al.entries(frame,(-20,-20,20,20),r,lambda *args:True,zero))
    for fid,kind,ring,l,h in d['plots']:
        if min((h-l)*[81000,111000])<55:continue
        x,y=(l+h)/2
        frame=geodesy.EnuFrame(y-.001, x-.001)
        apples=plan(frame,walks=[],ways=[])[0]
        if apples:
            assert all(j.kind=='az_apple' for j in apples)
            verify(art.mesh(b,apples,np.zeros(2)))
            break
    else:raise AssertionError('No orchard rows')
    print('Almaty and southern styles, aryk crossings, tree clearances, walls, underpasses and orchards passed')

if __name__=='__main__':checks()
