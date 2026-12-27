"""OSM © OpenStreetMap contributors, ODbL. Save PREFIX + each query to .runtime/tj<key>.json."""
import gzip,heapq,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path[:0]=['server','.runtime/server']
import tjrefs as tj, russian
from pack_kg_guides import cell,metres,route_graph
PREFIX='[out:json][timeout:150];area["ISO3166-1"="TJ"][admin_level=2]->.t;'
QUERIES={
   "towns": "(node(area.t)[place~\"^(city|town|village)$\"][name];node(area.t)[highway=milestone];nwr(area.t)[tourism~\"^(attraction|museum|gallery)$\"][name];nwr(area.t)[historic~\"^(monument|archaeological_site|castle|fort)$\"][name];nwr(area.t)[aeroway~\"^(aerodrome|terminal)$\"];);out center;",
   "ways": "way(area.t)[highway~\"^(motorway|trunk|primary|secondary|tertiary)$\"][ref];out geom;",
   "notices": "(node(area.t)[traffic_sign~\"rock|avalanche|1[.]28|камнепад|лавин\",i];nwr(area.t)[hazard~\"rock|avalanche\",i];way(area.t)[highway][destination~\"аэропорт|фурудгоҳ|airport\",i];nwr(area.t)[amenity~\"^(fuel|hospital|restaurant|cafe|toilets|drinking_water|car_repair)$\"];nwr(area.t)[tourism~\"^(motel|hotel|camp_site)$\"];);out center;",
   "addr": "(nwr(area.t)[\"addr:street\"][\"addr:housenumber\"];);out center;"
}

def read(k):
    d=json.loads(Path('.runtime/tj'+k+'.json').read_bytes())
    if d.get('remark'):raise ValueError(d['remark'])
    return d['elements']

def save(k,**fields):
    obj={'source':'© OpenStreetMap contributors, ODbL 1.0',**fields}
    Path('server/data/tj_'+k+'.bin').write_bytes(gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))

def inside(p):return russian.borders().at(*p)=='TJ'

def posts(roads,points):
    km=defaultdict(list)
    xy={};graph=defaultdict(dict)
    for n,(p,value) in points.items():km[cell(p)].append([*p,value,n])
    for w in roads:
        t=w['tags']
        if 'РБ01' not in tj.routes(t['ref']) or t.get('access') in ('no','private'):continue
        for n,p in zip(w['nodes'],w['geometry']):xy[n]=p['lat'],p['lon']
        for a,b in zip(w['nodes'],w['nodes'][1:]):
            graph[a][b]=graph[b][a]=metres(xy[a],xy[b])
    def distances(n):
        q=[(0,n)];dist={n:0}
        while q:
            d,u=heapq.heappop(q)
            if d!=dist[u]:continue
            for v,l in graph[u].items():
                if d+l<dist.get(v,62000):
                    dist[v]=d+l;heapq.heappush(q,(d+l,v))
        return dist
    pins={value:n for n,(p,value) in points.items() if n in xy}
    if 236 not in pins or 237 not in pins:return km
    a,b=distances(pins[236]),distances(pins[237])
    gap=a.get(pins[237],0)
    if not 850<gap<1150:return km
    # Grow outward only along unbranched road sections. Stop at a fork or data gap.
    for pin,sign,da,db in [(236,-1,a,b),(237,1,b,a)]:
        u=pins[pin];goal=1000
        while u in da and da[u]<60000:
            onward=[v for v in graph[u] if v in da and da[v]>da[u] and db.get(v,0)>da[v]+gap-1]
            if len(onward)!=1:break
            v=onward[0]
            while da[u]<goal<=da[v]:
                f=(goal-da[u])/(da[v]-da[u])
                p=tuple(i+(j-i)*f for i,j in zip(xy[u],xy[v]))
                value=pin+sign*(goal//1000)
                if inside(p):km[cell(p)].append([*p,value,-value])
                goal+=1000
            u=v
    return km

def build():
    towns=[];sites=[];terminals=[];pins={};addresses=defaultdict(list);services=defaultdict(list)
    for r in read('towns'):
        t=r['tags'];c=r.get('center',r);p=c['lat'],c['lon']
        if not inside(p):continue
        name=tj.upper(t.get('name:tg') or t.get('name'))
        ru=tj.upper(t.get('name:ru'))
        if name=='ҚАЛЪАИИ ХИСОР' and ru=='ГИССАРСКАЯ КРЕПОСТЬ':name='ҚАЛЪАИ ҲИСОР'
        en=tj.upper(t.get('name:tg-Latn') or t.get('name:en') or t.get('int_name'))
        if not re.fullmatch("[A-ZÀ-Ž .’'-]+",en):en=''
        if t.get('highway')=='milestone' and t.get('distance','').isdigit():
            pins[r['id']]=(p,int(t['distance']))
        elif t.get('aeroway')=='terminal':
            if all(metres(p,q)>280 for q in terminals):terminals.append(p)
        elif re.fullmatch('[А-ЯЁҒӢҚӮҲҶ .«»0-9-]+',name):
            if not re.fullmatch('[А-ЯЁҒӢҚӮҲҶ .«»0-9-]+',ru):ru=''
            if t.get('place') in ('city','town','village'):
                towns.append([*p,name,ru,en,t['place'],int(re.sub('[^0-9]','',t.get('population','')) or 0)])
            elif (ru or en) and max(len(name),len(ru))<=42 and ('tourism' in t or 'historic' in t):
                if all(metres(p,q)>130 for q in sites):sites.append([*p,name,ru or en])
    for r in read('notices'):
        t=r['tags'];c=r.get('center',r);p=c['lat'],c['lon']
        service={'restaurant':'food','cafe':'food','fuel':'fuel','hospital':'hospital','hotel':'bed','motel':'bed'}.get(t.get('amenity') or t.get('tourism'))
        if service and inside(p) and t.get('access') not in ('no','private'):services[cell(p)].append([*p,service])
    for r in read('addr'):
        t=r['tags'];c=r.get('center',r);p=c['lat'],c['lon']
        street=tj.street(t.get('addr:street'));n=tj.number(t.get('addr:housenumber'))
        if street and n and inside(p):addresses[cell(p)].append([p[1],p[0],street,n])
    roads=read('ways')
    guides,paths=route_graph(roads,towns,tj,inside)
    km=posts(roads,pins)
    assert guides and sites and km and terminals
    print(len(towns),'places',len(guides),'guides',sum(map(len,km.values())),'km posts',len(sites),'tourist sites',len(terminals),'terminals',sum(map(len,addresses.values())),'addresses')
    save('guides',towns=towns,sites=sites,guides=guides,terminals=terminals,services=services)
    save('paths',cells=paths)
    save('km',cells=km)
    save('addresses',cells=addresses)
if __name__=='__main__':build()
