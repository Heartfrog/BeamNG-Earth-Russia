"""Offline OSM road study. Run with --queries to print Overpass QL for each required export.
Save each JSON response in a working directory. Run with that directory to print a new CSV.
This is a research tool. It does not modify the game or download data.
Source © OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright
"""
from pathlib import Path
from collections import Counter
import csv, json, sys

# ISO, name, latitude, longitude, setting, exact route ref (if any), radius in metres
PLACES = [
    ["RU","Moscow",55.7543,37.627,"centre","",1100],
    ["RU","Yakutsk",62.031,129.733,"city","",1100],
    ["RU","Khandyga",62.653,135.566,"town","",1100],
    ["RU","Vladivostok",43.119,131.89,"city","",1100],
    ["BY","Minsk",53.902,27.562,"centre","",1100],
    ["BY","Brest",52.093,23.691,"city","",1100],
    ["BY","Mir",53.453,26.47,"town","",1100],
    ["BY","North of Minsk",54.092,27.554,"rural","",3400],
    ["UA","Kyiv",50.449,30.523,"centre","",1100],
    ["UA","Lviv",49.842,24.029,"centre","",1100],
    ["UA","Yaremche",48.448,24.556,"town","",1100],
    ["UA","Odesa",46.481,30.738,"city","",1100],
    ["GE","Tbilisi",41.693,44.802,"centre","",1100],
    ["GE","Batumi",41.651,41.637,"city","",1100],
    ["GE","Mestia",43.044,42.727,"town","",1100],
    ["GE","Stepantsminda",42.659,44.641,"town","",1100],
    ["AM","Yerevan",40.18,44.514,"centre","",1100],
    ["AM","Gyumri",40.787,43.846,"city","",1100],
    ["AM","Dilijan",40.741,44.863,"town","",1100],
    ["AM","Goris",39.507,46.34,"town","",1100],
    ["AZ","Baku",40.37,49.836,"centre","",1100],
    ["AZ","Quba",41.361,48.513,"town","",1100],
    ["AZ","Lankaran",38.754,48.85,"city","",1100],
    ["AZ","Şəki",41.199,47.167,"town","",1100],
    ["KZ","Astana",51.128,71.43,"centre","",1100],
    ["KZ","Almaty",43.253,76.946,"city","",1100],
    ["KZ","Kegen",43.02,79.22,"town","",1100],
    ["KZ","Talgar",43.302,77.238,"town","",1100],
    ["KG","Bishkek",42.875,74.604,"centre","",1100],
    ["KG","Osh",40.527,72.8,"city","",1100],
    ["KG","Karakol",42.49,78.4,"town","",1100],
    ["KG","Bokonbaevo",42.116,76.994,"town","",1100],
    ["RU","M-11 near Zavidovo",56.585,36.5,"corridor","М-11",14000],
    ["BY","M14 west of Minsk",53.933,27.13,"corridor","М14",14000],
    ["UA","M-06 west of Kyiv",50.425,30.01,"corridor","М-06",14000],
    ["GE","E60 near Gori",42.012,44.12,"corridor","ს 1",14000],
    ["AM","M4 near Sevan",40.53,44.94,"corridor","Մ-4",14000],
    ["AZ","M3 near Salyan",39.59,48.95,"corridor","M3",14000],
    ["KZ","Almaty–Khorgos corridor",43.64,77.96,"corridor","KAZ06",14000],
    ["KG","Issyk-Kul south shore",42.16,77.49,"corridor","ЭМ-10",14000],
]
LOCAL = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|track"
HIGHWAY = "motorway|trunk|primary"
SMOOTH = "excellent good intermediate bad very_bad horrible very_horrible impassable".split()

def groups():
    towns=[p for p in PLACES if not p[5]]
    highways=[p for p in PLACES if p[5]]
    for label,places in (('local',towns),('route',highways),('crossing',towns)):
        for offset in range(0,len(places),16):
            yield label, f'{label}{offset//16}.json', places[offset:offset+16]

