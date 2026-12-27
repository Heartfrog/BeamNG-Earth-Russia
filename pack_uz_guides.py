"""Save each Overpass PREFIX + query response to .runtime/uz<key>.json. Build after prepare.py."""
from pathlib import Path
from collections import defaultdict
import gzip,json,sys,re,zipfile
from shapely.geometry import LineString,Point
from shapely.ops import polygonize
sys.path[:0]=['server','.runtime/server']
import uzrefs as uz,russian
from pack_kg_guides import route_graph,metres,cell
PREFIX="[out:json][timeout:210];area[\"ISO3166-1\"=\"UZ\"][admin_level=2]->.t;"
QUERIES={
    "towns": "(node(area.t)[place~\"^(city|town|village)$\"][name];node(area.t)[highway=milestone];nwr(area.t)[tourism~\"^(attraction|museum|gallery)$\"][name];nwr(area.t)[historic~\"^(monument|archaeological_site|castle|fort|ruins|mausoleum)$\"][name];nwr(area.t)[aeroway~\"^(aerodrome|terminal)$\"];);out center;",
    "ways": "way(area.t)[highway~\"^(motorway|trunk|primary|secondary|tertiary)$\"][ref];out geom;",
    "notices": "(node(area.t)[traffic_sign~\"camel|cattle|1[.]2[56]|livestock|animals|верблюд\",i];nwr(area.t)[hazard~\"livestock|cattle|camel|animals\",i];nwr(area.t)[amenity~\"^(fuel|hospital|restaurant|cafe)$\"];nwr(area.t)[tourism~\"^(motel|hotel)$\"];);out center;",
    "addr": "nwr(area.t)[\"addr:street\"][\"addr:housenumber\"];out center;",
    "routes": "relation(area.t)[type=route][route=road][ref];out tags;",
    "border": "rel(196241);out geom;",
    "pasture": "(way(area.t)[landuse~\"^(meadow|pasture|farmyard)$\"][~\"^(animal|livestock|produce|meadow|farmyard|pasture|name)$\"~\"camel|cow|cattle|sheep|верблю|tuya|túye|pasture|chorva|molxona|qoramol\",i];nwr(area.t)[animal~\"camel|cattle|sheep\"];nwr(area.t)[livestock];nwr(area.t)[crossing=livestock];);out center;"
}
SOURCE='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'
def read(key):
    obj=json.loads(Path('.runtime/uz'+key+'.json').read_bytes())
    if obj.get('remark'):raise ValueError(obj['remark'])
    return obj['elements']
def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def save(key,**fields):
    Path('server/data/uz_'+key+'.bin').write_bytes(gzip.compress(encode(dict(source=SOURCE,**fields)),mtime=0))
def inside(p):return russian.borders().at(*p)=='UZ'
def pos(row):
    p=row.get('center',row)
    return p['lat'],p['lon']
def label(x):
    n=uz.upper(str(x or '').split('(')[0])
    return n if n and re.fullmatch('[A-ZÁǴÍİŃÓÚÄÉʻʼ0-9 .-]+',n) and re.search('[A-Z]',n) else ''
def build():
    border,=polygonize([LineString([(p['lon'],p['lat']) for p in m['geometry']])
        for m in read('border')[0]['members'] if m['role']=='outer'])
    boundary=list(border.simplify(.00025).exterior.coords)
    towns=[];sites=[];terminals=[];pins=defaultdict(list);services=defaultdict(list);pasture=[]
    kaa={};aliases={}
    # Prefer mapped landmark complexes over nearby minor exhibits.
    for row in sorted(read('towns'),key=lambda r:r['tags'].get('place')!='square'):
        t=row['tags'];p=pos(row)
        if not inside(p):continue
        if t.get('highway')=='milestone':
            v=t.get('distance','')
            if re.fullmatch('[0-9]{1,4}',v):pins[cell(p)].append([*p,int(v),row['id']])
            continue
        if t.get('aeroway')=='terminal':
            if all(metres(p,q)>270 for q in terminals):terminals.append(p)
            continue
        name=label(t.get('name:uz-Latn')) or label(t.get('name:uz')) or label(t.get('name'))
        if not name:continue
        if name=='UGRUT' and t.get('name')=='Urgut':name='URGUT'
        ru=uz.upper(t.get('name:ru')).split(' (')[0]
        if re.search('[А-ЯЁ]',ru):ru=ru.translate(str.maketrans('XO','ХО'))
        if not re.fullmatch('[А-ЯЁ0-9 .«»-]+',ru):ru=''
        local=label(t.get('name:kaa-Latn')) or label(t.get('name:kaa'))
        if not local and border.contains(Point(p[::-1])):local=label(t.get('name'))
        if local and local!=name:kaa[name]=local
        if t.get('place') in ('city','town','village'):
            en=label(t.get('name:en') or t.get('int_name'))
            towns.append([*p,name,ru,en,t['place'],int(re.sub('[^0-9]','',t.get('population','')) or 0)])
            if t['place']!='village':
                for alias in (ru,en,local,label(t.get('name'))):
                    if alias:aliases[alias]=name
        elif ('tourism' in t or 'historic' in t) and max(len(name),len(ru))<=40 and all(metres(p,q)>135 for q in sites):
            sites.append([*p,name,ru])
    for row in read('notices'):
        t=row['tags'];p=pos(row)
        k={'fuel':'fuel','hospital':'hospital','restaurant':'food','cafe':'food','motel':'bed','hotel':'bed'}.get(t.get('amenity') or t.get('tourism'))
        if k and inside(p) and t.get('access') not in ('private','no'):services[cell(p)].append([*p,k])
    for row in read('pasture'):
        p=pos(row)
        if inside(p):pasture.append(p)
    # At shared alignments two routes can use different chainages on one post.
    # Without an unambiguous route match from the pavement, suppress both.
    markers=[r for group in pins.values() for r in group]
    for key,rows in pins.items():
        pins[key]=[r for r in rows if not any(r[2]!=s[2] and metres(r[:2],s[:2])<15 for s in markers)]
    roads=read('ways')
    for way in roads:
        t=way['tags']
        t['int_ref']=';'.join(r for r in uz.routes([t.get('int_ref'),t['ref']]) if r in uz.INTL)
    # The radial highways terminate at Tashkent's ring, 8–10 km from the city label.
    guides,paths=route_graph(roads,towns,uz,inside,metro_radius=10000)
    save('guides',towns=towns,sites=sites,terminals=terminals,guides=guides,services=services,
         pasture=pasture,border=boundary,kaa=kaa,aliases=aliases)
    save('paths',cells=paths)
    save('km',cells=pins)
    print(len(towns),'towns',len(guides),'boards',sum(map(len,paths.values())),'distances',len(sites),'attractions',
          len(terminals),'terminals',sum(map(len,services.values())),'services',sum(map(len,pins.values())),'milestones',flush=True)
    addresses=defaultdict(list)
    for row in read('addr'):
        t=row['tags'];p=pos(row)
        street=uz.street(t.get('addr:street'));num=uz.number(t.get('addr:housenumber'))
        if street and num and inside(p):addresses[cell(p)].append([p[1],p[0],street,num])
    # Avoid decompressing the entire country in each tile worker.
    with zipfile.ZipFile('server/data/uz_addresses.bin','w') as z:
        for k,rows in sorted(addresses.items()):
            z.writestr(zipfile.ZipInfo(k),encode(rows),compress_type=zipfile.ZIP_DEFLATED)
        z.comment=SOURCE.encode()
    print(sum(map(len,addresses.values())),'addresses')
if __name__=='__main__':build()
