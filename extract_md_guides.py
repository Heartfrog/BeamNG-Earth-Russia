"""Build-only. Read Geofabrik's europe/moldova-latest.osm.pbf as .runtime/md106.osm.pbf with osmium 4."""
from pathlib import Path
import sys, json
from collections import defaultdict
sys.path.insert(0,'.runtime/osmlib')
import osmium
def extract():
    rows=defaultdict(list)
    for f in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.TagFilter(*[('highway',k+'_link') for k in ('motorway','trunk','primary','secondary','tertiary')],('place','city'),('place','town'),('place','village'),('highway','milestone'),('highway','motorway'),('highway','trunk'),('highway','primary'),('highway','secondary'),('highway','tertiary'),('route','road'),('aeroway','terminal'),('aeroway','aerodrome'),*[('historic',h) for h in 'monument archaeological_site castle fort ruins mausoleum'.split()],*[('tourism',h) for h in 'attraction museum gallery motel hotel'.split()],*[('amenity',h) for h in 'fuel hospital restaurant cafe'.split()],('craft','winery'),('industrial','winery'),('building','winery'),('amenity','winery'),('tourism','wine_cellar'),('railway','level_crossing'),('highway','stop'),('highway','give_way'),('highway','crossing'),('highway','traffic_signals'),('traffic_calming','hump'),('traffic_sign','city_limit'))):
        t=dict(f.tags);h=t.get('highway')
        if f.is_relation():
            if t.get('route')=='road' and t.get('ref'):rows['routes'].append(dict(tags=t,id=f.id,ways=[m.ref for m in f.members if m.type=='w']))
            continue
        isway=f.is_way()
        if isway:
            pts=[(n.lat,n.lon) for n in f.nodes if n.location.valid()]
            if not pts:continue
            y,x=[(min(v)+max(v))/2 for v in zip(*pts)]
        else:y,x=f.location.lat,f.location.lon
        r=dict(tags=t,id=f.id,lat=y,lon=x)
        if isway and (h or "").removesuffix("_link") in ('motorway','trunk','primary','secondary','tertiary') and len(pts)==len(f.nodes):
            rows['ways'].append(dict(r,nodes=[n.ref for n in f.nodes],geometry=[dict(lat=a,lon=b) for a,b in pts]))
        elif h in ('stop','give_way','crossing','traffic_signals') or 'traffic_calming' in t or 'railway' in t:rows['warning'].append(r)
        elif 'amenity' in t and t['amenity'] in ('fuel','hospital','restaurant','cafe') or t.get('tourism') in ('hotel','motel'):rows['notices'].append(r)
        else:rows['towns'].append(r)
    for f in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter('addr:housenumber')):
        if f.is_relation() or 'addr:street' not in f.tags:continue
        if f.is_node():y,x=f.location.lat,f.location.lon
        else:
            pts=[(n.lat,n.lon) for n in f.nodes if n.location.valid()]
            if not pts:continue
            y,x=[(min(v)+max(v))/2 for v in zip(*pts)]
        rows['addr'].append(dict(tags={k:v for k,v in f.tags if k.startswith('addr:')},lat=y,lon=x))
    for key,v in rows.items():
        print(key,len(v))
        Path('.runtime/mdraw'+key+'.json').write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':extract()
