"""Offline Moldovan POIs. Use the same Geofabrik PBF as extract_md_guides.py."""
import sys,json,zlib,gzip,re
from collections import Counter,defaultdict
from pathlib import Path
sys.path[:0]=['.runtime/osmlib','server','.runtime/server']
import osmium,moldova

def classify(t):
    if t.get('access') in ('no','private') or t.get('disused')=='yes' or t.get('construction')=='yes':return
    if (t.get('highway')=='bus_stop' or (t.get('public_transport')=='platform' and t.get('bus')=='yes')
          or t.get('shelter_type')=='public_transport'):
        return 'bare' if t.get('shelter')=='no' else 'stop'
    if t.get('advertising')=='billboard':return 'ad'
    if t.get('man_made')=='water_well' and t.get('pump') not in ('powered','manual'):return 'fountain'
    if t.get('craft')=='winery':return 'wine'
    am=t.get('amenity')
    if am=='fuel' and t.get('fuel:diesel')!='no':return 'fuel'
    if am=='marketplace' and not re.search(r'auto|авто|îmbrăcăminte|haine|flori|вещев',t.get('name','').lower()):return 'market'
    if am=='pharmacy':return 'pharmacy'
    if am=='car_wash':return 'wash'
    if am=='waste_disposal' or (am=='recycling' and t.get('recycling_type')=='container'):return 'bins'
    if am in ('restaurant','cafe','fast_food'):
        if 'plăcin' in t.get('name','').lower() or 'placin' in t.get('name','').lower():return 'pastry'
        if am=='restaurant':return 'dining'
    return {'greengrocer':'fruit','farm':'fruit','fruit':'fruit','vegetables':'fruit','bakery':'bakery',
        'kiosk':'kiosk','convenience':'grocery','car_repair':'auto','hardware':'supply','building_materials':'supply'}.get(t.get('shop'))

def build():
    cells=defaultdict(list);counts=Counter()
    src='.runtime/md106.osm.pbf'
    f=osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.KeyFilter(
        'highway','public_transport','shelter_type','amenity','man_made','craft','advertising','shop'))
    for obj in f:
        if obj.is_relation():continue
        kind=classify(dict(obj.tags))
        if not kind:continue
        if obj.is_node():y,x=obj.location.lat,obj.location.lon
        else:
            pts=[(n.lat,n.lon) for n in obj.nodes if n.location.valid()]
            if not pts:continue
            y,x=((min(v)+max(v))/2 for v in zip(*pts))
        if not moldova.zone(y,x):continue
        k=zlib.crc32(f'md/{obj.type_str()}/{obj.id}'.encode())
        cells[f'{int(y*100)}:{int(x*100)}'].append([kind,y,x,k])
        counts[kind]+=1
    print(counts)
    payload=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik',cells=cells)
    Path('server/data/md_street.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':build()
