"""Astana skyline. Local metres, CCW exterior profiles, shared near/far silhouettes."""
import math
import numpy as np
import armenia,gehomes,kazakhstan

MAT='bne_kz_astana'
# OSM parent centres, expected area, artistic height, floor bands.
SITES={'baiterek':(51.128288,71.430455,174,105,27),
       'shatyr':(51.132509,71.403873,25870,150,5),
       'alem':(51.089252,71.416193,6924,100,8)}
TOWERS=('oval','twist','lantern','twin','sail','steps')
CIVIC=('ministry','colonnade')
MALL=('atrium','gallery')
GLASS=('f9bb45','ffda7d','48cac5','319dac','4c94d2','659fca','3678bd','8cbfda')
COLORS='ffffff e7e3d9 e6ae48 223b50 658599 8bcedd 2d7a99 c5dbdf f8d47e'.split()

def assign(s,at,area,year,box):
    form=at.get('_astana')
    if form in SITES:
        s.height,s.floors=SITES[form][3:]
        s.floor_h=s.height/s.floors
        s.roof='flat';s.hf=False;s.skel=None;s.eave=None
    else:
        if s.plain or s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal'):return
        if s.roof not in ('flat','hipped','gabled') or len(s.ring)>64:return
        k=armenia.seed(s)
        cls=s.cls
        n=s.floors or 0
        sub=at.get('subtype')
        if sub in ('industrial','religious','agricultural','education') or n<1:return
        if (cls in ('government','civic','townhall','courthouse','administrative','government_office') or sub=='government') and 450<area<40000 and n<=15:
            form=CIVIC[k//59%2]
        elif (cls in ('mall','shopping_centre','shopping_mall','department_store','retail','supermarket') or
              (cls in ('yes','building','commercial',None,'') and sub=='commercial' and area>4800)) and 1100<area<98000 and n<=6:
            form=MALL[k//59%2]
        elif 12<=n<=85 and 280<area<6200 and s.roof=='flat' and not (year and year<1995):
            tagged=cls in ('office','hotel','commercial','mixed_use') or sub=='commercial'
            if not tagged and (cls not in ('building','yes',None,'','apartments','residential') or k%100>=36):return
            _,_,a,b=box(s.ring)
            if b<6 or a>3.4*b or area<.74*4*a*b:return
            form=TOWERS[k//103%len(TOWERS)]
        else:return
    s.kz_form=form

def active(s,lo,hi):
    if not s.kz_form or s.min_h or s.holes or s.portal:return False
    return s.kz_form in SITES or hi-lo<4.

def draw(m,s,ring,box,z0,base,lite,mats,tok=None,far=False):
    kind=s.kz_form
    k=armenia.seed(s)
    a=gehomes.Kit(lite)
    center,u,A,B=box
    palette=COLORS+[GLASS[k//31%8],GLASS[(k//31+1)%8]]
    H=s.height
    def pt(x,y,z):return (*list(center+u*x+np.array([-u[1],u[0]])*y),base+z)
    def loop(rx,ry,z,n=16,x=0,rot=0,power=1):
        def curve(q):return math.copysign(abs(q)**power,q)
        return [pt(x+rx*curve(math.cos(t+rot)),ry*curve(math.sin(t+rot)),z) for t in (math.tau*i/n for i in range(n))]
    def join(p,q,t,c):
        for i in range(len(p)):a.q([p[i-1],p[i],q[i],q[i-1]],t,c)
    def cap(p,c):
        # Opposite perimeter strips avoid zero-area triangles at the poles.
        for i in range(len(p)//2-1):a.q([p[i],p[i+1],p[-2-i],p[-1-i]],7,c)
    def stack(profile,n,c,t=7):
        prev=None
        for z,r in profile:
            row=loop(r,r,z,n)
            if prev:join(prev,row,t,c)
            prev=row
        cap(prev,c)
    def rod(p,q,r,c):
        p=np.array(p);q=np.array(q)
        d=q-p;d/=np.linalg.norm(d)
        v=np.cross(d,[0,0,1] if abs(d[2])<.97 else [1,0,0])
        v*=r/np.linalg.norm(v);w=np.cross(d,v)
        join([p+t for t in (v,w,-v,-w)],[q+t for t in (v,w,-v,-w)],7,c)
    def orb(z,r,n,rows,col,grid):
        prev=None
        for i,t in enumerate(np.linspace(-1.51,1.51,rows+1)):
            rr=r*math.cos(t)
            row=loop(rr,rr,z+r*math.sin(t),n)
            if prev:
                for j in range(n):
                    glint=math.cos(math.tau*(j-.5)/n+1.1)*math.cos(t-.42)
                    tint=col if glint<.75 else (8 if col==2 else 5)
                    a.q([prev[j-1],prev[j],row[j],row[j-1]],1 if grid else 0,tint)
            prev=row
        cap(prev,col)
    bottom=z0-base
    if kind=='baiterek':
        stack([(bottom,8.1),(3,8.1),(8,5.3),(73,3.3),(84,7.6)],10 if lite else 18,4,3)
        orb(94,11,14 if lite else 28,9 if lite else 18,2,False)
        if tok is None:
            cnt=8 if lite else 16
            profile=[(1,8),(17,5.5),(47,4.3),(67,5.8),(79,10),(89,13),(96,12)]
            for j in range(cnt):
                t=math.tau*j/cnt
                def node(z,r,theta):return pt(r*math.cos(theta),r*math.sin(theta),z)
                for (z,r),(Z,R) in zip(profile,profile[1:]):
                    rod(node(z,r,t),node(Z,R,t),.34 if lite else .26,0)
                    if not lite:
                        steps=max(1,round((Z-z)/4))
                        for b in range(steps):
                            def end(i,t):return node(z+(Z-z)*i/steps,r+(R-r)*i/steps,t)
                            for sign in (-1,1):rod(end(b,t),end(b+1,t+sign*math.tau/cnt),.095,0)
    elif kind=='shatyr':
        n=18 if lite else 40
        profile=[(bottom,1,0),(12,1,0),(22,.94,0),(37,.70,.04),(60,.42,.10),(86,.20,.16),(110,.055,.21)]
        prev=None
        for z,r,x in profile:
            row=loop(A*r,B*r,z,n,x*A)
            if prev:
                join(prev,row,3 if z==12 else 0,6 if z==12 else 7)
                if tok is None and z>12:
                    for i in range(0,n,2 if lite else 1):rod(prev[i],row[i],.48,0)
                    if not lite:
                        for i in range(n):rod(row[i-1],row[i],.23,4)
            prev=row
        cap(prev,0)
        for dx in (-3,0,3):rod(pt(.21*A+dx,0,109),pt(.31*A+dx*.12,0,150),.74,3)
    elif kind=='alem':
        stack([(bottom,39),(7,39),(11,32),(20,24),(26,24)],16 if lite else 32,4,3)
        orb(60,40,16 if lite else 36,10 if lite else 22,6,True)
        if tok is None:
            for i in range(0,16,2 if lite else 1):
                t=math.tau*i/16
                for v,V in zip(np.linspace(-1.23,1.5,11),np.linspace(-1.23,1.5,11)[1:]):
                    def q(b):return pt(40.65*math.cos(t)*math.cos(b),40.65*math.sin(t)*math.cos(b),60+40.65*math.sin(b))
                    rod(q(v),q(V),.24,3)
    elif kind in TOWERS:
        n=10 if lite else 20
        # One podium joins the paired shafts, with no extra footprint.
        join(loop(A,B,bottom,n,power=.5),loop(A,B,.09*H,n,power=.5),3,3)
        cap(loop(A,B,.09*H,n,power=.5),4)
        for side in ((-1,1) if kind=='twin' else (0,)):
            high=H*(.81 if side<0 else 1)
            levels=max(4,min(9 if lite else 28,round(s.floors/(6 if lite else 3))))
            last=None
            for i in range(levels+1):
                f=i/levels
                r=.89
                x=side*.47
                if kind=='steps':r-=.09*int(f*3)
                if kind=='sail':r-=.35*f*f;x=.32*f*f
                if kind=='twist':r=.77+.09*math.cos(f*math.tau)
                z=H*.09+(high*.93-H*.09)*f
                row=loop(A*r*(.48 if side else 1),B*r,z,n,A*x,
                         f*1.22 if kind=='twist' else 0,.52 if kind in ('steps','twist','lantern') else 1)
                if last:
                    join(last,row,6 if lite else 3,10 if i%6==0 else 9)
                    if not lite and tok is None and kind in ('twist','sail','lantern'):
                        for j in range(0,n,4):rod(last[j],row[j],.16,8 if k%2 else 7)
                last=row
            crown=kind=='lantern' or k//77%3==0
            rim=loop(A*r*(.48 if side else 1)*(.64 if crown else .92),B*r*(.64 if crown else .92),high,n,A*x,
                     1.22 if kind=='twist' else 0,.52 if kind in ('steps','twist','lantern') else 1)
            join(last,rim,2,8 if crown else 3);cap(rim,4)
            if crown and tok is None:
                for j in range(0,n,2):rod(last[j],rim[j],.21,0)
    else:
        civic=kind in CIVIC
        edges=np.roll(ring,-1,axis=0)-ring
        lengths=np.linalg.norm(edges,axis=1)
        front=int(lengths.argmax())
        if kind=='atrium' and s.roof=='flat' and len(ring)==4 and B>9:
            # Barrel-vaulted skylight, capped at each end.
            for i in range(9):
                def arc(j,x):
                    t=j*math.pi/9
                    return pt(x,.42*B*math.cos(t),H+min(5.,.3*B)*math.sin(t))
                l=.58*A
                a.q([arc(i,-l),arc(i,l),arc(i+1,l),arc(i+1,-l)],1,5)
            for side in (-1,1):
                for i in range(4):
                    p=[arc(j,l*side) for j in (i,i+1,8-i,9-i)]
                    a.q(p if side>0 else p[::-1],7,6)
        for j,L in enumerate(lengths):
            if L<.05:continue
            a.wall(ring[j],edges[j]/L)
            a.panel(0,L,0,z0,base+H,8,1 if civic else 7)
            a.box(0,L,0,.43,base+H-.5,base+H,7,0)
            if j==front and L>16 and civic:
                span=min(14.,L*.23)
                x=L/2
                for i in range(3):
                    z=base+H+i*.52
                    a.box(x-span+i,x+span-i,-1.,1.72,z,z+.52,7,2 if i==1 else 0,True)
                if kind=='ministry':
                    a.box(x-span*.7,x+span*.7,-2.,1.22,base+H+1.56,base+H+4.7,8,0,True)
                    a.panel(x-1.45,x+1.45,1.25,base+H+1.65,base+H+4.58,14,0)
            bays=max(1,min(46,round(L/(4.35 if civic else 8.5))))
            w=L/bays
            for i in range(bays):
                x=i*w;X=x+w
                if w<1.4:continue
                entry=j==front and abs(i-(bays-1)/2)<1.1
                if civic:
                    for f in range(min(s.floors,15)):
                        h=H/s.floors
                        z=base+f*h
                        a.panel(x+.22*w,X-.22*w,.055,z+(.08 if entry else .23)*h,z+.81*h,4,7)
                    if j==front and (kind=='colonnade' or abs(i-(bays-1)/2)<3):
                        a.box(x+.05,x+.52,.22,1.38,z0,base+H-.58,9,0,True)
                        a.box(x,X,.01,1.65,base+H-.68,base+H+.32,7,0,True)
                        a.panel(x,X,1.67,base+H-.45,base+H-.26,7,2)
                else:
                    a.panel(x+.18,X-.18,.06,base+.15,base+H*.74,3,9 if kind=='atrium' else 5)
                    if kind=='gallery' and j==front:
                        a.box(x,x+.31,.06,.68,z0,base+H+.44,7,0,True)
                        if i%4==0 and not entry:a.panel(x+.35,X-.35,.13,base+.24,base+H*.64,14,0)
                    if j==front:
                        a.panel(x+.14,X-.14,.11,base+H*.76,base+H*.94,(12,13,15)[i%3] if i%2==0 or entry else 14,0)
                        a.box(x,X,.04,1.65,base+H*.68,base+H*.72,7,2 if entry else 0)
                if entry:a.panel(x+.13*w,X-.13*w,.16,base,base+min(H*.65,3.35),10,0)
        # The caller caps irregular civic and retail footprints.
    if tok is not None:a.flush(m,mats,palette,tok)
    else:emit(a,m,mats,palette)

def emit(a,m,mats,palette):
    p,t,col=zip(*a.faces)
    m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.asarray(col,np.int64),
            [(mats.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in palette])

def boulevards(frame,box,roads,rings,props,park,rails,obstacles,bands,ground):
    import azinfra,euguardrails
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if kazakhstan.zone(y,x)!='Astana':return []
    rails=euguardrails._rail_segments(rails)
    free=azinfra.clearance(roads,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    return [j._replace(kind='kz_median') for j in azinfra.medians(box,roads,ground,free,rails,wide=True)]

def median_art(a,j,solid):
    if solid:return
    import azroadart
    # Alternate planting beds, trees and twin lanterns at 30 m intervals.
    lamp=j.seed%6==2
    azroadart.build(a,j._replace(kind='az_median',seed=1 if lamp else j.seed),False)
    def block(x,y,w,d,z,Z,col):
        a.box(x-w,x+w,y-d,y+d,z,Z,7,col,True)
    if j.height>3.3 and not a.lite:
        for side in (-1,1):
            for i in range(5):
                block((i-2)*.88,side*j.height*.34,.32,.25,.12,.33,7 if i%2 else 8)
    if not lamp:return
    block(0,0,.35,.35,.11,.83,13)
    block(0,0,.14,.14,.83,8.98,13)
    for z in (.75,1.,6.75,8.13,8.86):block(0,0,.2,.2,z,z+.12,7)
    for side in (-1,1):
        for i in range(6):
            t=i/5
            block(0,side*(.24+t*1.16),.082,.13,7.04+1.18*math.sin(t*1.57),7.5+1.18*math.sin(t*1.57),13)
        y=side*1.43
        block(0,y,.34,.34,8.4,8.54,7)
        block(0,y,.25,.25,8.54,9.24,6)
        block(0,y,.35,.35,9.24,9.4,13)
        block(0,y,.13,.13,9.4,9.62,7)
        if not a.lite:
            for dx in (-.25,.25):
                for dy in (-.25,.25):block(dx,y+dy,.032,.032,8.54,9.24,13)
    block(0,0,.22,.22,9.,9.32,7)
