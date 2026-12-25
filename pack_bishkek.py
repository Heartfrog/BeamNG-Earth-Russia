"""Build the offline Chüy index from Overpass 'out geom' exports.
Save the two queries below as .runtime/bishkek.json and .runtime/kgpins.json.
[out:json][timeout:65];(
way["highway"~"^(footway|steps|path|pedestrian)$"]["tunnel"="yes"](42.52,73.35,43.19,76.01);
way["place"="square"](42.52,73.35,43.19,76.01);
way["amenity"="marketplace"](42.52,73.35,43.19,76.01);
way["highway"="pedestrian"]["area"="yes"](42.73,74.4,43.02,74.8);
way["building"]["government"](42.77,74.43,42.97,74.76);
way["building"]["office"="government"](42.77,74.43,42.97,74.76);
);out geom;
[out:json][timeout:55];(
way["highway"~"^(footway|steps|path|pedestrian)$"]["tunnel"="yes"](42.52,73.35,43.19,76.01);
)->.under;
node(w.under)->.ends;
(way(bn.ends)["highway"="steps"];
node["shop"="kiosk"](42.52,73.35,43.19,76.01);
way["building"](42.931,74.609,42.943,74.623);
way["building"](42.873,74.599,42.881,74.607);
);out geom;
"""
from pathlib import Path
import gzip,json,math,sys
from collections import Counter,defaultdict
sys.path.insert(0,'.runtime/server')
import kyrgyzstan as kg

def pack():
    def load(name):
        return json.loads(Path('.runtime/'+name+'.json').read_bytes())['elements']
    def allowed(p):
        return kg.zone(p['lat'],p['lon']) in ('Bishkek','Chuy')
    def xy(p):return [p['lon'],p['lat']]
    data=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',
              squares=[],markets=[],civic=[],entries=[],kiosks=[])
    stairs=defaultdict(list)
    for w in load('kgpins'):
        if w['tags'].get('access') in ('private','no'):continue
        if w['type']=='node' and w['tags'].get('shop')=='kiosk' and allowed(w):
            data['kiosks'].append([w['id'],*xy(w)])
        if w['tags'].get('highway')=='steps' and w['tags'].get('tunnel')!='yes':
            for j in (0,-1):stairs[w['nodes'][j]].append(w['geometry'][::-1] if j==0 else w['geometry'])
    ways=[w for w in load('bishkek') if w['tags'].get('access') not in ('private','no')
          and w['tags'].get('indoor')!='yes' and all(map(allowed,w['geometry']))]
    ends=Counter(n for w in ways if w['tags'].get('tunnel')=='yes' for n in w['nodes'][::len(w['nodes'])-1])
    for w in ways:
        t=w['tags'];fid=w['id'];pts=w['geometry']
        if t.get('tunnel')=='yes':
            for i in (0,-1):
                node=w['nodes'][i]
                if ends[node]!=1:continue
                for line in stairs[node] or [pts if i==0 else pts[::-1]]:
                    x,y=xy(line[0])
                    for p in line[1:]:
                        X,Y=xy(p)
                        if math.hypot((X-x)*81000,(Y-y)*111000)>1.8 and allowed(line[0]) and allowed(p):
                            data['entries'].append([fid,x,y,X,Y,bool(stairs[node])])
                            break
        elif len(pts)>=4 and pts[0]==pts[-1]:
            if fid in (22774750,181568920,235395238,635289954):key='squares'
            elif t.get('amenity')=='marketplace' and not any(v in t.get('name','').lower()
                    for v in ('унаа','моторс','авто','скотн')):key='markets'
            elif t.get('building') in ('yes','civic','office','government','public','administrative') and (
                    t.get('office')=='government' or 'government' in t):key='civic'
            else:continue
            data[key].append([fid,list(map(xy,pts[:-1]))])
    print({k:len(v) for k,v in data.items() if k!='source'})
    out=Path('server/data/kg_bishkek.bin')
    out.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':pack()
