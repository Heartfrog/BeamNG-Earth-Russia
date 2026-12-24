"""Exercise the live coastal planner, export and country limits."""
from check_geheritage import sample,find,geodesy,b,flat,verify,np
import gecoast as coast
BA=(41.636,41.612)
KO=(41.841,41.777)
UR=(41.996,41.763)
cases=[(BA,'hotel',26,19,24,'sail'),(BA,'apartments',24,18,17,'arc'),
       (BA,'hotel',41,19,24,'twins'),(KO,'hotel',30,18,8,'terrace'),
       (BA,'hotel',29,20,6,'riviera'),(UR,'guest_house',21,18,3,'villa')]
def model(city,s):
    scene,_=b.road_tile(geodesy.EnuFrame(*city),0,0,None,flat,items=[(s,0.,0.)],entries=[],radii=[])
    mesh=scene[0][0]
    for m in (mesh,mesh[6]):
        verify(m)
        assert coast.MAT in {m[4][i] for i in m[3]}
        assert np.isfinite(m[0]).all()
        assert np.min(m[1])>=0 and np.max(m[1])<=1
    verify(scene[2],True)
    assert len(mesh[6][2])<len(mesh[2])
    return mesh
if __name__=='__main__':
    for city,cls,L,D,n,form in cases:
        s=find(city,cls,L,D,n,form)
        mesh=model(city,s)
        print(form,s.height,len(mesh[2]),len(mesh[6][2]))
    for city in [(41.71,44.80),(41.64,41.86),(41.28,36.33),(43.58,39.72),(42.26,42.70)]:
        assert sample(city,'hotel',27,19,25).ge_form not in coast.KINDS
    for cls in ('industrial','church','school','warehouse','house'):
        assert sample(BA,cls,25,19,16).ge_form not in coast.KINDS
    assert sample(BA,'hotel',21,14,6,_osm_year=1967).ge_form not in coast.KINDS
    assert sample(KO,'hotel',25,15,16).ge_form not in ('arc','sail','twins')
    assert sample(BA,'hotel',30,18,23,H=78,roof_shape='flat').height==78
    print('Georgian coastal checks passed')
    import ruverge,rutransit
    from unittest.mock import patch
    import estate
    bounds=(-100,-100,100,100)
    def avenue(city,fid):
        frame=geodesy.EnuFrame(*city)
        w=dict(fid=fid,side=1,w=2.5,pts=np.array([[0.,0.,0.],[80.,0.,0.]]),
               caps=(True,True),ramps=[(36,40)],ru_kerb=True)
        rows=[]
        ruverge.prepare([w],[],rows,frame)
        ruverge.boulevard([w],rows,frame,bounds,lambda a,b:a*0,[],[])
        return w,rows
    for fid in range(200):
        w,rows=avenue(BA,fid)
        if w.get('ge_palms'):break
    else:raise AssertionError('No palms on Batumi boulevards')
    assert not avenue((41.71,44.8),fid)[0].get('ge_palms')
    assert all(abs(p[1]-38)>5 for p in w['ge_palms'])
    count=len(rows)
    with patch.object(estate,'plan',return_value=([],[],[])):
        scene=rutransit.apply(None,rows,[],geodesy.EnuFrame(*BA),bounds,flat,[],[],[],context=([w],None,None,None))
    assert len(rows)==count-len(w['ge_palms'])
    verify(scene[0][0])
    verify(scene[0][0][6])
    print('Palm row replacement and ramp clearance passed')
