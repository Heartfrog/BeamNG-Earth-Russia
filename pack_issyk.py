"""Save the three Overpass JSON responses below in .runtime before packing.

lakesites.json
[out:json][timeout:90][bbox:40.52,75.62,42.99,80.36];(
nwr["tourism"~"^(hotel|guest_house|chalet|alpine_hut|camp_site|camp_pitch|resort|holiday_village|wilderness_hut|hostel|motel)$"];
nwr["building"~"^(yurt|ger|hotel|chalet|bungalow)$"];
nwr["leisure"~"^(resort|beach_resort)$"];
nwr["name"~"yurt|юрт|боз үй|боз уй|пансионат|санатор",i];
nwr["camp_site"="yurt"];
);out center;
lakeways.json
[out:json][timeout:90][bbox:40.52,75.62,42.99,80.36];(
way["tourism"~"^(hotel|chalet|alpine_hut|camp_site|resort|holiday_village)$"];
way["leisure"~"^(resort|beach_resort)$"];
way["name"~"yurt|юрт|боз үй|боз уй|пансионат|санатор",i];
way["building"~"^(yurt|ger|hotel|chalet|bungalow)$"];
);out geom;
lakebeach.json
[out:json][timeout:60];way["natural"="beach"](42.06,76.10,42.8,78.45);out geom;
lakering.json
[out:json][timeout:80];(way["natural"="water"]["name"~"Issyk|Ысык|Иссык",i](42.05,76.1,42.82,78.49);rel["natural"="water"]["name"~"Issyk|Ысык|Иссык",i](42.05,76.1,42.82,78.49););out geom;
"""
from pathlib import Path
import sys,json,gzip,math
sys.path.insert(0,'.runtime/server')
import kyrgyzstan as kg

def rows(name):
    d=json.loads(Path('.runtime/'+name+'.json').read_bytes())
    assert not d.get('remark'),d.get('remark')
    return d['elements']

def xy(p):return [p['lon'],p['lat']]

def coast():
    lake=next(w for w in rows('lakering') if w['id']==1082659)
    parts=[[xy(p) for p in w['geometry']] for w in lake['members'] if w['role']=='outer']
    ring=parts.pop()
    while parts:
        i=next(i for i,v in enumerate(parts) if ring[-1] in (v[0],v[-1]))
        v=parts.pop(i)
        if v[0]!=ring[-1]:v.reverse()
        ring.extend(v[1:])
    assert ring[0]==ring[-1] and len(ring)>10000
    return [[round(x*1e7),round(y*1e7)] for x,y in ring]

def shade_sites(resorts,shore):
    """Sample mapped resort beaches inland of the actual coast, then check again at tile time."""
    import numpy as np,rusigns
    scale=np.array([82200.,111100.])
    edge=np.array(shore)*1.e-7*scale
    # Positive winding has land to the right of each coastline segment.
    if np.sum(edge[:-1,0]*np.diff(edge[:,1]))<0:edge=edge[::-1]
    holiday=[np.array(r)*scale for _,r in resorts]
    sample=[]
    for w in rows('lakebeach'):
        g=w.get('geometry',[])
        if len(g)<4 or g[0]!=g[-1] or w['tags'].get('access') in ('no','private'):continue
        poly=np.array(list(map(xy,g[:-1])))*scale
        low=poly.min(0);high=poly.max(0)
        if min(high-low)<7:continue
        near=[r for r in holiday if np.all(r.min(0)<high+185) and np.all(r.max(0)>low-185)]
        if not near:continue
        for i in np.flatnonzero(((edge>=low-35)&(edge<=high+35)).all(1)):
            u=edge[(i+2)%len(edge)]-edge[i-2]
            if np.linalg.norm(u)<2:continue
            u/=np.linalg.norm(u)
            inland=np.array([u[1],-u[0]])
            for dist in (13,21,9):
                p=edge[i]+dist*inland
                if np.any(p<low+3) or np.any(p>high-3):continue
                if any(np.linalg.norm(c-p)<25 for c,_,_ in sample):continue
                if not all(rusigns.in_ring(p+[x,y],poly) for x in (-3,0,3) for y in (-3,0,3)):continue
                if not any(rusigns.in_ring(p,r) or np.min(np.linalg.norm(p-r,axis=1))<185 for r in near):continue
                if rusigns.in_ring(p,edge):continue
                sample.append((p,-u,w['id']))
                break
    return sorted([[float(y),float(x),i,0,list(u)] for p,u,i in sample for x,y in [p/scale]])

