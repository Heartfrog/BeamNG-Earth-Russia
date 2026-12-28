"""Plan Uzbek, Turkmen and Moldovan frontages from road and lot geometry, including neighbours across tile seams."""
import math
import numpy as np
import uzbekistan as uz, turkmenistan as tm, yards, moldova


def candidate(r,A,D,L2,half,streets,valley=False):
    # Project the whole footprint on the nearest street, independent of vertex order.
    mid=(r.max(0)+r.min(0))*.5
    t=np.clip(((mid-A)*D).sum(1)/L2,0.,1.)
    Q=A+t[:,None]*D
    distance=np.linalg.norm(mid-Q,axis=1)-half
    i=distance.argmin()
    if not streets[i] or distance[i]>31 or L2[i]<1:return
    u=D[i]/math.sqrt(L2[i])
    n=np.array([-u[1],u[0]])
    if (mid-Q[i])@n<0:u,n=-u,-n
    if abs((mid-Q[i])@u)>1.7:return
    street=Q[i]+n*half[i]
    along=(r-street)@u
    across=(r-street)@n
    span=np.ptp(along)
    if not 4.8<=span<=25.5 or across.min()<(2.34 if valley else 2.79) or np.ptp(across)>29:return
    setback=min(3.82 if valley else 3.05,across.min()-(1.20 if valley else 1.68))
    centre=street+u*(along.max()+along.min())*.5+n*setback
    return centre,u,n,float(span),float(across.min()-setback),float(across.max()-setback)


