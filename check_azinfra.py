"""Offline road fixtures and real crossing records, no game process required."""
from check_geroads import b,verify,geodesy,np,box,sp,line,slope,zero,fixture,art,GE
from unittest.mock import patch
import azinfra as az
f=geodesy.EnuFrame(40.38,49.84)
rural=geodesy.EnuFrame(41.28,48.43)
def test():
    urban=sp._replace(urban=True,oneway=True,dir=1)
    lines=[('one',urban,line,0.),('two',urban._replace(dir=-1),line+[0,14,0],0.)]
    walk=dict(fid='one',pts=line+[0,-5.25,0],side=-1,w=2.5,drives=[(30,50)],ramps=[(100,117)])
    def plan(frame=f,roads=lines,ground=zero,walks=[walk],chunks=[],rings=[]):
        return az.plan(frame,box,roads,[],chunks,walks,[],[],[],rings,[],ground)
    assert not plan(GE)
    # Slopes beyond the sidewalk can receive cladding. Flat streets cannot.
    sloped=plan(ground=lambda xy:np.maximum(0,-xy[:,1]-8.5)*.72)
    assert any(j.kind=='az_wall' for j in sloped)
    import highwaydetail
    assert highwaydetail.profile(rural,box)[1].spacing<highwaydetail.profile(f,box)[1].spacing
    jobs=plan()
    print({k:sum(j.kind==k for j in jobs) for k in {j.kind for j in jobs}})
    assert {'az_median','az_lamp'}<={j.kind for j in jobs}
    for j in jobs:
        if j.kind=='az_median':assert 4.4<j.c[1]-j.height<j.c[1]+j.height<9.6
        if j.kind in ('az_kerb','az_rail','az_lamp'):
            assert not (30<j.c[0]<50 or 100<j.c[0]<117) and abs(j.c[1]+4)<.01
    assert not any(j.kind=='az_median' for j in plan(roads=lines[:1]))
    assert not plan(rings=[np.array([[-25,-30],[270,-30],[270,30],[-25,30]])])
    roads=[('trunk',sp,line,0.)]
    hill=plan(rural,roads,slope,[])
    kinds={j.kind for j in hill}
    assert kinds&{'wall','net'} and 'az_block' in kinds and not kinds&{'cross','hill_cross','shrine'}
    tube=dict(m="asphalt",tunnel=True,deck=True,fixed=True,n=line,w=8.,portal=[True,False])
    assert any(j.kind=='az_portal' for j in plan(rural,[],zero,[],[tube]))
    deck=dict(m='asphalt',deck=True,fixed=True,n=line+[0,0,8],w=12.)
    deck['n']=np.array([[10.,0.,8.],[21.,0.,8.],[31.,0.,8.]])
    assert abs(sum(j.width for j in az.flyovers([deck],box,zero))-42)<.01
    assert not list(az.flyovers([dict(deck,ctx=True)],box,zero))
    data=[('entry',np.array([80.,-9]),np.array([80.,7.])),('bridge',np.array([140.,-13]),np.array([140.,24.]))]
    with patch.object(az,'nearby',return_value=data):
        structures=plan()
        assert {'az_span','az_entry'}<={j.kind for j in structures}
        assert not any(j.kind=='az_span' for j in plan(chunks=[dict(deck,n=line+[0,0,8])]))
    with patch.object(az,'nearby',return_value=[('farm',np.array([65.,0.]),np.array([65.,16.]))]):
        local=[('r',sp._replace(cls='tertiary'),line,0.)]
        assert az.approaches(rural,box,local,[],[],[],zero,None)[0]['m']=='bne_dirt_gravel'
        assert not az.approaches(GE,box,local,[],[],[],zero,None)
        assert not az.approaches(rural,box,local,[],[],[],slope,None)
    assert any(t=='bridge' for t,p,q in az.nearby(geodesy.EnuFrame(40.3712983,49.8486151),box))
    for kind in ['az_wall','az_median','az_span','az_entry','az_fascia','az_lamp','az_rail','az_block','az_portal']:
        s=fixture(kind,w=18 if kind=='az_span' else 5,h=6 if kind=='az_portal' else 2)
        for lite in (True,False):verify(art.mesh(b,[s],np.zeros(2),lite))
    parts,_,collision=az.attach(None,jobs+hill,box)
    for m in parts:
        verify(m);verify(m[6]);assert len(m[0])<56000
    verify(collision,True)
    print('AZ road scenery, deck fit, access and crossing checks passed')
if __name__=='__main__':test()
