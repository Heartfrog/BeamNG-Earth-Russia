"""Moldovan road meshes, mapped routes, scope and exported terrain."""
from check_estates import b,verify,np,geodesy,roads
from check_pavement import tile,layers,roadmesh,rp,pv,elev,way
from check_roadcontinuity import build,road,ids
from check_roadrelief import sampler,exported,heightmap
from unittest.mock import patch
from tempfile import TemporaryDirectory
import mdpavement as pvmd,mdroads as md,mdroadart as art
from geroadart import Job
city=geodesy.EnuFrame(47.024,28.832)
field=geodesy.EnuFrame(47.256,28.575)
box=(0.,0.,256.,256.)
def flat(p):return np.full(len(p),80.)
def net(k=0):
    return [(str(k),roads.Spec(7.,'paved',False,'primary',False),np.array([[0.,128.,80.],[300.,128.,80.]]),0.)]
def jobs(lines,props=(),drives=(),frame=field,ground=flat,limits=(),fuel=(),gas=True):
    return md.plan(frame,box,lines,props,[],drives,[],limits,[],[],None,ground,None,fuel,gas)

def surfaces():
    assert rp.region(city,box).cc=='MD'
    assert not md.interior(geodesy.EnuFrame(47.16,27.58),box)
    path=[[10,125],[102,125],[235,125]]
    ch=build([road('md',path,frame=city)],city)
    p,t,_,m,mid,_=roadmesh.build(city,ch,elev,(0.,0.,0.))
    def level(name):return np.median(p[np.unique(t[mid==m.index(name)]),2])
    assert level('bne_rs_fresh_white')>level(pv.PREFIX+'new')+.008
    assert not any(c.get('rs_fresh') for c in build([road('md',path,mark='no',frame=city)],city))
    assert not layers(tile('asphalt','bad','residential',city,tier=0)[0])
    for a,q,cls,style in [('asphalt','bad','residential','poor'),('asphalt','good','primary','new'),
        ('ground','','track','earth'),('gravel','','unclassified','gravel'),('asphalt','intermediate','trunk','repaired'),
        ('concrete:plates','bad','service','broken')]:
        ch,_=tile(a,q,cls,field)
        assert any(c['m'].startswith(pv.PREFIX+style) or (q=='intermediate' and c['m'].endswith('_weathered')) for c in ch)
    assert any(0 in ids(build([road(str(k),path,frame=city)],city)) for k in range(20))
    ch,n=tile('asphalt','','primary',field)
    md.surfaces(field,box,n,ch,[],[],[],flat,None,None)
    assert any(c['m'] in ('bne_edge_gravel','bne_dirt_gravel') for c in ch)
    rings,quality,points=pvmd.index()
    assert len(quality)>1500
    r=next(r for page in rings.values() for r in page if pvmd.industrial(*r.mean(0)))
    assert pvmd.industrial(*r.mean(0))
    sp=net()[0][1]._replace(cls='service')
    with patch.object(pvmd,'industrial',return_value=True):
        for raw,style in [('', 'broken'),('asphalt','poor')]:
            assert pvmd.select(field,net()[0][2],sp,'a','standard','',.1,raw).startswith(style)
        ch,_=tile('concrete:plates','bad','service',field)
        assert 2 in ids(ch)
    f=way(field,'asphalt','','primary',np.array([[0.,126.],[236.,126.]]))
    f.attrs['src_record']=np.array(['w'+next(i for i,v in quality.items() if v=='excellent')])
    assert any(c['m']==pv.PREFIX+'new' for c in roads.build_tile(field,0,0,[f],elev,None,walks=[],wear=2))
    print('MD scope, mapped quality, factory yards, markings, utility covers and shoulders passed')

