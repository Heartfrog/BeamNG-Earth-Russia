"""Optional OSM refresh and placement replay. Save the Overpass responses as
.runtime/silkmap.json and .runtime/silkmore.json. Rebuilding the compact dataset
requires shapely. No map service is contacted by the game for these features."""
import json, math, numpy as np
QUERIES=["[out:json][timeout:160];(way[building](around:225,39.6548,66.9758);way[barrier~\"city_wall|wall\"](around:225,39.6548,66.9758);nwr[historic](around:225,39.6548,66.9758);nwr[man_made=tower](around:225,39.6548,66.9758);relation[building](around:225,39.6548,66.9758);way[building](around:125,39.6487,66.969);way[barrier~\"city_wall|wall\"](around:125,39.6487,66.969);nwr[historic](around:125,39.6487,66.969);nwr[man_made=tower](around:125,39.6487,66.969);relation[building](around:125,39.6487,66.969);way[building](around:170,39.6606,66.98);way[barrier~\"city_wall|wall\"](around:170,39.6606,66.98);nwr[historic](around:170,39.6606,66.98);nwr[man_made=tower](around:170,39.6606,66.98);relation[building](around:170,39.6606,66.98);way[building](around:240,39.6625,66.988);way[barrier~\"city_wall|wall\"](around:240,39.6625,66.988);nwr[historic](around:240,39.6625,66.988);nwr[man_made=tower](around:240,39.6625,66.988);relation[building](around:240,39.6625,66.988);way[building](around:220,39.7757,64.4146);way[barrier~\"city_wall|wall\"](around:220,39.7757,64.4146);nwr[historic](around:220,39.7757,64.4146);nwr[man_made=tower](around:220,39.7757,64.4146);relation[building](around:220,39.7757,64.4146);way[building](around:270,39.7779,64.4103);way[barrier~\"city_wall|wall\"](around:270,39.7779,64.4103);nwr[historic](around:270,39.7779,64.4103);nwr[man_made=tower](around:270,39.7779,64.4103);relation[building](around:270,39.7779,64.4103);way[building](around:510,41.3783,60.362);way[barrier~\"city_wall|wall\"](around:510,41.3783,60.362);nwr[historic](around:510,41.3783,60.362);nwr[man_made=tower](around:510,41.3783,60.362);relation[building](around:510,41.3783,60.362);way[building](around:155,39.0605,66.829);way[barrier~\"city_wall|wall\"](around:155,39.0605,66.829);nwr[historic](around:155,39.0605,66.829);nwr[man_made=tower](around:155,39.0605,66.829);relation[building](around:155,39.0605,66.829);way[building](around:280,40.5399,70.933);way[barrier~\"city_wall|wall\"](around:280,40.5399,70.933);nwr[historic](around:280,40.5399,70.933);nwr[man_made=tower](around:280,40.5399,70.933);relation[building](around:280,40.5399,70.933);way[highway](around:535,41.3783,60.362);way[highway](around:254,39.7779,64.4103););out geom;","[out:json][timeout:130];(nwr(around:1800,39.655,66.976)[~\"^name(:en|:ru)?$\"~\"madrasa|medres|madrass|caravan|karvon|tim |toki |toq[i ]|mausole|maqbara|медресе|мавзолей|сарой|bazaar|bozor|minaret|minorasi|palace|saroy|masjid\",i];nwr[amenity=marketplace](around:1800,39.655,66.976);nwr(around:1250,39.774,64.417)[~\"^name(:en|:ru)?$\"~\"madrasa|medres|madrass|caravan|karvon|tim |toki |toq[i ]|mausole|maqbara|медресе|мавзолей|сарой|bazaar|bozor|minaret|minorasi|palace|saroy|masjid\",i];nwr[amenity=marketplace](around:1250,39.774,64.417);nwr(around:900,41.378,60.36)[~\"^name(:en|:ru)?$\"~\"madrasa|medres|madrass|caravan|karvon|tim |toki |toq[i ]|mausole|maqbara|медресе|мавзолей|сарой|bazaar|bozor|minaret|minorasi|palace|saroy|masjid\",i];nwr[amenity=marketplace](around:900,41.378,60.36);nwr(around:1170,39.055,66.829)[~\"^name(:en|:ru)?$\"~\"madrasa|medres|madrass|caravan|karvon|tim |toki |toq[i ]|mausole|maqbara|медресе|мавзолей|сарой|bazaar|bozor|minaret|minorasi|palace|saroy|masjid\",i];nwr[amenity=marketplace](around:1170,39.055,66.829);nwr(around:1600,40.5385,70.9377)[~\"^name(:en|:ru)?$\"~\"madrasa|medres|madrass|caravan|karvon|tim |toki |toq[i ]|mausole|maqbara|медресе|мавзолей|сарой|bazaar|bozor|minaret|minorasi|palace|saroy|masjid\",i];nwr[amenity=marketplace](around:1600,40.5385,70.9377);way[building](around:110,40.53861,70.93778);way[highway](around:130,39.6606,66.98);way[building](around:90,39.7744,64.4156););out geom;"]
from pathlib import Path
els=json.loads(Path('.runtime/silkmap.json').read_bytes())['elements']
def ext(e):
 t=e.get('tags',{})
 if 'lat' in e:return e['lat'],e['lon'],0,0,0
 if 'members' in e:r=[p for m in e['members'] if m['role']=='outer' for p in m.get('geometry',[])]
 else:r=e.get('geometry',[])
 if not r:return 0,0,0,0,0
 p=np.array([[i['lon'],i['lat']] for i in r])
 scale=np.array([111310*math.cos(math.radians(p[0,1])),111080.])
 r=(p-p[0])*scale; seg=np.diff(r,axis=0)
 j=np.linalg.norm(seg,axis=1).argmax()
 u=seg[j]/np.linalg.norm(seg[j]);a=math.degrees(math.atan2(u[1],u[0]))
 axes=np.array([u,[-u[1],u[0]]])
 box=r@axes.T; w,d=np.ptp(box,axis=0)
 x,y=p[0]+(box.min(0)+[w/2,d/2])@axes/scale
 return round(y,6),round(x,6),round(a),round(w),round(d)
