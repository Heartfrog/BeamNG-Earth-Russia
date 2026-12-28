"""Build offline Kyrgyz direction signs. Save the results of PREFIX + each query
as .runtime/kg<key>.json after running prepare.py. Map data © OpenStreetMap
contributors under ODbL 1.0, https://www.openstreetmap.org/copyright
"""
from pathlib import Path
from collections import defaultdict
import sys,json,gzip,heapq,math,re
sys.path[:0]=['server','.runtime/server']
import kgrefs as kg,russian

PREFIX='[out:json][timeout:150];area["ISO3166-1"="KG"][admin_level=2]->.kg;'
QUERIES={
    "notices": '(nwr(area.kg)[aeroway=terminal];nwr(area.kg)[tourism~"museum|attraction|gallery"]["name:ky"]["name:ru"];nwr(area.kg)[historic]["name:ky"]["name:ru"];nwr(area.kg)[name~"Бурана|Таш-Рабат|Сулайман-Тоо|Бураны|Таш Рабат|Сулейман-Тоо",i][historic];way(area.kg)[highway][destination~"аэропорт|аба майдан|airport",i];);out center;',
    "towns": "(node(area.kg)[place~\"^(city|town|village)$\"][name];node(area.kg)[highway=milestone];nwr(area.kg)[tourism~\"^(attraction|museum)$\"][name];nwr(area.kg)[historic~\"^(monument|archaeological_site|castle)$\"][name];nwr(area.kg)[aeroway=aerodrome][iata];);out center;",
    "ways": "way(area.kg)[highway~\"^(motorway|trunk|primary|secondary)$\"][ref];out geom;"
}

def read(k):
    d=json.loads(Path('.runtime/kg'+k+'.json').read_bytes())
    if d.get('remark'):raise ValueError(d['remark'])
    return d['elements']

def save(k,**fields):
    obj={'source':'© OpenStreetMap contributors, ODbL 1.0',**fields}
    Path('server/data/kg_'+k+'.bin').write_bytes(gzip.compress(
        json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))

def cell(p):return '%d:%d'%(p[0]*10,p[1]*10)
def inside(p):return russian.borders().at(*p)=='KG'
def metres(a,b):
    return 111195*math.hypot(a[0]-b[0],math.cos(math.radians((a[0]+b[0])/2))*(a[1]-b[1]))

def cyr(s):
    s=kg.upper(s).replace('–','-')
    return s if re.fullmatch('[А-ЯЁҢӨҮ .«»0-9-]+',s) else ''

def build():
    towns=[];sites=[];km=defaultdict(list);terminals=[]
    # Short bilingual display labels for mapped landmarks whose names lack one language.
    landmark={
        ('way',163524875):('БУРАНА МУНАРАСЫ','БАШНЯ БУРАНА'),
        ('way',353624535):('ТАШ-РАБАТ','КАРАВАН-САРАЙ ТАШ-РАБАТ'),
        ('node',1842876338):('СУЛАЙМАН-ТОО МУЗЕЙИ','МУЗЕЙ СУЛАЙМАН-ТОО'),
        ('way',1157862293):('ЖОМОК КАНЬОНУ','КАНЬОН «СКАЗКА»'),
        ('way',1121189373):('ЧОЛПОН-АТА ПЕТРОГЛИФТЕРИ','ПЕТРОГЛИФЫ ЧОЛПОН-АТЫ'),
        ('node',1838595735):('ЧЫҢГЫЗ АЙТМАТОВДУН МУЗЕЙИ','МУЗЕЙ ЧИНГИЗА АЙТМАТОВА'),
        ('way',1249244510):('ТОКМОК МУЗЕЙИ','МУЗЕЙ ТОКМОКА')}
    for row in read('towns')+read('notices'):
        c=row.get('center',row)
        p=c['lat'],c['lon']
        if not inside(p):continue
        tag=row['tags']
        ky=cyr(tag.get('name:ky'))
        ru=cyr(tag.get('name:ru'))
        en=kg.upper(tag.get('name:en') or tag.get('name:ky-Latn') or tag.get('int_name'))
        if not re.fullmatch("[A-ZÀ-Ž .’'-]+",en):en=''
        if tag.get('aeroway')=='terminal':
            if all(metres(p,q)>250 for q in terminals):terminals.append(p)
        elif tag.get('highway')=='milestone':
            num=tag.get('distance','')
            if re.fullmatch('[0-9]{1,4}',num):km[cell(p)].append([*p,int(num),row['id']])
        elif tag.get('place') in ('city','town','village'):
            ky=ky or cyr(tag.get('name'))
            if not ky:continue
            towns.append([*p,ky,ru,en,tag['place'],int(re.sub('[^0-9]','',tag.get('population','')) or 0)])
        elif tag.get('tourism') in ('museum','gallery','attraction') or tag.get('historic') in ('castle','archaeological_site','monument'):
            ky,ru=landmark.get((row['type'],row['id']),(ky,ru))
            if ky and ru and ky!=ru and max(len(ky),len(ru))<=40 and all(metres(p,q)>130 for q in sites):
                sites.append([*p,ky,ru])

    guides,paths=route_graph(read('ways'),towns,kg,inside)
    print(len(towns),'places',len(guides),'guides',sum(map(len,km.values())),'km posts',len(sites),'tourist sites')
    save('km',cells=km)
    save('guides',towns=towns,sites=sites,guides=guides,terminals=terminals)
    save('paths',cells=paths)

