"""Baku street architecture and footprint-bound skyline models, local ENU metres."""
import math
import numpy as np
import gehomes,armenia
from geheritage import band

MAT='bne_az_baku'
# Approximate footprint centres and dimensions from OpenStreetMap contributors.
# (latitude, longitude, plan area, height, floor bands). Never scatter these by seed.
SITES={
    'flame_south':(40.359122,49.826857,2280,181.8,39),
    'flame_west':(40.359933,49.825755,2366,164.6,37),
    'flame_north':(40.360659,49.826586,2273,160.8,34),
    'crescent':(40.371799,49.858431,5796,166.,36),
    'city':(40.373468,49.857931,1284,210.,50),
    'maiden':(40.366120,49.837261,257,28.,8)}
# Approximation for style assignment, not the heritage property's legal boundary.
WALL=((40.3657,49.8308),(40.3686,49.8315),(40.3699,49.8349),
      (40.3693,49.8373),(40.3661,49.8379),(40.3644,49.8346),(40.3642,49.8322))
OLD=('shutter','timber','bazaar')
CENTRE=('palazzo','oriel','arcade')
MODERN=('ribbon','crown','setback')
TOWERS=set(SITES)|set(MODERN)
USES={'','yes','building',None,'apartments','residential','house','detached','commercial',
      'retail','shop','mixed_use','hotel','office','historic','terrace','cafe','restaurant','townhouse'}

def inside(y,x):
    result=False
    for (a,b),(c,d) in zip(WALL,WALL[1:]+WALL[:1]):
        if (a>y)!=(c>y) and x<b+(y-a)*(d-b)/(c-a):result=not result
    return result

