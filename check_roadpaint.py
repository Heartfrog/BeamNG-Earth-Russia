"""Run against the actual private BeamNG.Earth runtime, including its native geometry helpers."""
import os
from unittest.mock import patch
from check_geroads import roads, np, geodesy, box, line
import furniture, markings, mapgeom, railtags, regionalpaint as rp, roadmesh

MOS = geodesy.EnuFrame(55.7543,37.627)
JP = geodesy.EnuFrame(35.68,139.76)
street = roads.Spec(11.,'paved',True,'residential',False,lanes=2,kmh=40)


def elev(lat,lon):
    return np.zeros_like(lat)


def urban(lat,lon):
    return np.ones_like(lat,dtype=bool)


def feature(frame, path, fid='street', record='', tags=None):
    lat,lon,_ = frame.enu_to_geodetic(*path[:,:2].T,0.)
    off = np.arange(2,dtype=np.int64)
    attrs = {k:np.array([v]) for k,v in {'class':'residential','subtype':'road','src_record':record}.items()}
    attrs.update({railtags.lane_attr(k):np.array([v]) for k,v in (tags or {}).items()})
    return mapgeom.Features('roads',np.array([fid]),np.array([mapgeom.LINE],np.uint8),
                            off,off,off*len(path),np.column_stack((lon,lat)),attrs=attrs)


def build(frame=MOS, observed=None):
    f = feature(frame,line+[3,128,0],tags={'turn:lanes:forward':'through;right','turn:lanes:backward':'through'})
    cells = [f]
    park,walks,candidates,near = [],[],{},[]
    with patch.object(rp,'observed',return_value=observed) if observed is not None else patch.object(rp,'observed',wraps=rp.observed):
        chunks = roads.build_tile(frame,0,0,cells,elev,urban,walks=walks,park=park,curb_paint=candidates,roads_out=near)
    chunks.extend(rp.bays(park,candidates))
    return chunks,park,candidates,near

TAGGED = {'cycleway:right':'lane','parking:left':'lane','parking:left:orientation':'parallel','turn:lanes:forward':'through;right',
          'turn:lanes:backward':'through'}


def integration():
    from collections import Counter
    chunks,park,bays,near = build(observed=TAGGED)
    counts = Counter(c['m'] for c in chunks)
    assert counts['bne_rp_arrows']==counts['roadmarkings1']==2
    assert counts['bne_rp_cycle']>=2 and len(park)==len(bays)>0
    assert all(p[1]>128 for p in park)
    assert len(rp.bays(park[1:],bays))==2*(len(park)-1)+1
    assert not rp.bays([],bays)
    assert build(observed=TAGGED)[:3]==(chunks,park,bays)
    mesh = roadmesh.build(MOS,chunks,elev,(0.,0.,0.))
    assert {'bne_rp_arrows','bne_rp_cycle','line_white'}<=set(mesh[3])
    assert np.isfinite(mesh[0]).all() and np.isfinite(mesh[2]).all()
    assert not any(c['m'].startswith('bne_rp') for c in build(JP, TAGGED)[0])
    assert any(c['m']=='bne_rp_arrows' for c in build()[0])  # actual lane tag join
    ch,spots,candidates,_ = build(observed={'parking:both':'no','cycleway:both':'track'})
    assert not spots and not candidates and not any(c['m']=='bne_rp_cycle' for c in ch)
    print('Road mesh, parking, arrows and exclusions passed',counts)


