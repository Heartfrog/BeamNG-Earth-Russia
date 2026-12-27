"""Compile OSM GBAO data. Save each query as <key>.json with [out:json][timeout:150]; prepended."""
from pathlib import Path
import gzip,json,math,sys
import numpy as np
import shapely as sh

QUERIES={
    "pamborder": "rel[\"ISO3166-2\"=\"TJ-GB\"];out geom;",
    "pamsites": "area[\"ISO3166-2\"=\"TJ-GB\"]->.p;(nwr(area.p)[\"place\"~\"^(village|hamlet|town|city|isolated_dwelling)$\"];nwr(area.p)[amenity~\"^(fuel|marketplace|townhall|public_building)$\"];nwr(area.p)[\"shop\"~\"^(kiosk|convenience|general|greengrocer|supermarket)$\"];nwr(area.p)[office=government];nwr(area.p)[tourism=camp_site];nwr(area.p)[\"building\"~\"^yurt$|^ger$|ruins|abandoned\"];nwr(area.p)[\"generator:source\"=hydro];nwr(area.p)[\"plant:source\"=hydro];nwr(area.p)[\"abandoned:building\"];nwr(area.p)[\"disused:building\"];nwr(area.p)[name~\"ГЭС|НБО|юрта|yurt\",i];);out center;",
    "pamways": "area[\"ISO3166-2\"=\"TJ-GB\"]->.p;(way(area.p)[bridge][highway~\"^(footway|path|steps|pedestrian)$\"];way(area.p)[waterway~\"^(ditch|canal|drain)$\"];way(area.p)[amenity=marketplace];);out geom;",
    "pamriver": "area[\"ISO3166-2\"=\"TJ-GB\"]->.p;(way(area.p)(36.49,70.1,39.45,73.18)[waterway=river];);out geom;",
    "pamwork": "area[\"ISO3166-2\"=\"TJ-GB\"]->.p;(way(area.p)(36.6,72.6,39.5,75.2)[building~\"industrial|manufacture|warehouse|government|civic|public|office|commercial|retail|yes\"][name];way(area.p)(36.6,72.6,39.5,75.2)[landuse~\"industrial|brownfield\"];way(area.p)(36.6,72.6,39.5,75.2)[building~\"industrial|warehouse|hangar|factory|government|civic\"];way(38.174,73.973,38.176,73.9755)[building];way(area.p)[\"plant:source\"=hydro];);out geom;",
    "pameast": "rel(3281933);out geom;"
}

def coords(e):
    return [(p['lon'],p['lat']) for p in e['geometry']]

def boundary(el):
    line=sh.line_merge(sh.MultiLineString([coords(m) for m in el['members'] if m['role']=='outer']))
    assert line.is_ring
    return sh.Polygon(line)

def scan(poly):
    # Store only crossings for each 22 m scanline. Parity gives membership.
    x,y=np.array(poly.exterior.coords).T
    ix=[]
    for a,b,c,d in zip(x,y,x[1:],y[1:]):
        if b>d:a,b,c,d=c,d,a,b
        for j in range(math.ceil((b-36)*5000-.5),math.ceil((d-36)*5000-.5)):
            lon=a+(36+(j+.5)/5000-b)*(c-a)/(d-b)
            ix.append(j*10**7+round((lon-70)*1e6))
    assert len(ix)%2==0
    return sorted(ix)

def build(folder):
    def load(key):
        d=json.loads((folder/(key+'.json')).read_bytes())
        assert 'remark' not in d,d.get('remark')
        return d['elements']
    region=boundary(load('pamborder')[0]);east=boundary(load('pameast')[0])
    sh.prepare(region);sh.prepare(east)
    trade=[];stops=[];bridges=[];trees=[];market=[];villages=[];industry=[]
    def add(y,x,k,key,stop=False):
        trade.append([y,x,k,key])
        if stop:stops.append([y,x,k,int(key[1:])])
    for e in load('pamsites'):
        p=e.get('center',e);y,x=p['lat'],p['lon'];t=e['tags'];key=e['type'][0]+str(e['id'])
        if not sh.contains_xy(region,x,y):continue
        high=sh.contains_xy(east,x,y)
        if 'place' in t:
            if not high:villages.append([x,y])
            continue
        name=t.get('name','').lower()
        if high:
            if t.get('building') in ('ger','yurt') or 'yurt' in name or 'юрта' in name:add(y,x,'felt',key,True)
            elif t.get('amenity')=='fuel':add(y,x,'fuel',key,True)
            elif t.get('office')=='government' or t.get('amenity') in ('public_building','townhall'):add(y,x,'office',key)
            elif 'shop' in t:add(y,x,'container',key,True)
            elif t.get('building')=='ruins' or 'disused:building' in t or 'abandoned:building' in t:add(y,x,'derelict',key)
        elif t.get('plant:source')=='hydro' or t.get('generator:source')=='hydro':
            add(y,x,'hydro',key,True)
    for e in load('pamwork'):
        t=e['tags']
        if t.get('landuse') in ('industrial','brownfield') and 'power' not in t:
            industry.append(coords(e))
    scale=np.array([87700.,111000.])
    towns=sh.STRtree(sh.points(np.array(villages)*scale))
    for e in load('pamways')+load('pamriver'):
        t=e['tags'];points=np.array(coords(e));key=e['id']
        if key==542438501:market=points.tolist()
        if points[:,0].min()>73.1:continue
        if 'bridge' in t and t['bridge']!='no' and t.get('access')!='private':
            a,b=points[0]*scale,points[-1]*scale
            chord=np.linalg.norm(b-a)
            if 3.8<chord<46 and sh.LineString(points*scale).length<chord*1.045:
                if sh.contains_xy(region,*points.T).all() and not sh.contains_xy(east,*points.T).any():
                    bridges.append([key,*points[0],*points[-1]])
        if t.get('waterway') not in ('river','ditch','canal') or t.get('tunnel'):continue
        line=sh.LineString(points*scale)
        if line.length<13:continue
        river=t['waterway']=='river'
        step=14 if river else 10
        samples=np.arange(6,line.length-2,step)
        p=sh.line_interpolate_point(line,samples)
        ids=np.unique(towns.query(p,predicate='dwithin',distance=650 if river else 420)[0])
        if not len(ids):continue
        xy=sh.get_coordinates(p[ids])
        delta=sh.get_coordinates(sh.line_interpolate_point(line,samples[ids]+1))-xy
        for j,a,d in zip(ids,xy,delta):
            if (key+j//6)%3==0:continue
            offset=(13 if river else 2.15)*(-1 if (key+j//8)%2 else 1)
            x,y=(a+offset*np.array([-d[1],d[0]]))/scale
            if sh.contains_xy(region,x,y) and not sh.contains_xy(east,x,y):
                trees.append([round(y,6),round(x,6),int((key+j*31)%1000)])
    data=dict(region=scan(region),east=scan(east),trade=sorted(trade),stops=sorted(stops),trees=sorted(trees),
              bridges=bridges,market=market,villages=villages,industry=industry)
    print({k:len(v) for k,v in data.items()})
    assert all(data.values())
    Path('server/data/tj_pamir.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':build(Path(sys.argv[1] if len(sys.argv)>1 else '.runtime'))
