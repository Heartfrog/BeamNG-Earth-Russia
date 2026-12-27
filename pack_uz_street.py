"""Save the public Overpass QUERY to .runtime/uzstreet.json. Run after prepare.py."""
from pathlib import Path
from collections import Counter,defaultdict
import json,gzip,zlib,re,sys
sys.path[:0]=['server','.runtime/server']
import uzbekistan
QUERY='''[out:json][timeout:210];area["ISO3166-1"="UZ"][admin_level=2]->.t;(node(area.t)[highway=bus_stop];nwr(area.t)[public_transport=platform][bus=yes];nwr(area.t)[amenity=shelter][shelter_type=public_transport];nwr(area.t)[advertising=billboard];nwr(area.t)[shop~"^(greengrocer|farm|kiosk|convenience|fruit|vegetables|newsagent|bakery|fabric|carpet|textiles|rugs)$"];nwr(area.t)[amenity~"^(fuel|tea_house|marketplace)$"];nwr(area.t)[leisure=playground];nwr(area.t)[amenity~"^(restaurant|cafe|fast_food)$"][~"^(name|name:uz|cuisine)$"~"чайхана|чойхона|чай[ -]хана|choyxona|choykhona|chaykhana|chaikhana|teahouse|tea_house|somsa|samsa|самса|сомса|palov|plov|osh markazi|oshxona|плов|ошхона|ош марказ",i];);out center;'''

def classify(t):
    if t.get('access') in ('no','private') or t.get('disused')=='yes':return
    if t.get('highway')=='bus_stop' or t.get('public_transport')=='platform' or t.get('shelter_type')=='public_transport':
        return 'bare' if t.get('shelter')=='no' else 'stop'
    if t.get('leisure')=='playground':return 'play'
    if t.get('advertising')=='billboard':return 'ad'
    name=' '.join(t.get(k,'') for k in ('name','name:uz','name:ru','cuisine','brand','operator')).lower()
    am=t.get('amenity')
    if am=='fuel':
        gas=t.get('fuel:cng')
        if gas=='yes' or (gas!='no' and re.search(r'\b(cng|metan|метан|агнкс|agnks|methane)\b',name)):return 'cng'
        if t.get('fuel:lpg')=='yes' and not any(t.get(k)=='yes' for k in ('fuel:diesel','fuel:octane_92','fuel:octane_95')):return
        return 'fuel'
    if am=='marketplace':
        if re.search('gilam|mato|atlas|ipak|textil|ков[её]р|ткани',name):return 'textile'
        if not re.search('avto|mashina|запчаст|авто|машин|чорва|chorva|qurilish|строй',name):return 'market'
        return
    if am in ('tea_house','cafe','restaurant','fast_food'):
        if re.search('s[ao]msa|с[ао]мса',name):return 'somsa'
        if re.search('palov|plov|плов|osh markazi|ош марказ',name):return 'plov'
        return 'osh' if re.search('oshxona|ошхона',name) else 'tea'
    shop=t.get('shop')
    if shop in ('carpet','textiles','rugs','fabric'):return 'textile'
    if shop in ('greengrocer','fruit','vegetables','farm'):return 'melon' if re.search('tarvuz|тарвуз|арбуз|qovun',name) else 'fruit'
    return {'bakery':'bakery','kiosk':'kiosk','newsagent':'kiosk','convenience':'shop'}.get(shop)

def pack():
    data=json.loads(Path('.runtime/uzstreet.json').read_bytes())
    if data.get('remark'):raise ValueError(data['remark'])
    counts=Counter();cells=defaultdict(list)
    for r in data['elements']:
        k=classify(r['tags']);p=r.get('center',r)
        if not k or 'lat' not in p:continue
        y,x=p['lat'],p['lon']
        if not uzbekistan.zone(y,x):continue
        seed=zlib.crc32(('uz/'+r['type']+str(r['id'])).encode())
        counts[k]+=1
        if k in ('fuel','cng'):
            seed=(seed//3)*3+(2 if k=='cng' else seed%2)
            k='fuel'
        cells[f'{int(y*100)}:{int(x*100)}'].append([k,y,x,seed])
    payload=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
                 date=data['osm3s']['timestamp_osm_base'],cells=cells)
    Path('server/data/uz_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    print(counts,sum(counts.values()))
if __name__=='__main__':pack()
