"""Offline simulation of Turkmen equipment, footprint replacement, roads and export."""
from check_estates import b,verify,np,geodesy,roads,patch
from types import SimpleNamespace as NS
import azoil,tmindustry as kit
BOX=(-128.,-128.,128.,128.)
def ground(p):return p[:,0]*.003

def run():
    data=kit.data()
    jobs=data['jobs']
    assert jobs==sorted(jobs)
    assert set(r[2] for r in jobs)>=set('cotton bales pump textile collective silos pumpjack gaswell gas plant compressor flare chemical grid tank header factory'.split())
    assert {r[2] for r in data['flow']}==set(kit.WIDTH)
    for k in sorted({r[2] for r in jobs}|set(kit.WIDTH)):
        length=12. if k in kit.WIDTH else 0.
        args=(k,np.zeros(2),np.array([1.,0.]),0.,13,length,.1 if length else 0.)
        result=azoil.attach(None,[args],BOX,[],[],kit)
        assert result,k
        mesh=result[0][0]
        verify(mesh);verify(mesh[6]);verify(result[2],True)
        for part in (mesh,mesh[6]):
            assert part[1].min()>=0 and part[1].max()<=1
        if length:
            assert np.isclose(result[1][0][3],6.) and np.isclose(result[1][0][4],kit.WIDTH[k])
    def prepare(r,lines=(),rings=(),sea=None,elev=ground,access=(),props=(),wells=()):
        frame=geodesy.EnuFrame(*r[:2])
        with patch.object(kit,'nearby',return_value=[r]):
            planned,_=azoil.prepare(frame,BOX,lines,[],rings,props,[],access,elev,None,wells,sea,kit)
        return planned
    for kind in sorted(set(kit.WIDTH)|{r[2] for r in jobs}):
        row=next(r for r in jobs+data['flow'] if r[2]==kind)
        if row[-1]:row=[*row[:-1],15.]
        assert prepare(row)[0][0]==kind,kind
        assert not prepare(row,rings=[np.array([[-3.,-3.],[4.,4.]])])
        edge=np.array([[-45.,0.],[45.,0.]])
        assert not prepare(row,lines=[(edge,3.,'primary')])
        assert not prepare(row,access=[dict(n=edge,w=3.)])
        assert not prepare(row,elev=lambda p:np.linalg.norm(p,axis=1))
        assert not prepare(row,sea=NS(water=lambda x,y,wait:(np.ones(len(x)),np.zeros(len(x)),True)))
        assert not prepare([38.57,68.79,*row[2:]])
        if kind=='pumpjack':assert not prepare(row,wells=[(0.,0.)])
    r=np.array([[-32.,-10.],[32.,-10.],[32.,10.],[-32.,10.]])
    def spec(cls,y,x,**attrs):
        return b.plan(r,{'class':cls,'height':10,'num_floors':1,'roof_shape':'flat',**attrs},lat=y,lon=x)

    for name,kind in [('cotton','cotton'),('textile','textile'),('pump','pump'),('collective','collective'),('compressor','compressor')]:
        y,x=next(r[:2] for r in jobs if r[2]==name and kit.use(*r[:2])==('farm' if name=='collective' else name))
        s=spec('industrial',y,x)
        assert s.tm_industry==kind,(s.tm_industry,kind,kit.use(y,x))
        for lite in (True,False):verify(b.build([(s,0.,0.)],lite=lite))
        verify(b.collision_mesh([(s,0.,0.)]),True)
        assert not spec('house',y,x,subtype='residential').tm_industry
    for lat,lon in [(38.57,68.79),(40.52,72.8),(43.25,76.94),(39.76,64.31)]:
        assert not spec('industrial',lat,lon,industrial='cotton_gin').tm_industry
    import powerlines,furniture
    f=geodesy.EnuFrame(*next(r[:2] for r in jobs if r[2]=='pumpjack'))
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
    assert len(result[1])>=2
    local=next(r for r in jobs if r[2]=='pumpjack')
    with patch.object(kit,'nearby',return_value=[local]):
        assert not kit.apply(None,f,BOX,[],[],[],[],[],[],ground,None,[],None,[],[],
                             fuel=[dict(areas=[dict(pos=[0.,1.,0.])])])
    # The native substation already owns its equipment yard.
    assert not list(kit.shared.kz.filter_jobs([('grid',np.zeros(2),None,0.,0,0.,0.)],
                                              [['sub_mast',10.,10.]],[]))
    for k in ('gaspipe','canal','widecanal'):
        row=next(r for r in data['flow'] if r[2]==k and r[-1]>100)
        spans=[r for r in kit.nearby('jobs',row[0],row[1],.001,.0012) if r[3]==row[3] and r[2]==k]
        assert len(spans)>=6 and all(0<r[-1]<=18 for r in spans)
    assert not prepare(next(r for r in jobs if r[2]=='gas'),props=[['pole',0.,0.]])
    assert not kit.apply(None,geodesy.EnuFrame(41.3,69.28),BOX,[],[],[],[],[],[],ground,None,[],None,[],[])
    assert all(x<56 for y,x,k,*_ in jobs if k=='pumpjack')
    assert all(x>60 for y,x,k,*_ in jobs if k=='gas')
    assert set(k for y,x,k,*_ in jobs)<=set(kit.SIZES)
    print('Turkmen equipment, building meshes, transmission lines, terrain, collisions, country isolation passed')
if __name__=='__main__':run()
