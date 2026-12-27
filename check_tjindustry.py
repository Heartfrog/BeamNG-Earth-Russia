"""Tajik factory footprints, machinery, valley transmission and dam clearance."""
from check_estates import b,verify,np,geodesy,patch,roads,flat
import azoil,tjindustry as kit,powerlines,furniture,blockworker
from types import SimpleNamespace as NS
BOX=(-128.,-128.,128.,128.)
def ground(p):return p[:,0]*.003
def run():
    data=kit.data()
    jobs=data['jobs']
    assert jobs==sorted(jobs)
    assert set(r[2] for r in jobs)>=set('hydro pump cotton cement machinery headframe crusher potline ruin bales heap factory collective'.split())
    profile=kit
    assert len(data['crests'])==7
    for k in sorted({r[2] for r in jobs}|{'pylon','dam'}):
        length={'dam':9.,'pylon':35.8}.get(k,0.)
        args=(k,np.zeros(2),np.array([1.,0.]),0.,13,length,.1)
        result=azoil.attach(None,[args],BOX,[],[],profile)
        assert result,k
        mesh=result[0][0]
        verify(mesh);verify(mesh[6]);verify(result[2],True)
        for part in (mesh,mesh[6]):
            assert part[1].min()>=0 and part[1].max()<=1
        if k=='pylon':
            p=mesh[0]-[128.,128.,0.]
            for side,h,*_ in powerlines.ARMS:
                assert min(np.linalg.norm(p-[0,side,h],axis=1))<.12
    def prepare(r,lines=(),rings=(),sea=None,elev=ground):
        frame=geodesy.EnuFrame(*r[:2])
        planned,_=azoil.prepare(frame,BOX,lines,[],rings,[],[],[],elev,None,[],sea,kit)
        return [j for j in planned if np.linalg.norm(j[1])<1.]
    for kind,key in [('potline',704943927),('hydro',441401045),('cotton',636812063),('cement',7028452172),('ruin',997013304)]:
        row=next(r for r in jobs if r[2]==kind and r[3]==key)
        assert prepare(row)[0][0]==kind
        assert not prepare(row,rings=[np.array([[-3.,-3.],[4.,4.]])])
        assert not prepare(row,lines=[(np.array([[-45.,0.],[45.,0.]]),3.,'primary')])
        assert not prepare(row,elev=lambda p:p[:,0]*.7)
        assert not prepare(row,sea=NS(water=lambda x,y,wait:(np.ones(len(x)),np.zeros(len(x)),True)))
    r=np.array([[-32.,-10.],[32.,-10.],[32.,10.],[-32.,10.]])
    def spec(cls,y,x):
        return b.plan(r,{'class':cls,'height':10,'num_floors':1,'roof_shape':'flat'},lat=y,lon=x)
    for cls,y,x,kind in [('industrial',38.54315,68.21925,'potline'),('industrial',38.2925681,68.9317048,'cement'),
        ('industrial',37.82622,68.86294,'cotton'),('factory',38.58,68.79,'factory'),('barn',37.83,68.78,'collective')]:
        s=spec(cls,y,x)
        assert s.tj_industry==kind,(s.tj_industry,kind,kit.use(y,x))
        for lite in (True,False):verify(b.build([(s,0.,0.)],lite=lite))
        verify(b.collision_mesh([(s,0.,0.)]),True)
    for winding in (1,-1):
        hall=b.plan((r*[11.7,1.4])[::winding].copy(),{'class':'industrial','height':10,'num_floors':1},
                    lat=38.54635,lon=68.21859)
        assert hall.tj_industry=='potline'
        verify(b.build([(hall,0.,0.)]))
        verify(b.collision_mesh([(hall,0.,0.)]),True)
    assert not spec('industrial',42.87,74.61).tj_industry
    assert not spec('house',38.54315,68.21925).tj_industry
    with patch.object(b.ps5,'MODE','off'):assert not spec('industrial',38.54315,68.21925).tj_industry
    for key,path in data['crests']:
        Y,X=np.array(path).mean(0)
        f=geodesy.EnuFrame(Y,X)
        line=np.column_stack(f.geodetic_to_enu(*np.array(path).T,0.))
        main=[('dam',roads.Spec(8.,'paved',False,'tertiary',False),line,8.)]
        def crest(obstacles=()):
            return kit.crests(f,BOX,main,[],[],obstacles,ground,None)
        panels=crest()
        assert panels,key
        assert not crest([dict(n=line,w=25.)])
        for _,p,u,z,seed,L,dz in panels:
            import exitsigns
            for t in (-.5,0,.5):assert exitsigns._nearest(p+t*L*u,main)[0]>5.5
    f=geodesy.EnuFrame(38.371,69.347)
    props=[powerlines.tower_row(powerlines.G_PYLON,35.8,0,0,0,30)]
    line=np.array([[-150.,0.,26.],[-50.,0.,21.],[50.,0.,21.],[150.,0.,26.]])
    wires=furniture.with_ends([(line,powerlines.WIRE_R)],['pylon',-150,0],['pylon',150,0],span_id='span')
    def apply(scene):
        return kit.apply(scene,f,BOX,[],[],[],props,[],[],ground,None,[],None,wires,[])
    full=([None]*roads.BLD_PARTS_MAX,[],None)
    assert apply(full) is full and props
    assert len(wires)==2 and wires[1][0].span_id=='span'
    assert np.array_equal(wires[1][0][[0,-1]],line[[0,-1]])
    wires.clear()
    assert apply(None) and not props
    print('Tajik industrial meshes, dam spans, pylon attachments and exclusions passed')
if __name__=='__main__':run()
