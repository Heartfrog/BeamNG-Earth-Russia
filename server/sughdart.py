"""Modular brick and glazed-tile architecture for Sughd and the Zeravshan valley."""
import math
import numpy as np
import armenia,dushart,gehomes,oshart

MAT='bne_tj_sughd'
UV=np.concatenate([gehomes.UV,gehomes.UV]).copy()
UV[:,:,0]=(UV[:,:,0]+(np.arange(32)[:,None]>=16))*.5
COLORS='ffffff fceacd 203745 c5744b 754327 198a8b 195889 b43729 eab657 8c9e4d 428350 8e4639 628646 d73921 f68c24 94b449 e8bb89 e2a05c 313346 d29669 9b623b f8d9ae'.split()
SIZE=dict(oshart.SIZE,wall=(8.,1.,7.),cotton=(6.,2.82,.8))
COLORS+=' 465f2d 668337 8f9945 f6efd6 faf9ee'.split()

class Kit(dushart.Kit):
    def q(self,pts,t,c=0):self.faces.append((pts,7 if t==51 else t,c))
    def flush(self,m,mats,tok=None):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        if tok is not None:
            m.quads(np.asarray(p,float),np.zeros((len(p),4,2)),np.zeros(len(p),np.int64),[tok])
        else:
            palette=[(mats.index(MAT),tuple(bytes.fromhex(c))+(255,)) for c in COLORS]
            m.quads(np.asarray(p,float),UV[list(t)],np.array(k,np.int64),palette)

    def brick(self,x,y,w,d,z,Z,col=16):
        self.block(x,y,w,d,z,Z,col,0)
        # box() assigns plain colour to its returns. Texture those existing faces.
        for i in (-4,-3):
            pts,_,shade=self.faces[i]
            self.faces[i]=(pts,0,shade)
        self.block(x,y,w+.28,d+.28,Z,Z+.19,20)
        self.block(x,y,w+.46,d+.46,Z+.19,Z+.36,1)

    def row(self,x,y,w,z,Z,t,step=4.4,side=1):
        n=max(1,min(32,round(w/step)))
        for i in range(n):
            X=x+w*((i+.5)/n-.5)
            b=side*w/n*.47
            self.panel(X-b,X+b,y,z,Z,t)

    def portal(self,x,y,w,z,Z,t=6):
        self.block(x,y,w,.85,z,Z,0,1)
        self.panel(x-w*.43,x+w*.43,y+.446,z,Z-.27,t)
        self.block(x,y,w+.42,1.07,Z,Z+.29,8)
        for s in (-1,1):
            X=x+s*w*.47
            self.block(X,y+.44,.077*w,.16,z,Z,5)
            if not self.lite:self.panel(X-.035*w,X+.035*w,y+.53,z,Z,1)

    def drum(self,x,y,z,r,h,col):
        self.turn(x,y,[(z,r*.96,0),(z+h*.21,r*.96,1),(z+h*.27,r,6),(z+h*.31,r,8)],20)
        self.dome(x,y,z+h*.31,r,h*.69,col,24)
        if not self.lite:
            for i in range(16):
                t=i*math.pi/8
                self.block(x+math.cos(t)*r*.96,y+math.sin(t)*r*.96,.16,.16,z,z+h*.21,5)

    def tower(self,x,y,g,h,r,peak=True):
        self.turn(x,y,[(g,r,0),(.08*h,r,19),(.11*h,r*.85,8),(.38*h,r*.74,16),
            (.417*h,r*.74,6),(.71*h,r*.61,16),(.765*h,r*.96,5),(.81*h,r*.96,1),
            (.83*h,r*.67,8),(.92*h,r*.66,19)],14)
        if not self.lite:
            for t in np.linspace(0,math.tau,8,endpoint=False):
                self.block(x+math.sin(t)*r*.65,y+math.cos(t)*r*.65,r*.29,r*.29,.84*h,.91*h,2)
        if peak:self.dome(x,y,.92*h,.76*r,.08*h,5,12)
        else:self.turn(x,y,[(.92*h,.77*r,0),(h,.79*r,16)],12)

    def timber(self,x,y,z,Z,r):
        if self.lite:self.block(x,y,2*r,2*r,z,Z,4);return
        self.turn(x,y,[(z,1.38*r,0),(z+.25,1.38*r,16),(z+.38,r,20),
            (Z-.55,.74*r,4),(Z-.44,1.18*r,8),(Z-.27,r*1.22,4),(Z,r*2.25,20)],8)
        self.block(x,y,r*6,.31,Z-.19,Z,0,3)

