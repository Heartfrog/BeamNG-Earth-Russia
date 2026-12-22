"""Join interrupted runs of Russian distribution poles before tile export."""
import math
import numpy as np
import furniture as f
from poleprofiles import RU_CONCRETE as STYLE

class Network(list):
    # Per-build context only. Export the ordinary wire list.
    def __init__(self):
        super().__init__()
        self.neighbours={}
        self.incoming=set()
        self.street_trees={}

    def remember(self,row,box):
        if row[0]!=STYLE.group or f._owns(box,*row[1:3]):return
        x,y=row[1:3]
        if box[0]-96<x<box[2]+96 and box[1]-96<y<box[3]+96:
            self.neighbours[(x,y)]=row

def repair(wires,props,box,rings,decks,frame,elev,bands=None):
    import fast
    local={tuple(p[1:3]):p for p in props if p[0]==STYLE.group}
    poles={**wires.neighbours,**local}
    links={}
    def connect(a,b):
        links.setdefault(a,set()).add(b)
        links.setdefault(b,set()).add(a)
    for a,b in wires.incoming:connect(a,b)
    valid=[]
    for w in wires:
        ends=f.wire_ends(w)
        if ends and all(r is not None for r in ends) and any(r[0]==STYLE.group for r in ends):
            a,b=[tuple(r[1:3]) for r in ends]
            if any(r[0]==STYLE.group and p not in local and f._owns(box,*p) for p,r in zip((a,b),ends)):continue
            connect(a,b)
        valid.append(w)
    if not local:
        wires[:]=valid
        return
    # Bound work to nearby endpoints. A pole can extend only in an unused direction.
    nodes=sorted(p for p in poles if len(links.get(p,()))<2)
    pos=np.asarray(nodes).reshape(-1,2)
    options=[]
    def free(a,b):
        if len(links.get(a,()))>=2:return False
        d=np.subtract(b,a)
        for c in links.get(a,()):
            e=np.subtract(c,a)
            if d@e>=-.65*math.hypot(*d)*math.hypot(*e):return False
        return True
    for i,a in enumerate(nodes):
        if a not in local:continue
        delta=pos-a
        dist2=(delta*delta).sum(1)
        for j in np.flatnonzero((dist2>=9**2)&(dist2<=94**2)):
            b=nodes[j]
            if b in local and j<=i:continue
            if not free(a,b) or not free(b,a):continue
            d=delta[j]/math.sqrt(dist2[j])
            # Both crossarms should be roughly perpendicular to the line.
            def skew(p):
                t=math.radians(poles[p][4])
                return abs(d[0]*math.cos(t)+d[1]*math.sin(t))
            if max(skew(a),skew(b))>.49:continue
            options.append((math.sqrt(dist2[j]),a,b))
    if not options:
        wires[:]=valid
        return
    bounds=[]
    for ring in rings or ():
        q=np.asarray(ring)[:,:2]
        if len(q):bounds.append((q.min(0)-1,q.max(0)+1))
    decklines=[(np.asarray(r['n'])[:,:2],float(r.get('w',5))/2+1) for r in decks if 'n' in r and len(r['n'])>=2]
    if decklines:
        A,B=[np.ascontiguousarray(np.vstack([p[s] for p,_ in decklines]),float) for s in (slice(None,-1),slice(1,None))]
        W=np.concatenate([np.full(len(q)-1,w) for q,w in decklines])
    limits=np.asarray(bounds).reshape(-1,2,2)
    pending=[]
    for length,a,b in sorted(options):
        if not free(a,b) or not free(b,a):continue
        # Coordinate order gives each seam a single owner.
        if b not in local:
            la,lo,_=frame.enu_to_geodetic(*np.array([a,b]).T,0.)
            if (round(la[0],6),round(lo[0],6))>(round(la[1],6),round(lo[1],6)):continue
        rows=[poles[a],poles[b]]
        if abs(rows[0][3]-rows[1][3])>length*.18:continue
        xy=np.linspace(a,b,math.ceil(length/1.5)+1)
        if bands and np.any(bands.points(xy)):continue
        if decklines and np.any(fast._ef.points_near_segments(np.ascontiguousarray(xy),A,B,W)):continue
        lo,hi=limits[:,0],limits[:,1]
        nearby=(lo<xy.max(0)).all(1)&(hi>xy.min(0)).all(1)
        if any(np.any(((xy>=l)&(xy<=h)).all(1)) for l,h in limits[nearby]):continue
        # Don't skip over another support.
        d=np.subtract(b,a)/length
        rel=np.asarray(list(poles))-a
        t=rel@d
        if np.any((t>2)&(t<length-2)&(abs(rel@[-d[1],d[0]])<3)):continue
        span=f.wire_lines([r[1:5] for r in rows],STYLE.wire_anchors,STYLE.wire_radius,max_span=94)
        pending.append((a,b,span))
        if len(pending)>=128:break
    if pending:
        # Check the low conductor against actual terrain including mid-span crests.
        pts=np.concatenate([s[-1][0] for _,_,s in pending])
        lat,lon,_=frame.enu_to_geodetic(*pts[:,:2].T,0.)
        terrain=frame.geodetic_to_enu(lat,lon,elev(lat,lon))[2]
        clear=pts[:,2]-terrain
        start=0
        for a,b,span in pending:
            end=start+len(span[-1][0])
            ok=np.all(clear[start:end]>4.8)
            start=end
            if ok and free(a,b) and free(b,a):
                valid.extend(f.with_ends(span,poles[a],poles[b]))
                connect(a,b)
    wires[:]=valid
