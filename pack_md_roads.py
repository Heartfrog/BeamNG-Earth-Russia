"""Rebuild the offline Moldova road hints from Geofabrik's Moldova .osm.pbf (OSM, ODbL)."""
import sys,json,zlib
from pathlib import Path
from collections import Counter

def extract(path):
    import osmium
    for f in osmium.FileProcessor(path).with_locations().with_filter(
            osmium.filter.KeyFilter('amenity','highway','landuse','historic','shop')):
        if f.is_relation():continue
        t=f.tags
        if not (t.get('amenity') in ('fuel','cafe','parking','shelter','restaurant')
                or t.get('shop') in ('greengrocer','farm','fruit','vegetables')
                or t.get('historic')=='memorial' or t.get('highway') in
                ('bus_stop','rest_area','services','trunk','primary','secondary','tertiary')
                or t.get('landuse')=='industrial'):continue
        c=[(f.lat,f.lon)] if f.is_node() else [(n.lat,n.lon) for n in f.nodes if n.location.valid()]
        if c:yield f.id,dict(t),c

def pack(rows):
    import shapely as sh
    def metres(c):return [(x*75500,y*111100) for y,x in c]
    industrial=[];roads=[];points=[];quality={}
    for i,t,c in rows:
        if t.get('landuse')=='industrial' and len(c)>3 and c[0]==c[-1]:
            p=sh.Polygon(metres(c))
            if p.area>2500 and p.is_valid:
                industrial.append([[round(y/111100,6),round(x/75500,6)] for x,y in p.simplify(2.).exterior.coords])
            continue
        h=t.get('highway');a=t.get('amenity')
        if h in ('trunk','primary','secondary','tertiary') and len(c)>1:
            roads.append(sh.LineString(metres(c)))
            if t.get('smoothness'):quality[i]=t['smoothness']
            continue
        if t.get('access') in ('private','no','customers') and a=='parking':continue
        if h=='bus_stop':k='bare' if t.get('shelter')=='no' else 'stop'
        elif a=='shelter' and t.get('shelter_type')=='public_transport':k='stop'
        elif h in ('rest_area','services') or (a=='parking' and t.get('parking','surface') in ('surface','layby')):k='bay'
        elif a=='fuel':k='fuel'
        elif a in ('cafe','restaurant'):k='cafe'
        elif t.get('shop') in ('greengrocer','farm','fruit','vegetables'):k='stall'
        elif t.get('historic')=='memorial' and t.get('memorial','') in ('','stone','stele','obelisk','cross'):k='memorial'
        else:continue
        p=sh.Point(metres(c)[0]) if len(c)==1 else sh.LineString(metres(c)).centroid
        points.append((k,p,i))
    tree=sh.STRtree(roads)
    sites=[]
    for k,p,i in points:
        if p.distance(roads[tree.nearest(p)])<dict(stop=24,bare=24,memorial=24,bay=36,stall=40).get(k,70):
            sites.append([k,round(p.y/111100,6),round(p.x/75500,6),i])
    Path('server/data/md_roads.bin').write_bytes(zlib.compress(json.dumps([industrial,quality,sites],separators=(',',':')).encode(),9))
    print(len(industrial),len(quality),Counter(k for k,*_ in sites))

if __name__=='__main__':pack(extract(sys.argv[1]))
