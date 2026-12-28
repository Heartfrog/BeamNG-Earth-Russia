"""Optional Turkmen street replay. Uses the v100 Geofabrik extract on flat terrain."""
from check_estates import np,geodesy,roads
from collections import Counter
import tmstreet as kit,sys
sys.path.insert(0,'.runtime/osmlib')
import osmium
SITES=[(37.909926,58.397349),(37.940863,58.378178),(37.952226,58.364783),
 (37.941060,58.39569),(37.941543,58.341479),(37.917888,58.440358),
 (39.04898,63.58723),(37.36784,60.49782),(39.998674,52.989655),(39.998439,52.969157),
 (39.093259,63.571586),(39.048744,63.582252),(39.503808,54.354676),
 (37.82498,65.213565),(39.26384,55.300203),(39.012762,56.232795),(37.920689,66.487398),
 (37.611348,61.936449),(38.978922,56.301923),(37.91765,58.35977),(37.8974424,58.394)]
# Include a spread of out-of-town sites where canopies have more space.
SITES+=[(a,b) for group in kit.cells().values() for kind,a,b,_ in group if kind=='fuel' and abs(b-58.38)>.5][::7]
def inputs():
    out=[[] for _ in SITES]
    for f in osmium.FileProcessor('.runtime/tm100.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter('highway','building')):
        if not f.is_way() or len(f.nodes)<2:continue
        p=f.nodes[0]
        if not p.location.valid():continue
        y,x=p.lat,p.lon
        for i,(a,b) in enumerate(SITES):
            if abs(a-y)>.026 or abs(b-x)>.034:continue
            out[i].append((str(f.id),'building' if 'building' in f.tags else f.tags.get('highway'),
                           [(n.lat,n.lon) for n in f.nodes if n.location.valid()]))
    return out

def replay(y,x,data):
    f=geodesy.EnuFrame(y,x)
    lines=[];rings=[];walks=[]
    widths={'residential':6,'living_street':5,'unclassified':6,'service':4,'tertiary':8,
            'secondary':10,'primary':12,'trunk':14,'motorway':16,'track':3}
    for way,c,g in data:
        p=np.column_stack(f.geodetic_to_enu(*np.array(g).T,0.))
        if np.any(p.min(0)[:2]>340) or np.any(p.max(0)[:2]<-340):continue
        if c=='building':rings.append(p[:,:2]);continue
        if c in widths:
            w=widths[c]
            lines.append((way,roads.Spec(w,'paved',True,c,False),p,w))
        elif c in ('footway','path','cycleway','steps'):walks.append(dict(pts=p,w=1.7))
    seen=Counter()
    for a in (-1,0):
        for b in (-1,0):
            box=a*256,b*256,(a+1)*256,(b+1)*256
            jobs,taken=kit.plan(f,box,lines,rings,[],[],[],[],lambda p:np.zeros(len(p)),walks=walks)
            for j in jobs:
                if not seen[j.kind]:
                    la,lo,_=f.enu_to_geodetic(*j.c,0.)
                    print(j.kind,round(la,6),round(lo,6))
                seen[j.kind]+=1
    return seen
if __name__=='__main__':
    total=Counter()
    for (y,x),group in zip(SITES,inputs()):total.update(replay(y,x,group))
    print(len(SITES),total)
    assert {'glass','board','play','fuel','ad'}<=set(total)<=set(kit.art.SIZE)
