"""Offline simulation of Moldovan equipment, footprint replacement, roads and export."""
from check_estates import b,verify,np,geodesy,roads,patch
from types import SimpleNamespace as NS
import azoil,mdindustry as kit
BOX=(-128.,-128.,128.,128.)
def ground(p):return p[:,0]*.003

def run():
    data=kit.data()
    jobs=data['jobs']
    assert jobs==sorted(jobs)
    assert {r[2] for r in jobs}>=set('winery vats cannery sugar silo elevator intake hydro thermal stack grid gantry containers crane limestone crusher ruin freight'.split())
    for k in sorted(kit.SIZES):
        length=36. if k=='pylon' else 0.
        args=(k,np.zeros(2),np.array([1.,0.]),0.,13,length,.1 if length else 0.)
        result=azoil.attach(None,[args],BOX,[],[],kit)
        assert result,k
        mesh=result[0][0]
        verify(mesh);verify(mesh[6]);verify(result[2],True)
        for part in (mesh,mesh[6]):
            assert part[1].min()>=0 and part[1].max()<=1
    def prepare(r,lines=(),rings=(),sea=None,elev=ground,access=(),props=(),wells=()):
        frame=geodesy.EnuFrame(*r[:2])
        with patch.object(kit,'nearby',return_value=[r]):
            planned,_=azoil.prepare(frame,BOX,lines,[],rings,props,[],access,elev,None,wells,sea,kit)
        return planned
    for kind in sorted({r[2] for r in jobs}):
        row=next(r for r in jobs if r[2]==kind and prepare(r))
        assert prepare(row)[0][0]==kind,kind
        assert not prepare(row,rings=[np.array([[-3.,-3.],[4.,4.]])])
        edge=np.array([[-45.,0.],[45.,0.]])
        assert not prepare(row,lines=[(edge,3.,'primary')])
        assert not prepare(row,access=[dict(n=edge,w=3.)])
        assert not prepare(row,elev=lambda p:np.linalg.norm(p,axis=1))
        assert not prepare(row,sea=NS(water=lambda x,y,wait:(np.ones(len(x)),np.zeros(len(x)),True)))
        assert not prepare([38.57,68.79,*row[2:]])
    r=np.array([[-32.,-10.],[32.,-10.],[32.,10.],[-32.,10.]])
    def spec(cls,y,x,**attrs):
        return b.plan(r,{'class':cls,'height':10,'num_floors':1,'roof_shape':'flat',**attrs},lat=y,lon=x)

    for site,kind in [('wine','winery'),('food','cannery'),('sugar','sugar'),('thermal','thermal'),('hydro','hydro'),('grain','elevator'),('abandoned','ruin'),('farm','collective')]:
        matches=[]
        for y,x,k,*_ in jobs:
            if k!=kind or kit.use(y,x)!=site:continue
            s=spec('industrial',y,x)
            if s.md_industry==kind:
                matches.append(s)
                break
        assert matches,(site,kind)
        for lite in (True,False):verify(b.build([(s,0.,0.)],lite=lite))
        verify(b.collision_mesh([(s,0.,0.)]),True)
        assert not spec('house',y,x,subtype='residential').md_industry
        assert not spec('school',y,x,subtype='education').md_industry
    for y,x in [(47.16,27.58),(46.48,30.72),(41.3,69.28),(38.57,68.79)]:
        assert not spec('industrial',y,x).md_industry
    for y,x,k,*_ in jobs:
        if k in ('gantry','loader','crane'):assert 45.465<y<45.48 and 28.19<x<28.22
    import powerlines,furniture
    f=geodesy.EnuFrame(*next(r[:2] for r in jobs if r[2]=='sugar'))
    def apply(scene,props,wires):
        return kit.apply(scene,f,BOX,[],[],[],props,[],[],ground,None,[],None,wires,[])
    full=([None]*roads.BLD_PARTS_MAX,[],None)
    props=[[powerlines.G_PYLON,65.,45.,0.,0.,1.,36.,0.]]
    assert apply(full,props,[]) is full and props
    wire=np.array([[-155.,18.,21.],[-67.,18.,18.],[67.,18.,18.],[155.,18.,21.]])
    wires=[(wire,powerlines.WIRE_R)]
    result=apply(None,props,wires)
    assert result and not props and len(wires)==2
    assert np.allclose(wires[1][0][[0,-1]],wire[[0,-1]])
    for part in result[0]:
        verify(part);verify(part[6])
    verify(result[2],True)
    assert len(result[1])>=1
    local=next(r for r in jobs if r[2]=='sugar')
    with patch.object(kit,'nearby',return_value=[local]):
        assert not kit.apply(None,f,BOX,[],[],[],[],[],[],ground,None,[],None,[],[],
                             fuel=[dict(areas=[dict(pos=[0.,1.,0.])])])
    # The native substation already owns its equipment yard.
    assert not list(kit.shared.kz.filter_jobs([('grid',np.zeros(2),None,0.,0,0.,0.)],
                                              [['sub_mast',10.,10.]],[]))
    assert not kit.apply(None,geodesy.EnuFrame(41.3,69.28),BOX,[],[],[],[],[],[],ground,None,[],None,[],[])
    print('MD production sites, cargo, equipment, buildings, collisions, wires and country checks passed')
if __name__=='__main__':run()
