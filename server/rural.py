"""Street-facing village details. Gate coordinates use the yard's road-aligned frame."""
import math
import numpy as np
from rudetail import roll
import russian,yards

MAT='bne_village_verge'
# Picket share, drainage share, street palette share.
PROFILES={'GE':(20,55,51),'UA':(62,53,48),'RU':(59,56,28),'BY':(69,49,68)}

def prepare(items,frame,box,walks,drives,props,lines,ground,bands=None):
    candidates=[s for s,_,_ in items if s.ps_yard and isinstance(getattr(s,'rural',None),tuple)]
    if not candidates or not russian.interior(frame,box):return
    origin=np.asarray(box[:2])
    lat,lon,_=frame.enu_to_geodetic(*((origin+box[2:])*.5),0.)
    cc=russian.country(float(lat),float(lon))
    if cc not in PROFILES:return
    wood,drain,consistent=PROFILES[cc]
    hub=not russian.older_area(float(lat),float(lon))
    if sum((s.floors or 0)>3 for s,_,_ in items)>2:return
    paths=[(np.asarray(w['pts'])[:,:2],w.get('w',2.5)/2) for w in walks or () if 'pts' in w]
    rows=[(np.asarray(p)[:,:2],r) for p,r,*_ in lines]
    access=[(np.asarray(p)[:,:2],r) for p,r,cls,*_ in lines
            if cls in ('service','driveway','track','path','footway')]
    existing=np.asarray([p[1:3] for p in props if len(p)>2 and isinstance(p[1],(float,int,np.number))],float).reshape(-1,2)
    def near(pts,obstacles,margin):
        for path,r in obstacles:
            if len(path)<2:continue
            if ((path.max(0)+r+margin<pts.min(0))|(path.min(0)-r-margin>pts.max(0))).any():continue
            d=np.diff(path,axis=0)
            delta=pts[:,None,:]-path[:-1]
            f=np.clip((delta*d).sum(2)/np.maximum(1e-8,(d*d).sum(1)),0,1)
            if np.any(((delta-f[:,:,None]*d)**2).sum(2)<(r+margin)**2):return True
        return False
    samples=[]
    plans=[]
    for s in candidates:
        a,b,half,urban=s.rural
        s.rural=None
        if (hub and urban) or half>4.5:continue
        c,u,w,off,angle,k=s.ps_yard[:6]
        n=np.array([-u[1],u[0]])
        gate=c+origin+off*u
        gap=float((gate-a)@n-half)
        if not 2.35<=gap<=3.35:continue
        # Neighbours share a palette within roughly one village block.
        la,lo,_=frame.enu_to_geodetic(*gate,0.)
        token=(round(float(la)*600),round(float(lo)*350),round(abs(float(u[0]))*4))
        picket=s.ru_zone not in ('South','Coast') and roll(k,'picket')<wood
        paint=roll(token if roll(k,'street')<consistent else k,'paint')%8
        plan=dict(wood=picket,paint=paint,channel=[],mail=roll(k,'postbox')<61)
        s.rural=plan
        axis=np.stack([gate+n*.4,gate-n*(gap-.12)])
        if near(axis,paths,.65) or near(np.array([gate-n*gap*.53]),paths,.6):continue
        # A mapped access has priority. Reuse an existing synthetic door drive when present.
        approach=np.linspace(gate+n*.25,gate-n*(gap-.12),6)
        if bands and bands.intersects(approach.tolist(),1.65):continue
        if near(approach,access,1.6):continue
        end=gate-n*(gap-.12)
        source=next((d for d in drives if len(d.get('n',())) and
                     np.linalg.norm(np.array(d['n'][-1][:2])-end)<1.3),None)
        if source is None:
            # Keep closed gates closed and stop at the fence. Open ones reach into the yard.
            start=gate+n*(2.25 if angle else -.08)
            strip=np.linspace(start,end,7)
            if near(strip,[(np.array(d['n'])[:,:2],d['w']/2) for d in drives if len(d.get('n',()))],1.7):continue
            if np.any(((existing[:,None]-strip)**2).sum(2)<1.55**2):continue
            source=dict(w=3.25,n=[[float(x),float(y),0.] for x,y in strip])
            drives.append(source)
        source.update(m='bne_dirt_gravel',tl=6.5,p=21)
        if roll(k,'ditch')>=drain:continue
        # A dark channel and raised banks straddle the entrance. No terrain excavation.
        for side in (-1,1):
            stop=w*.5-side*off-.35
            if stop<4.1:continue
            along=np.linspace(2.17,stop,math.ceil(stop-2.17)+1)
            mid=gate+side*along[:,None]*u-gap*.5*n
            if near(mid,paths,.88) or near(mid,rows,.72):continue
            if near(mid,[(np.array(d['n'])[:,:2],d['w']/2) for d in drives if d is not source and len(d.get('n',()))],.8):continue
            if np.any(((existing[:,None]-mid)**2).sum(2)<.87**2):continue
            if bands and bands.intersects(mid.tolist(),.8):continue
            xy=mid[:,None]+np.array([-.62,-.30,.30,.62])[None,:,None]*n
            samples.append(xy.reshape(-1,2))
            plans.append((plan,xy,side*u,n))
    if not samples:return
    z=iter(np.split(np.asarray(ground(np.vstack(samples)),float),np.cumsum(list(map(len,samples)))[:-1]))
    for plan,xy,d,n in plans:
        h=next(z).reshape(xy.shape[:2])
        if not np.isfinite(h).all() or np.max(np.abs(np.diff(h,axis=0)))>.16 or np.ptp(h,axis=1).max()>.18:continue
        plan['channel'].append((np.dstack((xy-origin,h)),d,n))