def name(t):return t.get('name:en',t.get('name',t.get('name:ru','')))


# Short centre lines in local metres, traced inside the OSM wall footprints.
# Khiva 167449164, 185037021/23/29, 185066869, Bukhara 904471943.
KHIVA=(41.378337,60.359904)
ARK=(39.777789,64.410891)
PATHS=[
(KHIVA,[(-29,-382),(-115,-356),(-197,-326),(-290,-297),(-295,-289),(-289,-241),(-270,-158),(-247,-72)]),
(KHIVA,[(-2,-389),(71,-409),(80,-400),(94,-355),(124,-226),(135,-197),(137,-174)]),
(KHIVA,[(114,354),(114,337),(142,318),(256,266),(281,249),(273,204),(229,86),(199,20)]),
(KHIVA,[(-158,159),(-107,274),(-78,338),(-44,339),(12,342),(53,332),(88,330),(101,354),(101,360)]),
(KHIVA,[(-218,41),(-199,72),(-191,103)]),
(ARK,[(-122,11),(-113,48),(-105,60),(-96,101),(-88,107),(-44,106),(62,95),(119,85),(129,69),(118,38),(107,-33),(81,-49),(40,-100),(-40,-91),(-88,-87),(-94,-32),(-103,-10),(-121,-8)])]
from shapely.geometry import LineString
from shapely.ops import unary_union
out={'credit':'© OpenStreetMap contributors, https://www.openstreetmap.org/copyright, ODbL 1.0','walls':[],'tags':[]}
def xy(y,x,o):return np.array([(x-o[1])*111310*math.cos(math.radians(o[0])),(y-o[0])*111080])
def ll(x,y,o):return [round(o[0]+y/111080,7),round(o[1]+x/(111310*math.cos(math.radians(o[0]))),7)]
for o,points in PATHS:
 track=LineString(points)
 ways=[]
 for e in els:
    t=e['tags']
    if t.get('highway') not in ('service','residential','living_street','unclassified','tertiary','secondary','primary','track','pedestrian','footway','path','steps'):continue
    if t.get('area')=='yes' or t.get('tunnel')=='yes':continue
    p=[xy(v['lat'],v['lon'],o) for v in e.get('geometry',[])]
    if p and np.linalg.norm(p[0])<1400:
        gap=2 if t['highway'] in ('footway','steps','path') else 5 if t['highway'] in ('pedestrian','service','track') else 8
        line=LineString(p)
        if gap!=2 or line.crosses(track) and line.intersection(track.buffer(2)).length<14:ways.append(line.buffer(gap))
 roads=unary_union(ways)
 # Cut transverse passages. A walkway alongside or on the rampart is not a breach.
 cuts=track.intersection(roads)
 print(o[0],round(track.length),round(cuts.length))
 safe=track.difference(roads.buffer(1.65 if o==KHIVA else 2.7))
 for seg in getattr(safe,'geoms',[safe]):
    if seg.length<5:continue
    out['walls'].append([int(o==ARK),[ll(*p,o) for p in seg.coords]])
