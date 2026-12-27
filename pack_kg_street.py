"""Offline Kyrgyz street furniture index. Save QUERY from Overpass as .runtime/kgstreet.json.
© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright
"""
from pathlib import Path
from collections import Counter
import json,gzip,zlib

QUERY='[out:json][timeout:150];area["ISO3166-1"="KG"][admin_level=2]->.kg;(node(area.kg)[highway=bus_stop];nwr(area.kg)[public_transport=platform][bus=yes];nwr(area.kg)[amenity=shelter][shelter_type=public_transport];nwr(area.kg)[advertising=billboard];nwr(area.kg)[shop~"^(greengrocer|farm|kiosk|convenience|fruit|vegetables|newsagent)$"];nwr(area.kg)[amenity=fuel];nwr(area.kg)[amenity~"^(cafe|restaurant|fast_food|tea_house)$"][name~"чайкана|чайхана|чойхона|чай хана|чай кана|chaykhana|chaikhana|teahouse|чайхане",i];nwr(area.kg)[amenity~"^(restaurant|cafe|fast_food|tea_house)$"][cuisine~"tea_house|teahouse|tea_shop"];);out center;'

def kind(t):
    if t.get('access') in ('private','no') or t.get('disused')=='yes':return
    if t.get('highway')=='bus_stop' or t.get('public_transport')=='platform' or t.get('shelter_type')=='public_transport':
        return 'bare' if t.get('shelter')=='no' else 'stop'
    if t.get('amenity')=='fuel':return 'fuel'
    if t.get('advertising')=='billboard':return 'ad'
    if t.get('shop') in ('farm','greengrocer','fruit','vegetables'):return 'fruit'
    if t.get('shop') in ('kiosk','newsagent'):return 'kiosk'
    if t.get('shop')=='convenience':return 'shop'
    if t.get('amenity') in ('restaurant','cafe','fast_food','tea_house'):return 'tea'

def pack():
    data=json.loads(Path('.runtime/kgstreet.json').read_bytes())
    if data.get('remark'):raise ValueError(data['remark'])
    counts=Counter();cells={}
    for r in data['elements']:
        tag=r['tags'];k=kind(tag);p=r.get('center',r)
        if not k or 'lat' not in p:continue
        y,x=p['lat'],p['lon']
        seed=zlib.crc32(('kg/'+r['type']+str(r['id'])).encode())
        cells.setdefault(f'{int(y*100)}:{int(x*100)}',[]).append([k,y,x,seed])
        counts[k]+=1
    source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'
    payload=dict(source=source,date=data['osm3s']['timestamp_osm_base'],cells=cells)
    Path('server/data/kg_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    print(counts)
if __name__=='__main__':pack()
