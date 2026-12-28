"""Offline Turkmenistan signs. Run extract_tm_guides.py first. OSM / Geofabrik, ODbL."""
from pathlib import Path
import gzip,json,sys,re,zipfile,heapq
from collections import defaultdict
sys.path[:0]=['server','.runtime/server']
import tmrefs as tm,russian
from pack_kg_guides import route_graph,metres,cell
SOURCE='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik'
def read(k):return json.loads(Path('.runtime/tmraw'+k+'.json').read_bytes())
def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def save(key,**fields):
    Path('server/data/tm_'+key+'.bin').write_bytes(gzip.compress(encode(dict(source=SOURCE,**fields)),mtime=0))
def inside(p):return russian.borders().at(*p)=='TM'
def pos(row):return row['lat'],row['lon']
def label(x):
    n=tm.upper(str(x or '').split('(')[0])
    return n if n and re.fullmatch("[A-ZÄÇŽŇÖŞÜÝ0-9 .«»'-]+",n) and re.search('[A-Z]',n) else ''

def express(ways,towns,pins,guides):
    # Follow both directed carriageways independently. Kilometres start at the
    # western end and increase eastward, even on the westbound carriageway.
    xy={};rev=defaultdict(dict);motor={}
    for w in ways:
        t=w['tags'];nodes=w['nodes']
        if t.get('access') in ('private','no') or t.get('motor_vehicle')=='no':continue
        if not inside(pos(w)):continue
        motorway=t['highway']=='motorway'
        one=t.get('oneway','yes' if motorway or t.get('junction')=='roundabout' else 'no')
        for n,q in zip(nodes,w['geometry']):xy[n]=pos(q)
        for a,b in zip(nodes,nodes[1:]):
            length=metres(xy[a],xy[b])
            if one!='-1':rev[b][a]=length
            if one not in ('yes','1','true'):rev[a][b]=length
            if motorway:
                assert a not in motor and one=='yes'
                motor[a]=b
    starts=set(motor)-set(motor.values())
    assert len(starts)==2
    paths=[]
    for a in sorted(starts):
        path=[a]
        while path[-1] in motor:
            path.append(motor[path[-1]])
            assert len(path)<=len(motor)+1
        paths.append(path)
        if xy[path[0]][1]>xy[path[-1]][1]:path=path[::-1]
        d=0;km=1
        for a,b in zip(path,path[1:]):
            p,q=xy[a],xy[b];length=metres(p,q)
            while d+length>=km*1000:
                t=(km*1000-d)/length
                point=[(1-t)*u+t*v for u,v in zip(p,q)]
                if inside(point):pins[cell(point)].append([*point,km,a])
                km+=1
            d+=length
        print('motorway length',round(d/1000,2))
    # Use measured network runs to populated destinations, including the
    # motorway ramps. Give no synthetic route number to this named motorway.
    runs={}
    for y,x,name,ru,en,kind,pop in towns:
        if kind!='city' or name not in {'AŞGABAT','TEJEN','MARY','TÜRKMENABAT'}:continue
        a=min(xy,key=lambda n:metres(xy[n],(y,x)))
        gap=metres(xy[a],(y,x))
        if gap>3000:continue
        ds={n:0 for n in xy if metres(xy[n],(y,x))<gap+300};queue=[(0,n) for n in ds];heapq.heapify(queue);nxt={}
        while queue:
            d,n=heapq.heappop(queue)
            if d!=ds[n]:continue
            for prev,l in rev[n].items():
                if d+l<ds.get(prev,700000):
                    ds[prev]=d+l;nxt[prev]=n;heapq.heappush(queue,(d+l,prev))
        runs[name]=(ds,nxt,x,y)
    tolls=[p[1:3] for p in json.load(gzip.open('server/data/tmawtoban.bin'))['sites'] if p[0]=='toll']
    for path in paths:
        last={};used=-11000;d=0;direction=1 if xy[path[-1]][1]>xy[path[0]][1] else -1
        for a,b in zip(path,path[1:]):
            p,q=xy[a],xy[b];seg=metres(p,q);d+=seg
            # Stand off from vertices, flyover approaches and toll spans.
            if seg<80:continue
            offset=max(40,used+18500-(d-seg))
            if offset>seg-40:continue
            point=[u+(v-u)*offset/seg for u,v in zip(p,q)]
            if any(metres(point,c)<250 for c in tolls):continue
            at=d-seg+offset
            options=[]
            for name,(ds,nxt,lon,lat) in runs.items():
                if nxt.get(a)!=b or (lon-p[1])*direction<=0:continue
                left=ds[a]-offset
                if not 8000<=left<=1.5*metres(point,(lat,lon))+18000:continue
                # Once past the exit do not advertise a detour back to the same city.
                if name in last and abs(last[name]-at-left)>1200:continue
                options.append((left,name))
            if not options:continue
            length,name=min(options)
            last[name]=at+length
            guides.append([*point,q[0]-p[0],q[1]-p[1],'',[],name,round(length/1000)])
            used=at
    print('motorway directions',len(guides))

