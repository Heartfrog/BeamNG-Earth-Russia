"""Save each public Overpass query below as .runtime/<key>.json, then run after prepare.
Map data © OpenStreetMap contributors, ODbL 1.0. Only the compact index ships.
"""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys,gzip,re,math
sys.path.insert(0,'.runtime/server')
import kyrgyzstan as kg

QUERIES = {
  "kghigh": "[out:json][timeout:100];area[\"ISO3166-1\"=\"KG\"][admin_level=2]->.kg;\n(way(area.kg)[tunnel=avalanche_protector];way(area.kg)[covered=avalanche_protector];way(area.kg)[highway][covered=yes];);out geom;\n(node(area.kg)[mountain_pass=yes][ele];nwr(area.kg)[tourism=viewpoint];nwr(area.kg)[highway~\"^(rest_area|services)$\"];nwr(area.kg)[amenity~\"^(fuel|cafe|restaurant)$\"];node(area.kg)[historic=memorial];node(area.kg)[traffic_sign~\"1[.]26|cattle|livestock\"];);out center;",
  "kgmore": "[out:json][timeout:90];area[\"ISO3166-1\"=\"KG\"][admin_level=2]->.kg;\n(way(area.kg)[highway~\"^(primary|secondary|tertiary|trunk|unclassified)$\"][tunnel];way(area.kg)[man_made~\"avalanche|snow_shed\"];way(area.kg)[highway][name~\"галере|көчкү\",i];);out geom;\n(nwr(area.kg)[landuse=pasture];nwr(area.kg)[meadow=pasture];nwr(area.kg)[farmyard~\"livestock|stockyard|cattle|sheep\"];nwr(area.kg)[barrier=cattle_grid];nwr(area.kg)[animal~\"cow|sheep|cattle\"];);out center;",
  "kgpass": "[out:json][timeout:90];area[\"ISO3166-1\"=\"KG\"][admin_level=2]->.kg;\nway(area.kg)[highway~\"^(trunk|primary|secondary|tertiary|unclassified)$\"]->.roads;\nnode(w.roads)[mountain_pass=yes][ele];out;\n(nwr(area.kg)[landuse=farmyard];nwr(area.kg)[building~\"^(cowshed|stable|livestock|sty|sheepfold)$\"];nwr(area.kg)[animal=keeping];nwr(area.kg)[animal_keeping];);out center;"
}

def pack():
    cells=defaultdict(list)
    labels=[]
    gallery=[]
    counts=Counter()
    seen=set()
    for name in QUERIES:
        data=json.loads(Path('.runtime/'+name+'.json').read_bytes())
        if data.get('remark'):raise ValueError(data['remark'])
        for r in sorted(data['elements'],key=lambda v:(v['type'],v['id'])):
            tag=r['tags']
            if 'geometry' in r:
                if (tag.get('tunnel')=='avalanche_protector' or tag.get('covered')=='avalanche_protector'
                    or 'галере' in tag.get('tunnel:name:ky','').lower() or r['id']==1396607435):
                    gallery.append([[p['lat'],p['lon']] for p in r['geometry']])
                continue
            point=r.get('center',r)
            y,x=point['lat'],point['lon']
            if not kg.zone(y,x):continue
            k=r['id']
            if name=='kgpass' and tag.get('mountain_pass')=='yes':
                try:h=round(float(tag['ele']))
                except ValueError:continue
                if not 900<=h<5000:continue
                label=tag.get('name:ky') or tag.get('name','')
                label=re.sub(r'^(перевал|пер\.) +| +ашуу(су(нан)?)?$','',label,flags=re.I).split('/')[0]
                label={'Tuz-Ashuu':'Туз-Ашуу','MELS Pass':'МЭЛС','Börülu':'Бөрүлү','Irkeschtam Pass':'Эркечтам','char':''}.get(label,label)
                k=len(labels)
                labels.append([label.upper() or 'АШУУ',h])
                kind='pass'
            elif tag.get('mountain_pass'):continue
            elif tag.get('amenity') in ('cafe','restaurant','fuel'):
                kind='fuel' if tag['amenity']=='fuel' else 'cafe'
            elif tag.get('tourism')=='viewpoint':kind='lookout'
            elif tag.get('highway') in ('services','rest_area'):kind='bay'
            elif tag.get('historic')=='memorial':kind='memorial'
            elif name in ('kgpass','kgmore') or 'traffic_sign' in tag:
                if tag.get('landuse')=='farmyard' and not (tag.get('animal_keeping') or tag.get('building') in ('stable','cowshed','sheepfold','livestock') or
                    re.search('кой|мал сарай|скот|жайлоо|кошара|коровник|овец',tag.get('name',''),re.I)):continue
                kind='herd'
            else:continue
            ident=(kind,round(y,5),round(x,5))
            if ident in seen:continue
            seen.add(ident)
            cells[f'{int(y*100)}:{int(x*100)}'].append([kind,round(y,7),round(x,7),k])
            counts[kind]+=1
    assert 0<len(labels)<=60 and gallery
    payload=dict(cells=cells,passes=labels,galleries=gallery,source='© OpenStreetMap contributors, ODbL 1.0')
    Path('server/data/kg_highways.bin').write_bytes(gzip.compress(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
    print(counts,'galleries',len(gallery))
if __name__=='__main__':pack()
