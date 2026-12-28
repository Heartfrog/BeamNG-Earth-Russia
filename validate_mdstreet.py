"""Optional Moldovan street replay. Uses the v106 Geofabrik extract on flat terrain."""
from check_estates import np,geodesy,roads
from collections import Counter
import mdstreet as kit,sys
sys.path.insert(0,'.runtime/osmlib')
import osmium
SITES=[(47.024,28.832),(47.017,28.85),(47.764,27.926),(46.8374,29.61),(46.83,29.48),(46.3,28.66),(48.155,28.302)]
# Stratified sample across all mapped street roles.
for name in kit.ORDER:
    rows=[(a,b) for group in kit.cells().values() for kind,a,b,_ in group if kind==name]
    SITES.extend(rows[::max(1,len(rows)//10)][:10])
def inputs():
    out=[[] for _ in SITES]
    from collections import defaultdict
    index=defaultdict(list)
    for i,(a,b) in enumerate(SITES):
        for da in (-1,0,1):
            for db in (-1,0,1):index[int(a*20)+da,int(b*20)+db].append(i)
    for f in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter('highway','building')):
        if not f.is_way() or len(f.nodes)<2:continue
        p=f.nodes[0]
        if not p.location.valid():continue
        y,x=p.lat,p.lon
        targets=index.get((int(y*20),int(x*20)))
        if not targets:continue
        building='building' in f.tags
        geom=None
        for i in targets:
            a,b=SITES[i]
            if abs(a-y)>(.005 if building else .026) or abs(b-x)>(.007 if building else .034):continue
            if geom is None:geom=[(n.lat,n.lon) for n in f.nodes if n.location.valid()]
            out[i].append((str(f.id),'building' if building else f.tags.get('highway'),geom))
    return out

def replay(y,x,data):
    f=geodesy.EnuFrame(y,x)
    lines=[];rings=[];walks=[]
    widths={'residential':6,'living_street':5,'unclassified':6,'service':4,'tertiary':8,
            'secondary':10,'primary':12,'trunk':14,'motorway':16,'track':3}
    for way,c,g in data:
        if len(g)<2:continue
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
                    print(j.kind,round(la,6),round(lo,6),j.height,j.seed,flush=True)
                seen[j.kind]+=1
    return seen
if __name__=='__main__':
    total=Counter()
    for (y,x),group in zip(SITES,inputs()):total.update(replay(y,x,group))
    print(len(SITES),total)
    assert {'glass','board','bins','fuel','ad','pipe','fountain','fruit'}<=set(total)<=set(kit.art.SIZE)
