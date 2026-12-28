"""Rebuild southern layers from Geofabrik Moldova. © OSM contributors, ODbL.
Run with pyosmium and Shapely. Omit multipolygon vineyard fragments.
"""
from pathlib import Path
import sys,osmium,json,zlib
from shapely.geometry import LineString,Polygon,Point
from shapely.ops import linemerge
from shapely import STRtree

def mask(root,green):
    from PIL import Image,ImageDraw,ImageFilter
    import numpy as np
    # ~18 m coarse protection for existing trees, settlements and wet areas.
    im=Image.new('L',(11000,9000))
    draw=ImageDraw.Draw(im)
    for ring in green:
        draw.polygon([((x-27.65)*4400,(y-45.35)*6000) for x,y in ring],fill=1)
    for ring in json.loads((root/'dniester.json').read_bytes())['bounds']:
        draw.polygon([((x-27.65)*4400,(y-45.35)*6000) for y,x in ring],fill=1)
    g=np.asarray(im)
    # Pad by one pixel without filtering the entire grid at runtime.
    pad=g.copy()
    for j in (-1,1):
        for axis in (0,1):pad|=np.roll(g,j,axis=axis)
    (root/'south_green.bin').write_bytes(zlib.compress(np.packbits(pad).tobytes(),9))

def pack(path):
    borders={1699032:set(),1699034:set()}
    skip=set()
    for f in osmium.FileProcessor(path,osmium.osm.RELATION):
        if f.id in borders:
            borders[f.id].update(m.ref for m in f.members if m.type=='w')
        if f.tags.get('type')=='multipolygon' and f.tags.get('landuse')=='vineyard':
            skip.update(m.ref for m in f.members if m.type=='w')
    ids=set.union(*borders.values())
    paths={}
    for f in osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.IdFilter(list(ids))):
        if f.is_way():paths[f.id]=LineString([(p.lon,p.lat) for p in f.nodes])
    vines=[];sites=[];green=[];grapes=[]
    for f in osmium.FileProcessor(path).with_locations().with_filter(
        osmium.filter.KeyFilter('landuse','craft','industrial','man_made','product','building','natural','leisure')):
        if f.is_relation():continue
        if f.is_node():
            if f.lat<46.78 and f.tags.get('craft')=='winery':grapes.append(Point(f.lon,f.lat))
            continue
        if len(f.nodes)<4 or not f.is_closed() or not f.nodes[0].location.valid():continue
        if not 45.38<f.nodes[0].lat<46.83:continue
        land=f.tags.get('landuse')
        name=f.tags.get('name','').lower()
        winery=(f.tags.get('craft')=='winery' or f.tags.get('product')=='wine' or f.tags.get('industrial')=='winery'
               or (land=='industrial' or f.tags.get('building')=='industrial') and any(
               s in name for s in ('vinuri','fabrica de vin','винзавод','винодель','vinăria','vinaria','winery','crama','-vin','basavin')))
        if not winery and land not in ('vineyard','farmyard','industrial','forest','residential','orchard','allotments') and f.tags.get('natural') not in ('wood','water','wetland') and f.tags.get('leisure') not in ('park','garden'):continue
        if not all(p.location.valid() for p in f.nodes):continue
        poly=Polygon([(p.lon,p.lat) for p in f.nodes])
        if not poly.is_valid or poly.area<60/8.5e9:continue
        if winery or land in ('farmyard','industrial'):
            sites.append(('wine' if winery else 'farm' if land=='farmyard' else 'test',poly))
        elif land=='vineyard':
            if f.id not in skip and poly.area>500/8.5e9:vines.append((f.id,poly))
        elif poly.area>450/8.5e9:green.append(list(poly.simplify(.000035).exterior.coords))
    tree=STRtree(grapes)
    regions=[]
    for key in borders:
        parts=linemerge([paths[k] for k in sorted(borders[key])])
        rings=[parts] if parts.geom_type=='LineString' else parts.geoms
        assert all(p.is_ring for p in rings)
        regions.append([list(p.simplify(.000012).coords) for p in rings])
    areas=[('wine' if k=='test' else k,list(p.exterior.coords)) for k,p in sites if k!='test' or len(tree.query(p,predicate='contains'))]
    root=Path(__file__).parent/'server/data'
    for key,obj in [('south_estates',[regions,areas]),('south_vines',[(i,list(p.exterior.coords)) for i,p in vines])]:
        (root/(key+'.bin')).write_bytes(zlib.compress(json.dumps(obj,separators=(',',':')).encode(),9))
    mask(root,green)
    print(len(vines),'vineyards',len(areas),'sites',sum(k=='wine' for k,p in areas),'wineries',len(green),'green masks',list(map(len,regions)))
if __name__=='__main__':pack(sys.argv[1])
