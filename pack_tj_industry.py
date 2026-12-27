"""Offline works index. Save PREFIX + each Overpass query as .runtime/<key>.json.
© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright
"""
import math,random,json,gzip,sys,re
from collections import Counter
from pathlib import Path
from shapely import Polygon,Point,LineString
from shapely.affinity import rotate,translate,scale
sys.path[:0]=['server','.runtime/server']
import russian
PREFIX="[out:json][timeout:155];area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.t;"
QUERIES={
  "tjindustry": "(way(area.t)[landuse~\"^(industrial|quarry|farmyard)$\"];way(area.t)[\"abandoned:landuse\"=industrial];way(area.t)[man_made~\"^(works|mineshaft|water_works|pumping_station)$\"];way(area.t)[building~\"^(barn|farm_auxiliary|cowshed|stable|farm|industrial|warehouse|ruins|silo|manufacture)$\"];way(area.t)[power~\"^(plant|generator)$\"];way(area.t)[waterway=dam];);out geom;",
  "tjplant": "(node(area.t)[man_made~\"^(works|mineshaft|water_works|pumping_station|silo)$\"];node(area.t)[power~\"^(plant|generator)$\"];relation(area.t)[power=plant];relation(area.t)[landuse~\"^(industrial|quarry|farmyard)$\"];nwr(area.t)[industrial~\"aluminium|aluminum|mine|cement|cotton|quarry\"];nwr(area.t)[name~\"пахтатозакун|пахта тозакун|корхонаи пахта|хлопкоочист|хлопкозавод|семент|цемент|талько|талко|алюмин|насосная станция|пойгоҳи обкаш\",i];);out center;",
  "tjcrest": "(way(area.t)[waterway=dam]->.d;way(around.d:65)[highway];way(area.t)[\"abandoned:building\"];way(area.t)[\"disused:building\"];way(area.t)[\"abandoned:industrial\"];way(area.t)[industrial][disused=yes];way(area.t)[landuse=industrial][name~\"заброш|бывш|партофт|собиқ|abandoned|derelict\",i];way(area.t)[building=industrial][ruins=yes];);out geom;"
}
def read(k):
    raw=json.loads(Path('.runtime/'+k+'.json').read_bytes())
    if raw.get('remark'):raise ValueError(raw['remark'])
    return raw['elements']

def classify(t):
    name=' '.join(t.get(k,'') for k in ('name','name:tg','name:ru','name:en','industrial','resource','product')).lower()
    land=t.get('landuse')
    if 'abandoned' in name or t.get('abandoned:landuse')=='industrial' or t.get('abandoned:building') in ('industrial','factory','warehouse'):return 'ruin'
    if t.get('plant:source')=='hydro' or t.get('generator:source')=='hydro':return 'hydro'
    if t.get('man_made')=='pumping_station':
        return 'pump' if (t.get('substance') or t.get('pumping_station') or t.get('type')) in ('irrigation','water') else ''
    if t.get('man_made')=='mineshaft' or t.get('industrial')=='mine':return 'mine'
    if land=='quarry':return 'quarry'
    if t.get('industrial')=='aluminium_smelting':return 'potline'
    if re.search('семент|цемент|cement',name) and 'блок' not in name and 'администр' not in name:return 'cement'
    if re.search('пахтатозакун|пахта тозакун|корхонаи пахта|хлопкоочист|хлопзавод|хлопкозавод|cotton',name):return 'cotton'
    if land=='farmyard':return 'farm'
    if t.get('power') or t.get('industrial') in ('communication','electrical','scrap_yard') or t.get('man_made')=='wastewater_plant':return ''
    if land=='industrial' and (t.get('man_made')=='works' or t.get('industrial')=='factory' or re.search('завод|корхона|фабрик|factory',name)):return 'factory'
    return ''

def polygon(r):
    if len(r['nodes'])<4 or r['nodes'][0]!=r['nodes'][-1]:return
    poly=Polygon([(p['lon'],p['lat']) for p in r['geometry']])
    if not poly.is_valid:poly=poly.buffer(0)
    if poly.is_empty or poly.geom_type!='Polygon':return
    return poly

def inside(y,x):return russian.borders().at(y,x)=='TJ'
def metric(y):return 111195*math.cos(math.radians(y))

