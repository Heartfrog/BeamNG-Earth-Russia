"""Shared low-poly courtyard furniture. Local positive Y faces the pedestrian approach."""
import math
import numpy as np
import streetkit as st,works,russian,industrial
from rudetail import roll

MAT='bne_estate'
# Footprint half-extents, height, per-tile limit, and separation within each type.
SIZES={'pitch':(9,5.3,3.8,1,75),'shoplet':(2.2,1.55,3.3,1,60),
       'refuse':(2.8,1.45,2.6,3,30),'fitness':(3.3,2.3,2.5,2,40)}
RATES={'GE':(31,42,68,29),'UA':(32,45,71,32),'RU':(31,35,73,32),'BY':(35,32,78,36)}
COL=['f9f9ee','3a4449','96a3a3','785138','38866e','416782','dab247','b74632','395368','f0e0c5','669c88','757973']
def uv(x,y,w,h):
    return [((x+5+(w-10)*a)/2048,1-(y+5+(h-10)*b)/2048) for a,b in ((0,1),(1,1),(1,0),(0,0))]
UV=[uv(0,0,1024,1024),uv(1024,0,1024,1024),uv(0,1024,1024,1024)]
UV.extend(uv(1024,1024+128*i,1024,128) for i in range(4))
UV.extend([uv(1024,1536,1024,256),uv(1024,1792,1024,256)])

