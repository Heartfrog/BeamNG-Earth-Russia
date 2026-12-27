"""Pamir mesh, terrain, ownership and native bridge coexistence checks."""
from check_sughd import b,geodesy,flat,verify,np,layer,AVENUE,box,SQUARE_BOX,zero,patch,sample
from check_tajikistan import building,model,tj,REGIONS
import pamir as pm
import pamirland as land
from geroadart import Job

VALLEY=REGIONS['West Pamir']
HIGH=REGIONS['East Pamir']
BAZAAR=(38.1751,73.97413)
OPEN=(38.416,73.2)
BRIDGE=(37.491719,71.598734)
OUT=[(38.56,68.77),(40.53,72.79),(37.10,71.25),(38.,75.4)]

def run(point,roads=(),bounds=SQUARE_BOX,rings=(),ground=zero,**kw):
    return pm.plan(geodesy.EnuFrame(*point),bounds,list(roads),[],[],[],[],list(rings),[],None,ground,[],**kw)

def houses():
    for region,kind in [('West Pamir','chid'),('East Pamir','white')]:
        s=building(region,1,14,44031)
        assert s.pam_use==kind
        near,lite,col=model(s,True)
        assert s.ps_yard
        for m in near,lite:
            verify(m)
            assert pm.art.MAT in {m[4][i] for i in m[3]}
        verify(col,True)
        assert pm.active(s,0,4.5)==(kind=='chid')
        assert not pm.active(s,0,8)
    for cls,kind in [('government','office'),('kiosk','container'),('ruins','derelict'),('yurt','felt'),('industrial','hydro')]:
        pt=VALLEY if kind=='hydro' else HIGH
        s=sample(cls,9 if kind=='felt' else 18,9,1,pt,_pam_site=kind)
        assert s.pam_use==kind,(cls,s.pam_use)
        items=[(s,0.,0.)]
        for m in [b.build(items),b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))]:verify(m)
        verify(b.collision_mesh(items),True)
    for cls in ('school','hospital','church','apartments'):
        assert not sample(cls,15,10,1,HIGH).pam_use
    for point in OUT:
        assert not sample('house',14,10,1,point).pam_use
        assert run(point)==([],[],[])
    print('Houses, wall kits, hillside placement, workplace and yurt meshes passed')

def groundcover():
    import vegetation as v,surface as s
    from check_kzland import trees,SITES
    y,x=np.array([VALLEY,OPEN,*OUT]).T
    w,e=land.masks(y,x)
    assert w.tolist()==[True,False]+[False]*len(OUT) and e.tolist()==[False,True]+[False]*len(OUT),(w,e)
    idx=np.full(len(y),s.GRASS)
    result=land.paint(idx,dict(lat=y,lon=x))
    assert result[1]!=s.GRASS and np.array_equal(result[2:],idx[2:]) and (idx==s.GRASS).all()
    with patch('check_kzland.SITES',[OPEN,VALLEY]):
        p=trees(1);p.kind[:50]=v.KIND_ROCK
        thin=land.sparse(p,751)
        assert 50<len(thin)<115 and (thin.kind==v.KIND_ROCK).sum()==50
        assert len(land.sparse(trees(2),751))==900
    print('Plateau synthetic vegetation, terrain and border checks passed')

def roadside():
    import footbridges,railways
    assert run(OPEN,AVENUE)==([],[],[])
    assert run(VALLEY)[1]
    market,_,_=run(BAZAAR)
    assert len(market)>5 and all(j.kind=='container' for j in market)
    blocked=[np.array([[-155.,-155.],[155.,155.]])]
    assert run(BAZAAR,rings=blocked)==([],[],[])
    assert run(BAZAAR,ground=lambda p:p[:,1]*.8)==([],[],[])
    jobs=run(BRIDGE)[0]
    bridge=next(j for j in jobs if j.kind=='bridge' and j.seed==173686551)
    line=bridge.c+bridge.u*np.linspace(-.5,.5,31)[:,None]*bridge.width
    with patch.object(railways,'FOOTBRIDGES_ON',True),patch.object(footbridges,'parts',return_value=[('native',line,2.,None)]):
        def valley(p):return np.r_[0.,np.full(len(p)-2,-5.),0.]
        assert all(j.seed!=bridge.seed for j in run(BRIDGE,native=([],valley))[0])
    assert not run(BRIDGE,rings=blocked)[0]
    assert any(j.kind=='hydro' for j in run((37.4838663,71.5934375))[0])
    assert run((38.633494,73.5264484))[2]
    fuel=(37.5375256,74.8288669)
    road=[(fid,sp,line+[-100.,-19.,0],t) for fid,sp,line,t in AVENUE]
    assert any(j.kind=='fuel' for j in run(fuel,road)[0])
    assert not any(j.kind=='fuel' for j in run(fuel,road,fuel=[dict(ll=fuel)])[0])
    assert not any(j.kind=='fuel' for j in run(fuel)[0])
    f=geodesy.EnuFrame(*VALLEY)
    p=np.array([[0.,10.],[210.,10.],[210.,80.],[0.,80.],[0.,10.]])
    y,x,_=f.enu_to_geodetic(*p.T,0.)
    field=layer(np.column_stack((x,y)),'farmland','farm','land_use')
    farms=run(VALLEY,AVENUE,bounds=box,fields=[field,field])[0]
    plots=[j for j in farms if j.kind in ('canal','terrace')]
    assert plots and len(plots)==len({tuple(j.c) for j in plots})
    assert all(10<j.c[1]<80 for j in plots)
    for jobs in [market,plots,[bridge],[Job(k,np.array([0.,0.]),np.array([1.,0.]),0.,pm.art.SIZE[k][0]) for k in ('hydro','fuel')]]:
        out=pm.art.attach(None,SQUARE_BOX,jobs)
        for m in out[0]:
            verify(m);verify(m[6])
        if jobs is plots:assert out[2] is None
        else:verify(out[2],True)
    print('Mapped footbridge, farms, hydro, market, camp, clearance and empty highway passed')

if __name__=='__main__':
    houses()
    groundcover()
    roadside()