def query(label, places):
    out=['[out:json][timeout:90];']
    for _,_,lat,lon,_,ref,radius in places:
        where=f'(around:{radius},{lat},{lon})'
        if label=='crossing': selector=f'node{where}["highway"="crossing"]'
        else: selector=f'way{where}["highway"~"^({HIGHWAY if ref else LOCAL})$"]'
        out.append(selector+';out tags;out count;')
    return '\n'.join(out)

def parse(path, places, crossing):
    d=json.loads(path.read_bytes())
    if d.get('remark'): raise ValueError(d['remark'])
    rows=[]; batches=[]
    for w in d['elements']:
        if w['type']=='count':
            assert len(rows)==int(w['tags']['nodes' if crossing else 'ways'])
            batches.append(rows)
            rows=[]
        else:
            assert w['type']==('node' if crossing else 'way')
            rows.append(w)
    assert not rows and len(batches)==len(places)
    return batches, d['osm3s']['timestamp_osm_base']

def summary(p,ways,timestamp,nodes=None,crossdate=''):
    co,name,y,x,setting,ref,radius=p
    tags=[w['tags'] for w in ways]
    def counts(key):return Counter(t.get(key) for t in tags)
    surface=counts('surface')
    smooth=counts('smoothness')
    lines=counts('lane_markings')
    out=dict(iso=co,area=name,latitude=y,longitude=x,setting=setting,ref=ref,radius_m=radius,
             ways=len(ways),surface_known=len(tags)-surface[None],asphalt=surface['asphalt'],
             concrete=surface['concrete'],concrete_plates=surface['concrete:plates'],
             sett=surface['sett'],paving_stones=surface['paving_stones'],gravel=surface['gravel'],
             compacted=surface['compacted'],ground=surface['ground'],unpaved=surface['unpaved'],
             smoothness_known=sum(smooth[v] for v in SMOOTH),
             excellent_good=smooth['excellent']+smooth['good'],intermediate=smooth['intermediate'],
             bad_or_worse=sum(smooth[v] for v in SMOOTH[3:]),
             lanes_marked=lines['yes'],lanes_unmarked=lines['no'],
             unmarked_major=sum(t.get('lane_markings')=='no' and t['highway'] in
                                ('motorway','trunk','primary','secondary','tertiary') for t in tags),
             overtaking_tag=sum('overtaking' in t for t in tags),shoulder_tag=sum('shoulder' in t for t in tags),
             roads_utc=timestamp)
    if nodes is not None:
        marks=[w['tags'].get('crossing:markings','') for w in nodes]
        out.update(crossings=len(nodes),marking_type=sum(bool(t) for t in marks),
                   crossing_no=marks.count('no'),bicolour=sum('zebra:bicolour' in t for t in marks),
                   explicit_colours=sum('crossing:markings:colour' in w['tags'] for w in nodes),crossings_utc=crossdate)
    return out

def report(directory,stream):
    ways={};nodes={}
    for label,file,places in groups():
        batches,stamp=parse(directory/file,places,label=='crossing')
        for p,rows in zip(places,batches):
            key=tuple(p)
            if label=='crossing':nodes[key]=(rows,stamp)
            else:ways[key]=([w for w in rows if not p[5] or w['tags'].get('ref')==p[5]],stamp)
    for items in (ways,nodes):
        ids=[w['id'] for rows,_ in items.values() for w in rows]
        if len(set(ids))!=len(ids):print('Overlapping samples. Report observations rather than unique features.',file=sys.stderr)
    rows=[summary(p,*ways[tuple(p)],*nodes.get(tuple(p),())) for p in PLACES]
    writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8',newline='')
    if sys.argv[1:]==['--queries']:
        for label,name,places in groups():print('//',name,'\n'+query(label,places)+'\n')
    elif len(sys.argv)==2:report(Path(sys.argv[1]),sys.stdout)
    else:raise SystemExit('Use --queries or pass an export directory')
