"""Build after prepare and v87 Overpass extracts. Save QUERY to .runtime/uzhigh.json."""
from collections import defaultdict,Counter
from pathlib import Path
import gzip,json,sys
from shapely.geometry import LineString,Point
from shapely.ops import substring
from shapely.strtree import STRtree
sys.path[:0]=['server','.runtime/server']
import uzrefs,uzbekistan
QUERY='''[out:json][timeout:130];area["ISO3166-1"="UZ"][admin_level=2]->.uz;
(node(40.94,70.2,41.25,70.85)[mountain_pass];node(40.94,70.2,41.25,70.85)[ele][highway];way(40.94,70.2,41.25,70.85)[highway][covered];way(40.94,70.2,41.25,70.85)[highway][tunnel];way(40.94,70.2,41.25,70.85)[man_made~"avalanche|snow_shed"];);out geom;
(nwr(area.uz)[highway~"^(services|rest_area|passing_place)$"];nwr(area.uz)[amenity=parking][hgv];nwr(area.uz)[amenity=parking][name~"truck|yuk|фур|груз",i];nwr(40.98,70.25,41.17,70.81)[amenity=parking];);out center;'''
def read(k):
    raw=json.loads(Path('.runtime/uz'+k+'.json').read_bytes())
    if raw.get('remark'):raise ValueError(raw['remark'])
    return raw['elements']
def xy(p):return (p['lon']*83900,p['lat']*111100)
def ll(p):return [round(p[1]/111100,7),round(p[0]/83900,7)]
def build():
    maps={};cells=defaultdict(list);segments=defaultdict(list)
    roads=[];refs=[];galleries=[];tunnels=[];passpoints=[]
    for r in read('ways'):
        t=r['tags'];codes=uzrefs.routes(t['ref'])
        if not codes:continue
        ref=codes[0];surf=t.get('surface','');smooth=t.get('smoothness','')
        maps[str(r['id'])]=[ref,surf,smooth]
        if ref not in ('A380','A373'):continue
        path=LineString([xy(p) for p in r['geometry']])
        if ref=='A373' and t.get('tunnel')=='yes':
            tunnels.append([ll(path.coords[0]),ll(path.coords[-1])])
            # Sign the incoming road before the main bore, never the saddle over the tunnel.
            if path.length>900:passpoints.append(path.coords[0])
            continue
        # Illustrative 45 m avalanche roofs where the opposing lanes separate.
        if r['id'] in (244251953,244248110):
            a=path.length-84 if r['id']==244251953 else 39
            galleries.append([ll(p) for p in substring(path,a,a+45).coords])
        roads.append(path);refs.append(ref)
        # Near-road fallback for Overture segments without a usable OSM record ID.
        p=list(path.simplify(1.5).coords)
        for a,b in zip(p,p[1:]):
            y,x=ll(a);Y,X=ll(b)
            for i in range(int((min(y,Y)-.0003)*100),int((max(y,Y)+.0003)*100)+1):
                for j in range(int((min(x,X)-.0004)*100),int((max(x,X)+.0004)*100)+1):
                    segments[f'{i}:{j}'].append([y,x,Y,X,str(r['id'])])
    tree=STRtree(roads)
    def add(k,p,seed):
        y,x=ll(p)
        cells[f'{int(y*100)}:{int(x*100)}'].append([k,y,x,seed])
    for point in passpoints:add('pass',point,0)
    accepted=[]
    for r in read('high')+read('notices'):
        t=r['tags'];p=r.get('center',r)
        if t.get('highway') in ('services','rest_area','passing_place') or (t.get('amenity')=='parking' and t.get('hgv')!='no'):k='bay'
        elif t.get('amenity')=='fuel':k='fuel'
        elif t.get('amenity') in ('cafe','restaurant'):k='cafe'
        else:continue
        if t.get('access') in ('private','no') or not uzbekistan.zone(p['lat'],p['lon']):continue
        q=Point(xy(p));i=tree.nearest(q)
        if refs[i]=='A373':
            if not 70.25<p['lon']<70.84 or k!='bay':continue
        elif p['lon']>64.6 or p['lat']<39.73:continue
        path=roads[i];dist=path.distance(q)
        if dist>(115 if k=='bay' else 85):continue
        if any(a==k and q.distance(b)<(1100 if k=='bay' else 3500) for a,b in accepted):continue
        accepted.append((k,q));add(k,q.coords[0],r['id'])
    data=dict(ways=maps,segments=segments,cells=cells,galleries=galleries,tunnels=tunnels,
              source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright')
    Path('server/data/uz_highways.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    print(len(maps),len(segments),len(galleries),Counter(p[0] for rows in cells.values() for p in rows))
    print(passpoints)
if __name__=='__main__':build()
