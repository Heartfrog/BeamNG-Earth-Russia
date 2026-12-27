"""Optional flat-ground OSM replay. Save QUERY response as .runtime/tjstreet_test.json."""
from check_estates import np,ground,geodesy,roads
from pathlib import Path
from collections import Counter
import tjstreet as kit,json
QUERY="[out:json][timeout:150];(way[building](38.5740,68.7780,38.5860,68.7940);way[highway](38.5740,68.7780,38.5860,68.7940);way[building](40.2790,69.6190,40.2910,69.6350);way[highway](40.2790,69.6190,40.2910,69.6350);way[building](37.8280,68.7720,37.8400,68.7880);way[highway](37.8280,68.7720,37.8400,68.7880);way[building](38.5200,68.5470,38.5320,68.5630);way[highway](38.5200,68.5470,38.5320,68.5630););out tags geom;"
def replay(y,x,data):
    f=geodesy.EnuFrame(y,x)
    segments=[];rings=[];walks=[]
    widths={'residential':6,'living_street':5,'unclassified':6,'service':4,'tertiary':8,
            'secondary':10,'primary':12,'trunk':14,'motorway':16,'track':3}
    for e in data:
        if not e.get('geometry'):continue
        g=e['geometry'];tags=e['tags']
        if abs(g[0]['lat']-y)>.04 or abs(g[0]['lon']-x)>.04:continue
        p=np.column_stack(f.geodetic_to_enu(*np.array([[j['lat'],j['lon']] for j in g]).T,0.))
        if 'building' in tags:rings.append(p[:,:2]);continue
        c=tags.get('highway')
        if c in widths:
            w=widths[c]
            segments.append((str(e['id']),roads.Spec(w,'paved',True,c,False),p,w))
        elif c in ('footway','path','cycleway','steps'):walks.append(dict(pts=p,w=1.7))
    seen=Counter()
    for a in range(-2,2):
        for b in range(-2,2):
            box=a*256,b*256,(a+1)*256,(b+1)*256
            jobs,taken=kit.plan(f,box,segments,rings,[],[],[],[],ground,walks=walks)
            for j in jobs:
                if not seen[j.kind]:
                    la,lo,_=f.enu_to_geodetic(*j.c,0.)
                    print(j.kind,round(la,6),round(lo,6))
                seen[j.kind]+=1
    print(y,x,seen)
    return seen
if __name__=='__main__':
    data=json.loads(Path('.runtime/tjstreet_test.json').read_bytes())
    assert not data.get('remark')
    total=Counter()
    for y,x in [[38.58,68.786],[40.285,69.627],[37.834,68.78],[38.526,68.555]]:total.update(replay(y,x,data['elements']))
    print(total)
    assert total['mosaic']+total['wing']>0 and total['glass'] and total['board']
