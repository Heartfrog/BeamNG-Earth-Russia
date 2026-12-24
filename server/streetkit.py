"""Seeded Russian roadside props in local tile metres. Billboard artwork lives in one atlas."""
import math,zlib,logging
import numpy as np
import works,russian,yards,ironwork,ukraine
MAT='bne_street'
UV=np.array([[((i%8*512+9+494*x)/4096,1-(i//8*256+247-238*z)/4096) for x,z in [(0,0),(1,0),(1,1),(0,1)]] for i in range(128)])
COL=['ffffff','48505a','bfc9c8','955039','3f7869','d6b057','507a96','7b8785','cf4d32','ff631a','42612c','739042','f8bb19','223948','465961','222326','533456']
class Kit(works.Kit):
    def q(self,pts,t,c=0):self.faces.append((pts,0 if t==51 else t,c))
    def flush(self,m,materials,tok=None):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        if tok is not None:
            m.quads(np.asarray(p,float),np.zeros((len(p),4,2)),np.zeros(len(p),np.int64),[tok]);return
        sheets=(works.MAT,MAT,ukraine.FOLK) if max(t)>=144 else (works.MAT,MAT)
        ids=[j+len(COL)*(2 if i>=144 else 1 if i>=16 else 0) for i,j in zip(t,c)]
        m.quads(np.asarray(p,float),np.asarray([ukraine.ART[i-144] if i>=144 else UV[i-16] if i>=16 else works.UV[i] for i in t]),np.asarray(ids,np.int64),[(materials.index(mat),tuple(bytes.fromhex(x))+(255,)) for mat in sheets for x in COL])
    def solid(self,x,X,y,Y,z,Z,t=0,c=1):
        self.box(x,X,y,Y,z,Z,t,c,True)
    def board(self,w,z,H,key,y=.17):
        self.panel(-w/2,w/2,y,z,z+H,16+key%128)
    def tube(self,A,B,r,col=2):
        A=np.asarray(A);B=np.asarray(B);v=B-A;v=v/np.linalg.norm(v)
        U=np.array([0.,1.,0.]);V=np.cross(v,U)
        n=6 if self.lite else 10
        for i in range(n):
            def pt(P,j):
                angle=j*math.tau/n
                return self.pt(*(P+r*(U*math.cos(angle)+V*math.sin(angle))))
            self.q([pt(A,i),pt(B,i),pt(B,i+1),pt(A,i+1)],0,col)

def draw(a,kind,w,g,k,collision=False):
    h=w/2;detail=not (a.lite or collision)
    if kind.startswith('ge_'):
        import gestreet
        gestreet.draw(a,kind,w,g,k,collision)
    elif kind in ('urban','rural','court','mosaic'):
        import rutransit
        rutransit.draw(a,kind,w,g,k,collision)
    elif kind in SMALL:
        roadside(a,kind,w,g,k,collision)
    elif kind=='billboard':
        a.solid(-.43,.43,-.43,.43,g-.65,g+.38,11,0)
        a.solid(-.19,.19,-.19,.19,g+.37,g+3.48)
        a.solid(-3.09,3.09,-.15,.15,g+3.38,g+6.56)
        if not collision:
            a.board(6,g+3.47,3,k,.177)
            a.panel(3,-3,-.177,g+3.47,g+6.47,16+(k+37)%128)
        if detail:
            a.solid(-2.2,2.2,-.19,.19,g+3.23,g+3.38,0,7)
            for x in [-2,0,2]:
                a.solid(x-.037,x+.037,-.59,.59,g+6.56,g+6.63)
                for y in [-.56,.56]:a.solid(x-.23,x+.23,y-.09,y+.09,g+6.48,g+6.62,0,2)
    elif kind in FENCES:
        extension=k//2**34
        def posts(n):
            xs=np.linspace(-h,h,n+1)
            return xs[1:] if extension==1 else xs[:-1] if extension==2 else xs
        k%=2**34
        if kind in ('rail','mesh','spear'):
            H=1.66 if kind=='rail' else 1.94
            if collision:a.solid(-h,h,-.065,.065,g-.47,g+H);return
            n=max(1,round(w/2.5))
            color=[1,4,6,3][k%4]
            a.solid(-h,h,-.085,.085,g-.46,g+.12,11,0)
            for i in range(n):
                ironwork.panel(lambda p:a.q([a.pt(*v) for v in p],0,color),-h+i*w/n,-h+(i+1)*w/n,g+.04,g+H,kind,a.lite)
            for x in posts(n):
                a.solid(x-.054,x+.054,-.055,.055,g+.1,g+H+.065,0,color)
                if detail:a.solid(x-.068,x+.068,-.069,.069,g+H+.065,g+H+.11,0,1)
            return
        n=round(w/2.5)
        if collision:a.solid(-h,h,-.14,.14,g-.57,g+2.28);return
        for i in range(n):
            x=-h+i*w/n
            a.solid(x,x+w/n,-.07,.07,g-.51,g+2.16,11 if kind=='wall' else 4,0 if kind=='wall' else 3+k%5)
        for x in posts(n):a.solid(x-.085,x+.085,-.12,.12,g-.52,g+2.28,11 if kind=='wall' else 0,7)
        if kind=='wall':a.solid(-h,h,-.15,.15,g+2.14,g+2.25,0,7)
        if not extension and k%5<3:
            a.solid(-1.68,1.68,.13,.18,g+.31,g+2.02)
            a.board(3.25,g+.35,1.625,k,.21)
    elif kind in ('crossing','heat'):
        cross=kind=='crossing'
        z=g+(7.65 if cross else 2.85)
        # Two footings outside the road. No collider spans the opening below the pipes.
        xs=[-h,h] if cross else np.linspace(-h,h,max(3,round(w/6)+1))
        for x in xs:
            a.solid(x-.35,x+.35,-.65,.65,g-1.6,g+.35,11,0)
            a.solid(x-.14,x+.14,-.18,.18,g+.34,z-.27,0,3)
            a.solid(x-.22,x+.22,-.88,.88,z-.5,z-.27,0,3)
            if detail:
                for i in range(3):a.solid(x-.15,x+.15,-.19,.19,g+.58+i*.35,g+.74+i*.35,0,5)
        if collision:
            a.solid(-h-.25,h+.25,-.74,.74,z-.31,z+.32)
            if not cross:
                for x in [-h,h]:a.solid(x-.32,x+.32,-.74,.74,g-1.55,z)
            if cross:
                for x in [-h-.64,h+.64]:a.solid(x-.32,x+.32,-.74,.74,g-1.55,z)
            return
        for y in [-.39,.39]:
            a.tube((-h,y,z),(h,y,z),.31)
            for x in np.linspace(-h,h,max(4,round(w/3)+1)):
                a.tube((x-.055,y,z),(x+.055,y,z),.335,1)
            for side in [-1,1]:
                x=side*h
                if cross:
                    a.tube((x-side*.14,y,z),(x+side*.64,y,z-.68),.313)
                    a.tube((x+side*.64,y,z-.51),(x+side*.64,y,g-1.55),.31)
                else:
                    a.tube((x,y,z+.02),(x,y,g-1.55),.31)
    elif kind=='column':
        a.solid(-.63,.63,-.63,.63,g-.35,g+.23,11,0)
        a.solid(-.53,.53,-.53,.53,g+.22,g+2.55,0,4)
        a.solid(-.68,.68,-.68,.68,g+2.55,g+2.72)
        if not collision:
            for i in range(4):
                key=16+(k+17*i)%128
                z=g+.33+i*.54
                a.panel(-.49,.49,.553,z,z+.49,key)
                a.panel(.49,-.49,-.553,z,z+.49,16+(key+9)%128)
    elif kind=='bins':
        for i in range(3):
            x=i*1.36-1.36
            a.solid(x-.53,x+.53,-.42,.42,g-.14,g+1.14,0,[4,6,5][i])
            a.solid(x-.58,x+.58,-.46,.46,g+1.14,g+1.25)
            if detail:
                a.panel(x-.24,x+.24,.435,g+.59,g+.88,0,0)
                for q in (x-.45,x+.35):a.solid(q,q+.1,-.45,.45,g-.18,g+.18)
    else:
        a.solid(-1.37,1.37,-.87,.87,g-.42,g+.23,11,0)
        a.solid(-1.24,1.24,-.77,.77,g+.23,g+2.34,4,7)
        a.solid(-1.34,1.34,-.83,.83,g+2.34,g+2.5)
        if not collision:
            for x in [-1.16,.04]:
                a.panel(x,x+1.12,.79,g+.32,g+2.28,0,6)
                a.panel(x+.1,x+1.02,.813,g+.43,g+.78,8)
                a.panel(x+.43,x+.69,.82,g+1.47,g+1.72,9)

def mesh(jobs,Mesh,mats,lite=False,collision=False):
    a=Kit(lite)
    for kind,c,u,w,g,k in jobs:
        a.wall(c,u);draw(a,kind,w,g,k,collision)
    if not a.faces:return None
    m=Mesh();a.flush(m,mats,(mats.index(works.MAT),(255,255,255,255)) if collision else None)
    P,U,T,M,C=m.arrays()
    return P,U,T,M,mats,C

def ad_on_yard(m,s,g,materials):
    c,u,w,offset,angle,k,profile=s.ps_yard[:7]
    if (k//101)%100>=17:return
    l,r=(-w/2,offset-yards.HALF_SPAN) if offset>=0 else (offset+yards.HALF_SPAN,w/2)
    width=min(2.55,r-l-.54)
    if width<1.52:return
    a=Kit();x=(l+r)/2
    a.wall(c+u*x,u)
    z=(g if profile is None else np.interp(x,np.linspace(-w/2,w/2,5),profile))+.37
    a.solid(-width/2,width/2,.05,.093,z,z+width*.5,0,1)
    key=k//17
    if (getattr(s,'ru_zone',None) or '').startswith('GE_'):key%=112
    a.board(width-.08,z+.03,width*.5-.06,key,.115)
    a.flush(m,materials)

MAJOR_ROADS={'motorway','trunk','primary','secondary','tertiary'}
MAJOR_SETBACK=12.

def major_road(line):
    return len(line)>2 and str(line[2]).removesuffix('_link') in MAJOR_ROADS

def inside(frame,box):
    return russian.interior(frame,box)

def plan(frame,box,items,ground,lines,drives=(),rings=(),props=(),decks=(),radii=()):
    import roads,fast
    if not lines or ground is None or not inside(frame,box):return []
    ge=russian.tile_country(frame,box)=='GE'
    origin=np.asarray(box[:2],float)
    size=np.subtract(box[2:],origin)
    bounds=[];industry=[]
    for s,_,_ in items:
        p=s.ring
        bounds.append((p.min(0)-1.4,p.max(0)+1.4))
        if s.cls in ('industrial','warehouse','factory','hangar','manufacture'):industry.append(p.mean(0))
        if s.ps_yard:
            q=yards.solids(s.ps_yard,0).reshape(-1,3)[:,:2]
            bounds.append((q.min(0)-.5,q.max(0)+.5))
    for r in rings:
        q=np.asarray(r,float)[:,:2]-origin
        if len(q):bounds.append((q.min(0)-.55,q.max(0)+.55))
    for _,x,y,r in radii or ():
        q=np.array([x,y])-origin;bounds.append((q-r,q+r))
    for p in props or ():
        if len(p)>=3 and isinstance(p[1],(int,float,np.number)) and isinstance(p[2],(int,float,np.number)):
            q=np.asarray(p[1:3])-origin;bounds.append((q-1.1,q+1.1))
    A=[];B=[];widths=[];owners=[];paths=[]
    def segments(p,w,j):
        q=np.asarray(p,float)[:,:2]-origin
        if len(q)<2:return
        A.extend(q[:-1]);B.extend(q[1:]);widths.extend([w]*(len(q)-1));owners.extend([j]*(len(q)-1))
        return q
    for j,line in enumerate(lines):
        p=segments(line[0],float(line[1]),j)
        if p is None or len(line)<3 or line[2] not in ('primary','secondary','tertiary','unclassified','residential','service','trunk'):continue
        lengths=np.linalg.norm(np.diff(p,axis=0),axis=1)
        distance=np.r_[0,np.cumsum(lengths)]
        if distance[-1]<17:continue
        # Skip long off-tile approaches while preserving the original distance along the road.
        positions=np.arange(8,distance[-1]-7,32.)
        samples=np.array([np.interp(positions,distance,axis) for axis in p.T]).T
        for pos,q in zip(positions,samples):
            if np.any(q<3) or np.any(q>size-3):continue
            v=np.array([np.interp(pos+6,distance,axis)-np.interp(pos-6,distance,axis) for axis in p.T])
            if np.linalg.norm(v)<11.7:continue
            paths.append((j,q,v/np.linalg.norm(v),float(line[1]),line[2]))
    if not paths:return []
    for obj in list(drives or ())+list(decks or ()):
        if 'n' in obj:segments(obj['n'],float(obj.get('w',4))/2+1,-1)
    A,B,W=np.ascontiguousarray(A,float),np.ascontiguousarray(B,float),np.asarray(widths,float)
    owners=np.asarray(owners)
    # Owner -1 denotes a driveway or deck, covered by the final False.
    major=np.asarray([major_road(line) for line in lines]+[False])[owners]
    lo,hi=np.asarray(bounds).transpose(1,0,2) if bounds else (np.empty((0,2)),np.empty((0,2)))
    lat,lon,_=frame.enu_to_geodetic(*origin,0.)
    salt=zlib.crc32(f'{lat:.5f}/{lon:.5f}'.encode())
    rng=np.random.default_rng(salt)
    rng.shuffle(paths)
    jobs=[];sources=[];used=[];pending=[];limit=min(10,max(2,round(np.prod(size)/7700)))
    for j,q,d,half,cls in paths[:120]:
        if len(pending)>=limit*3:break
        k=int(rng.integers(0,2**31))
        if k%100>=62:continue
        main=cls in ('primary','secondary','tertiary','trunk')
        industrial=any(np.linalg.norm(pt-q)<110 for pt in industry)
        hot=industrial or lat>=60 or lon>=75
        roll=(k//100)%100
        if hot and cls in ('service','residential','unclassified','tertiary') and 2<=half<=6 and roll<(30 if industrial else 15):
            kind='crossing' if roll%3==0 else 'heat'
        elif main and roll<65:kind='billboard'
        elif cls=='trunk':continue
        else:kind=('wall','fence','column','cabinet','bins','billboard' if main or industrial or (cls!='service' and k%4==0) else 'column')[(k//113)%6]
        if k%100>=49:
            if cls=='trunk':continue
            kind=SMALL[(k//139)%4]
        elif kind=='fence' or (kind=='column' and k%3==0):
            kind=('fence','rail','mesh','spear')[(k//271)%4]
        urban=len(lines[j])>3 and bool(lines[j][3])
        # Thin candidates without rerolling rejected scenery into other props.
        density=(k//10000)%100
        if kind=='billboard' and density >= (40 if urban else 20):continue
        decorative=kind in FENCES or kind=='planter'
        if decorative and (main or (not urban and (kind=='planter' or density>=8))):continue
        w={'cones':3.4,'bollards':5.2,'stops':4.5,'planter':2.1,'rail':7.5,'mesh':7.5,'spear':7.5,'heat':17.,'crossing':2*(half+4.2),'wall':12.5,'fence':10.,'column':1.4,'billboard':6.3,'bins':4.,'cabinet':2.8}[kind]
        if ge and urban and cls in ('secondary','tertiary','unclassified','residential') and kind in ('column','cabinet','bins','billboard') and k//97%100<46:
            kind='ge_bakery' if k//67%2 else 'ge_kiosk'
            w=3.85
        v=d if k&1 else -d
        normal=np.array([-v[1],v[0]])
        cross=kind=='crossing'
        c=q if cross else q+normal*(half+(5.8 if kind=='billboard' else 4.25))
        u=normal if cross else (.8*v+.6*normal if kind=='billboard' else v)
        if kind in ('ge_bakery','ge_kiosk'):c=q+normal*(half+6.85)
        extent=w/2+(.99 if cross else .15)
        pts=c+np.linspace(-extent,extent,int(extent*3)+3)[:,None]*u
        if np.any(pts<3) or np.any(pts>size-3) or not all(roads.box_owns(box,*point) for point in pts[[0,-1]]+origin):continue
        if kind in ('ge_bakery','ge_kiosk'):pts=np.vstack([pts,pts-1.2*normal,pts+1.2*normal])
        l=pts.min(0)-1.05;h=pts.max(0)+1.05
        if ((lo<h).all(1)&(hi>l).all(1)).any():continue
        if any(np.linalg.norm(old-c)<max(18,oldw+w/2+4) for old,oldw in used):continue
        def hits(points,mask,margin):
            return len(points)>0 and np.any(mask) and np.any(fast._ef.points_near_segments(np.ascontiguousarray(points,float),A[mask],B[mask],W[mask]+margin))
        if hits(pts,owners!=j,2.55) or hits(pts[[0,-1]] if cross else pts,owners==j,2.35):continue
        if cross and hits(q[None,:],owners!=j,10.):continue
        if decorative and hits(pts,major,MAJOR_SETBACK):continue
        used.append((c,w/2));pending.append((kind,c,u,w,k,j,half,pts))
    if not pending:return []
    xy=np.concatenate([p[-1] for p in pending])+origin
    la,ln,_=frame.enu_to_geodetic(xy[:,0],xy[:,1],0.)
    heights=np.asarray(frame.geodetic_to_enu(la,ln,np.asarray(ground(la,ln),float))[2])
    n=0;counts={}
    for kind,c,u,w,k,j,half,pts in pending:
        z=heights[n:n+len(pts)];n+=len(pts)
        if not np.isfinite(z).all() or np.ptp(z)>(1.25 if kind in ('heat','crossing') else .07 if kind in SMALL else .4):continue
        if counts.get(kind,0)>=(1 if kind in ('crossing','billboard') else 3):continue
        sources.append((j,half))
        if ge and kind=='wall' and k//17%3==0:
            kind='ge_posters'
        seed=k>>8
        if ge and kind=='billboard':
            # Reserve the last 16 cells for shelter mosaics and shop labels on both faces.
            seed=seed%24 if seed%5<3 else 32+seed%42
        elif ge and kind=='column':
            seed%=35
        elif ge and kind in FENCES and seed%128>=112:
            seed-=80
        jobs.append((kind,c,u,w,float(max(z)),seed))
        counts[kind]=counts.get(kind,0)+1
        if len(jobs)>=limit:break
    nbase=len(jobs)
    clearance=W+np.where(major,MAJOR_SETBACK,2.55)
    grow(jobs,sources,box,origin,size,lo,hi,A,B,clearance,frame,ground,owners)
    if len(jobs)>nbase:counts['extensions']=len(jobs)-nbase
    if jobs:logging.getLogger('earthd.street').info('Street scenery %s near %.5f,%.5f',counts,lat,lon)
    return jobs

def guards(jobs,origin):
    for kind,c,u,w,g,k in jobs:
        if kind=="cones":continue
        for offset in ([-w/2,w/2] if kind=='crossing' else [0]):
            mid=origin+c+u*offset
            delta=np.abs(u)*(1.1 if offset else w/2)+1
            yield [*(mid-delta),g-1.6,*(mid+delta),g+8]

FENCES=('wall','fence','rail','mesh','spear')
SMALL=('cones','bollards','stops','planter')
def roadside(a,kind,w,g,k,collision):
    def ring(x,z,Z,r,R,color):
        n=6 if a.lite else 10
        def vertex(i,z,r):
            t=i*math.tau/n
            return a.pt(x+r*math.cos(t),-r*math.sin(t),g+z)
        for i in range(n):
            a.q([vertex(i,z,r),vertex(i+1,z,r),vertex(i+1,Z,R),vertex(i,Z,R)],0,color)
    if kind=='cones':
        if collision:return
        for x in np.linspace(-w*.41,w*.41,3):
            a.solid(x-.21,x+.21,-.21,.21,g-.035,g+.055,0,1)
            for z,Z,c in [(.055,.23,9),(.23,.32,0),(.32,.45,9),(.45,.54,0),(.54,.69,9)]:
                ring(x,z,Z,.177-.2*z,.177-.2*Z,c)
            ring(x,.69,.695,.039,0,9)
    elif kind=='bollards':
        c=(1,5,8)[k%3]
        for x in np.linspace(-w*.47,w*.47,4):
            if collision:a.solid(x-.09,x+.09,-.09,.09,g-.18,g+.91);continue
            ring(x,-.18,.09,.14,.14,1)
            ring(x,.09,.12,.14,.088,1)
            for z,Z,t in [(.12,.56,c),(.56,.65,0),(.65,.72,c),(.72,.81,0),(.81,.89,c),(.89,.95,1)]:
                ring(x,z,Z,.088,.088 if Z<.95 else 0,t)
    elif kind=='stops':
        for x in (-1.25,1.25):
            a.solid(x-.91,x+.91,-.14,.14,g-.07,g+.16,0,1)
            if not collision:
                for t in (-.62,0,.62):a.solid(x+t-.14,x+t+.14,-.145,.145,g+.02,g+.169,0,5)
    else:
        a.solid(-.96,.96,-.39,.39,g-.21,g+.56,11,0)
        if collision:return
        a.solid(-1,1,-.43,.43,g+.52,g+.62,0,7)
        a.solid(-.91,.91,-.34,.34,g+.62,g+.64,0,3)
        for i in range(7):
            x=-.78+i*.26
            H=.82+((k>>i)%4)*.06
            a.solid(x-.12,x+.12,-.23,.23,g+.635,g+H,0,10+i%2)
            if not a.lite:
                for y in [-.14,.14]:a.solid(x-.058,x+.058,y-.058,y+.058,g+H,g+H+.10,0,[5,8,0][(k+i)%3])

def grow(jobs,paths,box,origin,size,lo,hi,A,B,clearance,frame,ground,owners):
    """Extend both ends with full bays. A failed span also rejects its successors."""
    import roads,fast
    extra=[];reserved=[]
    for kind,c,u,w,g,k in jobs:
        radius=w/2+(.95 if kind=='crossing' else .17)
        reserved.append((c-abs(u)*radius-1,c+abs(u)*radius+1))
    for idx,(kind,c,u,w,g,k) in enumerate(jobs):
        if kind not in FENCES:continue
        j,half=paths[idx]
        P,Q=A[owners==j],B[owners==j]
        D=Q-P;L2=np.maximum(.0001,(D*D).sum(1))
        for sign in (-1,1):
            last=c+sign*u*w/2
            direction=u
            for step in range(2+(k//17)%2):
                goal=last+sign*direction*7.5
                near=P+D*np.clip(((goal-P)*D).sum(1)/L2,0,1)[:,None]
                ix=np.argmin(((near-goal)**2).sum(1))
                tangent=D[ix]/math.sqrt(L2[ix])
                if tangent@u<0:tangent=-tangent
                end=near[ix]+np.array([-tangent[1],tangent[0]])*(half+4.25)
                length=np.linalg.norm(end-last)
                if length<5 or length>9:break
                axis=sign*(end-last)/length
                if axis@direction<.95 or tangent@axis<.94:break
                pts=np.linspace(last,end,25)
                if np.any(pts<3) or np.any(pts>size-3) or not roads.box_owns(box,*(end+origin)):break
                l=pts.min(0)-.72;h=pts.max(0)+.72
                if ((lo<h).all(1)&(hi>l).all(1)).any():break
                if any(i!=idx and np.all(a<h) and np.all(b>l) for i,(a,b) in enumerate(reserved)):break
                if np.any(fast._ef.points_near_segments(np.ascontiguousarray(pts),A,B,clearance)):break
                extra.append((idx,sign,kind,(last+end)*.5,axis,length,k,pts))
                reserved[idx]=(np.minimum(reserved[idx][0],l),np.maximum(reserved[idx][1],h))
                last=end;direction=axis
    if not extra:return
    xy=np.concatenate([ex[-1] for ex in extra])+origin
    la,ln,_=frame.enu_to_geodetic(xy[:,0],xy[:,1],0.)
    Z=np.asarray(frame.geodetic_to_enu(la,ln,np.asarray(ground(la,ln),float))[2]).reshape(-1,25)
    stopped=set()
    for (idx,sign,kind,c,u,w,k,_),z in zip(extra,Z):
        if (idx,sign) in stopped:continue
        if not np.isfinite(z).all() or np.ptp(z)>.38:
            stopped.add((idx,sign));continue
        # Keep the finish, suppress repeated adverts along the same run.
        jobs.append((kind,c,u,w,float(max(z)),k+(1 if sign>0 else 2)*2**34))