def checks():
    for cc,city,y,x,_ in rp.data()[0]:
        assert rp.region(geodesy.EnuFrame(y,x),box).cc==cc,city
    assert rp.region(JP,box) is None
    with patch.dict(os.environ,BNE_PS_FLATS='off'):
        assert rp.region(MOS,box) is None
    assert rp.region(MOS,(-3e6,-3e6,3e6,3e6)) is None
    plan = rp.Plan(MOS,'RU')
    rural = street._replace(cls='secondary',urban=False,kmh=80,width=8.)
    ex = roads.extras(rural,line,37.,country='RU',regional=True)
    sep = [seg for look,w,seg in ex if look.get('kind')=='centre']
    assert abs(roads._length(sep[0])-4.)<.001 and abs(sep[1][0,0]-sep[0][0,0]-16)<.001
    plan.tags['a'] = {'lane_markings':'no'}
    assert not any(look.get('kind') in ('centre','lane') for look,w,l in plan.lines(ex,'a',rural,line))
    for s in [rural,street._replace(width=6.),street._replace(kind='gravel'),street._replace(link=True)]:
        p = rp.Plan(MOS,'RU')
        p.edges('f',s,line,TAGGED)
        assert not p.bikes and not p.park
    assert rp.side_tags({'parking:lane:both':'parallel','parking:left':'no'},1)[1]
    assert rp.side_tags({'parking:lane:both':'parallel','parking:left':'no'},-1)[2]
    assert rp.arrow_kind('through;right')==rp.arrow_kind('right;through')==1
    assert rp.arrow_kind('through')=='through'
    for flag in (True,False):
        p = rp.Plan(MOS,'RU')
        p.edges('s',street,line,TAGGED,variable=flag)
        assert bool(p.bikes)!=flag
    for cc in rp.PROFILES:
        p = rp.Plan(MOS,cc)
        for i in range(300):
            p.edges(str(i),street,line,{})
        assert not p.bikes and not p.park


def bus_layer(fr,points,classes=None):
    points = np.asarray(points,float)
    lat,lon,_ = fr.enu_to_geodetic(*points.T,0.)
    off = np.arange(len(points)+1,dtype=np.int64)
    return mapgeom.Features('infrastructure',np.array([str(i) for i in off[:-1]]),
                            np.full(len(points),mapgeom.POINT,np.uint8),off,off,off,
                            np.column_stack([lon,lat]),attrs={'class':np.array(classes or ['bus_stop']*len(points))})


def audit():
    import stoppaint
    from types import SimpleNamespace as NS
    seen = set()
    for cc,city,y,x,_ in rp.data()[0]:
        if cc in seen:
            continue
        seen.add(cc)
        frame = geodesy.EnuFrame(y,x)
        plan = rp.Plan(frame,cc)
        tags = dict(TAGGED,**{'parking:left:fee':'no'})
        plan.edges('s',street,line,tags)
        assert ('s',1) in plan.park and ('s',-1) in plan.bikes
        look,width,_ = plan.lines([],'s',street,line)[0]
        assert bool(look['rp_cycle'])==(cc in ('RU','BY','UA','KZ'))
        assert width==(.20 if cc=='UA' else .13)
        cw = dict(a=line[0],b=line[1],w=3.)
        expected = {'RU':'yellow','BY':'yellow','UA':'red','KZ':'yellow'}.get(cc,'')
        for kind in ('','pair','red','yellow'):
            out = []
            with patch.object(rp,'crossing_record',return_value=kind):
                drawn = plan.crossing(out,cw,line[0])
            assert drawn==bool(expected and kind in ('pair',expected))
            if drawn:
                assert out[0]['m']=='bne_rp_'+expected
        raw,park,_,near = build(frame,{'turn:lanes:forward':'left;through'})
        assert any(c['m']=='bne_rp_arrows' for c in raw)
        assert all(c['m']!='bne_rp_cycle' for c in raw)
        # Mapped stop on right, duplicated point and an unmapped shelter on the other side.
        layer = bus_layer(frame,[(128,121.3),(129,121.3),(127,134.5)],['bus_stop','bus_stop','shelter'])
        def cell(*args,**kwargs):
            return NS(layers={'infrastructure':layer})
        spots = [[128,124,0,0],[128,132,0,180],[128,124,0,0,1]]
        stoppaint.tile(frame,(0,0,256,256),near,raw,spots,[],NS(cell=cell),[0])
        z = [c for c in raw if c['m']=='line_yellow']
        if cc in ('TJ','UZ','TM','MD'):
            assert not z and len(spots)==3
            continue
        assert len(z)==1 and len(z[0]['n'])==11,(cc,z)
        ys = np.array(z[0]['n'])[:,1]
        assert ys.min()>122.7 and ys.max()<125.2 and np.ptp(ys)>1.7
        assert len(spots)==2 and spots[0][1]==132
        assert 'line_yellow' in roadmesh.build(frame,raw,elev,(0.,0.,0.))[3]
    assert set(rp.PROFILES)==seen
    print('Regional country profiles, stops, arrows, symbols, parking and colours passed')


