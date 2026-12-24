"""Offline fixture builder. Use Overpass JSON out geom after the area declaration.
area["ISO3166-1"="AZ"][admin_level=2]->.az;
azwalk: (way(area.az)["highway"~"^(footway|pedestrian|steps|path)$"]["bridge"="yes"];way(area.az)["highway"~"^(footway|pedestrian|steps|path)$"]["tunnel"="yes"];);
aztracks: way(area.az)["highway"="track"]["tracktype"~"^grade[1-4]$"];
"""
import json,gzip,math,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,'.runtime/server')
import russian
cells=defaultdict(list)
counts=Counter()
def span(a,b):return math.hypot((a[0]-b[0])*111100,(a[1]-b[1])*85000)
def save(kind,a,b):
    if span(a,b)<2 or any(russian.borders().at(*p)!='AZ' for p in (a,b)):return
    cells[f'{int(a[0]*100)}:{int(a[1]*100)}'].append([kind,*a,*b])
    counts[kind]+=1
for file in ('azwalk','aztracks'):
    ways=json.loads(Path('.runtime/'+file+'.json').read_bytes())['elements']
    ends=Counter(n for w in ways if w['tags'].get('tunnel')=='yes' for n in [w['nodes'][0],w['nodes'][-1]])
    for w in ways:
        t=w['tags']
        if t.get('access') in ('private','no') or t.get('indoor')=='yes':continue
        pts=[(p['lat'],p['lon']) for p in w['geometry']]
        length=sum(span(a,b) for a,b in zip(pts,pts[1:]))
        if t.get('bridge')=='yes':
            if 12<length<85 and span(pts[0],pts[-1])>.975*length:save('bridge',pts[0],pts[-1])
        elif t.get('tunnel')=='yes' and length>8:
            for i,j in [(0,1),(-1,-2)]:
                if ends[w['nodes'][i]]==1:save('entry',pts[i],pts[j])
        elif file=='aztracks' and length>22 and not t.get('bridge') and not t.get('tunnel'):
            for line in (pts,pts[::-1]):
                a=line[0]
                for b in line[1:]:
                    d=span(a,b)
                    if d>=16:
                        save('farm',a,[round(x+(y-x)*16/d,7) for x,y in zip(a,b)])
                        break
print(counts)
data=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',cells=cells)
Path('server/data/az_infra.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