def plan(items,frame,origin,box,A,B,D,L2,half,streets,bands,fast,neighbours=(),drives=(),walks=()):
    """One gate per eligible house. Each plot owns its half of a clear connecting wall."""
    import exitsigns,signroads,roads
    if not len(A) or not streets.any():return
    bounds=[]
    offers=[]
    valley=uz.zone(*frame.enu_to_geodetic(*origin,0.)[:2])=="Fergana"
    def consider(s,r,house):
        if len(r)<3:return
        if np.allclose(r[0],r[-1],atol=.001,rtol=0):r=r[:-1]
        if len(r)<3:return
        bounds.append(np.vstack([r,r[0]]))
        if not house:return
        shape=candidate(r,A,D,L2,half,streets,valley)
        if shape is not None:offers.append((s,r,*shape))

    for s,lo,hi in items:
        if (s.min_h or 0)>.5:continue
        house=s.uz_zone and not s.uz_farm and not s.uz_silk and not s.shop and hi-lo<1.1 and uz.choose(s,lo,hi) in uz.HOUSES
        if s.tm_zone and not s.shop and hi-lo<1.1:house=tm.choose(s,lo,hi) in tm.HOUSES
        if s.md_zone and not s.shop and hi-lo<1.1:house=moldova.choose(s,lo,hi) in moldova.HOUSES
        consider(s,s.ring+origin,house)
    if not offers:return
    # A neighbour is geometry only. Never export its building or a second pair of gates.
    for r,house in neighbours:
        if len(r)<3:continue
        c=(r.max(0)+r.min(0))*.5
        if box is not None and roads.box_owns(box,*c):continue
        consider(None,r,house)
    polygons=signroads.Outlines(bounds)
    aa=np.ascontiguousarray(A,float)
    bb=np.ascontiguousarray(B,float)
    # Dense lanes without footways can have walls nearer the curb. Explicit
    # sidewalks, tracks, and every other carriageway still have an exclusion strip.
    widths=np.asarray(half,float)+np.where(streets,1.02,.55)
    if walks:
        pavement=[w for w in walks if len(w.get('pts',()))>=2 and w.get('w',0)>0]
        if pavement:
            strips=[np.asarray(w['pts'],float)[:,:2] for w in pavement]
            aa=np.vstack([aa,*[p[:-1] for p in strips]])
            bb=np.vstack([bb,*[p[1:] for p in strips]])
            widths=np.concatenate([widths,*[np.full(len(w['pts'])-1,w['w']*.5+.39) for w in pavement]])
    paths=[dict(d,deck=True) for d in drives or () if isinstance(d,dict) and 'n' in d]

    def samples(p,q):
        return np.linspace(p,q,max(2,1+math.ceil(np.linalg.norm(p-q)/.68)))

    def clear(points,host):
        if np.asarray(fast.points_near_segments(np.ascontiguousarray(points,float),aa,bb,widths)).any():return False
        if bands and bands.intersects(points.tolist(),.48):return False
        if paths and any(exitsigns._on_deck(p,paths,.54) for p in points):return False
        low=points.min(0)-.57
        high=points.max(0)+.57
        ids=np.flatnonzero(((low<=polygons.hi)&(high>=polygons.lo)).all(1))
        if len(ids):
            near=signroads.Outlines([bounds[i] for i in ids])
            if not all(exitsigns._clear(p,.57,near) for p in points):return False
        lat,lon,_=frame.enu_to_geodetic(*np.vstack((points[::3],points[-1])).T,0.)
        return host.inside(lat,lon)

    centres=np.array([row[2] for row in offers])
    axes=np.array([row[3] for row in offers])
    plots={}
    for i,(s,r,c,u,n,L,gap,back) in enumerate(offers):
        region=s.tm_zone if s is not None else tm.zone(*frame.enu_to_geodetic(*c,0.)[:2])
        md=s.md_zone if s is not None else moldova.zone(*frame.enu_to_geodetic(*c,0.)[:2])
        host=moldova if md else tm if region else uz
        # Match only parallel neighbours facing the same side of this street.
        delta=centres-c
        along=delta@u
        nearby=(axes@u>.963)&(np.abs(delta@n)<2.3)&(np.abs(along)<39.)
        nearby[i]=False
        if np.any(nearby&(np.abs(along)<6.6)):continue
        peers=[]
        limit=29.
        for sign in (-1,1):
            opts=np.flatnonzero(nearby&(sign*along>0))
            other=opts[np.argmin(abs(along[opts]))] if len(opts) else None
            peers.append(other)
            if other is not None:limit=min(limit,abs(along[other])-1.1)
        if limit<5.4:continue
        w=min(limit,max(6.2,L+1.8))
        # A short return at a junction can still fit a narrower pair of gate wings.
        for span in (w,max(5.4,w*.72),5.4):
            if clear(samples(c-u*span/2,c+u*span/2),host):
                w=span
                break
        else:continue
        plots[i]=(w,peers)

    occupied=[]
    def conflict(points,segments):
        lo=points.min(0)-.60
        hi=points.max(0)+.60
        return any(np.min(np.sum((prev[:,None]-points[None,:])**2,axis=2))<.35
                   for lower,upper,prev in segments if (lo<=upper).all() and (hi>=lower).all())
    def reserve(points):
        occupied.append((points.min(0),points.max(0),points))
    for i in sorted(plots,key=lambda i:tuple(centres[i])):
        s,r,c,u,n,L,gap,back=offers[i]
        w,peers=plots[i]
        if s is None:continue
        host=moldova if s.md_zone else tm if s.tm_zone else uz
        k=uz.shared.seed(s)
        opened=gap>3.65 and k%5>=3
        off=min(w*.24,w*.5-yards.HALF_SPAN-.56)*(1 if k//13%2 else -1) if k//23%3 else 0.
        if opened:
            # Swing leaves inward only where both hinge paths are clear.
            opened=all(clear(samples(c+u*(off+sign*1.94),c+u*(off+sign*1.94)+2.12*n),host) for sign in (-1,1))
        sides=[]
        def run(p,q):
            v=q-p
            length=np.linalg.norm(v)
            return ((p+q)*.5-origin,v/length,length,0,0,k,None)

        # A full rear enclosure is optional. A blocked return must not suppress the frontage.
        front=samples(c-u*w/2,c+u*w/2)
        if conflict(front,occupied):continue
        prior=len(occupied)
        reserve(front)
        if w>L+1.36:
            for extra in (5.1,3.35,1.45):
                depth=back+extra
                if depth>40:continue
                a,b=c-u*w/2,c+u*w/2
                edges=[(b,b+n*depth),(b+n*depth,a+n*depth),(a+n*depth,a)]
                fence=np.vstack([samples(p,q) for p,q in edges])
                if not clear(fence,host):continue
                if conflict(fence,occupied[:-1]):continue
                # Do not enclose a second mapped building or shed.
                low=np.array([a,b,a+n*depth,b+n*depth]).min(0)
                high=np.array([a,b,a+n*depth,b+n*depth]).max(0)
                near=np.flatnonzero(((low<=polygons.hi)&(high>=polygons.lo)).all(1))
                if any((len(bounds[j])!=len(r)+1 or not np.array_equal(bounds[j][:-1],r))
                       and np.any((abs((bounds[j]-c)@u)<w/2)&(((bounds[j]-c)@n)>0)&(((bounds[j]-c)@n)<depth))
                       for j in near):continue
                sides=[run(p,q) for p,q in edges]
                reserve(fence)
                break
        # Requiring reciprocal nearest neighbours keeps links from skipping a gate.
        for idx,other in enumerate(peers):
            if other not in plots or plots[other][1][1-idx]!=i:continue
            sign=2*idx-1
            p=c+u*sign*w/2
            q=centres[other]-axes[other]*sign*plots[other][0]/2
            delta=q-p
            if delta@u*sign<.28 or np.linalg.norm(delta)>(15 if valley else 12) or abs(delta@n)>2.15:continue
            if not clear(samples(p,q),host):continue
            sides.append(run(p,(p+q)*.5))
        if s.md_zone:
            def available(points):
                # Beside our own wall a roof overhang may be within 0.59 m.
                # The local layout leaves the gate and both returns clear.
                if not clear(points,host) or conflict(points,occupied[:prior]):return False
                reserve(points)
                return True
            props=moldova.front_objects(s,c,u,n,w,gap,off,opened,k,available)
            s.md_props=[(kind,p-origin,*args) for kind,p,*args in props]
        s.ps_yard=(c-origin,u,w,off,90 if opened else 0,k,None,sides)
