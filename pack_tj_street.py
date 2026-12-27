"""Offline Tajik street furniture index. Save QUERY from Overpass as .runtime/tjstreet.json.
© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright
"""
from pathlib import Path
from collections import Counter
import json,gzip,zlib,re

QUERY='[out:json][timeout:150];area["ISO3166-1"="TJ"][admin_level=2]->.t;(node(area.t)[highway=bus_stop];nwr(area.t)[public_transport=platform][bus=yes];nwr(area.t)[amenity=shelter][shelter_type=public_transport];nwr(area.t)[advertising=billboard];nwr(area.t)[shop~"^(greengrocer|farm|kiosk|convenience|fruit|vegetables|newsagent|bakery|dried_fruit)$"];nwr(area.t)[amenity~"^(fuel|drinking_water|tea_house|marketplace)$"];nwr(area.t)[leisure=playground];nwr(area.t)[amenity~"^(restaurant|cafe|fast_food)$"][name~"чайхана|чойхона|чой[ -]хона|чай[ -]хана|choyxona|choykhona|chaykhana|chaikhana|teahouse",i];nwr(area.t)[amenity~"^(restaurant|cafe|fast_food)$"][cuisine~"tea_house|teahouse|tea_shop"];);out center;'

def kind(t):
    if t.get('access') in ('private','no') or t.get('disused')=='yes':return
    if t.get('highway')=='bus_stop' or t.get('public_transport')=='platform' or t.get('shelter_type')=='public_transport':
        return 'bare' if t.get('shelter')=='no' else 'stop'
    if t.get('leisure')=='playground':return 'play'
    if t.get('amenity')=='drinking_water' and t.get('drinking_water')!='no':return 'fountain'
    if t.get('amenity')=='marketplace':
        name=t.get('name:tg') or t.get('name','')
        # Some downtown retail points use marketplace for individual businesses.
        if name and not re.search('бозор|рынок|базар|bazaar|market|bozor|сабзавот|мева',name,re.I):return
        if re.search('мошин|авто|строй|либос|одежд|запчаст|чорво',name,re.I):return
        return 'market'
    if t.get('shop')=='bakery':return 'bakery'
    if t.get('shop')=='dried_fruit':return 'dried'
    if t.get('amenity')=='fuel':return 'fuel'
    if t.get('advertising')=='billboard':return 'ad'
    if t.get('shop') in ('farm','greengrocer','fruit','vegetables'):return 'fruit'
    if t.get('shop') in ('kiosk','newsagent'):return 'kiosk'
    if t.get('shop')=='convenience':return 'shop'
    if t.get('amenity') in ('restaurant','cafe','fast_food','tea_house'):return 'tea'

def pack():
    data=json.loads(Path('.runtime/tjstreet.json').read_bytes())
    if data.get('remark'):raise ValueError(data['remark'])
    counts=Counter();cells={}
    for r in data['elements']:
        tag=r['tags'];k=kind(tag);p=r.get('center',r)
        if not k or 'lat' not in p:continue
        y,x=p['lat'],p['lon']
        if not (36.5<y<41.2 and 67.2<x<75.3):continue
        seed=zlib.crc32(('tj/'+r['type']+str(r['id'])).encode())
        cells.setdefault(f'{int(y*100)}:{int(x*100)}',[]).append([k,y,x,seed])
        counts[k]+=1
    source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'
    payload=dict(source=source,date=data['osm3s']['timestamp_osm_base'],cells=cells)
    Path('server/data/tj_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    print(counts)
if __name__=='__main__':pack()