def pack():
    def local(p):
        return kg.zone(p['lat'],p['lon']) in ('Karakol','Issyk-Kul','Naryn') and p['lon']>75.8
    def skip(t):
        return t.get('access') in ('no','private') or t.get('building') in ('ruins','construction') or t.get('disused')=='yes'
    def names(t):return ' '.join(v.lower() for k,v in t.items() if k.split(':')[0]=='name')
    def yurt(t):
        return any(q in names(t) for q in ('yurt','юрт','боз үй','боз уй')) or t.get('camp_site')=='yurt'
    resorts=[];examples=[];boundaries={}
    for w in rows('lakeways'):
        g=w.get('geometry',[]);t=w['tags'];i=w['id']
        if skip(t) or len(g)<4 or g[0]!=g[-1] or not all(map(local,g)):continue
        r=list(map(xy,g[:-1]))
        if t.get('building'):
            if i in (305662316,309707844,195721188,285908976) or (t['building']=='ger' and not any(q[1]=='ger' for q in examples)):
                examples.append([i,t['building'],r])
        elif t.get('tourism')=='camp_site' and yurt(t):boundaries[i]=r
        elif (t.get('leisure') in ('resort','beach_resort') or t.get('tourism') in ('resort','holiday_village') or
              any(v in names(t) for v in ('пансионат','санатори'))):
            if all(42.08<y<42.78 and 76.12<x<78.42 for x,y in r):resorts.append([i,r])
    sites=[];camps=[];singles=[]
    for w in rows('lakesites'):
        t=w['tags'];p=w.get('center',w);i=w['id']
        if skip(t) or not local(p):continue
        key=w['type'][0]+str(i)
        y,x=p['lat'],p['lon']
        kind=t.get('tourism')
        if t.get('building') in ('ger','yurt'):
            tag='felt'
            singles.append([y,x,i,1,[]])
        elif yurt(t) and (kind in ('guest_house','alpine_hut','chalet','camp_site','wilderness_hut','hotel','hostel') or t.get('camp_site')=='yurt'):
            camps.append([y,x,i,4+i%4,boundaries.get(i,[])])
            continue
        elif kind in ('hotel','guest_house','chalet','alpine_hut','wilderness_hut','hostel','motel') or t.get('building') in ('hotel','chalet','bungalow'):
            tag='hotel' if kind in ('hotel','motel') or t.get('building')=='hotel' else 'lodge'
            if 'санатори' in names(t):tag='spa'
        else:continue
        sites.append([y,x,tag,key])
    # Do not duplicate a camp node if individual yurts are already mapped nearby.
    stops=singles[:]
    for row in sorted(camps,key=lambda r:(not r[4],r[2])):
        y,x,i,n,r=row
        if all(math.hypot((y-a)*111100,(x-b)*82200)>45 for a,b,*_ in stops):stops.append(row)
    print(len(sites),'building candidates,',len(resorts),'resorts,',len(singles),'yurts,',len(stops)-len(singles),'camps',[(q[0],q[1]) for q in examples])
    assert resorts and camps and singles
    edge=coast()
    beach=shade_sites(resorts,edge)
    print(len(beach),'shade sites across',len(set(p[2] for p in beach)),'beaches')
    d=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',
           sites=sorted(sites),resorts=resorts,camps=sorted(stops),coast=edge,beach=beach,examples=examples)
    Path('server/data/kg_issyk.bin').write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':pack()
