"""Offline OSM import. Overpass out geom on ways:
kzgreen.json (43.02,76.45,43.47,77.47) landuse=orchard
kzsouth.json (40.65,64,45.58,79.8) and kzgreen.json (Almaty and Shymkent)
amenity=marketplace or highway=footway|steps|path|pedestrian with tunnel=yes.
"""
import gzip,json,math,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,'.runtime/server')
import kazakhstan as kz

ways={w['id']:w for name in ('kzgreen','kzsouth')
      for w in json.loads(Path('.runtime/'+name+'.json').read_bytes())['elements']}
ends=Counter(n for w in ways.values() if w['tags'].get('tunnel')=='yes'
             for n in (w['nodes'][0],w['nodes'][-1]))
markets=[];orchards=[];entries=[]
for fid,w in sorted(ways.items()):
    t=w['tags']
    if t.get('access') in ('private','no') or t.get('indoor')=='yes':continue
    pts=[(p['lon'],p['lat']) for p in w['geometry']]
    if not all(kz.zone(y,x) in ('South','Almaty') for x,y in pts):continue
    if t.get('tunnel')=='yes':
        for points,node in ((pts,w['nodes'][0]),(pts[::-1],w['nodes'][-1])):
            if ends[node]!=1:continue
            x,y=points[0]
            for X,Y in points[1:]:
                if math.hypot((X-x)*81000,(Y-y)*111000)>2:
                    entries.append([y,x,Y,X])
                    break
    elif len(pts)>=4 and pts[0]==pts[-1]:
        if t.get('amenity')=='marketplace':markets.append(pts)
        elif t.get('landuse')=='orchard' and t.get('trees') in (None,'apple_trees'):
            orchards.append([fid,'az_apple',pts])
data=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',
          markets=markets,orchards=orchards,entries=entries)
print(len(markets),len(orchards),len(entries))
Path('server/data/kz_south.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
