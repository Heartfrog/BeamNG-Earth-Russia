"""Offline Kazakh road data © OpenStreetMap contributors, ODbL.
Overpass [out:json][timeout:110];area["ISO3166-1"="KZ"][admin_level=2]->.kz;
kztowns.json: (node(area.kz)[place~"^(city|town|village)$"][name];node(area.kz)[highway=milestone];node(area.kz)[traffic_sign~"1[.](24|25|26|27|28|29)|cow|cattle|snow|ice|livestock"];node(area.kz)[hazard];node(area.kz)[crossing=livestock];);out center;
kzways.json: way(area.kz)[highway~"^(motorway|trunk|primary)$"][ref];out geom;
kzhaz.json: (way(area.kz)[hazard];way(area.kz)[barrier=snow_fence];way(area.kz)[snowplowing=no][highway~"^(primary|secondary|trunk|motorway)$"];nwr(area.kz)[man_made=snow_fence];nwr(area.kz)[crossing~"livestock|cattle|animal"];node(area.kz)[tourism~"^(attraction|museum)$"]["name:kk"]["name:ru"];node(area.kz)[historic~"^(monument|memorial|archaeological_site)$"]["name:kk"]["name:ru"];);out center;
Bozaygyr snow corridor https://www.gov.kz/memleket/entities/transport/press/news/details/1175175?lang=ru
"""
import sys,json,re,math,gzip,heapq
from collections import defaultdict
from pathlib import Path
sys.path[:0]=['server','.runtime/server']
import russian,kzrefs as kz
source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright'

def read(k):
    d=json.loads(Path('.runtime/kz'+k+'.json').read_bytes())
    if 'remark' in d:raise ValueError(d['remark'])
    return d['elements']

def save(k,**fields):
    data=json.dumps(dict(source=source,**fields),ensure_ascii=False,separators=(',',':')).encode()
    p=Path('server/data/kz_'+k+'.bin')
    p.write_bytes(gzip.compress(data,mtime=0))
    print(k,p.stat().st_size)
def dist(a,b):
    return math.hypot(111195*(a[0]-b[0]),111195*math.cos(math.radians((a[0]+b[0])/2))*(a[1]-b[1]))
def cell(p):return '%d:%d'%(p[0]*10,p[1]*10)
def inside(p):return russian.borders().at(*p)=='KZ'
def words(s):return bool(re.fullmatch('[А-ЯЁӘҒҚҢӨҰҮҺІ .0-9-]+',kz.upper(s)))

def build():
    towns=[];cells=defaultdict(list);sites=[];hazards=[]
    for e in read('towns')+read('haz'):
        c=e.get('center',e);p=(c['lat'],c['lon']);t=e['tags']
        if not inside(p):continue
        if t.get('highway')=='milestone':
            n=t.get('distance',t.get('name','')).strip()
            if re.fullmatch('[0-9]{1,4}',n):cells[cell(p)].append([*p,int(n),e['id']])
        elif t.get('place'):
            kk=t.get('name:kk') or t['name']
            ru=t.get('name:ru','')
            en=t.get('name:en','')
            if not words(kk):continue
            towns.append([*p,kz.upper(kk),kz.upper(ru) if words(ru) else '',
                          kz.upper(en) if en and re.fullmatch('[a-zA-ZÀ-ž .’-]+',en) else '',
                          t['place'],int(re.sub('[^0-9]','',t.get('population','')) or 0)])
        elif t.get('hazard:animal') in ('livestock','cattle') or t.get('crossing') in ('livestock','cattle'):
            hazards.append([*p,'cattle'])
        elif 'snow_fence' in t.values():
            if all(dist(p,q)>1800 for q in hazards):hazards.append([*p,'snow'])
        elif t.get('tourism') in ('attraction','museum') or t.get('historic') in ('monument','archaeological_site'):
            kk=t.get('name:kk','');ru=t.get('name:ru','')
            if words(kk) and words(ru) and max(len(kk),len(ru))<=38:sites.append([*p,kz.upper(kk),kz.upper(ru)])
    links=defaultdict(list)
    for e in read('ways'):
        t=e['tags'];ref=kz.route(t['ref'])
        if not ref or ref.startswith(('E','AH')):continue
        links[ref].append(e)
    # Reverse shortest paths respect divided highways. Sample distance to the
    # nearest mapped approach to a settlement, never across a disconnected gap.
    paths=defaultdict(list);guides=[]
    for ref,ways in sorted(links.items()):
        rev=defaultdict(dict);samples=set();index=defaultdict(list);intl={}
        for w in ways:
            t=w['tags'];line=[(p['lat'],p['lon']) for p in w['geometry']]
            one=t.get('oneway','yes' if t['highway']=='motorway' else 'no')
            extra=kz.routes(t.get('int_ref',''))
            samples.update((line[0],line[-1]));since=0
            for a,b in zip(line,line[1:]):
                l=dist(a,b);since+=l
                if not l:continue
                if since>=650:samples.add(b);since=0
                if one!='-1':rev[b][a]=l
                if one not in ('yes','true','1'):rev[a][b]=l
                intl[a]=intl[b]=extra
        for p in intl:index[int(p[0]*20),int(p[1]*20)].append(p)
        if ref=='KAZ02':
            boz=(51.47559,71.211052)
            site=min(intl,key=lambda p:dist(p,boz))
            if dist(site,boz)<6000:hazards.append([*site,'snow'])
        candidates=[]
        for y,x,name,ru,en,kind,pop in towns:
            if kind=='village' and pop<3500:continue
            close=[p for i in range(int(y*20)-2,int(y*20)+3) for j in range(int(x*20)-2,int(x*20)+3)
                   for p in index.get((i,j),()) if dist(p,(y,x))< (5800 if kind=='city' else 2400)]
            if not close:continue
            nearest=min(dist(p,(y,x)) for p in close)
            ds={p:0 for p in close if dist(p,(y,x))<nearest+65}
            queue=[(0,p) for p in ds];heapq.heapify(queue);nxt={}
            while queue:
                d,p=heapq.heappop(queue)
                if ds[p]!=d:continue
                if p in samples and d>=1500:
                    paths[cell(p)].append([*p,ref,name,round(d)])
                    if d>=7500 and d%20000<1300 and (ru or en) and inside(p):
                        q=nxt[p]
                        candidates.append([*p,q[0]-p[0],q[1]-p[1],ref,intl[p],name,round(d/1000)])
                for prev,l in rev[p].items():
                    if d+l<ds.get(prev,260000):
                        ds[prev]=d+l;nxt[prev]=p;heapq.heappush(queue,(d+l,prev))
        used=[]
        for sign in sorted(candidates,key=lambda s:s[-1]):
            if any(dist(sign,p)<11000 for p in used):continue
            used.append(sign)
        guides+=used
    print(len(towns),'places',len(guides),'guides',sum(map(len,cells.values())),'markers',len(sites),'sites',hazards)
    save('km',cells=cells)
    save('guides',towns=towns,sites=sites,guides=guides,hazards=hazards)
    save('paths',cells=paths)
if __name__=='__main__':build()
