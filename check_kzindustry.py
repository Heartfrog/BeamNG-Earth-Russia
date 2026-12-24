"""Offline Kazakhstan site, placement, mesh, footprint and conductor regressions."""
from check_estates import b,verify,np,geodesy,patch,os
import azoil,kzindustry as ki,powerlines,furniture,blockworker
from types import SimpleNamespace

def checks():
    rows=ki.records()['jobs'][0]
    assert {r[2] for r in rows}==set(ki.SIZES)|{'pipe'}
    assert all(r[0]<=s[0] for r,s in zip(rows,rows[1:]))
    box=(-128.,-128.,128.,128.)
    frame=geodesy.EnuFrame(47.0652453,51.9245791)
    def run(f=frame,rings=(),lines=(),ground=lambda p:np.zeros(len(p)),sea=None,wells=()):
        jobs,spurs=azoil.prepare(f,box,lines,[],rings,[],[],[],ground,None,wells,sea,ki)
        assert not spurs
        return [j for j in jobs if np.linalg.norm(j[1])<2]
    assert run()[0][0]=='plant'
    assert not run(rings=[np.array([[-4.,-4.],[4.,4.]])])
    assert not run(lines=[(np.array([[-130.,0.],[130.,0.]]),4.,'motorway',False)])
    assert not run(ground=lambda p:np.full(len(p),np.nan))
    assert not run(sea=SimpleNamespace(water=lambda y,x,wait:(np.ones(len(x)),np.zeros(len(x)),True)))
    assert not run(wells=[[0,0,0,0]])
    for kind,source in [('crane',785136427),('steel',311385895),('coal',753800450),('plant',332522697)]:
        row=next(r for r in rows if r[2]==kind and r[3]==source)
        assert run(geodesy.EnuFrame(*row[:2]))[0][0]==kind
    with patch.dict(os.environ,BNE_AZ_PUMP_ANIMATION='0'):
        for kind in sorted(ki.SIZES.keys()|{'pipe'}):
            job=(kind,np.zeros(2),np.array([1.,0.]),0.,42,16 if kind=='pipe' else 0,.15)
            parts,guards,collision=azoil.attach(None,[job],box,[],[],ki)
            assert len(guards)==1
            for mesh in (parts[0],parts[0][6]):
                verify(mesh)
                assert {mesh[4][i] for i in mesh[3]}=={ki.oil.MAT}
                assert mesh[1].min()>=0 and mesh[1].max()<=1
            verify(collision,True)
            if kind=='kiosk':
                assert not list(ki.filter_jobs([job],[],[]))
                assert list(ki.filter_jobs([job],[],[dict(x=-9,y=0)]))
            if kind=='grid':
                assert not list(ki.filter_jobs([job],[['sub_mast',20,0]],[]))
    for cls,kind in [('barn','barn'),('factory','factory'),('cowshed','collective'),('house','')]:
        r=np.array([[-16.,-8.],[16.,-8.],[16.,8.],[-16.,8.]])
        at={'class':cls,'num_floors':1,'roof_shape':'flat','height':8}
        s=b.plan(r,at,lat=50.06,lon=73.0)
        assert s.kz_industry==kind,(cls,s.kz_industry)
        verify(b.build([(s,0.,0.)]))
        verify(b.collision_mesh([(s,0.,0.)]),True)
        assert not b.plan(r,at,lat=55.75,lon=37.62).kz_industry
        with patch.object(b.ps5,'MODE','off'):assert not b.plan(r,at,lat=50.06,lon=73.).kz_industry
    p=np.array([[-150.,0.,26.],[-50.,0.,21.],[50.,0.,21.],[150.,0.,26.]])
    wires=furniture.with_ends([(p,powerlines.WIRE_R)],['pylon',-150,0],['pylon',150,0],span_id='span')
    ki.bundle(frame,wires)
    assert len(wires)==2 and wires[1][0].ends==wires[0][0].ends and wires[1][0].span_id=='span'
    assert np.array_equal(wires[1][0][[0,-1]],p[[0,-1]]) and abs(wires[1][0][1,1]-.34)<1e-6
    for f,points in [(geodesy.EnuFrame(55.75,37.62),p),(frame,p*.5)]:
        wires=[(points,powerlines.WIRE_R)]
        ki.bundle(f,wires)
        assert len(wires)==1
    print(len(rows),'industrial and agricultural candidates,',len(ki.SIZES)+1,'kits')
if __name__=='__main__':checks()
