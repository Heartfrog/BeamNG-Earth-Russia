"""Offline simulation of Uzbek equipment, footprint replacement, roads and export."""
from check_estates import b,verify,np,geodesy,roads,patch
from types import SimpleNamespace as NS
import azoil,uzindustry as kit
BOX=(-128.,-128.,128.,128.)
def ground(p):return p[:,0]*.003

def run():
    data=kit.data()
    jobs=data['jobs']
    assert jobs==sorted(jobs)
    assert set(r[2] for r in jobs)>=set('cotton bales pump silk textile collective elevator silos pumpjack pit truck gas plant solar thermal cooling cement grid'.split())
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
    for kind in ('pit','gas','solar','pump','pumpjack','cement','thermal','grid','cotton','silk','elevator','canal','gaspipe'):
        row=next(r for r in jobs+data['flow'] if r[2]==kind and 37.5<r[0]<42)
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
    for cls,y,x,kind in [('industrial',37.493965,67.406382,'cotton'),('industrial',37.671618,66.633326,'cement'),
                         ('industrial',38.755879,65.889274,'pump'),('barn',38.849548,66.4739,'collective'),
                         ('yes',39.766882,64.31262,'thermal'),('yes',39.710712,66.672689,'elevator')]:
        s=spec(cls,y,x)
        assert s.uz_farm=='works/'+kind,(s.uz_farm,kind,kit.use(y,x))
        for lite in (True,False):verify(b.build([(s,0.,0.)],lite=lite))
        verify(b.collision_mesh([(s,0.,0.)]),True)
        assert not spec('house',y,x,subtype='residential').uz_farm
    for lat,lon in [(38.57,68.79),(40.52,72.8),(43.25,76.94)]:
        assert not spec('industrial',lat,lon,industrial='cotton_gin').uz_farm
    f=geodesy.EnuFrame(38.451074,65.810649)
    def apply(scene):
        return kit.apply(scene,f,BOX,[],[],[],[],[],[],ground,None,[],None,[])
    full=([None]*roads.BLD_PARTS_MAX,[],None)
    assert apply(full)[0] is full
    result,guards=apply(None)
    assert guards
    verify(result[0][0]);verify(result[2],True)
    print('Uzbek sites, clearances, both detail levels, collision and country isolation passed')
if __name__=='__main__':run()