def route_graph(roads,towns,kg,inside,metro_radius=5500,allow_international=False):
    links=defaultdict(list)
    for way in roads:
        t=way['tags']
        if t.get('access') in ('no','private') or t.get('motor_vehicle')=='no':continue
        for ref in kg.routes(t['ref']):
            if allow_international or not ref.startswith(('E','AH')):links[ref].append(way)
    paths=defaultdict(list);guides=[]
    for ref,ways in sorted(links.items()):
        # Use node IDs to avoid joining grade-separated roads at coincident coordinates.
        rev=defaultdict(dict);xy={};samples=set();index=defaultdict(list);intl={}
        for w in ways:
            t=w['tags'];nodes=w['nodes']
            one=t.get('oneway','yes' if t.get('junction')=='roundabout' or t['highway']=='motorway' else 'no')
            extra=kg.routes(t.get('int_ref',''))
            for n,p in zip(nodes,w['geometry']):xy[n]=(p['lat'],p['lon'])
            samples.update([nodes[0],nodes[-1]])
            length=0
            for a,b in zip(nodes,nodes[1:]):
                l=metres(xy[a],xy[b]);length+=l
                if length>=380:samples.add(b);length=0
                if one!='-1':rev[b][a]=l;intl[a,b]=extra
                if one not in ('yes','true','1'):rev[a][b]=l;intl[b,a]=extra
        for n,(y,x) in xy.items():index[int(y*20),int(x*20)].append(n)
        candidates=[]
        for y,x,name,ru,en,kind,pop in towns:
            if kind=='village' and pop<3000:continue
            close=[n for i in range(int(y*20)-2,int(y*20)+3) for j in range(int(x*20)-2,int(x*20)+3)
                   for n in index.get((i,j),()) if metres(xy[n],(y,x))<(metro_radius if kind=='city' and pop>=2000000 else 5500 if kind=='city' else 2300)]
            if not close:continue
            nearest=min(metres(xy[n],(y,x)) for n in close)
            ds={n:0 for n in close if metres(xy[n],(y,x))<nearest+50}
            queue=[(0,n) for n in ds];heapq.heapify(queue);nxt={}
            while queue:
                d,n=heapq.heappop(queue)
                if ds[n]!=d:continue
                if n in samples and d>=1500:
                    p=xy[n]
                    paths[cell(p)].append([*p,ref,name,round(d)])
                    if d>=9500 and d%10000<720 and (ru or en) and inside(p):
                        q=xy[nxt[n]]
                        if metres(p,q)>1:
                            candidates.append([*p,q[0]-p[0],q[1]-p[1],ref,intl[n,nxt[n]],name,round(d/1000)])
                for prev,l in rev[n].items():
                    if d+l<ds.get(prev,270000):
                        ds[prev]=d+l;nxt[prev]=n;heapq.heappush(queue,(d+l,prev))
        # Keep both directions, but space out boards on each approach.
        used=[]
        for s in sorted(candidates,key=lambda r:r[-1]):
            if any(metres(s,p)<8500 and (s[2]*p[2]+s[3]*p[3]>0 or metres(s,p)<200) for p in used):continue
            used.append(s)
        guides+=used
    return guides,paths

if __name__=='__main__':build()