def arcade(a,x,y,w,z,Z,n):
    a.block(x,y,w+.45,2.36,Z,Z+.3,4,3)
    for X in np.linspace(x-w/2,x+w/2,n+1):a.timber(X,y+.83,z,Z,.15 if Z-z<5 else .23)
    a.row(x,y+1.2,w,Z-.54,Z,3,3.)

def bazaar(a,g):
    # The long axis of the hall runs back from the decorated western entrance.
    a.brick(0,-2,76,130,g,10,7)
    for s in (-1,1):
        a.brick(s*42,0,9,137,g,10.4,7)
        for i in range(16):
            y=-61+i*8.1
            a.block(s*46.6,y,.6,.63,0,10.5,1)
            X=s*46.55
            a.q([a.pt(X,y+s*3.35,1),a.pt(X,y-s*3.35,1),a.pt(X,y-s*3.35,9),a.pt(X,y+s*3.35,9)],21)
        a.brick(s*43,61,14,16,g,13,7)
        a.row(s*43,69.04,13,.4,12,21)
        a.block(s*43,61,14.8,16.6,13.4,14,1)
    # Barrel vault with transverse cream ribs.
    for i in range(12):
        t=math.pi*i/12;T=math.pi*(i+1)/12
        x,X=-36*math.cos(t),-36*math.cos(T)
        z,Z=10.45+8*math.sin(t),10.45+8*math.sin(T)
        a.q([a.pt(x,63,z),a.pt(X,63,Z),a.pt(X,-65,Z),a.pt(x,-65,z)],7,1 if i%3 else 21)
        for y in (-65,63):
            p=[a.pt(x,y,10),a.pt(X,y,10),a.pt(X,y,Z),a.pt(x,y,z)]
            a.q(p if y>0 else p[::-1],7,7)
    a.brick(0,62,75,7,g,12,7)
    a.row(0,65.56,74,.3,11.7,21,6.)
    for x in np.linspace(-36,36,13):
        a.block(x,66,.7,1.3,0,12.4,1)
        a.block(x,66,1.3,1.7,11,12.3,1)
    a.block(0,65,76,4.2,12.4,12.95,1)
    a.brick(0,65,26,8,g,18,7)
    a.panel(-10.6,10.6,69.08,.2,17.5,21)
    for s in (-1,1):
        a.block(12*s,69.1,1.33,1.56,0,18,1)
        a.panel(12*s-.68,12*s+.68,69.91,2,17,3)
    a.block(0,69.6,20,1.3,6.2,8.6,0,16)
    a.dome(0,65,18.4,7,4.6,7)
    for x in (-8,-4,0,4,8):a.panel(x-1.85,x+1.85,69.17,0,6,5)
    for s in (-1,1):
        for i in range(5):
            x=s*(16+i*4.2)
            oshart.canopy(a,x-2,x+2,66.7,69.7,3,1,5 if i%2 else 7)
            for dx in (-1.89,1.89):a.block(x+dx,69.45,.12,.12,-.22,3.01,4)
            if not a.lite:oshart.produce(a,x-1.81,x+1.81,69.41,0,i,True)

def battlements(a,x,y,w,d,z,col):
    n=max(1,round(w/2.05))
    for i in range(n):a.block(x+w*((i+.5)/n-.5),y,w/n*.56,d,z,z+.93,col,0)

def fort(a,g,w,d,h,mug=False,ramp=False):
    col=19 if mug else 16
    r=min(w*.106,d*.42,7.1)
    gap=0 if ramp else min(5.,w*.112)
    for s in (-1,1):
        if gap or s==1:
            L=w/2-gap if gap else w
            x=(gap+L/2)*s if gap else 0
            a.brick(x,0,L,d*.65,g,h*.56,col)
            battlements(a,x,d*.3,L,1.1,h*.56+.36,col)
            battlements(a,x,-d*.3,L,1.1,h*.56+.36,col)
        for X in ([w*.45,w*.215] if ramp else [w*.405,gap+r*1.10]):
            x=X*s
            H=h*(.81 if X>w*.29 else .92)
            a.turn(x,0,[(g,1.1*r,0),(H*.68,r*.94,col),(H*.71,r*.94,20),(H*.88,r*.91,col),
                (H*.95,r*1.09,col),(H,r*1.09,20)],16)
            for i in range(10):
                t=math.pi*i/5
                a.block(x+math.cos(t)*r*.91,math.sin(t)*r*.91,r*.32,r*.32,H,H+.92,col,0)
                if not a.lite:a.block(x+math.cos(t)*r*.96,math.sin(t)*r*.96,.32,.32,H*.49,H*.64,18)
    if ramp:return
    # Open archway, including the collision mesh. No hidden block across the entrance.
    for i in range(14):
        t=math.pi*i/14;T=math.pi*(i+1)/14
        l,R=-gap*math.cos(t),-gap*math.cos(T)
        z,Z=h*(.36+.32*math.sin(t)),h*(.36+.32*math.sin(T))
        D=d*.34
        for y in (D,-D):
            q=[a.pt(l,y,z),a.pt(R,y,Z),a.pt(R,y,h-1),a.pt(l,y,h-1)]
            a.q(q if y>0 else q[::-1],0,col)
        a.q([a.pt(l,-D,z),a.pt(R,-D,Z),a.pt(R,D,Z),a.pt(l,D,z)],7,20)
    a.block(0,0,gap*2.7,d*.71,h-1,h-.55,20)
    a.row(0,d*.36,gap*2.6,h-2.65,h-1.1,2,4.)
    battlements(a,0,d*.31,gap*2.45,1.3,h-.55,col)
    for s in (-1,1):a.block(s*(gap+.46),0,.92,d*.68,g,h-1,col,0)