def build():
    towns=[];sites=[];terminals=[];pins=defaultdict(list);services=defaultdict(list);pasture=[]
    aliases={}
    for row in read('towns'):
        t=row['tags'];p=pos(row)
        if not inside(p):continue
        if t.get('aeroway')=='terminal':
            if re.search('vip|cip|cargo|military|presidential',t.get('name',''),re.I):continue
            if t.get('access') not in ('private','no') and all(metres(p,q)>320 for q in terminals):terminals.append(p)
            continue
        name=label(t.get('name:tk')) or label(t.get('name'))
        if not name:continue
        ru=tm.upper(t.get('name:ru')).split(' (')[0]
        if not re.fullmatch('[А-ЯЁ0-9 .«»-]+',ru):ru=''
        if t.get('place') in ('city','town','village'):
            en=label(t.get('name:en') or t.get('int_name'))
            towns.append([*p,name,ru,en,t['place'],int(re.sub('[^0-9]','',t.get('population','')) or 0)])
            if t['place']!='village':
                for alias in (ru,en,label(t.get('name'))):
                    if alias:aliases[alias]=name
        elif ('tourism' in t or 'historic' in t) and (t.get('name:tk') or name=='KÖNE NUSAÝ') and max(len(name),len(ru))<=40 and all(metres(p,q)>175 for q in sites):
            sites.append([*p,name,ru])
    for row in read('notices'):
        t=row['tags'];p=pos(row)
        k={'fuel':'fuel','hospital':'hospital','restaurant':'food','cafe':'food','motel':'bed','hotel':'bed'}.get(t.get('amenity') or t.get('tourism'))
        if k and inside(p) and t.get('access') not in ('private','no'):services[cell(p)].append([*p,k])
    for row in read('pasture'):
        p=pos(row)
        if inside(p):pasture.append(p)
    links=defaultdict(list)
    for r in read('routes'):
        t=r['tags']
        for i in r['ways']:links[i]+=tm.routes(t['ref'],t.get('network',''))
    roads=read('ways')
    guides=[]
    express(roads,towns,pins,guides)
    selected=[]
    for w in roads:
        t=w['tags']
        if t['highway'].endswith('_link') or not inside(pos(w)):continue
        refs=tm.routes([t.get('ref'),t.get('int_ref'),*links[w['id']]])
        t['ref']=';'.join(v for v in refs if v in tm.MAIN)
        if 'M37' in refs and 'E60' in refs and 'AH5' in refs:refs=[v for v in refs if v in tm.MAIN or v in ('E60','AH5')]
        # Some approaches have international references only.
        if not t['ref'] and refs:t['ref']=refs[0]
        t['int_ref']=';'.join(v for v in refs if v in tm.INTL and v!=t['ref'])
        if t['ref']:selected.append(w)
    signs,paths=route_graph(selected,towns,tm,inside,allow_international=True)
    guides+=signs
    save('guides',towns=towns,sites=sites,terminals=terminals,guides=guides,services=services,pasture=pasture,aliases=aliases)
    save('paths',cells=paths)
    save('km',cells=pins)
    print(len(towns),'towns',len(guides),'boards',sum(map(len,paths.values())),'distances',len(sites),'attractions',
          len(terminals),'terminals',sum(map(len,services.values())),'services',sum(map(len,pins.values())),'kilometres')
    addresses=defaultdict(list)
    for row in read('addr'):
        t=row['tags'];p=pos(row)
        street=tm.street(t.get('addr:street'));num=tm.number(t.get('addr:housenumber'))
        if street and num and inside(p):addresses[cell(p)].append([p[1],p[0],street,num])
    with zipfile.ZipFile('server/data/tm_addresses.bin','w') as z:
        for k,rows in sorted(addresses.items()):
            z.writestr(zipfile.ZipInfo(k),encode(rows),compress_type=zipfile.ZIP_DEFLATED)
        z.comment=SOURCE.encode()
    print(sum(map(len,addresses.values())),'addresses')
if __name__=='__main__':build()
