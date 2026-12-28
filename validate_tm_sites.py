"""Replay the 13 station yards against a local Geofabrik Turkmenistan PBF (optional pyosmium)."""
import sys
from validate_tj_sites import reproduce,rb,np,json,Path


def features(path,rows):
    sys.path.insert(0,'.runtime/osmlib')
    import osmium
    pins={r[4]:tuple(r[:2]) for r in rows}
    found=set()
    cells={(int(a*100)+i,int(b*100)+j) for a,b,*_ in rows
           for i in (-1,0,1) for j in (-1,0,1)}
    ways=[]
    for f in osmium.FileProcessor(str(path)).with_locations().with_filter(
            osmium.filter.KeyFilter('highway','building','barrier')):
        if f.is_node() and f.id in pins:
            assert (f.lat,f.lon)==pins[f.id] and f.tags.get('barrier')=='border_control'
            assert f.tags.get('access')!='no'
            found.add(f.id)
        if not f.is_way():continue
        if 'building' not in f.tags and f.tags.get('highway') not in (
                'motorway','primary','secondary','tertiary','unclassified','trunk',
                'residential','service','trunk_link','primary_link','motorway_link'):continue
        if not any(n.location.valid() and (int(n.lat*100),int(n.lon*100)) in cells for n in f.nodes):continue
        geom=[dict(lat=n.lat,lon=n.lon) for n in f.nodes if n.location.valid()]
        if len(geom)>=2:ways.append(dict(id=f.id,type='way',tags=dict(f.tags),geometry=geom))
    assert found==set(pins),set(pins)-found
    return ways


if __name__=='__main__':
    rows=json.loads(Path('server/data/tm_crossings.json').read_bytes())
    ways=features(sys.argv[1] if len(sys.argv)>1 else '.runtime/tm100.osm.pbf',rows)
    passed=0
    for y,x,cc,name,key in rows:
        jobs=[j for j in reproduce(y,x,ways) if j[2].startswith('TM-')]
        print(name,cc,len(jobs),[round(np.linalg.norm(j[0]-200)) for j in jobs])
        assert all(j[2]=='TM-'+cc for j in jobs)
        if len(jobs)==2:assert jobs[0][1]@jobs[1][1]<-.83 and all(not j[-1] for j in jobs)
        assert len(jobs)==2 or (len(jobs)==1 and jobs[0][-1]),name
        passed+=bool(jobs)
    print('Sites with clearance using approximate widths and flat terrain',passed)
    assert passed==len(rows)