def sheikh(a,g):
    a.brick(0,-25,60,30,g,10)
    a.brick(-23,11,21,44,g,9)
    a.brick(24,7,14,34,g,8)
    for x,y,d,H in ((31.,7,34,8),(-12.5,11,44,9),(30.,-25,30,10)):
        for i in range(6):
            l=y+d*(i/6-.5)+.17;r=l+d/6-.34
            a.q([a.pt(x+.06,r,.25),a.pt(x+.06,l,.25),a.pt(x+.06,l,H-.85),a.pt(x+.06,r,H-.85)],20)
    a.row(0,-40.08,59,.3,9.4,20,5.,-1)
    a.row(0,-9.93,27,9.48,10,2)
    a.row(-23,33.08,20,8.72,9,2)
    a.row(24,24.08,13,7.72,8,2)
    a.row(0,-9.94,28,0,9.4,20,4.)
    a.row(-23,33.06,20,0,8.7,6)
    a.row(24,24.06,13,.1,7.7,20)
    arcade(a,1,-8.6,28,0,8.6,7)
    arcade(a,24,25.3,13,0,7.4,4)
    a.drum(0,-25,10.4,8,6.6,5)
    a.portal(-23,33.8,11,0,12.5)

def sacred(a,kind,w,d,g,H,k):
    col=(16,19,17,21)[k%4];glaze=(5,6,5)[k//7%3]
    h=H*.52
    if kind=='kok':
        a.brick(-w*.27,0,w*.46,d,g,h,16)
        for s in (-1,1):
            a.brick(w*.21,s*d*.39,w*.57,d*.22,g,h*.63,16)
            a.row(w*.21,s*d*.39+d*.11+.04,w*.56,.2,h*.57,20)
        a.drum(-w*.27,0,h+.4,8,H-h-.4,6)
        a.portal(-w*.27,d*.5+.25,11,0,h+3)
        return
    school=kind in ('school','madrasa')
    tomb=kind in ('tomb','shrine')
    if school:h=H*.78
    a.brick(0,0,w,d,g,h,col)
    for s in (-1,1):
        a.row(0,s*(d/2+.052),w*.97,.22,h*.85,20 if not school else 19,4.25,s)
        a.row(0,s*(d/2+.061),w,h*.86,h,2,5.6,s)
        for j in range(max(1,round(d/4.2))):
            n=max(1,round(d/4.2));y=d*((j+.5)/n-.5)
            b=s*d*.44/n;X=s*(w/2+.057)
            a.q([a.pt(X,y+b,.3),a.pt(X,y-b,.3),a.pt(X,y-b,h*.9),a.pt(X,y+b,h*.9)],20,0)
    a.portal(0,d/2+.33,min(w*.62,h*.98),0,min(h*1.32,H-.3))
    if school:
        for s in (-1,1):a.tower(s*w*.46,d*.45,g,H,min(1.4,w*.06))
    else:
        r=min(w*.34,d*.39)
        a.drum(0,0,h+.37,r,H-h-.37,glaze if kind!='tomb' else 5)
        if not tomb:
            for s in ((1,-1) if w>21 and k%3 else (1,)):
                a.tower(s*w*.435,d*.4,g,H*1.22,min(w*.065,d*.084,2.2))

def model(m,s,box,lo,hi,lite,mats,tok=None):
    from sughd import SITES
    kind=s.tj_north
    if kind in SITES:
        c=s.ring.mean(0);u=s.ring[1]-s.ring[0];u=u/np.linalg.norm(u)
        w,d,H=SITES[kind][-3:]
    else:
        c,u,A,B=box(s.ring);w,d=A*1.9,B*1.89
        H=max(7.8,min(32,s.height*1.28+math.sqrt(w*d)*.36))
    a=Kit(lite);a.wall(c,u);g=lo-hi-1.8
    if kind=='panj':bazaar(a,g)
    elif kind=='sheikh':sheikh(a,g)
    elif kind=='minaret':a.tower(0,0,g,21,2.,False)
    elif kind in ('citadel','mug','rampart'):fort(a,g,w,d,H,kind=='mug',kind=='rampart')
    else:sacred(a,kind,w,d,g,H,armenia.seed(s))
    pts,t,k=zip(*a.faces)
    p=np.asarray(pts,float);p[:,:,2]+=hi
    a.faces=list(zip(p,t,k))
    a.flush(m,mats,tok)

def shops(m,s,r,z0,top,lite,mats):
    a=Kit(lite);k=armenia.seed(s);kind=s.tj_north
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4 else int(lengths.argmax())
    tea=kind=='tea';baz=kind=='market'
    base=top-s.height
    n=max(1,min(s.floors,int(s.height/2.6)))
    h=s.height/n
    for j,(v,L) in enumerate(zip(edges,lengths)):
        if L<.02:continue
        a.wall(r[j],v/L)
        count=max(1,min(40,round(L/(4.2 if baz else 3.54))))
        w=L/count;col=(16,17,19,3,21)[k//27%5]
        trading=j==front or (baz and L>7 and j%2==front%2)
        d=.99 if tea else .75
        if trading and w>1.75:
            cap=base+min(2.55,h*.75)
            a.block(L/2,d*.45,L+.13,d+.32,cap,cap+.15,4)
            for i in range(count):
                x=w*(i+.5)
                door=i==count//2 or (not tea and i%3==1)
                a.panel(x-w*.44,x+w*.44,.068,base+(.02 if door else .42),cap,5 if door else 4)
                a.block(x,d,w,.19,cap,cap+.54,4)
                t=8 if tea and door else 3 if tea else (12,13)[i%2] if kind=='fruit' else (10,11,14,15,17,9)[(k+i)%6]
                a.panel(x-w*.493,x+w*.493,d+.11,cap+.03,cap+.52,t)
                if not door and (baz or kind=='fruit') and not lite and L<92:
                    oshart.produce(a,x-w*.42,x+w*.42,d+.18,base,k+i,simple=L>27)
                if not lite and (tea or i%2==0):a.timber(i*w+.095,d,base-.14,cap,.111)
            a.timber(L-.115,d,base-.14,cap,.111)
        for i in range(count):
            x=i*w
            a.panel(x,x+w,0,z0,top,0,col)
            if w<1.75:continue
            for f in range(1 if trading else 0,n):
                z=base+f*h
                a.panel(x+.25,x+w-.25,.04,z+.37,z+h-.47,20 if baz or k%3 else 4)
            a.panel(x,x+w,.062,top-.38,top-.03,2 if baz or i%4==0 else 3)
        a.block(L/2,.09,L,.33,top-.04,top+.16,4 if tea else 16)
    a.flush(m,mats)

def roof(m,s,box,z,lite,mats):
    if s.roof!='flat' or s.tj_north not in ('market','tea'):return
    c,u,A,B=box
    if abs(np.sum(s.ring[:,0]*np.roll(s.ring[:,1],-1)-s.ring[:,1]*np.roll(s.ring[:,0],-1)))<7.35*A*B:return
    a=Kit(lite);a.wall(c,u)
    n=max(1,min(15,round(A/4))) if s.tj_north=='market' else 1
    for i in range(n):
        x=-A*.94+1.88*A*i/n
        X=x+1.88*A/n
        rise=min(2.5,A/n*.34)
        oshart.canopy(a,x,X,-B*.94,B*.94,z+.12,rise,5+(i+armenia.seed(s))%2)
        for side in (-1,1):
            y=B*.94*side
            for l,r,h,H in ((x,(x+X)/2,z+.06,z+rise+.06),((x+X)/2,X,z+rise+.06,z+.06)):
                q=[a.pt(l,y,z-.05),a.pt(r,y,z-.05),a.pt(r,y,H),a.pt(l,y,h)]
                a.q(q if side==1 else q[::-1],3,0)
            if n==1:a.panel(side*-.68,side*.68,y+side*.02,z+.12,z+.12+rise*.68,18)
    a.flush(m,mats)

def gate(m,mats,run,g,k,h,lite):
    import yards
    a=Kit(lite)
    x=run[3];r=yards.HALF_SPAN
    # The masonry rests on existing posts and does not narrow the gate opening.
    z=max(3.1,h+.58)
    for side in (-1,1):
        p=x+r*side
        a.block(p,0,.25,.33,h+.16,z+.09,16,0)
        a.block(p,0,.36,.41,z-.18,z+.1,5)
    for i in range(12):
        t=math.pi*i/12;T=t+math.pi/12
        def point(theta,R,y):
            return a.pt(x+R*math.cos(theta),y,z+.59*R*math.sin(theta))
        for y in (-.17,.17):
            q=[point(t,r-.13,y),point(t,r+.13,y),point(T,r+.13,y),point(T,r-.13,y)]
            a.q(q if y>0 else q[::-1],1 if k%2 else 3)
        for R in (r-.13,r+.13):
            q=[point(t,R,.17),point(t,R,-.17),point(T,R,-.17),point(T,R,.17)]
            a.q(q if R>r else q[::-1],7,6 if k%2 else 4)
    p,t,i=zip(*a.faces)
    a.faces=list(zip(yards.transform(np.asarray(p,float),run,g),t,i))
    a.flush(m,mats)

def detail(a,j,solid):
    if j.kind=='cotton':
        if not solid:cotton_rows(a,j)
        return
    if j.kind!='wall':
        oshart.detail(a,j,solid)
        return
    a.wall(j.c,j.u)
    w=j.width/2
    a.box(-w,w,-.81,.81,-.65,5.1,0,19,True)
    if solid:return
    a.box(-w,w,-.94,.94,4.72,4.92,7,20,True)
    n=max(1,round(w))
    for i in range(n):
        x=-w+(i+.5)*2*w/n
        a.box(x-.47,x+.47,-.83,.83,5.1,5.93,0,16,True)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,detail,MAT,COLORS,UV)

def attach(bld,jobs,box):
    import kzhighart
    for kind,batch in [('wall',45),('trade',6),('crop',56)]:
        work=[j for j in jobs if ('crop' if j.kind=='cotton' else j.kind if j.kind in ('wall','crop') else 'trade')==kind]
        for i in range(0,len(work),batch):
            boxes=bld[1] if bld else []
            bld=kzhighart.attach(bld,work[i:i+batch],box,mesh,SIZE)
            if kind=='crop' and bld:bld=bld[0],boxes,bld[2]
    return bld

def cotton_rows(a,j):
    """Low leaf ridges with scattered split bolls, simplified to five ridges in the far mesh."""
    a.wall(j.c,j.u)
    w=j.width/2
    rng=np.random.default_rng((j.seed+round(j.c[0]*11)+round(j.c[1]*29))%2**32)
    for i in range(5):
        y=(i-2)*1.09
        h=.48+.055*((j.seed+i)%4)
        top=.03 if a.lite else .19
        for side in (-1,1):
            r,l=sorted(((y+side*.49,-.08),(y+side*top,h)),reverse=True)
            a.q([a.pt(-w,*r),a.pt(w,*r),a.pt(w,*l),a.pt(-w,*l)],7,22+(i+j.seed+(side>0))%2)
        a.q([a.pt(-w,y+top,h),a.pt(w,y+top,h),a.pt(w,y-top,h),a.pt(-w,y-top,h)],7,24)
        if a.lite:continue
        for t in range(10):
            x=-w+.28+t*.6+rng.uniform(-.12,.12)
            b=y+rng.uniform(-.14,.14)
            r=rng.uniform(.066,.115)
            # A tilted leaf on each shoulder breaks up the continuous ridgeline.
            for side in (-1,1):
                tip=y+side*rng.uniform(.31,.51)
                z=h+rng.uniform(-.1,.04)
                leaf=[a.pt(x-.24,y,h-.04),a.pt(x-.11,tip,z),
                      a.pt(x+.09,tip,h-.11),a.pt(x+.19,y,h-.04)]
                a.q(leaf if side>0 else leaf[::-1],7,23+(t+i)%2)
            # Two folded facets meet on a ridge. No alpha cards or physics mesh.
            for side in (-1,1):
                R,L=sorted(((b+side*r,h-.012),(b,h+r)),reverse=True)
                a.q([a.pt(x-r,*R),a.pt(x+r,*R),a.pt(x+r*.62,*L),a.pt(x-r*.62,*L)],7,25+(t%2))
