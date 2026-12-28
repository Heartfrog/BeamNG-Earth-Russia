import ironwork
"""Road-facing yard runs and garage rows, local metres, CCW faces."""
import math,random,finishes
import numpy as np
import gardens
MAT='bne_ps7_yards'
def uv(t):
    return [((t%8+(8.5+239*x)/256)/8,1-(t//8+(247.5-239*y)/256)/8) for x,y in ((0,0),(1,0),(1,1),(0,1))]
UV=[uv(k) for k in range(64)]
class Builder:
    def __init__(self):
        self.faces=[]
        self.axis((0,0),(1,0))
    def axis(self,p,d):
        self.x,self.y=p;self.c,self.s=d
    def pt(self,x,y,z):return (self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y,z)
    def quad(self,pts,t):self.faces.append(([self.pt(*p) for p in pts],UV[t],0))
    def panel(self,l,r,y,z,h,t):
        self.quad([(l,y,z),(r,y,z),(r,y,h),(l,y,h)],t)
    def box(self,l,r,y,b,z,h,t,back=False,bottom=False):
        self.panel(l,r,y,z,h,t)
        self.quad([(l,b,z),(l,y,z),(l,y,h),(l,b,h)],t)
        self.quad([(r,y,z),(r,b,z),(r,b,h),(r,y,h)],t)
        self.quad([(l,y,h),(r,y,h),(r,b,h),(l,b,h)],t)
        if back:self.panel(r,l,b,z,h,t)
        if bottom:self.quad([(l,b,z),(r,b,z),(r,y,z),(l,y,z)],t)
HALF_SPAN=2.06
PILLAR=.125
LEAF_HALF=.06
CLEAR_WIDTH=2*(HALF_SPAN-PILLAR-LEAF_HALF)

def finish(seed,colour=None,age=None):
    rng=random.Random(seed)
    c=colour if colour!=None else rng.randrange(8)
    age=age if age!=None else rng.choice((0,1,1,2))
    h=rng.choice((1.72,1.86,1.96))
    return rng,c,age,h

def fence(width,seed,lite=False,opening=0,angle=0,colour=None,age=None,masonry=False,ornate=False):
    b=Builder()
    rng,c,age,h=finish(seed,colour,age)
    infill=ironwork.style(seed)
    gate=infill if infill!='solid' or seed%4 else 'rail'
    if ornate:gate="vine"
    def metal(points):b.quad(points,59)
    gap=HALF_SPAN
    for side in (-1,1):
        b.axis((0,0),(1,0))
        left,right=(-width/2,opening-gap) if side<0 else (opening+gap,width/2)
        n=max(1,round((right-left)/2.35))
        for j in range(n):
            x=left+(right-left)*j/n;end=left+(right-left)*(j+1)/n
            t=c+8*(age if rng.random()<.77 else rng.randrange(3))
            if masonry:t=56+seed%2
            if masonry or infill=='solid':
                b.panel(x,end,0,-.16,h,t);b.panel(end,x,.035,-.16,h,t)
            else:ironwork.panel(metal,x,end,0,h,infill,lite)
            if not lite:
                post=x if side<0 else end
                b.box(post-.044,post+.044,-.038,.071,-.18,h+.06,59,True)
        post=opening+gap*side
        if not lite:
            b.box(post-.125,post+.125,-.136,.15,-.16,h+.24,56+c%2,True)
            b.box(post-.165,post+.165,-.17,.18,h+.24,h+.33,58,True)
        if lite:b.box(post-.125,post+.125,-.09,.09,-.15,h+.1,56+c%2,True)
        rad=math.radians(angle)
        b.axis((post-side*PILLAR,0),(-side*math.cos(rad),math.sin(rad)))
        w=gap-PILLAR-.022
        if gate!='solid':
            ironwork.panel(metal,0,w,0,h,gate,lite,True)
            b.box(w-.05,w,-.05,.05,.05,h,59,True)
            continue
        b.panel(0,w,-.025,.045,h,48+c);b.panel(w,0,.025,.045,h,48+c)

        if not lite:
            for j in range(6):
                x=w*j/6;y=w*(j+1)/6
                z=h+.04+.23*math.sin(x/w*math.pi/2)
                q=h+.04+.23*math.sin(y/w*math.pi/2)
                coords=[(x,-.02,z),(y,-.02,q),(y,-.02,q+.058),(x,-.02,z+.058)]
                b.quad(coords,59);b.quad(coords[::-1],59)
                if j:
                    b.panel(x-.017,x+.017,-.015,h,z,59);b.panel(x+.017,x-.017,.015,h,z,59)
            b.box(w-.05,w,-.06,.06,.05,h+.32,59,True)
    return b.faces

def garage(r,front,z0,base,top,seed,lite=False,roof=True):
    b=Builder();rng=random.Random(seed)
    wall=rng.choice([56,57,58,56]);basewall=58
    edges=np.roll(r,-1,axis=0)-r
    lens=np.linalg.norm(edges,axis=1)
    if front is None or not allowed(lens,front):front=next(i for i in np.argsort(-lens) if allowed(lens,i))
    both=lens[(front+1)%4]>9.5
    unused=set(range(24,48))
    for i,(a,d,L) in enumerate(zip(r,edges,lens)):
        b.axis(a,d/L)
        doors=i==front or (both and i==(front+2)%4)
        n=max(1,round(L/3.55)) if doors else max(1,round(L/4))
        w=L/n
        b.panel(0,L,0,z0,base,basewall)
        for j in range(n):
            l=j*w;end=l+w
            b.panel(l,end,0,base,top,wall)
            if doors:
                if not unused:unused=set(range(24,48))
                door=rng.choice(sorted(unused));unused.remove(door)
                dh=min(2.54,top-base-.18)-rng.choice((0,.06,.12))
                inset=max(.13,(w-3.08)*.5)
                b.panel(l+inset,end-inset,-.035,base+.014,base+dh,door)
                if not lite:
                    b.box(l+.06,end-.06,-.155,.008,base+dh,base+dh+.112,58,False,True)
                    if rng.random()<.32:b.box(l+.28,l+.414,-.035,.095,top-.05,top+.38,59,True)
        if not lite:b.box(0,L,-.075,.085,top-.1,top+.04,59,False,True)
    if roof:
        b.axis((0,0),(1,0));b.quad([(x,y,top) for x,y in r],60)
    return b.faces

def allowed(lens,i):
    return 2.75<=lens[i]<=128 and 4.1<=lens[(i+1)%4]<=15.5 and (lens[i]>=lens[(i+1)%4] or lens[i]<=4.8)
def is_garage(s,lo,hi):
    inferred=s.cls in ('','building','yes',None)
    if inferred:
        if not s.plain or s.shop or s.steeple or s.portal or s.fr_house:return False
    elif s.cls not in ('garage','garages'):return False
    if s.deck or s.holes or s.min_h or s.floors!=1 or s.roof not in (('flat',) if inferred else ('flat','gabled','hipped')) or len(s.ring)!=4 or hi-lo>1.35 or not 2.15<=s.height<=4.4:return False
    e=np.roll(s.ring,-1,axis=0)-s.ring
    lens=np.linalg.norm(e,axis=1)
    if min(lens)<2.75 or max(lens)>128:return False
    if inferred:
        # Untagged utility rectangles. Leave ambiguous sheds and warehouses alone.
        short,long=sorted(((lens[0]+lens[2])/2,(lens[1]+lens[3])/2))
        single=2.8<=short<=4.45 and 4.9<=long<=7.9 and long/short>=1.35
        row=4.9<=short<=7.3 and 13.5<=long<=100 and long/short>=2.55
        double=10.1<=short<=13.2 and 33<=long<=110 and long/short>=3.0
        if not (single or row or double):return False
        if max(abs(lens[:2]-lens[2:]))>.7:return False
    u=e/lens[:,None]
    return max(abs((u*np.roll(u,1,axis=0)).sum(1)))<.12 and any(allowed(lens,i) for i in range(4))
def append(m,faces,materials,seed=0):
    p,u,_=zip(*faces)
    palette=finishes.colors(seed)
    ids=np.array([int(finishes.tile(q[0],8) in (56,57,58)) for q in u],np.int64)
    m.quads(np.asarray(p,float),np.asarray(u,float),ids,[(materials.index(MAT),color) for color in ((255,255,255,255),palette[2])])

def place(s,a,d,L,seg,A,B,D,L2,half,origin,others,used,bands,fast,drive):
    if L<5.6 or L>23:return
    mid=a+d*(L*.5)
    q=A[seg]+D[seg]*np.clip(np.dot(mid-A[seg],D[seg])/L2[seg],0.,1.)
    v=mid-q;dist=np.linalg.norm(v)
    if not half[seg]+6.65<=dist<=half[seg]+26:return
    along=D[seg]/math.sqrt(L2[seg])
    if abs(np.dot(along,d))<.87:return
    normal=np.array([-along[1],along[0]])
    if np.dot(normal,v)<0:normal=-normal;along=-along
    if abs(np.dot(v,along))>1.5:return
    setback=min(3.2,dist-half[seg]-4.25)
    centre=q+normal*(half[seg]+setback)
    width=min(16.,max(8.4,L+1.4))
    offset=0.
    if drive:
        offset=float(np.dot(a+d*(L*.82)-centre,along))
        if abs(offset)>width*.5-HALF_SPAN-.22:
            width=min(17.,2*(abs(offset)+HALF_SPAN+.35))
            if abs(offset)>width*.5-HALF_SPAN-.22:return
    seed=int(float(s.seed)*1000000007)
    angle=90 if drive else (0,0,0,90,90)[seed%5]
    # The road-facing edge can be oblique. Check its nearest corner and the porch.
    if min(np.dot(a-centre,normal),np.dot(a+d*L-centre,normal))<(2.55 if angle else 1.2):return
    if np.dot(mid-centre,normal)<(4.05 if angle else 2.2):return
    line=centre+np.linspace(-width*.5,width*.5,math.ceil(width)+1)[:,None]*along
    pts=np.ascontiguousarray(np.vstack([line,line+normal*(2.1 if angle else .25)]),dtype=float)
    if np.asarray(fast.points_near_segments(pts,np.ascontiguousarray(A,float),np.ascontiguousarray(B,float),np.array(half,float)+2.)).any():return
    if bands and bands.intersects(pts.tolist(),.66):return
    for other,ring in others:
        if other is s:continue
        lo=ring.min(0);hi=ring.max(0)
        if ((pts>=lo-.4)&(pts<=hi+.4)).all(1).any():return
    for prev in used:
        if (np.square(prev[:,None,:]-pts[None,:,:]).sum(2)<1.45).any():return
    # Extend a clear frontage into a plot in the road's coordinate system.
    local=s.ring+origin-centre
    span=np.max(np.abs(local@along))
    back=float(max(local@normal))
    extra=[]
    ge=(getattr(s,'ru_zone',None) or '').startswith('GE_')
    margins=(3.3,2.4,1.15) if ge else (2.4,1.15)
    if getattr(s,'tj_zone',None) or getattr(s,'kg_zone',None) in ('South','Batken'):margins=(3.4,2.4,1.15)
    if getattr(s,'kz_rural',False) or getattr(s,'kg_rural',False) or getattr(s,'tj_rural',False):margins=(4.1,2.4,1.15)
    for margin in margins:
        w=max(width,2*(span+margin))
        depth=back+margin*1.5
        if w>29 or depth>40 or depth<5 or min(local@normal)<1:continue
        left=centre-along*w/2
        right=centre+along*w/2
        corners=np.array([left,right,right+normal*depth,left+normal*depth])
        runs=[((a+b)*.5-origin,(b-a)/length,length,0,0,seed,None)
              for a,b,length in zip(corners,np.roll(corners,-1,axis=0),(w,depth,w,depth))]
        path=np.vstack([c+origin+np.linspace(-l/2,l/2,math.ceil(l)+1)[:,None]*u for c,u,l,*_ in runs])
        if np.asarray(fast.points_near_segments(np.ascontiguousarray(path,float),np.ascontiguousarray(A,float),np.ascontiguousarray(B,float),np.array(half,float)+2.)).any():continue
        if bands and bands.intersects(path.tolist(),.66):continue
        def overlaps(points):
            x,y=((points-centre)@np.stack([along,normal],axis=1)).T
            return x.min()<w/2+.6 and x.max()>-w/2-.6 and y.min()<depth+.6 and y.max()>-.6
        if any(other is not s and overlaps(ring) for other,ring in others):continue
        if any(overlaps(prev) for prev in used):continue
        width=w
        extra=runs[1:]
        pts=np.vstack([pts,path])
        break
    if (getattr(s,'kg_zone',None) or getattr(s,'tj_zone',None)) and not drive and extra and seed//23%3:
        # Only move a gate within an already cleared, enclosed plot. Keep
        # the swing inside the plot and away from protruding entrance roofs.
        shift=min(width*.27,width/2-HALF_SPAN-.65)
        if min(local@normal)>3.45 and shift>0:
            offset=shift if seed//13%2 else -shift
    used.append(pts)
    s.ps_yard=(centre-origin,along,width,offset,angle,seed,None,extra)

def elevations(items,frame,x0,y0,ground,gardens_on=True):
    active=[s for s,_,_ in items if s.ps_yard is not None]
    if not active or ground is None:return
    runs=[r for s in active for r in [s.ps_yard[:7],*s.ps_yard[7]]]
    samples=np.vstack([c+np.linspace(-w/2,w/2,5)[:,None]*u for c,u,w,*_ in runs])
    la,lo,_=frame.enu_to_geodetic(samples[:,0]+x0,samples[:,1]+y0,0.)
    profiles=iter(np.asarray(frame.geodetic_to_enu(la,lo,np.asarray(ground(la,lo),float))[2]).reshape(-1,5))
    for s in active:
        y=s.ps_yard
        front=next(profiles)
        sides=[(*r[:6],next(profiles).tolist()) for r in y[7]]
        if any(not np.isfinite(r[6]).all() or np.ptp(r[6])>1.35 for r in sides):sides=[]
        s.ps_yard=(*y[:6],front.tolist(),sides) if np.isfinite(front).all() and np.ptp(front)<.82 else None

    if gardens_on:gardens.fit(active,frame,x0,y0,ground)

def border(run,g,lite=False,collision=False,masonry=False,infill="solid",wood=False,height=None):
    w,seed=run[2],run[5]
    rng,c,age,h=finish(seed)
    b=Builder()
    if height is not None:h=height
    elif wood:h=1.27+.065*(seed%4)
    count=4 if collision else 4*max(1,round(w/10))
    cuts=np.linspace(-w/2,w/2,count+1)
    for l,r in zip(cuts,cuts[1:]):
        if collision:
            b.box(l,r,-.045,.075,-.19,h,59,True,True)
        else:
            tile=c+8*(age if rng.random()<.8 else rng.randrange(3))
            if masonry:tile=56+seed%2
            if masonry or infill=='solid':
                b.panel(l,r,0,-.16,h,tile)
                b.panel(r,l,.035,-.16,h,tile)
            else:ironwork.panel(lambda q:b.quad(q,59),l,r,0,h,infill,lite)
            if not lite:b.box(l-.044,l+.044,-.038,.071,-.18,h+.06,59,True)
    p,uv,_=zip(*b.faces)
    return transform(np.array(p,float),run,g),uv

def transform(p,yard,g):
    c,u,w,offset,angle,seed,profile=yard[:7]
    p[:,:,2]+=g if profile is None else np.interp(p[:,:,0],np.linspace(-w/2,w/2,5),profile)
    p[:,:,:2]=p[:,:,:2]@np.array([u,[-u[1],u[0]]])+c
    return p

def wooden(s):
    return isinstance(getattr(s,'rural',None),dict) and s.rural['wood']

def draw_fence(m,s,g,lite,materials):
    c,u,w,offset,angle,seed,profile=s.ps_yard[:7]
    if len(s.ps_yard)>8:gardens.draw(m,s.ps_yard[8],lite,materials)
    if isinstance(getattr(s,'rural',None),dict):
        import rural
        rural.draw(m,s,g,lite,materials)
        if wooden(s):return
    import ps_flats,streetkit
    if ps_flats.MODE=='russia' and getattr(s,'street_ads',False):streetkit.ad_on_yard(m,s,g,materials)
    south=getattr(s,'ru_zone',None) in ('South','Coast','GE_East','GE_Tbilisi','GE_Adjara') or (getattr(s,'ru_zone',None)=='Podillia' and seed%3!=0)
    ge=(getattr(s,'ru_zone',None) or '').startswith('GE_')
    south=south or (ge and seed%4!=0)
    if ge:
        import gestreet
        gestreet.pergola(m,s,g,lite,materials)
    faces=fence(w,seed,lite,offset,angle,masonry=south,ornate=ge and seed%5!=0)
    p,uv,_=zip(*faces)
    p=transform(np.array(p,float),s.ps_yard,g)
    for run in s.ps_yard[7] if len(s.ps_yard)>7 else ():
        points,tex=border(run,g,lite,masonry=south,infill=ironwork.style(seed))
        p=np.concatenate([p,points])
        uv+=tex
    ids=np.array([int(finishes.tile(q[0],8)<56) for q in uv],np.int64)
    palette=[(materials.index(MAT),color) for color in ((255,255,255,255),finishes.colors(seed)[4])]
    if ge and south:
        import geheritage,gehomes
        palette.append((materials.index(geheritage.MAT),(255,255,255,255)))
        uv=list(uv)
        for i,t in enumerate(uv):
            if finishes.tile(t[0],8) in (56,57):
                ids[i]=2;uv[i]=gehomes.UV[seed%2]
    m.quads(p,np.asarray(uv,float),ids,palette)

def solids(yard,g,wood=False,height=None):
    """Closed, outward-facing prisms. No single span across an open entrance."""
    c,u,w,offset,angle,seed,profile=yard[:7]
    h=height if height is not None else 1.27+.065*(seed%4) if wood else finish(seed)[3]
    b=Builder()
    def prism(l,r,y0,y1,top,bottom=-.19):
        b.box(l,r,y0,y1,bottom,top,59,True,True)
    for side in (-1,1):
        post=offset+side*HALF_SPAN
        end=side*(w*.5+.044)
        lo,hi=sorted((end,post))
        # Split where the ground slope changes to match the rendered terrain profile.
        cuts=[lo]+[x for x in (-w/4,0,w/4) if lo+.01<x<hi-.01]+[hi]
        for a,z in zip(cuts,cuts[1:]):
            prism(a,z,-.045,.075,h)
        prism(post-PILLAR,post+PILLAR,-.136,.15,h+.33)
        if angle==90:
            hinge=post-side*PILLAR
            prism(hinge-LEAF_HALF,hinge+LEAF_HALF,0,HALF_SPAN-PILLAR-.022,h+.16,.035)
    if angle==0:
        # A continuous closed pair avoids an invisible seam at the latch.
        span=HALF_SPAN-PILLAR
        prism(offset-span,offset+span,-LEAF_HALF,LEAF_HALF,h+.16,.035)
    elif angle!=90:
        raise ValueError("Unsupported gate position")
    front=transform(np.array([q[0] for q in b.faces],float),yard,g)
    if len(yard)<8 or (not yard[7] and len(yard)<9):return front
    rows=[front]+[border(run,g,collision=True,wood=wood,height=height)[0] for run in yard[7]]
    for kind,pos,axis,width,depth,_,base in yard[8] if len(yard)>8 else ():
        if kind=='beds':continue
        block=Builder()
        block.axis(pos,axis)
        if kind in ('vine','kitchen'):
            for x in [-width/2,width/2-.1]:
                for y in [-depth/2,depth/2-.1]:block.box(x,x+.1,y,y+.1,base-.19,base+2.06,59,True,True)
            block.box(-width/2,width/2,-depth/2,depth/2,base+2.02,base+2.23,59,True,True)
            if kind=='kitchen':
                block.box(-width/2,width/2,depth/2-.58,depth/2,base-.15,base+.9,59,True,True)
                block.box(-width/2,width/2,depth/2-.15,depth/2,base+.9,base+2.06,59,True,True)
        elif kind=='md_well':
            block.box(-.59,.59,-.59,.59,base-.19,base+.92,59,True,True)
            for x in (-.65,.65):block.box(x-.054,x+.054,-.064,.064,base-.16,base+2.19,59,True,True)
            block.box(-.85,.85,-.75,.75,base+1.94,base+2.4,59,True,True)
        elif kind=='md_vine':
            for x in (-width/2,width/2-.1):
                for y in (-depth/2,depth/2-.1):block.box(x,x+.1,y,y+.1,base-.19,base+2.86,59,True,True)
            block.box(-width/2,width/2,-depth/2,depth/2,base+2.86,base+3.19,59,True,True)
        elif kind=='md_cellar':
            block.box(-width/2,width/2,-depth/2,depth/2,base-.2,base+.59,59,True,True)
            block.box(-width/2,width/2,.0,depth/2,base+.59,base+1.34,59,True,True)
        elif kind=='tm_yurt':
            # Three strips keep the round corners open for vehicles.
            for lo,hi,span in ((-.49,-.27,.32),(-.27,.27,.47),(.27,.49,.32)):
                block.box(lo*width,hi*width,-span*depth,span*depth,base-.16,base+1.62,59,True,True)
            block.box(-width*.28,width*.28,-depth*.28,depth*.28,base+1.62,base+2.19,59,True,True)
        else:block.box(-width/2,width/2,-depth/2,depth/2,base-.22,base+(2.04 if kind=='shed' else 1.53),59,True,True)
        rows.append(np.asarray([q[0] for q in block.faces],float))
    return np.concatenate(rows)

def collide(m,yard,g,tok,wood=False,height=None):
    p=solids(yard,g,wood,height)
    m.quads(p,np.zeros((len(p),4,2),float),np.zeros(len(p),np.int64),[tok])

def guard_boxes(yard,g,x0,y0,wood=False,height=None):
    # Keep the spawn guard on individual solids instead of enclosing the driveway.
    for part in solids(yard,g,wood,height).reshape(-1,24,3):
        pts=part+(x0,y0,0)
        yield np.round(np.r_[pts.min(0),pts.max(0)],2).tolist()
