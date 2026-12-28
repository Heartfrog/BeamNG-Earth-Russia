"""Build the optional northern Moldova supplements from Geofabrik Moldova.
Requires pyosmium and shapely. © OpenStreetMap contributors, ODbL.
"""
from pathlib import Path
import json,sys,zlib
import osmium
from shapely.geometry import Polygon,Point
from shapely import STRtree
import pack_chisinau

def balti(y,x):return ((y-47.76)/.062)**2+((x-27.93)/.095)**2<1
def pack(path):
    fields=[];districts=[];shops=[];buildings=[];wires=[]
    source=osmium.FileProcessor(path).with_locations().with_filter(
        osmium.filter.KeyFilter('landuse','building','trolley_wire','shop','amenity'))
    for f in source:
        if f.is_relation():continue
        if f.is_node():
            if not balti(f.lat,f.lon):continue
            if f.tags.get('shop') not in (None,'no','vacant') or f.tags.get('amenity') in ('pharmacy','cafe','fast_food','restaurant'):
                shops.append(Point(f.lon,f.lat))
            continue
        if len(f.nodes)<2 or not f.nodes[0].location.valid():continue
        y,x=f.nodes[0].lat,f.nodes[0].lon
        if not 47.54<y<48.58 or not 26.4<x<29.24:continue
        city=balti(y,x)
        land=f.tags.get('landuse')
        if city and f.tags.get('trolley_wire')=='yes':
            wires.append((dict(f.tags),[(p.lat,p.lon) for p in f.nodes if p.location.valid()]))
        if not f.is_closed() or len(f.nodes)<4:continue
        if land not in ('industrial','orchard','commercial','retail') and not (city and 'building' in f.tags):continue
        if not all(p.location.valid() for p in f.nodes):continue
        shape=Polygon([(p.lon,p.lat) for p in f.nodes])
        if not shape.is_valid:continue
        area=shape.area*8.33e9
        if land=='orchard' and area>=500:
            # Preserve concavities, exclude multi-ring relation fragments.
            fields.append((f.id,list(shape.exterior.coords),f.tags.get('trees','')))
        elif land in ('industrial','commercial','retail') and area>320:
            districts.append((land,list(shape.exterior.coords)))
        elif city and 'building' in f.tags and 50<=area<10000:
            buildings.append((f.id,shape,area,'shop' in f.tags))
    tree=STRtree(shops)
    evidence=[]
    for fid,shape,area,tag in buildings:
        count=len(tree.query(shape,predicate='contains'))+int(tag)
        if count:
            c=shape.centroid
            evidence.append([round(c.y,7),round(c.x,7),round(area),count])
    root=Path(__file__).parent/'server/data'
    for name,obj in [('north_plots',fields),('north_blocks',[districts,evidence])]:
        (root/(name+'.bin')).write_bytes(zlib.compress(json.dumps(obj,separators=(',',':')).encode(),9))
    pack_chisinau.pack(wires,'balti_wires.json',balti)
    print(len(fields),'orchards',len(districts),'industrial and commercial sites',len(evidence),'shop buildings')
if __name__=='__main__':pack(sys.argv[1])
