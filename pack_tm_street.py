"""Offline Turkmen POIs. Use the same Geofabrik PBF as extract_tm_guides.py."""
import sys,json,zlib,gzip,re
from collections import Counter,defaultdict
from pathlib import Path
sys.path[:0]=['.runtime/osmlib','server','.runtime/server']
import osmium,turkmenistan

def classify(t):
    if t.get('access') in ('no','private') or t.get('disused')=='yes' or t.get('construction')=='yes':return
    if (t.get('highway')=='bus_stop' or (t.get('public_transport')=='platform' and t.get('bus')=='yes')
          or t.get('shelter_type')=='public_transport'):
        return 'bare' if t.get('shelter')=='no' else 'stop'
    if t.get('leisure')=='playground':return 'play'
    if t.get('advertising')=='billboard':return 'ad'
    name=' '.join(t.get(k,'') for k in ('name','name:tk','name:ru','cuisine')).lower()
    am=t.get('amenity')
    if am=='fuel' and t.get('fuel:diesel')!='no':return 'fuel'
    if am=='marketplace' and not re.search('awto|auto|авто|mallar|мал базар|gurluşyk',name):return 'market'
    if am=='tea_house' or (am in ('restaurant','cafe','fast_food') and re.search('чайхан|çaý|chay|chai|tea[ _]?house',name)):return 'tea'
    if am in ('restaurant','cafe','fast_food') and re.search('nahar|столов|aşhana|canteen',name):return 'dining'
    if am=='pharmacy':return 'pharmacy'
    shop=t.get('shop')
    if shop in ('greengrocer','farm','fruit','vegetables'):return 'melon' if re.search('gawun|garpyz|дыня|арбуз',name) else 'fruit'
    return {'kiosk':'kiosk','convenience':'shop','bakery':'bakery','car_repair':'auto','carpet':'carpet'}.get(shop)

def build():
    cells=defaultdict(list);counts=Counter()
    src='.runtime/tm100.osm.pbf'
    f=osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.KeyFilter(
        'highway','public_transport','shelter_type','amenity','leisure','advertising','shop'))
    for obj in f:
        if obj.is_relation():continue
        kind=classify(dict(obj.tags))
        if not kind:continue
        if obj.is_node():y,x=obj.location.lat,obj.location.lon
        else:
            pts=[(n.lat,n.lon) for n in obj.nodes if n.location.valid()]
            if not pts:continue
            y,x=((min(v)+max(v))/2 for v in zip(*pts))
        if not turkmenistan.zone(y,x):continue
        k=zlib.crc32(f'tm/{obj.type_str()}/{obj.id}'.encode())
        cells[f'{int(y*100)}:{int(x*100)}'].append([kind,y,x,k])
        counts[kind]+=1
    print(counts)
    payload=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik',cells=cells)
    Path('server/data/tm_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':build()
