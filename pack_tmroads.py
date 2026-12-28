"""Offline Overpass extract .runtime/tmroads99.json. Requires Shapely 2 for rebuilding."""
from pathlib import Path
from shapely.geometry import Point,LineString
from shapely import STRtree
import gzip
QUERY='''[out:json][timeout:165][bbox:36.97,58.28,39.4,63.91];(way[highway=motorway];way[construction=motorway];way[highway=motorway_link];nwr[barrier=toll_booth];nwr[highway~"^(toll_gantry|motorway_junction|services|rest_area)$"];nwr[amenity=fuel];nwr[building=toll_booth];);out geom;'''
import json,numpy as np,collections,math
a=json.load(open('.runtime/tmroads99.json',encoding='utf8'))['elements']
def pts(e):
 if e['type']=='relation':e=max(e['members'],key=lambda m:len(m.get('geometry',[])))
 return np.array([[p['lat'],p['lon']] for p in e.get('geometry',[e])])
def mid(e):
 p=pts(e)
 return (p.min(0)+p.max(0))/2

TOLL_QUERY='''[out:json][timeout:90][bbox:36.97,58.28,39.4,63.91];node[barrier=toll_booth]->.t;way(bn.t)[highway];out geom;'''
extra=json.loads(Path('.runtime/tmtoll99.json').read_bytes())['elements']
scale=np.array([111100.,87600.])
roads=[e for e in a if e['tags'].get('highway') in ('motorway','motorway_link')]
roads.extend(e for e in extra if e['id'] not in {r['id'] for r in roads})
lines=[LineString(pts(e)*scale) for e in roads]
tree=STRtree(lines)
sites=[]
for e in a:
 t=e['tags'];h=t.get('highway')
 kind={'services':'service','rest_area':'rest','motorway_junction':'garden'}.get(h)
 if t.get('barrier')=='toll_booth':kind='toll'
 if t.get('amenity')=='fuel':kind='fuel'
 if not kind:continue
 p=mid(e);q=Point(p*scale)
 i=tree.nearest(q)
 way=lines[i]
 d=way.distance(q)
 if d>(50 if kind=='toll' else 305 if kind=='fuel' else 450):continue
 s=way.project(q)
 dy,dx=np.subtract(way.interpolate(min(s+8,way.length)).coords[0],way.interpolate(max(s-8,0)).coords[0])
 sites.append([kind,*np.round(p,7),e['id'],round(math.atan2(dy,dx),5)])
# OSM sometimes maps the same facility as a node, a site and an amenity.
rows=[]
for r in sorted(sites,key=lambda r:('toll','fuel','service','rest','garden').index(r[0])):
 kind,y,x,i,t=r
 if any(np.linalg.norm((np.array([a,b])-[y,x])*scale)<(8 if kind=='toll' else 240 if kind=='garden' else 89)
        for k,a,b,_,_ in rows if k==kind or {k,kind}<={'rest','fuel','service'}):continue
 rows.append(r)
main=[np.round(np.array(l.simplify(2).coords)/scale,7).tolist() for l,e in zip(lines,roads)
      if e['tags']['highway']=='motorway' and e['tags'].get('lanes')=='3' and e['tags'].get('oneway')=='yes']
data={'source':'© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright','sites':rows,'main':main}
print(len(main),collections.Counter(r[0] for r in rows))

if __name__=='__main__':Path('server/data/tmawtoban.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