def draw(a,kind,g,k,col):
    detail=not (col or a.lite)
    def box(x,X,y,Y,z,Z,c=1):
        a.solid(x,X,y,Y,g+z,g+Z,0,c)
    def face(x,X,y,z,Z,t):
        a.panel(x,X,y,g+z,g+Z,100+t,0)
    def floor(x,y,t,z=.063):
        a.q([a.pt(-x,y,g+z),a.pt(x,y,g+z),a.pt(x,-y,g+z),a.pt(-x,-y,g+z)],100+t,0)
    if kind in industrial.SIZES:
        industrial.draw(a,kind,g,k,col,box)
    elif kind=='pitch':
        # Continuous ball-stop fence except for a 2 m pedestrian entrance.
        if col:box(-9,9,-5.3,5.3,-.45,.063,11)
        else:
            # The painted surface is the entire pad top. No overlapping slab behind it.
            for y in (-5.3,5.3):a.panel(-9,9,y,g-.45,g+.063,0,11)
            for x in (-9,9):
                a.q([a.pt(x,y,g+z) for y,z in [(-5.3,-.45),(5.3,-.45),(5.3,.063),(-5.3,.063)]],0,11)
        if not col:floor(9,5.3,0)
        old=a.a,a.u
        for y,l,r,side in [(-5.22,-8.9,8.9,False),(5.22,-8.9,-1,False),(5.22,1,8.9,False),
                           (-8.9,-5.22,5.22,True),(8.9,-5.22,5.22,True)]:
            if side:a.wall(old[0],np.array([-old[1][1],old[1][0]]))
            h=3.65 if side else 2.65
            if col:box(l,r,y-.046,y+.046,.045,h)
            else:
                xx=np.linspace(l,r,math.ceil((r-l)/2.7)+1)
                for x,X in zip(xx,xx[1:]):face(x,X,y,.14,h,1)
                for x in xx:box(x-.041,x+.041,y-.045,y+.045,.05,h+.04,4)
                for z in (.115,h-.04):box(l,r,y-.04,y+.04,z,z+.055,4)
            a.wall(*old)
        for side in (-1,1):
            x=side*8.52
            box(x-.065,x+.065,-.065,.065,.04,3.46,1)
            if col:continue
            x=side*8.05
            box(x-.06,x+.06,-.85,.85,2.62,3.68,0)
            box(min(x,side*8.55),max(x,side*8.55),-.05,.05,3.14,3.22)
            if detail:
                for z in (2.81,3.25):box(x-.07,x+.07,-.31,.31,z,z+.042,7)
                for y in (-.31,.31):box(x-.07,x+.07,y-.02,y+.02,2.81,3.28,7)
                # Shallow octagonal hoop and tapering net.
                def rim(j,r,z):
                    angle=j*math.pi/4
                    return a.pt(x-side*.29+r*math.cos(angle),r*math.sin(angle),g+z)
                for j in range(8):
                    for r,R,z,Z,c in ((.245,.245,2.79,2.84,7),(.245,.205,2.84,2.84,7)):
                        a.q([rim(j,r,z),rim(j+1,r,z),rim(j+1,R,Z),rim(j,R,Z)],0,c)
                    strand=[rim(j,.22,2.79),rim(j+.11,.22,2.79),rim(j+.11,.13,2.48),rim(j,.13,2.48)]
                    a.q(strand,0,0);a.q(strand[::-1],0,0)
    elif kind=='refuse':
        box(-2.75,2.75,-1.4,1.4,-.36,.055,2)
        box(-2.7,2.7,-1.37,-1.27,.05,1.89,4)
        for x in (-2.7,2.6):box(x,x+.1,-1.3,1.1,.05,1.89,4)
        if k%3:
            for x in (-2.63,2.63):box(x-.05,x+.05,.97,1.07,1.85,2.28)
            box(-2.74,2.74,-1.4,1.24,2.24,2.37,5)
            for x in (-2.63,2.63):box(x-.05,x+.05,-1.34,-1.24,1.85,2.28)
        for i,x in enumerate((-1.83,-.61,.61,1.83)):
            box(x-.51,x+.51,-.76,.24,.18,1.22,(4,5,6,11)[(i+k)%4])
            for dx in (-.45,.36):
                for y in (-.68,.05):box(x+dx,x+dx+.1,y,y+.16,.055,.2)
            if col:continue
            box(x-.55,x+.55,-.8,.29,1.22,1.32,1)
            if detail:
                face(x-.37,x+.37,.248,.7,.94,8)
                box(x-.29,x+.29,.29,.35,1.2,1.26,2)
    elif kind=='shoplet':
        trim=(4,3,7,5)[k%4]
        box(-2,2,-1.39,1.06,-.39,2.84,9)
        box(-2.14,2.14,-1.49,1.51,2.77,2.99,trim)
        if col:return
        box(-2.02,2.02,-1.41,1.08,-.22,.32,1)
        box(-2.02,2.02,-1.41,1.1,2.24,2.76,trim)
        face(-1.96,1.96,1.112,2.25,2.75,3+k%4)
        box(-1.87,.88,1.06,1.12,.86,2.17,1)
        if k%4 in (0,3):face(-1.8,.81,1.125,.95,2.07,7)
        else:
            box(-1.8,.81,1.12,1.13,.95,2.07,8)
            if detail:
                for j in range(5):
                    x=-1.69+j*.49
                    if k%4==1:
                        box(x,x+.2,1.14,1.29,.96,1.18,9)
                        box(x-.016,x+.216,1.12,1.30,1.18,1.22,3)
                    else:
                        box(x,x+.24,1.14,1.28,.96,1.23,3)
                        for off in (.02,.105,.195):
                            h=1.49+.1*math.sin(j+off*14)
                            box(x+off,x+off+.03,1.16,1.19,1.21,h,4)
                            box(x+off-.04,x+off+.07,1.14,1.23,h,h+.1,(0,6,7)[j%3])
        box(1.01,1.9,1.06,1.13,.04,2.16,trim)
        box(1.09,1.82,1.13,1.15,.88,2.05,8)
        box(-1.92,.94,1.1,1.44,.84,.93,2)
        if detail:
            for x in (-1.01,-.07):box(x,x+.056,1.12,1.15,.94,2.11,9)
            box(1.69,1.77,1.16,1.21,.73,1.01,2)
            for x in (-1.99,1.91):box(x,x+.08,1.07,1.14,.31,2.77,trim)
            for i in range(12):box(-1.92+i*.24,-1.68+i*.24,1.1,1.48,2.115,2.24,trim if i%2 else 0)
    else:
        # Outdoor exercise bars, parallel rails and a slatted resting bench.
        box(-3.3,3.3,-2.3,2.3,-.38,.04,11)
        for j in range(4):
            x=-2.8+1.18*j;h=2.36-.28*max(0,j-1)
            box(x,x+.09,-1.62,-1.53,.03,h,5)
            if j:box(x-1.18,x+.09,-1.62,-1.53,h-.08,h,6)
        for y in (.58,1.22):
            for x in (-2.7,-.84):box(x,x+.08,y,y+.08,.02,1.12,5)
            box(-2.86,-.58,y,y+.08,1.11,1.19,6)
        for x in (1.15,2.65):box(x,x+.11,.39,.87,.02,.47,1)
        for y in (.36,.55,.74):box(.91,3,y,y+.17,.46,.54,3)

def mesh(jobs,paths,Mesh,mats,lite=False,collision=False):
    a=st.Kit(lite)
    for kind,c,u,g,k in jobs:
        a.wall(c,u)
        draw(a,kind,g,k,collision)
    if not collision:
        for strip in paths:
            for (l,r),(L,R) in zip(strip,strip[1:]):a.q([l,r,R,L],102)
    if not a.faces:return None
    p,t,c=zip(*a.faces)
    m=Mesh()
    ids=np.array([j+(len(COL) if i>=100 else 0) for i,j in zip(t,c)],np.int64)
    tokens=[(mats.index(mat),tuple(bytes.fromhex(v))+(255,)) for mat in (works.MAT,MAT) for v in COL]
    m.quads(np.asarray(p,float),np.array([UV[i-100] if i>=100 else works.UV[i] for i in t]),ids,tokens)
    P,U,T,M,C=m.arrays()
    return P,U,T,M,mats,C