def draw(m,s,g,lite,materials):
    plan=s.rural
    c,u,w,off,angle,k=s.ps_yard[:6]
    faces=[];tiles=[]
    def quad(points,i):
        faces.append(points);tiles.append(i)
    def add(run,front):
        width=run[2]
        b=yards.Builder()
        h=1.27+.065*(k%4)
        def section(l,r):
            count=max(1,round((r-l)/2.02))
            stops=np.linspace(l,r,count+1)
            for a,z in zip(stops,stops[1:]):
                b.panel(a,z,0,-.055,h,plan['paint'])
                if not lite:b.box(a-.035,a+.035,-.03,.052,-.09,h+.04,13,True)
        if plan['wood']:
            if front:
                section(-width/2,off-yards.HALF_SPAN)
                section(off+yards.HALF_SPAN,width/2)
                for sign in (-1,1):
                    x=off+sign*yards.HALF_SPAN
                    b.box(x-.125,x+.125,-.136,.15,-.16,h+.24,13,True)
                    b.box(x-.15,x+.15,-.15,.16,h+.24,h+.29,14,True)
                    b.axis((x-sign*yards.PILLAR,0),(-sign if not angle else 0,1 if angle else 0))
                    span=yards.HALF_SPAN-yards.PILLAR-.022
                    b.panel(0,span,0,.045,h,plan['paint'])
                    if not lite:
                        b.box(span-.055,span,-.046,.046,.04,h,13,True)
                        b.quad([(0,.03,.26),(.02,.03,.17),(span,.03,h-.29),(span,.03,h-.2)],13)
                    b.axis((0,0),(1,0))
            else:section(-width/2,width/2)
        if front and plan['mail'] and not lite:
            x=off+(-1 if off>=0 else 1)*yards.HALF_SPAN
            b.box(x-.19,x+.19,-.29,-.12,.76,1.07,9,True)
            b.panel(x-.18,x+.18,-.296,.77,1.06,8)
            b.box(x-.21,x+.21,-.32,-.09,1.07,1.11,9,True)
        if front and not lite and roll(k,'flowers')<54:
            sign=-1 if off>=0 else 1
            if width/2-sign*off>4.6:
                x=off+sign*3.48
                b.box(x-.86,x+.86,.31,.86,-.1,.19,13,True)
                for y in (.39,.74):
                    b.panel(x-.83,x+.83,y,.14,.63,15)
                for dx in (-.61,.06,.52):
                    b.quad([(x+dx,.34,.14),(x+dx,.81,.14),(x+dx,.81,.56),(x+dx,.34,.56)],15)
        if b.faces:
            xyz=yards.transform(np.asarray([v[0] for v in b.faces],float),run,g)
            for points,(_,uv,_) in zip(xyz,b.faces):quad(points,yards.UV.index(uv))
    add(s.ps_yard,True)
    if plan['wood']:
        for run in s.ps_yard[7]:add(run,False)
    for points,d,n in plan['channel']:
        grid=points.copy()
        grid[:,:,2]+=[.105,.026,.026,.105]
        grid[-1,:,2]=points[-1,:,2]+.015
        for a,b in zip(grid,grid[1:]):
            for edge in (0,3):
                v=a[edge];q=b[edge]
                quad([v,q,q-[0,0,.18],v-[0,0,.18]],10)
            for j in range(3):quad([a[j],b[j],b[j+1],a[j+1]],11 if j==1 else 10)
        if lite:continue
        # Low concrete headwall with a shaded pipe mouth facing down the channel.
        centre=points[0].mean(0)
        b=yards.Builder();b.axis(centre[:2],n)
        z=centre[2]
        b.box(-.59,.59,-.075,.075,z-.08,z+.36,14,True)
        for pts,_,_ in b.faces:quad(pts,14)
        q=centre+.08*np.r_[d,0.]
        v=np.r_[n*.2,0.]
        quad([q-v,q+v,q+v+[0,0,.35],q-v+[0,0,.35]],12)
    if not faces:return
    uv=np.array([[[((i%4)+x)/4,1-((i//4)+y)/4] for x,y in
                   ((.012,.988),(.988,.988),(.988,.012),(.012,.012))] for i in tiles])
    m.quads(np.asarray(faces,float),uv,np.zeros(len(faces),np.int64),[(materials.index(MAT),(255,255,255,255))])
