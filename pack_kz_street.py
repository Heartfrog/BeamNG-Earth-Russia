"""Pack OpenStreetMap POIs for offline scenery. © OpenStreetMap contributors, ODbL 1.0
https://www.openstreetmap.org/copyright
Overpass query:
[out:json][timeout:110];area["ISO3166-1"="KZ"][admin_level=2]->.kz;
(nwr(area.kz)[amenity=marketplace];
nwr(area.kz)[shop~"^(kiosk|greengrocer|convenience|farm)$"];
nwr(area.kz)[amenity~"^(cafe|restaurant|fast_food)$"][name~"Шашлык|шашлык|Чайхана|Шайхана|шайхана|чайхана|Кәуап|кәуап"];
nwr(area.kz)[amenity~"^(restaurant|cafe|fast_food)$"][cuisine~"kebab|barbecue|tea_house|shashlik"];
nwr(area.kz)[advertising=billboard];
node(area.kz)[highway=bus_stop];
nwr(area.kz)[leisure=playground];
);
out center;
"""
from pathlib import Path
from collections import Counter
import gzip,json,sys,zlib

def kind(t):
    if t.get('highway')=='bus_stop':return '' if t.get('shelter')=='no' else 'stop'
    if t.get('leisure')=='playground':return 'play'
    if t.get('amenity')=='marketplace':return 'market'
    if t.get('advertising')=='billboard':return 'ad'
    if t.get('shop') in ('farm','greengrocer'):return 'fruit'
    if t.get('shop') in ('kiosk','convenience'):return 'store' if t['shop']=='convenience' else 'kiosk'
    s=(t.get('name','')+' '+t.get('cuisine','')).lower()
    return 'tea' if any(w in s for w in ('чайхана','шайхана','tea_house')) else 'grill'

def pack(path):
    data=json.loads(Path(path).read_bytes())
    assert 'remark' not in data
    cells={};counts=Counter()
    for e in data['elements']:
        p=e.get('center',e)
        k=kind(e['tags'])
        if not k or 'lat' not in p:continue
        y,x=round(p['lat'],6),round(p['lon'],6)
        seed=zlib.crc32((e['type']+str(e['id'])).encode())
        cells.setdefault(f'{int(y*100)}:{int(x*100)}',[]).append([k,y,x,seed])
        counts[k]+=1
    payload=dict(source='© OpenStreetMap contributors, ODbL 1.0',date=data['osm3s']['timestamp_osm_base'],cells=cells)
    Path('server/data/kz_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    print(counts)

if __name__=='__main__':pack(sys.argv[1])
