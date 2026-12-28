"""Prepare rural placement data. Save these three Overpass JSON responses under .runtime/."""
from pathlib import Path
import gzip,math
QUERIES={'high98':'''[out:json][timeout:125][bbox:38.68,53.4,41.61,62.88];way[highway~"^(trunk|primary|motorway)$"];out geom;''','kar98':'''[out:json][timeout:165];area["ISO3166-1"="TM"][admin_level=2]->.tm;(nwr(area.tm)[amenity~"^(fuel|cafe|restaurant|bus_station)$"];nwr(area.tm)[highway~"^(services|rest_area|bus_stop)$"];nwr(area.tm)[amenity=parking][hgv];nwr(area.tm)[place~"^(hamlet|village|isolated_dwelling)$"];nwr(area.tm)[landuse~"^(depot|farmyard)$"];nwr(area.tm)[industrial~"maintenance|depot"];nwr(area.tm)[natural~"^(salt|salt_flat|desert|bare_rock)$"];);out center;''','lines98':'''[out:json][timeout:165];area["ISO3166-1"="TM"][admin_level=2]->.tm;(way(area.tm)[man_made=pipeline][location!=underground];way(area.tm)[power=line];way(area.tm)[natural=salt];way(area.tm)[wetland=saltmarsh];way(area.tm)[natural=water][intermittent=yes];way(area.tm)[natural=cliff];);out geom;''','darvaza98':'''[out:json][timeout:90][bbox:40.23,58.416,40.28,58.473];(nwr[natural];nwr[geological];nwr[tourism];way[highway];nwr[building];nwr[amenity];nwr[barrier];nwr[name];);out geom;'''}
import json,collections,numpy as np
def read(f):return json.load(open('.runtime/'+f+'98.json',encoding='utf8'))['elements']
def points(e):return np.array([[p['lat'],p['lon']] for p in e['geometry']])
def inside(y,x):return 38.5<y<41.8 and 54<x<63.3

sites=[]
def add(k,p,i,t=0,w=0):
 sites.append([k,*np.round(p,7),i,round(float(t),4),round(float(w),2)])
for e in read('kar'):
 t=e['tags'];p=e.get('center',e)
 y,x=p['lat'],p['lon']
 if not (37.3<y<42.16 and 52.34<x<65.9):continue
 k={'hamlet':'herd','isolated_dwelling':'herd','village':'village'}.get(t.get('place'))
 if t.get('amenity') in ('fuel','cafe','restaurant'):k='fuel' if t['amenity']=='fuel' else 'cafe'
 if t.get('landuse')=='farmyard':k='farm'
 if t.get('landuse')=='depot' and not t.get('bus'):k='depot'
 if t.get('highway') in ('services','rest_area') or t.get('hgv') in ('yes','designated'):k='truck'
 if t.get('highway')=='bus_stop':k='stop'
 if k:add(k,[y,x],e['id'])
def runs(e,kind,step):
 p=points(e)
 for a,b in zip(p,p[1:]):
  y,x=(b-a)*[111100,111320*math.cos(math.radians(a[0]))]
  L=math.hypot(x,y)
  if L<2:continue
  n=math.ceil(L/step)
  for j in range(n):
   add(kind,a+(b-a)*(j+.5)/n,e['id'],math.atan2(y,x),L/n)
for e in read('lines'):
 t=e['tags']
 if t.get('man_made')=='pipeline' and t.get('location') in ('overground','surface'):runs(e,'pipe',16)
 if t.get('natural') in ('water','salt') and e['nodes'][0]==e['nodes'][-1]:
  p=points(e)
  mid=(p.min(0)+p.max(0))*.5
  if not (37.7<mid[0]<42 and 53.4<mid[1]<64):continue
  # Reject tiny ponds and long river channels.
  a,b=np.ptp(p,axis=0)*[111100,85200]
  if min(a,b)>125 and max(a,b)<10*min(a,b):
   add('pan',mid,e['id'],min(650,a*.29),min(650,b*.29))
 if t.get('natural')=='cliff':
  p=points(e)
  if 38.6<p[0,0]<41.6 and 53.3<p[0,1]<61.8 and e['id']%5==0 and e['id']!=205620275:runs(e,'ledge',16)
for e in read('darvaza'):
 if e['id'] in (5997735386,11764344343,1450286003,1450286008):
  c=points(e).mean(0) if 'geometry' in e else [e['lat'],e['lon']]
  add('camp',c,e['id'])
 if e.get('tags',{}).get('highway') in ('track','unclassified','service'):
  p=points(e)
  if np.min(np.linalg.norm((p-[40.252536,58.439604])*[111100,85100],axis=1))<940:runs(e,'track',9)
# Merge ways before sampling. Many ways are short segments of one long road.
from shapely.geometry import LineString,MultiLineString
from shapely.ops import linemerge
ff=[85100,111100]
high=linemerge(MultiLineString([LineString(points(e)[:,::-1]*ff) for e in read('high')
    if e['tags'].get('bridge','no')=='no' and e['tags'].get('tunnel','no')=='no']))
centres=[]
for line in sorted(high.geoms,key=lambda l:-l.length):
 for s in np.arange(850,line.length-200,3400):
  p=np.array(line.interpolate(s).coords[0])
  if any(np.linalg.norm(q-p)<2300 for q in centres):continue
  centres.append(p)
  k=round(p[0]*11+p[1]*29)
  kind=('marker','wind','marker','barrier','marker','wind','marker','camel','marker','stock','marker','wind','depot')[k%13]
  for t in (range(-4,5) if kind=='marker' else range(-3,4) if kind in ('wind','stock','barrier') else [0]):
   pt=np.array(line.interpolate(s+t*(55 if kind=='marker' else 5 if kind=='barrier' else 9)).coords[0])
   add(kind,(pt/ff)[::-1],k)
print(collections.Counter(e[0] for e in sites))
Path('server/data/karakum.bin').write_bytes(gzip.compress(json.dumps({'source':'© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright','sites':sites},separators=(',',':')).encode(),mtime=0))
