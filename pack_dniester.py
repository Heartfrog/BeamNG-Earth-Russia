"""Offline OSM scenery data for the Moldova add-on. Requires pyosmium and shapely.
python pack_dniester.py moldova.osm.pbf
© OpenStreetMap contributors, ODbL. See PROJECT_NOTES.md.
"""
import sys,json,math
from pathlib import Path
from shapely.geometry import Point,LineString,Polygon
from shapely.ops import polygonize,unary_union
from shapely.affinity import scale
from shapely.prepared import prep
import osmium,pack_chisinau

# Reviewed internal approach nodes only. No international ports of entry.
POSTS={457637135,6428786121,2102964009,6470781921,9122064726,1218980784,
       8213543073,304739241,8215440708,8215440743,2968795671,304739586,8621022567}
def pack(path):
    members={}
    for f in osmium.FileProcessor(path).with_filter(osmium.filter.EntityFilter(osmium.osm.RELATION)):
        if f.id==65335:
            members={m.ref:m.role for m in f.members if m.type=='w'}
            break
    ways={};plots=[];posts=[];wires=[]
    for f in osmium.FileProcessor(path).with_locations():
        if f.is_node():
            if f.id in POSTS and (f.tags.get('barrier')=='border_control' or f.tags.get('military')=='checkpoint'):
                posts.append([f.lat,f.lon])
        elif f.is_way():
            wall=f.tags.get('landuse')=='industrial' and f.is_closed()
            wire=f.tags.get('trolley_wire')=='yes'
            if not (f.id in members or wall or wire):continue
            pts=[(q.lat,q.lon) for q in f.nodes if q.location.valid()]
            if len(pts)<2:continue
            if f.id in members:ways[f.id]=LineString(pts)
            if wire:wires.append((dict(f.tags),pts))
            if wall and len(pts)>=4:plots.append(pts)
    assert members and members.keys()==ways.keys()
    def region(inner):
        return unary_union(list(polygonize([ways[k] for k,v in members.items() if (v=='inner')==inner])))
    poly=region(False).difference(region(True))
    assert poly.geom_type=='Polygon' and poly.is_valid
    region=prep(poly)
    def contains(y,x):return region.contains(Point(y,x))
    pack_chisinau.pack(wires,'dniester_wires.json',contains)
    def ring(r):return [[round(y,7),round(x,7)] for y,x in r.coords]
    walls=[]
    for pts in plots:
        if not contains(*pts[0]):continue
        shape=scale(Polygon(pts),111180,76200,origin=(0,0))
        if not shape.is_valid or not 2600<shape.area<2500000:continue
        edge=shape.simplify(1.1).exterior
        for p,q in zip(edge.coords,edge.coords[1:]):
            line=LineString([p,q]);L=line.length
            if L<13:continue
            n=math.ceil(L/65)
            for i in range(n):
                ends=[[round(t.x/111180,7),round(t.y/76200,7)] for t in
                      (line.interpolate(i/n,normalized=True),line.interpolate((i+1)/n,normalized=True))]
                if all(contains(*e) for e in ends):walls.append(ends)
    data=dict(bounds=[ring(poly.exterior),*map(ring,poly.interiors)],posts=[p for p in posts if contains(*p)],walls=walls)
    (Path(__file__).parent/'server/data/dniester.json').write_text(json.dumps(data,separators=(',',':')),encoding='ascii')
    print(len(data['posts']),'posts',len(walls),'industrial edges')
if __name__=='__main__':pack(sys.argv[1])