def footways(walks,lines):
    """Rear edges of walks, including tapered boulevards. Do not aim at the kerb."""
    import sidewalks
    edges=[]
    for w in walks or ():
        if 'side' not in w or len(w.get('pts',()))<2 or w.get('median') or w.get('front_widths'):continue
        width=w.get('w',2.5)
        curb,out=sidewalks.run_geometry(w['pts'],w['side'],width,w.get('end_n'))
        xy=curb[:,:2]
        if 'ru_extra' in w:
            axis=xy[-1]-xy[0]
            size=np.linalg.norm(axis)
            if size<1:continue
            axis/=size
            s,off=w['ru_extra']
            n=w['side']*np.array([-axis[1],axis[0]])
            xy=xy[0]+s[:,None]*axis+(np.interp(s,(xy-xy[0])@axis,(xy-xy[0])@n)+width+off)[:,None]*n
        else:xy=xy+out*width
        edges.append(xy)
    for line,r,kind,*_ in lines:
        if kind in ('footway','pedestrian','path') and len(line)>1:edges.append(np.asarray(line)[:,:2])
    if not edges:return None
    a=np.vstack([p[:-1] for p in edges])
    d=np.vstack([np.diff(p,axis=0) for p in edges])
    return a,d,np.maximum(1e-8,(d*d).sum(1))

def closest(p,edges):
    if edges is None:return None
    a,d,ll=edges
    q=a+d*np.clip(((p-a)*d).sum(1)/ll,0,1)[:,None]
    return q[np.argmin(((q-p)**2).sum(1))]

