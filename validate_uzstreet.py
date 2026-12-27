"""Optional flat-ground replay. Save QUERY to .runtime/uzstreet_test.json."""
from check_estates import np,ground,geodesy,roads
from pathlib import Path
from collections import Counter
import uzstreet as kit,json
SITES=[[42.4651868,59.6031357],[42.4422,59.6248],[41.287014,69.345936],[41.28122,69.2082255],[42.5339475,59.6337193],[41.304215,69.280542]]
QUERY='[out:json][timeout:120];(way(around:410,42.4651868,59.6031357)[highway];way(around:410,42.4651868,59.6031357)[building];way(around:410,42.4422,59.6248)[highway];way(around:410,42.4422,59.6248)[building];way(around:410,41.287014,69.345936)[highway];way(around:410,41.287014,69.345936)[building];way(around:410,41.28122,69.2082255)[highway];way(around:410,41.28122,69.2082255)[building];way(around:410,42.5339475,59.6337193)[highway];way(around:410,42.5339475,59.6337193)[building];way(around:410,41.304215,69.280542)[highway];way(around:410,41.304215,69.280542)[building];);out tags geom;'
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
    for a in range(-1,1):
        for b in range(-1,1):
            box=a*256,b*256,(a+1)*256,(b+1)*256
            jobs,taken=kit.plan(f,box,segments,rings,[],[],[],[],ground,walks=walks)
            for j in jobs:
                if not seen[j.kind]:
                    la,lo,_=f.enu_to_geodetic(*j.c,0.)
                    print(j.kind,round(la,6),round(lo,6))
                seen[j.kind]+=1
                if j.kind=='fuel' and j.seed%3==2:print('METAN',j.c)
    print(y,x,seen)
    return seen
if __name__=='__main__':
    data=json.loads(Path('.runtime/uzstreet_test.json').read_bytes())
    assert not data.get('remark')
    total=Counter()
    for y,x in SITES:total.update(replay(y,x,data['elements']))
    print(total)
    assert {'glass','mosaic','wing','board','play','fuel','bazaar','tea'}<=set(total)<=set(kit.art.SIZE)
