"""Pack OSM points, named ways and special footprints. Export these Overpass
queries as .runtime/{azfaith,azextra,azsheki}.json respectively.
area["ISO3166-1"="AZ"][admin_level=2]->.az;(nwr(area.az)["building"~"^(mosque|minaret|mausoleum|caravanserai)$"];nwr(area.az)["amenity"="place_of_worship"]["religion"="muslim"];nwr(area.az)["tower:type"="minaret"];nwr(area.az)["tomb"="mausoleum"];nwr(area.az)["historic"~"^(caravanserai|mausoleum)$"];nwr(area.az)["building"]["name"~"([Kk]arvansara|[Tt]ürbəsi|[Mm]əscidi)"];);out center;
(nwr(38.32,44.65,41.94,50.95)["name"~"([Kk]arvan|[Cc]aravanserai|[Mm]inarə|[Tt]ürbəsi|[Mm]ausoleum)"];way(around:120,40.429137,49.824244)["building"];way(around:150,40.626861,48.643792)["building"];way(around:100,40.6775,46.35886)["building"];way(around:100,40.3721,49.828678)["building"];way(561725052););out geom;
(way(around:250,41.2010218,47.1940784)["building"];rel(around:250,41.2010218,47.1940784)["building"];);out geom;
"""
import json,sys
from pathlib import Path
sys.path.insert(0,'.runtime/server')
import russian

SPECIAL={'w174900792':'teze','w419330723':'abbas','w561725052':'momine',
         'w387570161':'heydar','w387570160':'heydar_dome','w833916159':'shamakhi',
         'w1494754339':'minaret','w1494754340':'minaret',
         'r3724124':'sheki','r4819263':'sheki'}
def build():
    rows={}
    for file in ('azfaith','azextra','azsheki'):
        for w in json.loads(Path('.runtime/'+file+'.json').read_bytes())['elements']:
            key=w['type'][0]+str(w['id'])
            t=w.get('tags',{})
            p=w.get('center',w)
            if 'bounds' in w:
                b=w['bounds']
                p={v:(b['min'+v]+b['max'+v])/2 for v in ('lat','lon')}
            if 'lat' not in p or russian.borders().at(p['lat'],p['lon'])!='AZ':continue
            b=t.get('building','')
            name=t.get('name','').lower()
            if b in ('ruins','school','construction','no') or t.get('ruins')=='yes':continue
            if any(s in name for s in ('mərasim','qəbiristan','məktəb','xarabalıq','ziyarətgah','sinaqoq','kilsə')):continue
            if key in SPECIAL:kind=SPECIAL[key]
            elif 'türbəsi' in name or t.get('tomb')=='mausoleum':kind='tomb'
            elif b=='minaret' or t.get('tower:type')=='minaret':kind='minaret'
            elif b=='mosque' or (t.get('religion')=='muslim' and t.get('amenity')=='place_of_worship') or (b and 'məscid' in name):kind='mosque'
            elif b=='mausoleum' or t.get('tomb')=='mausoleum' or t.get('historic')=='mausoleum' or (b and ('türbəsi' in name or 'mausoleum' in name)):kind='tomb'
            elif b=='caravanserai' or t.get('historic')=='caravanserai' or (b in ('yes','historic') and ('karvansara' in name or 'caravanserai' in name)):kind='inn'
            else:continue
            # Grounds can include a school, ablution block or a cemetery.
            if key[0]!='n' and not b and kind=='mosque':continue
            if kind=='mosque' and key.startswith('n') and abs(p['lat']-40.429137)<.0002 and abs(p['lon']-49.824244)<.0002:continue
            rows[key]=[round(p['lat'],7),round(p['lon'],7),kind,key]
    assert SPECIAL.keys()<=rows.keys()
    data={'source':'© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright','sites':sorted(rows.values())}
    Path('server/data/az_culture.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
    from collections import Counter
    print(Counter(r[2] for r in rows.values()))
if __name__=='__main__':build()