def assign(s,attrs,y,x,area,year):
    if s.cls not in USES or s.min_h or s.deck or s.steeple or s.fr_house or attrs.get('_holes') or attrs.get('portal'):return
    if attrs.get('subtype') not in ('','residential','commercial','unknown','mixed_use',None):return
    for key,(lat,lon,size,height,n) in SITES.items():
        if not .68*size<=area<=1.34*size:continue
        if math.hypot((y-lat)*111100,(x-lon)*84900)>(9 if key=='maiden' else 21):continue
        if key=='crescent' and np.ptp(s.ring[:,0])<120:continue
        if len(s.ring)>96:continue
        s.az_form=key
        s.height=height;s.floors=n;s.floor_h=height/n
        s.roof='flat';s.hf=False;s.skel=None;s.eave=None
        return
    if s.plain or s.windows is False or len(s.ring)>64 or s.roof not in ('flat','hipped','gabled','mansard'):return
    n=s.floors or 0
    if n<1 or not 2.3<=s.height/n<=5.8:return
    lengths=np.linalg.norm(np.roll(s.ring,-1,axis=0)-s.ring,axis=1)
    if min(lengths)<.21 or max(lengths)<4.2:return
    k=armenia.seed(s)
    if n>=13 and 280<=area<=3800 and len(lengths)<=24 and n<=65 and s.roof=='flat':
        if year and year<1995:return
        if s.cls in ('commercial','office','hotel') or attrs.get('subtype')=='commercial' or k%100<42:
            s.az_form=MODERN[k//101%3]
        return
    if year and year>1940 or sum(lengths)*n>1400:return
    if inside(y,x) and n<=4 and 24<=area<=950:
        s.az_form=OLD[k//101%3]
    elif 2<=n<=6 and 60<=area<=2300 and math.hypot((y-40.3727)*111,(x-49.839)*85)<1.54:
        if year or k%100<71:s.az_form=CENTRE[k//101%3]

def style(s,lo,hi):
    if not s.az_form or s.holes or s.portal or s.min_h or s.deck:return ''
    if s.az_form not in SITES and hi-lo>(5 if s.az_form in MODERN else 2.7):return ''
    return s.az_form

class Kit(gehomes.Kit):
    def emit(self,m,materials,palette,tok=None):
        if tok is not None:
            self.flush(m,materials,palette,tok)
            return
        p,t,col=zip(*self.faces)
        mats=[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in palette]
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.asarray(col,np.int64),mats)

def arch(a,c,r,z,rise,d,col):
    ts=np.linspace(-math.pi/2,math.pi/2,5 if a.lite else 11)
    def p(t,w):return a.pt(c+(r+w)*math.sin(t),d,z+(rise+w)*math.cos(t))
    for l,h in zip(ts,ts[1:]):a.q([p(l,0),p(h,0),p(h,.14),p(l,.14)],7,col)

def street(m,s,ring,z0,top,lite,materials,form):
    a=Kit(lite)
    k=armenia.seed(s)
    old=form in OLD
    colors=[('e9d5ab','f1dfc4','d2b895','dec7a0','e6dac3','c8aa83')[k//37%6],
            'fff0d2','997957',('754629','415e5b','5d392a','624330')[k//83%4],
            'ffffff','322e2b','c9b798','b38b53']
    edges=np.roll(ring,-1,axis=0)-ring
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(ring)) and lengths[s.front]>=4 else int(lengths.argmax())
    base=top-s.height
    n=s.floors;h=s.height/n
    for j,L in enumerate(lengths):
        if L<.01:continue
        a.wall(ring[j],edges[j]/L)
        main=j==front
        street=main or j in (s.street or ())
        count=max(1,round(L/(2.5 if old else 3.2)))
        w=L/count
        a.panel(0,L,0,z0,base+.29,8,2)
        a.box(0,L,0,.20,top-.18,top+.04,7,1)
        if not old:
            a.box(0,L,.01,.33,top+.04,top+.19,7,2,True)
            a.box(0,L,.015,.16,base+h-.16,base+h,7,1)
            if form=='palazzo' and main and L>7:
                # Central pediment with recessed patterned stone and a projecting keystone.
                mid=L*.5;span=min(4.,L*.32)
                a.box(mid-span,mid+span,-.11,.27,top+.19,top+.76,14,1,True)
                for step in range(3):
                    radius=span*(1-step*.3)
                    z=top+.76+step*.24
                    a.box(mid-radius,mid+radius,-.14,.36,z,z+.24,7,1 if step else 2,True)
                a.box(mid-.42,mid+.42,.27,.43,top+.22,top+1.22,14,7,True)
            if not lite and street and L>4:
                for p in np.arange(.25,L-.1,.64):
                    a.box(p-.08,p+.08,.13,.29,top-.34,top-.17,7,1,True)
        elif s.roof=='flat':a.box(0,L,-.1,.09,top+.04,top+.36,8,0,True)
        for i in range(count):
            x=i*w;X=x+w;c=x+w*.5
            door=main and i==count//2
            feature=street or (not s.street and L>=max(lengths)*.7)
            if not old and w>2 and feature:
                for p in ([x,X-.21] if i==count-1 else [x]):
                    a.box(p,p+.21,.005,.17,base+.25,top-.19,7,1)
                    if not lite:a.box(p-.04,p+.25,.01,.23,top-.54,top-.21,14,2)
            for f in range(n):
                z=base+h*f;Z=z+h
                a.panel(x,X,0,z if f else z+.29,Z,8 if old or not f else 1,0)
                if w<1.42:continue
                entry=door and not f
                sale=not f and street and not entry and (form in ('bazaar','arcade') or s.shop or s.cls in ('retail','commercial','shop','cafe','restaurant'))
                v=(k+31*i+17*f+5*j)
                r=min(w*.29,.66 if old else .81)
                sill=z+(.04 if entry or sale else .61)
                cap=Z-(.8 if sale else .65)
                if sale:
                    a.panel(x+.12,X-.12,.062,sill,cap,4,4)
                    a.panel(x+.08,X-.08,.105,cap+.03,Z-.18,(12,13,15)[v%3],4)
                    if not lite:a.box(x+.07,X-.07,.025,.48,cap-.09,cap,7,3)
                    continue
                if form=='oriel' and f and feature and i%3==1 and w>2:
                    a.box(x+.2,X-.2,.01,.58,z,Z,1,0)
                    a.panel(x+.3,X-.3,.60,z+.28,Z-.38,5,4)
                    a.box(x+.13,X-.13,.02,.66,z,z+.16,7,1,True)
                    continue
                a.panel(c-r,c+r,.046,sill,cap,10 if entry else 5 if old else 4,4)
                if entry and old:
                    a.box(c-r-.18,c+r+.18,.01,.21,cap+.42,cap+.56,7,2,True)
                if entry or (not old and (f==1 or form=='arcade')):
                    arch(a,c,r+.02,cap,.38,.11,1 if not old else 2)
                if not lite:
                    for p in (c-r-.11,c+r):
                        if old and not entry and form=='shutter':
                            a.panel(p-.19 if p<c else p,p+.11 if p<c else p+.3,.07,sill,cap,9,3)
                        else:a.box(p,p+.11,.01,.103,sill,cap+.02,7,1)
                    if not entry:a.box(c-r-.16,c+r+.16,.01,.155,sill-.09,sill,7,1)
                if not f or not feature or w<2:continue
                if form=='timber' and f==n-1:
                    a.box(x,X,.02,.78,z,z+.16,7,3,True)
                    a.box(x,X,.02,.87,Z-.24,Z-.12,7,3,True)
                    a.box(x,X,.64,.75,z+.16,z+.86,9,3,True)
                    a.box(x,X,.61,.79,z+.86,z+.94,7,2,True)
                    for p in (x+.04,X-.13):a.box(p,p+.09,.62,.75,z+.94,Z-.24,7,3,True)
                elif not old and (door or (i+k)%3==0) and f<n-1:
                    a.box(c-r-.22,c+r+.22,.02,.72,z,z+.14,7,1,True)
                    a.box(c-r-.22,c+r+.22,.65,.71,z+.92,z+1,7,5,True)
                    for p in np.linspace(c-r-.2,c+r+.16,4 if lite else 10):
                        a.box(p,p+.04,.66,.7,z+.14,z+.93,7,5,True)
                    for p in (c-r-.2,c+r+.16):a.box(p,p+.04,.04,.66,z+.92,z+1,7,5,True)
    a.emit(m,materials,colors)

def crescent(a,box,z0,base,top,far):
    # Cross-sections along the long axis. The outer and inner arcs share
    # their edges with the soffit and roof, including in the collision mesh.
    c,u,A,B=box
    v=np.array([-u[1],u[0]])
    sections=16 if far else 28 if a.lite else 56
    prev=None
    for i in range(sections+1):
        t=math.pi*(1-i/sections)
        p=math.cos(t);q=math.sin(t)
        outer=c+u*(A*p)
        inner=c+u*(A*.65*p)
        roof=base+(top-base)*q**.83 if 0<i<sections else z0
        soffit=base+(top-base)*.61*q**.94 if 0<i<sections else z0
        def pt(side,f):
            return (*(inner*(1-f)+outer*f+side*v*B*(1-.14*q*f)),soffit+(roof-soffit)*f)
        rows=1 if far else 2 if a.lite else 6
        curr=[[pt(side,j/rows) for j in range(rows+1)] for side in (-1,1)]
        if prev:
            for side in (0,1):
                for j in range(rows):
                    pts=[prev[side][j],curr[side][j],curr[side][j+1],prev[side][j+1]]
                    a.q(pts[::-1] if side else pts,6 if a.lite else 3,1 if i%7==0 else 0)
            a.q([prev[0][-1],curr[0][-1],curr[1][-1],prev[1][-1]],7,2)
            a.q([prev[1][0],curr[1][0],curr[0][0],prev[0][0]],7,3)
        prev=curr

def tower(m,s,r,box,z0,base,lite,materials,form,tok=None,far=False):
    a=Kit(lite)
    c,u,A,B=box
    k=armenia.seed(s)
    h=s.height;top=base+h
    glass=('83b6d1','96bfbc','95a8be','b7b1a2')[k//59%4] if form in MODERN else '83b3d7'
    colors=[glass,'6086a5','dce5ec','3f5369','dec69e','ab916e','e0cfaf','2c3439']
    if form=='crescent':
        crescent(a,box,z0,base,top,far)
        a.emit(m,materials,colors,tok)
        return
    cap=r
    if form=='maiden':
        band(a,r,z0,r,base,8,5)
        count=2 if far else 8
        for j in range(count):
            z=base+j*h/count;Z=z+h/count
            band(a,r,z,r,Z,8,4 if j%2 or j<3 else 6)
        if not far and tok is None:
            rim=c+(r-c)*1.018
            for z in np.linspace(base+h*.52,top-.26,9 if lite else 24):
                band(a,rim,z,rim,z+.18,7,5)
            for j,p in enumerate(r):
                e=r[(j+1)%len(r)]-p;L=np.linalg.norm(e)
                if L<1.2 or j%3:continue
                a.wall(p,e/L)
                for z in (base+8,base+14,base+19,base+23):
                    a.panel(L/2-.18,L/2+.18,.32,z,z+1.05,7,7)
    else:
        flame=form.startswith('flame')
        direction={'flame_south':(.32,-.95),'flame_north':(.11,.99),'flame_west':(-1.,.07)}.get(form)
        def outline(t):
            if flame:
                # S-curved spine, broad shoulders and a slender off-centre tip.
                d=np.asarray(direction);v=np.array([-d[1],d[0]])
                scale=1+.1*math.sin(math.pi*t)-.965*t**4
                spine=d*A*(.88*t**3-.21*math.sin(math.pi*t))+v*B*.19*math.sin(2*math.pi*t)
                return c+spine+(r-c)*scale
            if form=='city':return c+(r-c)*(1-.22*t**3)+u*A*(.24*t-.28*math.sin(math.pi*t))
            if form=='crown':return c+(r-c)*(1-.36*max(0,(t-.82)/.18))
            if form=='setback':return c+(r-c)*(1-.095*sum(t>=x for x in (.45,.69,.84)))
            return r
        n=s.floors
        step=8 if far else 4 if lite else 1
        cuts=set(range(0,n,step))|{n}
        if flame:cuts.update([n-2,n-1])
        if form=='setback':
            for t in (.45,.69,.84):cuts.update((math.ceil(t*n)-1,math.ceil(t*n)))
        if tok is not None and not flame:cuts={0,n} if form=='ribbon' else cuts
        band(a,r,z0,r,base,7,3)
        last=0
        for j in sorted(cuts)[1:]:
            R=outline(j/n)
            # Start a recessed tier with a horizontal terrace.
            if form=='setback' and any(math.ceil(t*n)==j for t in (.45,.69,.84)):
                band(a,cap,base+h*last/n,R,base+h*last/n,7,2)
                cap=R
            z=base+h*last/n;Z=base+h*j/n
            tile=6 if j-last>4 else 3 if j-last>1 else 2
            if lite or tok is not None:
                band(a,cap,z,R,Z,tile,0)
            else:
                for i,p in enumerate(cap):
                    e=(i+1)%len(cap)
                    bays=max(1,round(np.linalg.norm(cap[e]-p)/8))
                    for b in range(bays):
                        t=b/bays;T=(b+1)/bays
                        def q(r,f,z):return (*(r[i]*(1-f)+r[e]*f),z)
                        a.q([q(cap,t,z),q(cap,T,z),q(R,T,Z),q(R,t,Z)],tile,
                            1 if (i+b)%7==0 or j==1 else 0)
                if form=='ribbon' or (form=='city' and j%5==0) or (form=='crown' and j>n-4):
                    rim=c+(R-c)*1.006
                    band(a,rim,Z-.44,rim,Z,7,2)
            cap=R;last=j
    a.emit(m,materials,colors,tok)
    m.poly([(*p,top) for p in cap],[(.94,.63)]*len(cap),tok if tok is not None else
           (materials.index(MAT),(145,141,135,255)))