def exclusions():
    import stoppaint
    assert rp.arrow_kind('through;reverse') is None and rp.arrow_kind('merge_to_left') is None
    for tags in ({'parking:left:markings':'no'}, {'parking:both:fee':'yes'}, {'parking:left:orientation':'diagonal'},
                 {'parking:left:restriction':'loading_only'},{'parking:left:maxstay':'2 hours'}):
        p = rp.Plan(MOS,'RU')
        p.edges('s',street,line,{**TAGGED,**tags})
        assert not p.park,tags
    p = rp.Plan(geodesy.EnuFrame(40.18,44.514),'AM')
    p.edges('s',street,line,TAGGED)
    assert not p.park
    for fr in (MOS,JP):
        for obs in ({},TAGGED):
            raw,park,_,near = build(fr,obs)
            layer = bus_layer(fr,[(128,121.2)])
            if not obs:
                raw.append(dict(m='crossing_white',n=[[128,122,0],[128,134,0]],w=3.))
            stoppaint.place(fr,(0,0,256,256),near,raw,park,[],[layer])
            assert not any(c['m']=='line_yellow' for c in raw)
    raw,park,_,near = build(MOS,{})
    stoppaint.place(MOS,(0,0,256,256),near,raw,park,[],[bus_layer(MOS,[(10,121.2),(80,128),(198,155)])])
    assert not any(c['m']=='line_yellow' for c in raw)
    assert not stoppaint.road_at(np.array([80,6.5]),[('id',street._replace(urban=False),line,0.)])
    assert not stoppaint.road_at(np.array([80,6.5]),[('id',street._replace(oneway=True,dir=1),line,0.)])
    print('Crossings, cycle lanes, junctions, unmapped stops, reserved parking and outside scope passed')


def mapped():
    # Reversed source geometry must mirror the side without changing its travel direction.
    key = '103621298'
    points = rp.data()[1][key][1]
    frame = geodesy.EnuFrame(*points[0])
    path = np.column_stack(frame.geodetic_to_enu(*np.array(points).T,0.))
    f = feature(frame,path,record='w'+key)
    assert rp.observed(frame,f,0,path)['cycleway:right']=='lane'
    assert rp.observed(frame,f,0,path[::-1])['cycleway:left']=='lane'
    for y,x,colour in ((55.7412305,37.6509022,'yellow'),(50.4354992,30.5039188,'red')):
        # Real crossing location centred on a controlled synthetic road.
        fr = geodesy.EnuFrame(y-128/111200,x-128/(111200*np.cos(np.radians(y))))
        ch,park,ca,_ = build(fr,TAGGED)
        painted = [c for c in ch if c['m']=='bne_rp_'+colour]
        assert len(painted)==1,(colour,painted)
        assert all(abs(p[0]-128)>6 for p in park)
        assert all(not (c['n'][0][0]<128<c['n'][-1][0]) for c in ch if c['m']=='line_white')
        assert 'bne_rp_'+colour in roadmesh.build(fr,ch,elev,(0.,0.,0.))[3]
    y,x,_ = next(p for p in rp.data()[3] if p[2]=='no')
    plan = rp.Plan(geodesy.EnuFrame(y,x),'RU')
    chunks = []
    assert plan.crossing(chunks,{'w':3.},np.zeros(3)) and not chunks
    assert not plan.crossing(chunks,{'stop':True},np.zeros(3))
    print('Packed OSM road orientation and mapped two-colour crossings passed')


if __name__=='__main__':
    checks()
    integration()
    mapped()
    audit()
    exclusions()
    print('Regional paint tests passed')