def plan(frame,box,items,lines,rings,drives,props,boxes,previous,context):
    import fast
    walks,ground,park,bands=context
    origin=np.asarray(box[:2])
    apartments=[s for s,*_ in items or () if getattr(s,'ru_site',False) and
                s.cls in ('residential','apartments','mixed_use') and (s.floors or 0)>=3]
    sites=[s for s,*_ in items or () if getattr(s,'ru_site',False) and s.cls in industrial.CLASSES]
    if not (apartments or sites) or not russian.interior(frame,box):return [],[],[]
    lat,lon,_=frame.enu_to_geodetic(*((origin+box[2:])/2),0.)
    cc=russian.country(float(lat),float(lon))
    if cc not in RATES:return [],[],[]
    walls=[(np.asarray(b[:2]),np.asarray(b[3:5])) for b in boxes]
    for r in [*rings,*(s.ring+origin for s in apartments+sites)]:
        if len(r):walls.append((np.min(r,axis=0)[:2],np.max(r,axis=0)[:2]))
    for what,c,u,w,g,k in previous:
        pad=abs(u)*w/2+abs(u[::-1])*(3 if what=='court' else 1)
        walls.append((c+origin-pad,c+origin+pad))
    for car in park or ():
        p=np.asarray(car[:2],float)
        walls.append((p-2.6,p+2.6))
    walls=np.asarray(walls,float).reshape(-1,2,2)
    points=np.asarray([p[1:3] for p in props if len(p)>=3 and isinstance(p[1],(int,float,np.number))],float).reshape(-1,2)
    streets=[(i,float(r),p) for i,(p,r,*_) in enumerate(lines)]
    streets.extend((('d',i),float(d.get('w') or 4)/2,d['n']) for i,d in enumerate(drives) if 'n' in d)
    roads=fast.Others(streets)
    edges=footways(walks,lines)
    walks_index=fast.Others([(i,w.get('w',2.5)/2+max(w['ru_extra'][1]) if 'ru_extra' in w else w.get('w',2.5)/2,w['pts'])
                             for i,w in enumerate(walks or ()) if 'pts' in w])
    def blocked(p,pad):
        return (np.any(((walls[:,0]<p+pad)&(walls[:,1]>p-pad)).all(1))
                or np.any((abs(points-p)<pad+.45).all(1)))
    jobs=[];guards=[];paths=[];probes=[];anchors=[]
    for what,c,u,w,g,k in previous:
        if what=='court':anchors.append((c+origin,np.array([u[1],-u[0]]),3.))
    sizes=SIZES|industrial.SIZES
    for s in apartments+sites:
        depot=s.cls in industrial.CLASSES
        choices=industrial.SIZES if depot else SIZES
        rates=industrial.RATES[cc] if depot else RATES[cc]
        fringe=s.cls in industrial.OUTSKIRTS
        k=int(s.seed*1000000007)
        ring=s.ring+origin
        for wall,(a,b) in enumerate(zip(ring,np.roll(ring,-1,axis=0))):
            length=np.linalg.norm(b-a)
            if length<10:continue
            u=(b-a)/length
            if (ring.mean(0)-a)@np.array([u[1],-u[0]])>0:u=-u
            n=np.array([u[1],-u[0]])
            for (kind,(w,h,height,cap,spacing)),rate in zip(choices.items(),rates):
                if fringe and kind not in ('panels','powerbox'):continue
                if kind=='panels' and wall==getattr(s,'front',None):continue
                if length<2*w or roll(k,kind)>=rate:continue
                for offset in ((17,24) if kind=='pitch' else (8,13,19)):
                    p=(a+b)/2+offset*n
                    if length>24 and kind!='pitch':
                        p=p+u*(.23*length)*(1 if roll(k,kind+'side')<50 else -1)
                    pad=abs(u)*w+abs(n)*h+.85
                    if np.any(p-pad<origin) or np.any(p+pad>box[2:]):continue
                    if blocked(p,pad):continue
                    radius=math.hypot(w,h)+.65
                    if not roads.clear(p,None,radius) or not walks_index.clear(p,None,radius):continue
                    if kind in ('watch','shoplet','refuse') and roads.clear(p,None,16 if kind in ('shoplet','watch') else 23):continue
                    if kind=='shoplet' and (edges is None or np.linalg.norm(p-closest(p,edges))>13):continue
                    if bands and bands.points([p],radius)[0]:continue
                    probes.append((kind,p,u,k,pad,id(s)))
                    break
        if len(probes)>=72:break
    grids=[np.array([p+x*sizes[kind][0]*u+y*sizes[kind][1]*np.array([u[1],-u[0]])
           for x in (-1,-.5,0,.5,1) for y in (-1,0,1)]) for kind,p,u,*_ in probes]
    heights=np.asarray(ground(np.vstack(grids)),float).reshape(-1,15) if grids else []
    used=set()
    for (kind,p,u,k,pad,owner),z in zip(probes,heights):
        w,h,height,cap,spacing=sizes[kind]
        if (owner,kind) in used or not np.isfinite(z).all() or np.ptp(z)>(.19 if kind=='pitch' else .28):continue
        same=[c for j,c,*_ in jobs if j==kind]
        if len(same)>=cap or any(np.linalg.norm(p-origin-c)<spacing for c in same):continue
        if any(((p+pad>r[:2])&(p-pad<r[3:5])).all() for r in guards):continue
        near=closest(p,edges)
        if near is not None and (near-p)@np.array([u[1],-u[0]])<0:u=-u
        g=float(z.max())
        jobs.append((kind,p-origin,u,g,k))
        used.add((owner,kind))
        guards.append(np.r_[p-pad,g-.45,p+pad,g+height])
        if kind not in industrial.SIZES:anchors.append((p,np.array([u[1],-u[0]]),h))
    for s in apartments:
        entry=getattr(s,'estate_entry',None)
        if entry is not None and roll(int(s.seed*1000000007),'shortcut')<57:
            anchors.append((entry[0]+origin,entry[1],.6))
    # A short worn shortcut to a real footway, draped across both edges.
    for p,n,h in anchors:
        start=p+n*h
        end=closest(start,edges)
        if end is None:break
        length=np.linalg.norm(end-start)
        if not 2.5<length<30 or (end-start)@n<length*.35:continue
        t=np.linspace(0,1,math.ceil(length/.85)+1)
        side=np.array([end[1]-start[1],start[0]-end[0]])/length
        spine=start+(end-start)*t[:,None]+np.sin(t*np.pi)[:,None]*side*min(.58,length*.055)
        if np.any(spine<origin+.65) or np.any(spine>np.array(box[2:])-.65):continue
        if any(not roads.clear(q,None,.52) for q in spine[:-1]):continue
        if any(blocked(q,.56) for q in spine[2:-1]):continue
        if any(np.any(((spine[1:]>r[:2]-.5)&(spine[1:]<r[3:5]+.5)).all(1))
               for r in guards if not ((p>=r[:2])&(p<=r[3:5])).all()):continue
        if bands and np.any(bands.points(spine,.65)):continue
        if any(np.min(np.linalg.norm(spine[:,None,:]-origin-strip.mean(1)[None,:,:2],axis=2))<1.25 for strip in paths):continue
        strip=spine[:,None,:]+np.array([-.55,.55])[None,:,None]*side
        z=np.asarray(ground(strip.reshape(-1,2)),float).reshape(-1,2)
        if not np.isfinite(z).all() or np.max(abs(np.diff(z,axis=0)))>.21 or np.max(np.ptp(z,axis=1))>.17:continue
        paths.append(np.dstack((strip-origin,z+.031)))
        if len(paths)>=5:break
    return jobs,paths,[r.tolist() for r in guards]
