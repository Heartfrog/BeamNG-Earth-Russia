"""Offline import of OSM facilities, railway sidings and mapped generating sites."""
import sys,json
from pathlib import Path
sys.path.insert(0,'.runtime/osmlib')
import osmium
def extract():
    rows=[]
    fields='industrial landuse man_made power building waterway railway craft abandoned:building disused:building abandoned:landuse disused:landuse harbour port'.split()
    for f in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter(*fields)):
        if f.is_relation():continue
        t=dict(f.tags)
        if not (t.get('landuse') in ('industrial','railway','quarry','farmyard','port','brownfield','depot','harbour')
            or t.get('man_made') in ('silo','works','storage_tank','crane','chimney','watermill','goods_conveyor')
            or t.get('power') in ('substation','generator','plant')
            or t.get('building') in ('industrial','warehouse','farm_auxiliary','barn','silo','storage_tank','factory','cowshed','winery','ruins','abandoned','manufacture')
            or t.get('railway') in ('freight_terminal','yard','goods','loading_ramp','station')
            or (t.get('railway')=='rail' and t.get('service') in ('yard','spur','siding'))
            or t.get('waterway') in ('dam','weir') or t.get('craft') in ('winery','agricultural_engines')
            or any(k in t for k in ('abandoned:building','disused:building','industrial','abandoned:landuse','disused:landuse','harbour','port'))):continue
        if f.is_node():pts=[(f.lon,f.lat)]
        else:pts=[(n.lon,n.lat) for n in f.nodes if n.location.valid()]
        if pts:rows.append([f.id,t,pts])
    # Power stations and the port also use multipolygon relations. Keep inner rings as exclusions.
    stream=osmium.FileProcessor('.runtime/md106.osm.pbf').with_areas().with_filter(osmium.filter.EntityFilter(osmium.osm.AREA)).with_filter(osmium.filter.KeyFilter(*fields))
    for f in stream:
        if f.from_way():continue
        t=dict(f.tags)
        if not (t.get('landuse') in ('industrial','quarry','farmyard','railway','harbour','port')
                or t.get('power') in ('plant','substation') or 'industrial' in t or 'harbour' in t):continue
        for outer in f.outer_rings():
            pts=[(n.lon,n.lat) for n in outer]
            holes=[[(n.lon,n.lat) for n in inner] for inner in f.inner_rings(outer)]
            rows.append([-f.orig_id(),dict(t,_holes=holes),pts])
    Path('.runtime/md_industrial.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(len(rows))
if __name__=='__main__':extract()
