"""Arkadag building and street checks. Optional replay from OSM with python check_arkadag.py --replay."""
from check_uzbekistan import b,geodesy,flat,verify,np,mapgeom,patch,Path,json
from check_geroads import sp,box,line,zero
from types import SimpleNamespace
from collections import Counter
import arkadag as ar,regionalpavement as pv,shelters,roads,sidewalks,nightwindows,furniture
QUERY="""[out:json][timeout:125];(way(38.024,58.025,38.092,58.105)[building];way(38.024,58.025,38.092,58.105)[highway];nwr(38.024,58.025,38.092,58.105)[highway=bus_stop];nwr(38.024,58.025,38.092,58.105)[public_transport=platform];nwr(38.024,58.025,38.092,58.105)[amenity=shelter];);out geom;"""
CENTRE=(38.060,58.06)
R=np.array([[0.,0.],[72.,0.],[72.,15.],[0.,15.]])
L=np.array([[0.,0.],[47.,0.],[47.,15.],[15.,15.],[15.,47.],[0.,47.]])

def building(y=38.06,x=58.06,cls='apartments',ring=R,seed='demo',**kw):
    return b.plan(ring.copy(),{'class':cls,'seed_id':seed,**kw},lat=y,lon=x)

def architecture():
    group=building().ark_group
    assert group and building().floors==7
    assert building(38.0601,58.0603,seed='next').ark_group==group
    assert building(38.06,58.06,ring=R+[300,0],seed='other').ark_group==group
    assert building(38.06,58.06,num_floors=5).floors==5
    assert abs(building(height=17.).height-17)<.01
    assert not building(37.92,58.37).ark_group
    assert not building(38.08,58.024).ark_group
    assert not building(roof_shape='gabled').ark_group
    assert not building(cls='factory').ark_group
    assert building(*ar.CIVIC[0],cls='yes').ark_group[0]=='civic'
    assert not building(*ar.CIVIC[0],cls='yes',subtype='religious').ark_group
    assert not building(cls='mosque').ark_group
    with patch.object(b.ps5,'MODE','off'):assert not building().ark_group
    palettes=set()
    for y,x in (CENTRE,(38.054,58.0644),(38.0676,58.08166),(38.058,58.0725)):
        s=building(y,x)
        palettes.add(ar.art.palette(s.ark_group))
    assert len(palettes)>=3
    for s in (building(),building(ring=L),building(cls='house',ring=R*[.3,1]),building(cls='office'),
              building(cls='government'),building(cls='hotel',num_floors=10)):
        items=[(s,0.,0.)]
        assert ar.active(s,0.,0.),s.cls
        assert not ar.active(s,0.,5.)
        verify(b.collision_mesh(items),True)
        near=b.build(items)
        for m in (near,b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))):
            verify(m)
            assert ar.art.MAT in {m[4][i] for i in m[3]}
            assert abs(near[0][:,2].max()-m[0][:,2].max())<.03
            assert len(m[0])<56000 and m[1].min()>=0 and m[1].max()<=1
        lit=nightwindows.select(near)
        assert ar.art.MAT+'_lit' in {lit[4][i] for i in lit[3]}
    print('Neighbourhoods, mapped heights, L-shaped slabs, LODs, night lights, collisions and exclusions passed')

