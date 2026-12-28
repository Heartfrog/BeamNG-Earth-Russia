"""Replay mapped bridges against synthetic dry banks and a buffered road footprint."""
from check_tmland import np,t,v,cell,cover
import sys,re
from shapely import LineString,STRtree,points,distance
sys.path.insert(0,'.runtime/osmlib')
import osmium
PBF='.runtime/tm100.osm.pbf'
def ways(tag):
    return osmium.FileProcessor(PBF).with_locations().with_filter(osmium.filter.KeyFilter(tag))
def path(f):return LineString([(n.lon,n.lat) for n in f.nodes if n.location.valid()])

def replay(pt,road):
    cd=cell(pt,'bare');chm=cd.layers['canopy']
    xx,yy=np.meshgrid(chm.x0+(np.arange(256)+.5)*chm.dx,chm.y0-(np.arange(256)+.5)*chm.dy)
    x,y=v._to4326(xx,yy)
    px,py=v._to3857(*np.asarray(road.coords).T)
    crossing=LineString(np.column_stack((px,py)))
    busy=distance(points(xx,yy),crossing)<14.
    busy|=t.has(t.flags(y,x),t.CHANNEL)
    planted=t.groves(cd.bounds,chm,busy,cover('bare'),(),lambda y,x:np.full(len(y),170.),[])
    if len(planted):
        f=t.flags(planted.lat,planted.lon)
        assert t.has(f,t.WET).all() and not t.has(f,t.NO_PLANT).any()
        assert not t.sample(chm,v._dilate(busy,4),planted).any()
    return len(planted)
if __name__=='__main__':
    lines=[]
    for w in ways('waterway'):
        if not w.is_way() or w.tags.get('waterway')!='canal' or w.tags.get('tunnel'):continue
        if re.search('karakum|garagum|каракум',str(dict(w.tags)),re.I):lines.append(path(w))
    tree=STRtree(lines)
    seen=set();sites=0
    for w in ways('highway'):
        if not w.is_way() or w.tags.get('highway') not in ('trunk','primary','motorway','secondary') or w.tags.get('bridge')!='yes':continue
        road=path(w)
        for i in tree.query(road,predicate='intersects'):
            p=lines[i].intersection(road)
            if p.geom_type!='Point':continue
            key=(round(p.y,3),round(p.x,3))
            if key in seen:continue
            seen.add(key)
            count=replay((p.y,p.x),road)
            print(round(p.y,6),round(p.x,6),w.tags.get('ref'),count)
            sites+=int(count>0)
    print(len(seen),'bridge samples,',sites,'with room for planting')
    assert len(seen)>=20 and sites>=10
