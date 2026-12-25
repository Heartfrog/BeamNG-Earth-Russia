"""Southern Kyrgyzstan OSM index. Save these Overpass exports under .runtime.
oshsites.json
[out:json][timeout:82];(
nwr["amenity"="marketplace"](39.36,69.20,42.19,74.59);
nwr["shop"~"^(greengrocer|farm|fruit|vegetables|tea)$"](39.36,69.20,42.19,74.59);
nwr["amenity"~"^(restaurant|cafe)$"]["name"~"чайхан|чайкан|чойхон|teahouse|Чайхан|Чайкан|Чойхон",i](39.36,69.20,42.19,74.59);
nwr["building"="mosque"](39.36,69.20,42.19,74.59);
nwr["amenity"="place_of_worship"]["religion"="muslim"](39.36,69.20,42.19,74.59);
nwr["historic"](40.515,72.769,40.542,72.814);
way["building"]["tourism"](40.515,72.769,40.542,72.814);
);out center;
oshways.json
[out:json][timeout:75];(
way["amenity"="marketplace"](39.36,69.2,42.19,74.59);
way["building"="mosque"](39.36,69.2,42.19,74.59);
way["building"]["amenity"="place_of_worship"]["religion"="muslim"](39.36,69.2,42.19,74.59);
way["building"](40.522,72.782,40.536,72.803);
);out geom;
"""
import gzip,json,sys
from pathlib import Path
sys.path.insert(0,'.runtime/server')
import kyrgyzstan as kg

LANDMARKS={371527545:'babur',1176591998:'asaf',1155187911:'museum',173484468:'sulaiman'}
def pack():
    def rows(name):return json.loads(Path('.runtime/'+name+'.json').read_bytes())['elements']
    def local(p):return kg.zone(p['lat'],p['lon']) in ('South','Batken')
    def usable(w):
        t=w.get('tags',{})
        return t.get('access') not in ('no','private') and t.get('disused')!='yes' and w['id']!=303976423
    def market(t):
        return not any(q in t.get('name','').lower() for q in ('авто','скот','унаа','мал базар','запчаст','эски'))
    sites=[];markets=[];stops=[];heritage=[]
    for w in rows('oshways'):
        pts=w.get('geometry',[])
        if not usable(w) or len(pts)<4 or pts[0]!=pts[-1] or not all(map(local,pts)):continue
        t=w['tags']
        ring=[[p['lon'],p['lat']] for p in pts[:-1]]
        if t.get('amenity')=='marketplace' and market(t):markets.append([w['id'],ring])
        if w['id'] in LANDMARKS:heritage.append([w['id'],LANDMARKS[w['id']],ring])
    for w in rows('oshsites'):
        t=w['tags'];p=w.get('center',w)
        if not usable(w) or not local(p):continue
        key=w['type'][0]+str(w['id'])
        kind=LANDMARKS.get(w['id']) if w['type']=='way' else None
        if not kind:
            if t.get('building')=='mosque' or (t.get('amenity')=='place_of_worship' and t.get('religion')=='muslim'):
                if w['type']!='node' and not t.get('building'):continue
                kind='mosque'
            elif t.get('shop') in ('greengrocer','farm','fruit','vegetables'):kind='fruit'
            elif t.get('amenity') in ('restaurant','cafe'):kind='tea'
            elif t.get('amenity')=='marketplace' and market(t):kind='market'
            else:continue
        sites.append([p['lat'],p['lon'],kind,key])
        if kind in ('tea','fruit','market'):stops.append([p['lat'],p['lon'],kind,w['id']])
    d=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',
           sites=sorted(sites),markets=markets,stops=sorted(stops),heritage=heritage)
    from collections import Counter
    print(len(markets),'markets',Counter(p[2] for p in sites))
    assert len(heritage)==len(LANDMARKS)
    Path('server/data/kg_south.bin').write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':pack()