def physical():
    import check_roadrelief as rel
    from pathlib import Path
    with TemporaryDirectory() as tmp,patch.object(rel,'MOS',field):
        s=int(256/heightmap.SQUARE)
        g=exported(Path(tmp),elev,128,128,s)[0]
        for a,q,c in [('asphalt','bad','residential'),('concrete:plates','bad','service'),('ground','','track'),
                      ('gravel','','unclassified'),('asphalt','excellent','primary')]:
            z=exported(Path(tmp),sampler(a,q,c,field),128,128,s,heightmap.ChunkCache())[0]-g
            if q=='excellent':assert not z.any()
            else:assert -.09<=z.min()<-.014 and z.max()<.05
    f=road('trackroad',[[0,128],[256,128]],'secondary',2,frame=city)
    rail=way(city,'','','rail',np.array([[190.,0.,0.],[190.,256.,0.]]),'rail')
    rail.attrs.update(subtype=np.array(['rail']),osm_railway=np.array(['rail']))
    assert set(ids(build([f,rail],city)))&{7,8}
    print('Road relief, undamaged fresh highway and at-grade rail panels passed')

def scenery():
    for kind,(w,_,_) in art.SIZE.items():
        j=Job(kind,np.zeros(2),np.array([1.,0]),0.,w)
        for lite,solid in [(True,False),(False,False),(False,True)]:
            m=art.mesh(b,[j],np.zeros(2),lite,solid)
            assert (m is None)==(solid and kind in art.LIGHT)
            if m:verify(m,solid)
    pieces=set()
    with patch.object(md,'sites',return_value=[]):
        for k in range(10):
            drive=dict(n=[[55.,129.,0.],[55.,153.,0.]],w=3.1)
            j,t,_=jobs(net(k),drives=[drive],ground=lambda p:80.+p[:,0]*.027)
            pieces.update(m.kind for m in j)
            assert all(abs(a.c[1]-128)>4.5 for a in j)
            assert all(abs(a.c[0]-55)>4 for a in j if a.c[1]>128 and a.kind in ('steel','ditch','block'))
            assert all(abs(p[2]-128)>8 for p in t)
            for a in j:
                if a.kind in ('steel','block','ditch'):assert abs(a.rise-.027*a.width*a.u[0])<.001
        assert {'steel','block','ditch','post','culvert'}<=pieces,pieces
        assert not jobs(net(),frame=geodesy.EnuFrame(48.4,31.5))[0]
        assert not jobs(net(),ground=lambda p:np.full(len(p),np.nan))[0]
        props=[['busshelter',135.,136.,80.,90.]]
        a=md.apply(None,field,box,net(),props,[],[],[],[],[],[],None,flat,None,filter_trees=lambda t:t)
        assert a and a[2] and not any(row[0]=='busshelter' for row in props)
        verify(a[2],True)
        with patch.object(md.geroads,'attach',side_effect=lambda b,*args:b):
            props=[['busshelter',135.,136.,80.,90.]]
            md.apply(None,field,box,net(),props,[],[],[],[],[],[],None,flat,None,filter_trees=lambda t:[])
            assert len(props)==1
    with patch.object(md,'sites',return_value=[('bay',np.array([140.,139.]),2)]):
        assert md.surfaces(field,box,net(),[],[],[],[],flat,None,None)
    with patch.object(md,'sites',return_value=[('fuel',np.array([130.,146.]),2)]):
        assert not any(j.kind=='fuel' for j in jobs(net(),gas=False)[0])
        assert not any(j.kind=='fuel' for j in jobs(net(),fuel=[{}])[0])
    print('Near/far and collision exports, drive clearances, shelter swap, fuel gates and slope passed')

def mapped():
    # OpenStreetMap contributors, ODbL. R30 way 43177009 via Geofabrik.
    p=np.array([[46.4888396,29.8731846],[46.4887003,29.8733587],[46.4885254,29.8735754],[46.4883229,29.8738251],
         [46.4881893,29.8739897],[46.4880484,29.8741632],[46.4879798,29.8742469],[46.4877812,29.874492],
         [46.4875826,29.8747362],[46.4874235,29.874932]])
    frame=geodesy.EnuFrame(46.486989,29.871898)
    line=np.column_stack(frame.geodetic_to_enu(*p.T,0.))
    j,t,_=jobs([('43177009',net()[0][1],line,0.)],frame=frame)
    result={m.kind for m in j}
    assert {'cafe','fuel','stop','post'}<=result and t,result
    print('Mapped R30 with flat test terrain',sorted(result),len(t),'trees')

if __name__=='__main__':
    surfaces()
    physical()
    scenery()
    mapped()