def roads_test():
    frame=geodesy.EnuFrame(*CENTRE)
    urban=sp._replace(urban=True,cls='tertiary',parking=False)
    tile=pv.Tile(frame,None,{},'full',box)
    assert tile.material('main',urban,line)=='new'
    import roaddetail
    initial=[dict(m='bne_spot_manhole')]
    roaddetail.add(tile,None,initial,None,[],[],[],box)
    assert initial==[dict(m='bne_spot_manhole')]
    tr=roads._TileRoads([('main',urban,line,0.)])
    tile.connect([('main',urban,line,0.)],{}, {},set())
    assert tile.paved('main',urban,line,None,box,tr,{})=='new'
    assert tile.chunks and 'main' in tile.skip_wear and not tile.detail
    assert not pv.Tile(frame,None,{},'off',box).material('main',urban,line)
    assert not pv.Tile(geodesy.EnuFrame(37.91,58.37),None,{},'full',box).material('main',urban,line)
    for field in ('gravel','concrete','dirt'):
        assert not ar.surface(frame,line,urban,field,'')
    assert not ar.surface(frame,line,urban,'asphalt','bad')
    f=SimpleNamespace(lonlat=np.array([[58.06,38.06],[58.061,38.06]]),coord_off=[0,2],ring_off=[0,1],part_off=[0,1])
    cols=dict(has_w=[False],osm_w=[np.nan],osm_lanes=[np.nan])
    with patch.object(roads,'lane_tags',return_value={}):
        assert ar.widths(f,[urban],cols)[0].width==10
        for kw in (dict(osm_w=[8]),dict(osm_lanes=[2]),dict(has_w=[True])):
            assert ar.widths(f,[urban],dict(cols,**kw))[0]==urban
    walk=dict(pts=line-[0,4.2,0],fid='a',side=-1,w=2.5,drives=[(50,61)])
    explicit=dict(walk,surface='gravel')
    with patch.object(sidewalks,'V2',True):
        ar.walks(frame,[walk,explicit])
        assert walk['town_mat']==sidewalks.TOWN_PAVERS and 'town_mat' not in explicit
    ways=[('a',urban._replace(oneway=True,dir=1),line,0.),('b',urban._replace(oneway=True,dir=-1),line+[0,24,0],0.)]
    native=shelters.SHELTERS['other']
    props=[[native.group,100.,-6.,native.lift,90.,1.,3.,0],[furniture.G_STREET_TREE,7.,-9.,0.,0.,1.,9.,.7]]
    rest=([],[],[],[],[],[],None,zero,[],None)
    jobs,trees,seats=ar.plan(frame,box,ways,[walk],props,*rest)
    assert len(seats)==1 and seats[0][1].kind=='shelter'
    assert len(trees)>8 and all(4<=t[6]<=5 and not 50<t[1]<61 for t in trees)
    assert props[1][6]<5
    assert {'median','lamp'}<={j.kind for j in jobs}
    for y,x,w in ar.CIRCLES:
        f=geodesy.EnuFrame(y,x)
        t=np.linspace(0,np.pi*2,50)
        loop=np.column_stack((35*np.cos(t),35*np.sin(t),0*t))
        rings,_,_=ar.plan(f,box,[('ring',urban._replace(width=13.),loop,0.)],[],[],*rest)
        assert any(j.kind=='circle' for j in rings)
        assert not any(j.kind=='circle' for j in ar.plan(f,box,ways,[],[],*rest)[0])
        jobs+=rings
    jobs.append(seats[0][1])
    for lite in (True,False):verify(ar.art.mesh(b,jobs,np.zeros(2),lite=lite))
    with patch('geroads.attach',side_effect=lambda old,*args:old):
        ar.apply(None,frame,box,ways,[walk],props,*rest)
        assert props[0][0]==native.group
    result,_=ar.apply(None,frame,box,ways,[walk],props,*rest)
    assert result and len(props)==1
    print('Street profile passed',len(trees),'saplings',len(jobs),'modules')

def replay():
    rows=[e for e in json.loads(Path('.runtime/ark95.json').read_bytes())['elements']
          if e.get('tags',{}).get('building') in ('house','apartments')]
    points=[[(p['lon'],p['lat']) for p in e['geometry']] for e in rows]
    lev=[int(e['tags']['building:levels']) if e['tags'].get('building:levels','').isdigit() else None for e in rows]
    types=[e['tags']['building'] for e in rows]
    off=np.arange(len(rows)+1,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array([str(e['id']) for e in rows]),np.full(len(rows),mapgeom.POLYGON,np.uint8),
          off,off,np.cumsum([0]+list(map(len,points))),np.vstack(points),
          attrs={'class':np.array(types),'num_floors':np.array(lev,dtype=object)})
    frame=geodesy.EnuFrame(*CENTRE)
    layer.localize(frame)
    items=b.tile_buildings(frame,-3500,-3500,3500,3500,[layer],flat)
    profiles=Counter()
    for s,l,h in items:
        if ar.active(s,l,h):
            profiles[s.ark_group]+=1
            m=b.build([(s,l,h)])
            assert np.isfinite(m[0]).all() and ar.art.MAT in {m[4][i] for i in m[3]}
    print('OSM',len(rows),'input',len(items),'planned',sum(profiles.values()),'matched in',len(profiles),'groups',profiles)
    assert sum(profiles.values())>.85*len(rows)
    count=0
    for e in json.loads(Path('.runtime/ark95.json').read_bytes())['elements']:
        if e.get('tags',{}).get('amenity') not in ('library','townhall','theatre','courthouse','bank'):continue
        if e['type']!='way':continue
        xy=np.array([(p['lat'],p['lon']) for p in e['geometry'][:-1]])
        if not len(xy):continue
        y,x=xy.mean(0)
        ring=np.column_stack(frame.geodetic_to_enu(*xy.T,0.)[:2])
        # Match the winding normalization performed by tile_buildings before plan.
        s=building(y,x,cls='yes',ring=ring if b._area2(ring)>0 else ring[::-1])
        if s.ark_group and s.ark_group[0]=='civic':
            verify(b.build([(s,0.,0.)]))
            count+=1
    print(count,'mapped civic outlines recognized')
    assert count>=6

if __name__=='__main__':
    import sys
    architecture()
    roads_test()
    if '--replay' in sys.argv:replay()
