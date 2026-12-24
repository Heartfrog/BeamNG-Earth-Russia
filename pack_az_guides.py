"""Build offline AZ guide data from two Overpass JSON exports (OSM contributors, ODbL).
Prefix each query with area["ISO3166-1"="AZ"][admin_level=2]->.az;
azroad.json: (node(area.az)["place"~"^(city|town|village)$"]["name"];node(area.az)["highway"="milestone"];);out center;
azways.json: way(area.az)["highway"~"^(motorway|trunk|primary|secondary)$"]["ref"~"^[MRМРЕE]"];out geom;
"""
import json,math,heapq,sys,gzip,re
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,'.runtime/server')
import russian
def read(key):return json.loads(Path('.runtime/'+key+'.json').read_bytes())['elements']
def dist(a,b):return math.hypot(111195*(a[0]-b[0]),111195*math.cos(math.radians((a[0]+b[0])/2))*(a[1]-b[1]))
towns=[];cells=defaultdict(list);guides=[]
def post(y,x,n,i):
    if russian.borders().at(y,x)=='AZ':cells[f'{int(y*10)}:{int(x*10)}'].append([round(y,7),round(x,7),n,i])
for o in read('azroad'):
    if o['type']!='node':continue
    t=o['tags'];y,x=o['lat'],o['lon']
    if t.get('highway')=='milestone':
        if t.get('distance','').isdigit():post(y,x,int(t['distance']),o['id'])
        continue
    name=t.get('name:az') or t['name']
    if not re.fullmatch('[A-Za-zəğıöşüçƏĞİÖŞÜÇ .’-]+',name) or russian.borders().at(y,x)!='AZ':continue
    towns.append([y,x,name,t.get('name:en',''),t['place'],int(re.sub('[^0-9]','',t.get('population','')) or '0')])
ways=read('azways')
baku=(40.38,49.84);nax=(39.203,45.409)
for k,origin in enumerate([baku,baku,(39.97,49.40),baku,(40.62,47.15),(40.04,48.94),nax,nax],1):
    ref='M'+str(k);adj=defaultdict(dict);intl={}
    for w in ways:
        if ref not in w['tags']['ref'].replace(' ','').split(';'):continue
        line=[(p['lat'],p['lon']) for p in w['geometry']]
        for a,b in zip(line,line[1:]):
            adj[a][b]=adj[b][a]=dist(a,b)
            intl[a]=w['tags'].get('int_ref','')
    # Ignore short detached stubs near city centres.
    unseen=set(adj);groups=[]
    while unseen:
        todo=[unseen.pop()];group=[]
        while todo:
            p=todo.pop();group.append(p)
            for q in adj[p]:
                if q in unseen:unseen.remove(q);todo.append(q)
        start=min(group,key=lambda p:(dist(origin,p),p))
        if dist(start,origin)<25000:groups.append((max(dist(start,p) for p in group),start))
    if not groups:continue
    start=max(groups)[1]
    if dist(start,origin)>25000:continue
    # Follow one continuous centreline per route, never bridge missing stretches.
    queue=[(0,start)];ds={start:0};prev={}
    while queue:
        d,a=heapq.heappop(queue)
        if ds[a]!=d:continue
        for b,l in adj[a].items():
            if d+l<ds.get(b,math.inf):
                ds[b]=d+l;prev[b]=a;heapq.heappush(queue,(d+l,b))
    path=[max(ds,key=ds.get)]
    while path[-1]!=start:path.append(prev[path[-1]])
    path.reverse()
    targets=[]
    for y,x,name,_,kind,pop in towns:
        if kind=='village':continue
        p=min(path,key=lambda a:dist(a,(y,x)))
        if dist(p,(y,x))<3000:targets.append((ds[p],name))
    km=5
    for a,b in zip(path,path[1:]):
        if ds[b]<1000*km:continue
        t=(1000*km-ds[a])/(ds[b]-ds[a])
        y,x=[round(i+(j-i)*t,7) for i,j in zip(a,b)]
        post(y,x,km,-1000*k-km)
        if km%20==0:
            for sign in (1,-1):
                ahead=sorted(((s-1000*km)*sign,n) for s,n in targets if 6500<(s-1000*km)*sign<140000)
                if ahead:
                    d,name=ahead[0]
                    guides.append([y,x,sign*(b[0]-a[0]),sign*(b[1]-a[1]),ref, intl.get(a,''),name,round(d/1000)])
        km+=5
    print(ref,int(ds[path[-1]]/1000),len(targets))
# Reverse shortest paths along each numbered road to its nearest town approach.
# Keep both carriageways separate and only sample vertices for the runtime lookup.
links=defaultdict(list)
for w in ways:
    t=w['tags']
    for ref in re.split('[;/]',t['ref']+';'+t.get('int_ref','')):
        ref=ref.replace(' ','').replace('-','')
        if re.fullmatch('[MRE][0-9]+',ref):links[ref].append(w)
paths=defaultdict(list)
for ref,group in sorted(links.items()):
    rev=defaultdict(dict);samples=set();points=set()
    for w in group:
        line=[(p['lat'],p['lon']) for p in w['geometry']]
        one=w['tags'].get('oneway','yes' if w['tags']['highway']=='motorway' else 'no')
        points.update(line);samples.update([line[0],line[-1]])
        since=0
        for a,b in zip(line,line[1:]):
            l=dist(a,b);since+=l
            if since>=350:samples.add(b);since=0
            if one!='-1':rev[b][a]=l
            if one not in ('yes','1','true'):rev[a][b]=l
    index=defaultdict(list)
    for p in points:index[int(p[0]*25),int(p[1]*25)].append(p)
    for y,x,name,_,kind,pop in towns:
        if kind=='village' and pop<3000:continue
        close=[p for i in range(int(y*25)-1,int(y*25)+2) for j in range(int(x*25)-1,int(x*25)+2)
               for p in index.get((i,j),()) if dist(p,(y,x))<=2600]
        if not close:continue
        nearest=min(dist(p,(y,x)) for p in close)
        costs={p:0 for p in close if dist(p,(y,x))<nearest+75}
        queue=[(0,p) for p in costs];heapq.heapify(queue)
        while queue:
            d,p=heapq.heappop(queue)
            if d!=costs[p]:continue
            if p in samples and d>1500:
                paths[ref+'|'+name].append([round(p[0],6),round(p[1],6),round(d)])
            for q,length in rev.get(p,{}).items():
                if d+length<costs.get(q,160000):
                    costs[q]=d+length;heapq.heappush(queue,(d+length,q))
source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright'
base=Path('server/data')
(base/'az_guides.json').write_bytes(json.dumps(dict(source=source,towns=sorted(towns),guides=guides),ensure_ascii=False,separators=(',',':')).encode())
(base/'az_km.bin').write_bytes(gzip.compress(json.dumps(dict(source=source,cells=cells)).encode(),mtime=0))
(base/'az_paths.bin').write_bytes(gzip.compress(json.dumps(dict(source=source,paths=paths),ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
print(len(paths),'route-town pairs')
print(len(towns),len(guides),sum(map(len,cells.values())))