def build():
    from tjindustry import SIZES
    ways=read('tjindustry');extra=read('tjcrest');pins=read('tjplant')
    areas=[];sites=[];jobs=[];crests=[];seen=set()
    roads=[LineString([(p['lon'],p['lat']) for p in r['geometry']]) for r in extra if 'highway' in r['tags'] and
           r['tags']['highway'] not in ('steps','footway','path','construction','proposed','cycleway')]
    def add(y,x,kind,key,yaw=0):
        if inside(y,x):jobs.append([round(y,7),round(x,7),kind,key,round(yaw,6),0])
    for r in ways+extra:
        key=r['id']
        if key in seen:continue
        seen.add(key)
        t=r['tags'];kind=classify(t)
        if not kind and t.get('waterway')!='dam' and t.get('building')!='ruins':continue
        poly=polygon(r)
        if poly is None:continue
        x,y=poly.centroid.coords[0]
        if not inside(y,x):continue
        if t.get('waterway')=='dam':
            if not t.get('name') or t.get('construction') or t.get('proposed'):continue
            pieces=[]
            for line in roads:
                if not poly.intersects(line):continue
                cut=line.intersection(poly)
                for part in getattr(cut,'geoms',[cut]):
                    if part.geom_type=='LineString' and part.length>.00035:pieces.append(part)
            if pieces:
                path=max(pieces,key=lambda p:p.length)
                crests.append([key,[[a,b] for b,a in path.coords]])
            continue
        if t.get('building')=='ruins':
            if t.get('landuse')=='industrial':kind='ruin'
            else:continue
        if t.get('building') and not t.get('landuse'):
            sites.append([y,x,kind]);continue
        xs=metric(y)
        local=scale(translate(poly,-x,-y),xfact=xs,yfact=111195,origin=(0,0))
        if local.area<30:continue
        areas.append([kind,key,[[round(a,7),round(b,7)] for a,b in poly.exterior.coords]])
        rng=random.Random(key)
        rect=list(local.minimum_rotated_rectangle.exterior.coords)
        dx,dy=max([(a-c,b-d) for (a,b),(c,d) in zip(rect,rect[1:])],key=lambda d:math.hypot(*d))
        yaw=math.atan2(dy,dx)
        site=rotate(local,-yaw,origin=(0,0),use_radians=True)
        l,b,R,T=site.bounds
        pattern={'farm':['collective','machinery','barn','silos','machinery'] if site.area>11500 else ['machinery','barn'],
                 'potline':['potline','potline','grid','potline','potline','stack','factory','potline'],
                 'factory':['factory','shed','stack'],'hydro':['hydro','grid','hydro'],
                 'pump':['pump'],'cement':['cement','stack','silos'],'cotton':['cotton','bales','barn','bales'],
                 'quarry':['crusher','heap','heap'],'mine':['headframe','crusher','heap'],'ruin':['ruin','heap']}[kind]
        if kind=='farm' and site.area<1050 and key%4:continue
        used=[]
        for i,k in enumerate(pattern):
            A,B,_=SIZES[k]
            if (R-l)<2*A+1 or (T-b)<2*B+1:continue
            for j in range(28):
                X,Y=(0,0) if j==0 and i==0 else (rng.uniform(l+A,R-A),rng.uniform(b+B,T-B))
                if any(abs(X-u)<w+A+4 and abs(Y-v)<d+B+4 for u,v,w,d in used):continue
                if not site.contains(Polygon([(X+a,Y+c) for a,c in ((-A,-B),(A,-B),(A,B),(-A,B))])):continue
                ex=X*math.cos(yaw)-Y*math.sin(yaw);ny=Y*math.cos(yaw)+X*math.sin(yaw)
                add(y+ny/111195,x+ex/xs,k,key,yaw);used.append((X,Y,A,B));break
            if kind=='farm' and site.area<4200 and used:break
    for r in pins:
        t=r['tags'];kind=classify(t)
        if r['type']=='way' and r['id'] in seen:continue
        if 'highway' in t or 'public_transport' in t:continue
        p=r.get('center',r);y,x=p['lat'],p['lon']
        if not inside(y,x):continue
        if kind in ('pump','cement','cotton','hydro','mine') and (t.get('man_made') or t.get('power') or t.get('industrial')):
            sites.append([y,x,kind])
            if not any(abs(y-a)<.0005 and abs(x-b)<.0007 and k==kind for a,b,k,*_ in jobs):
                add(y,x,'headframe' if kind=='mine' else kind,r['id'])
    # Do not duplicate Pamir micro-hydro plants already covered by v75.
    jobs=[r for r in jobs if not (r[2] in ('hydro','grid') and r[1]>70.24 and r[0]<39.49)]
    print('areas',Counter(k for k,*_ in areas),'sites',Counter(s[2] for s in sites))
    print('jobs',Counter(s[2] for s in jobs),'crests',[(r[0],len(r[1])) for r in crests])
    out=dict(source='© OpenStreetMap contributors, ODbL 1.0',areas=areas,sites=sorted(sites),jobs=sorted(jobs),crests=crests)
    Path('server/data/tj_industry.bin').write_bytes(gzip.compress(json.dumps(out,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':build()