more=json.loads(Path('.runtime/silkmore.json').read_bytes())['elements']
for e in {e['id']:e for e in els+more}.values():
 t=e['tags'];y,x,a,w,d=ext(e)
 if not y or t.get('highway') or max(w,d)>220:continue
 if not (t.get('building') or t.get('historic') or t.get('amenity') in ('marketplace','place_of_worship')):continue
 label=' '.join(v.lower() for k,v in t.items() if k.startswith('name'))
 for kind,words in [('madrasa','madrasa medres madrass медресе madrasah'),('caravan','caravans karvon caravanserai караван'),('market','bazaar bazar bozor toqi toki'),('tomb','mausole maqbara мавзолей'),('mosque','masjid mosque мечеть')]:
    if any(s in label for s in words.split()) or (kind=='market' and t.get('amenity')=='marketplace') or kind==t.get('building'):
        if t.get('building') in ('hotel','house','apartments'):break
        out['tags'].append([round(y,7),round(x,7),kind,round(min(17,max(4,min(w,d)*.35)),1)])
        break
import sys
path=Path('server/data/uz_silk.json')
if '--write' in sys.argv:path.write_bytes((json.dumps(out,ensure_ascii=False,indent=1)+'\n').encode())
else:assert out==json.loads(path.read_bytes())

from check_silkroad import sr,b,geodesy,mapgeom,flat,verify
from shapely.geometry import Polygon
def replay():
    features={e['id']:e for e in els+more}
    for key,(fid,y,x,angle,w,d,h) in sr.SITES.items():
        frame=geodesy.EnuFrame(y,x)
        e=features[fid]
        if 'lat' in e:continue
        if e['type']=='relation':
            segs=[LineString([(p['lon'],p['lat']) for p in m['geometry']]) for m in e['members'] if m['role']=='outer']
            from shapely.ops import linemerge
            geo=linemerge(segs)
            pts=np.array(geo.coords)
        else:pts=np.array([(p['lon'],p['lat']) for p in e['geometry']])
        assert np.allclose(pts[0],pts[-1])
        off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([str(fid)]),np.array([mapgeom.POLYGON],np.uint8),off,off,off*len(pts),pts,
                    attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        items=b.tile_buildings(frame,-250,-250,250,250,[layer],flat)
        hits=[s.uz_silk for s,l,g in items]
        print(key,len(pts),'points,',hits.count(key),'anchor,',hits.count(None),'stock')
        assert hits.count(key)==1 and None not in hits,key
    for y,x in [KHIVA,ARK]:
        frame=geodesy.EnuFrame(y,x)
        base=b.tile_buildings(frame,-535,-535,535,535,[],flat)
        pieces=[]
        for i in range(-2,2):
            for j in range(-2,2):
                pieces.extend(b.tile_buildings(frame,268*i,268*j,268*(i+1),268*(j+1),[],flat))
        for kind in sr.WALL+sr.GATES:
            assert sum(s.uz_silk==kind for s,l,h in pieces)==sum(s.uz_silk==kind for s,l,h in base)
        roads=[]
        for e in els:
            if e['tags'].get('highway') not in ('primary','trunk','secondary','tertiary','unclassified','residential','living_street','service','track'):continue
            if e['tags'].get('area')=='yes':continue
            p=np.array([(i['lat'],i['lon']) for i in e['geometry']])
            if np.min(np.abs(p[:,0]-y))>.009:continue
            roads.append(LineString(np.column_stack(frame.geodetic_to_enu(*p.T,0.)[:2])).buffer(2.5))
        roads=unary_union(roads)
        for it in base:
            if it[0].uz_silk not in sr.WALL+sr.GATES:continue
            P,_,T,*_=b.collision_mesh([it])
            for tri in P[T]:
                if tri[:,2].min()<3.5:
                    assert not Polygon(tri[:,:2]-535).convex_hull.intersects(roads),(it[0].uz_silk,tri)
    print('OSM footprint replay and mapped carriageway clearance passed')
if __name__=='__main__':replay()
