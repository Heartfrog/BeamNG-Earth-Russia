"""Armenian replacement rates and safeguards across the six building regions."""
from check_estates import b,np,patch
import armenia as am,amheritage as hist

def sample(y,x,n=2,width=14,cls='yes',**attrs):
    ring=np.array([[0.,0.],[width,0.],[width,10.],[0.,10.]])
    return b.plan(ring,{'class':cls,'num_floors':n,'height':3.2*n,'roof_shape':'flat',**attrs},lat=y,lon=x)

def picks(s):
    out=[]
    for i in range(100):
        s.seed=(i+.25)/1000000007
        k=am.choose(s,0.,0.)
        assert k==am.choose(s,0.,0.)
        if k:out.append(k)
    return out

def checks():
    for y,x in [(40.18,44.51),(40.74,44.86),(40.79,43.85),(39.95,44.55),(39.51,46.34),(40.54,44.96)]:
        def house(*args,**kwargs):return sample(y,x,*args,**kwargs)
        for n,w,rate in [(1,14,85),(2,23,93),(2,40,76),(3,15,94),(6,110,94)]:
            chosen=picks(house(n,w))
            assert len(chosen)==rate,(y,x,n,w,len(chosen))
            assert set(chosen)<=set(am.FLATS if n>=3 or w==40 else am.HOUSES)
        assert len(picks(house(2,50,subtype='residential')))==100
        assert len(picks(house(5,26,'unknown',subtype='mixed_use')))==100
        for cls in ['garage','warehouse','office','church','school','hospital','industrial','shop','shed','barn']:
            assert not picks(house(cls=cls))
        for tag in ['civic','commercial','industrial','agricultural']:
            assert not picks(house(subtype=tag))
        for s in [house(1,4.5),house(1,45),house(2,75),house(4,180),house(_parts_drawn=True)]:
            assert not picks(s)
        s=house(3,24)
        assert not am.choose(s,0.,6.)
        s.holes=[s.ring]
        assert not picks(s)
        s=house(4,20)
        s.min_h=3
        assert not picks(s)
    for y,x in [(41.71,44.8),(40.78,43.1),(39.05,45.5)]:
        assert not picks(sample(y,x))
    with patch.object(b.ps5,'MODE','off'):
        assert not picks(sample(40.18,44.51))
    s=sample(40.1814,44.5137,4)
    count=0
    for i in range(100):
        s.seed=(i+.25)/1000000007
        count+=bool(hist.choose(s,0.,0.))
    assert count==72
    print('Armenian regional coverage, historic mix and exclusions passed')

if __name__=='__main__':checks()
