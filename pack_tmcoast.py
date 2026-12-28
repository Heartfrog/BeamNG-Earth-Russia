"""Bake the two public Overpass extracts into compact coastal placement candidates.
Requires Shapely 2 and numpy at build time only. Query results go in .runtime/.
"""
from pathlib import Path
from collections import Counter
import json,math
import numpy as np
from shapely.geometry import Point,LineString,Polygon
from shapely import STRtree

MAIN="""[out:json][timeout:145][bbox:39.927,52.766,40.102,53.097];(way[building];nwr[tourism~"hotel|resort|guest_house|apartment|chalet"];nwr[man_made~"crane|pier|quay|breakwater"];nwr[industrial];nwr[landuse~"port|industrial"];nwr[harbour];nwr[natural~"coastline|beach"];nwr[leisure~"marina|beach_resort"];way[highway~"primary|secondary|tertiary|pedestrian|promenade"];);out geom;"""
DETAIL="""[out:json][timeout:90][bbox:39.933,52.800,40.027,53.062];(nwr[leisure~"swimming_pool|water_park|park"];nwr[amenity~"shelter|restaurant|cafe|fountain"];nwr[landuse=railway];nwr["seamark:type"];nwr[port];nwr["building:part"];way[highway~"footway|cycleway|service|residential|unclassified"];way[railway=rail];way[waterway];way[natural=water];);out geom;"""
SOURCE='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'
def xy(a):return (np.array(a)-[40,53])[...,::-1]*[85400,111100]
def ll(a):return (np.asarray(a)/[85400,111100])[...,::-1]+[40,53]
def geometry(e):
    if e['type']=='node':src=[e]
    elif e['type']=='way':src=e['geometry']
    else:src=max((m['geometry'] for m in e['members'] if m['role']=='outer' and 'geometry' in m),key=len,default=[])
    return xy([[p['lat'],p['lon']] for p in src if 'lat' in p]) if src else np.empty((0,2))

def bake(main,detail):
    rows={(e['type'],e['id']):e for e in main+detail}
    hotels=[];coast=[];beaches=[];pools=[];roads=[];walks=[];cranes=[];piers=[];buildings=[];beacons=[]
    for key,e in sorted(rows.items()):
        t=e.get('tags',{})
        p=geometry(e)
        if not len(p):continue
        c=(p.max(0)+p.min(0))/2
        if t.get('man_made')=='crane':cranes.append(c)
        if t.get('man_made')=='lighthouse':beacons.append(c)
        if len(p)<2:continue
        line=LineString(p)
        if t.get('natural')=='coastline':coast.append(line)
        if t.get('man_made')=='pier':piers.append(line)
        if t.get('highway') in ('footway','pedestrian','cycleway'):walks.append(line)
        elif 'highway' in t or 'railway' in t:roads.append(line)
        if len(p)<4 or not np.allclose(p[0],p[-1]):continue
        poly=Polygon(p).buffer(0)
        if poly.area<1:continue
        if t.get('natural')=='beach':beaches.append(poly)
        if t.get('leisure')=='swimming_pool':pools.append(poly)
        if 'building' not in t:continue
        buildings.append(poly)
        if t.get('tourism')=='hotel' and poly.area>300:
            name=t.get('name:tk',t.get('name','')).split(' Myhmanhanasy')[0].split(' Oteli')[0]
            hotels.append([key[1],name,*np.round(ll(c),7),round(poly.area),int(t.get('building:levels',0))])
    hotels.sort()
    assert 0<len(hotels)<=29
    blocked=STRtree(buildings+pools+roads+walks+piers+coast)
    shore=STRtree(coast)
    reserved=[];sites=[]
    def add(k,c,u,r,margin=1):
        y,x=ll(c)
        if not (39.929<y<40.03 and (52.80<x<52.89 or 52.94<x<53.051)):return
        p=Point(c)
        if len(blocked.query(p,predicate='dwithin',distance=r+margin)):return
        if any(np.linalg.norm(c-q)<r+s+1.2 for q,s in reserved):return
        reserved.append((c,r))
        sites.append([k,round(y,7),round(x,7),round(math.degrees(math.atan2(u[1],u[0])),2)])
    def nearest(p):
        line=coast[shore.nearest(p)]
        return line,line.project(p)
    def sample(line,d):
        c=np.array(line.interpolate(d).coords[0])
        v=np.array(line.interpolate(min(line.length,d+3)).coords[0])-line.interpolate(max(0,d-3)).coords[0]
        return c,v/max(.001,np.linalg.norm(v))
    def normal(u):return np.array([-u[1],u[0]])
    for c in cranes:
        line,d=nearest(Point(c))
        p,u=sample(line,d)
        add('gantry' if ll(c)[1]<53.035 else 'dock',c,u,13.5)
    for c in beacons:add('light',c,[1,0],2)
    for line in coast:
        for d in np.arange(12,line.length-10,20):
            p,u=sample(line,d)
            y,x=ll(p)
            if 53.026<x<53.032 and 40.001<y<40.004:
                for h in (54,83,112,141):
                    add('boxes',p+h*normal(u),u,8.7,4)
            if 53.038<x<53.043 and 40.002<y<40.004:
                for h in (51,85):add('boxes',p+h*normal(u),u,8.7,4)
            if x>52.89:continue
            for h in (18,38):
                c=p+h*normal(u)
                if not any(a.contains(Point(c).buffer(5)) for a in beaches):continue
                j=int(d/20)
                kind=('cabana' if j%6==0 else 'shade') if h==18 else ('boards' if j%5==0 else 'palm')
                add(kind,c,u,4.6)
    for pool in pools:
        if pool.area<120 or ll(pool.centroid.coords[0])[1]>52.89:continue
        edge=pool.minimum_rotated_rectangle.exterior
        for t in (.18,.68):
            p,u=sample(edge,t*edge.length)
            v=normal(u)
            if (p-pool.centroid.coords[0])@v<0:v=-v
            add('shade',p+v*6,u,4.2)
    # Alternate lights, benches and palms beside shoreline paths, with space for pedestrians.
    for line in walks:
        for d in np.arange(10,line.length-7,19):
            c,u=sample(line,d);y,x=ll(c)
            if not (52.809<x<52.881 or 52.958<x<53.01):continue
            near,dist=nearest(Point(c))
            p=np.asarray(near.interpolate(dist).coords[0])
            gap=np.linalg.norm(c-p)
            if not 9<gap<(170 if x<52.89 else 62):continue
            if (p-c)@normal(u)>0:u=-u
            kind=('palm','seat','palm','lamp')[int(d/19)%4] if x<52.89 else ('seat','lamp')[int(d/19)%2]
            add(kind,c+normal(u)*4.4,u,2.55)
    return dict(source=SOURCE,hotels=hotels,sites=sites)

if __name__=='__main__':
    data=bake(*(json.loads(Path('.runtime/'+f+'.json').read_bytes())['elements'] for f in ('tmsea96','tmcoast96')))
    print(len(data['hotels']),Counter(row[0] for row in data['sites']))
    Path('server/data/tmcoast.json').write_bytes((json.dumps(data,ensure_ascii=False)+'\n').encode())
