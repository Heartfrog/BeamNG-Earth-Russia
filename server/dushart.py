"""Shared Dushanbe atlas. Local x along the facade, positive y toward the street."""
import math
import numpy as np
import arcade,gehomes,armenia

MAT='bne_tj_city'
COLORS='ffffff eee9d8 d79b32 11878e 16455a 566065 fbd466 923230 478451 e2c598 75c3d4 313840 faf5ee 82552e b1a99b 225554 8da252'.split()

# Panels share one continuous flag design across a shallow ripple.
def cloth_uv(i):
    cell=gehomes.UV[9].copy()
    cell[:,0]=cell[0,0]+(cell[1,0]-cell[0,0])*(np.array([0,1,1,0])+i)/8
    return cell

UV=np.concatenate([gehomes.UV,[cloth_uv(i) for i in range(8)]])

class Kit(arcade.Kit):
    def flush(self,m,mats):
        if not self.faces:return
        p,t,col=zip(*self.faces)
        m.quads(np.asarray(p,float),UV[np.where(np.asarray(t)==51,7,t)],np.asarray(col,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in COLORS])

    def block(self,x,y,w,d,z,Z,c=0,t=7):
        self.box(x-w/2,x+w/2,y-d/2,y+d/2,z,Z,t,c,True)

    def turn(self,x,y,profile,n=16,squash=1.):
        # A sequence of (height, radius, colour of band below it). Cap with convex quads.
        if self.lite:n=max(6,n//4*2)
        unit=[(math.cos(t*math.tau/n),-squash*math.sin(t*math.tau/n)) for t in range(n)]
        prev=None
        for z,r,c in profile:
            ring=[self.pt(x+r*i,y+r*j,z) for i,j in unit]
            if prev:
                for i in range(n):self.q([prev[i-1],prev[i],ring[i],ring[i-1]],7,c)
            prev=ring
        for i in range(1,n-2,2):self.q([ring[0],ring[i],ring[i+1],ring[i+2]],7,c)

    def dome(self,x,y,z,r,h,c,n=20):
        self.turn(x,y,[(z,r,0),(z+.12*h,r,2),(z+.18*h,r*1.05,6),
            (z+.48*h,r*.96,c),(z+.74*h,r*.7,c),(z+.95*h,r*.15,c),(z+h,r*.04,6)],n)

    def column(self,x,y,z,Z,r):
        if self.lite:self.block(x,y,1.7*r,1.7*r,z,Z,1);return
        self.turn(x,y,[(z,r*1.28,1),(z+r*.62,r*1.28,1),(z+r*.91,r,2),
            (Z-r*1.24,r*.82,0),(Z-r*.95,r*1.15,2),(Z,r*1.42,1)],8)

    def hall(self,x,y,w,d,z,Z,t=4):
        # Windows on all four sides, including returns and courtyard elevations.
        origin,axis=self.a,self.u
        c=np.array(self.pt(x,y,0)[:2])
        u=np.array(axis);v=np.array([-u[1],u[0]])
        self.block(x,y,w,d,z,Z,1,8)
        for a,b,L,D in ((u,-v,w,d),(-u,v,w,d),(v,u,d,w),(-v,-u,d,w)):
            self.wall(c+b*(D/2+.045),a)
            N=max(1,round(L/(5.8 if t==6 else 16)))
            for j in range(N):
                p=L*(j/N-.5);q=p+L/N
                self.panel(p+.19,q-.19,0,z+.8,Z-.65,t)
        self.wall(origin,axis)
        self.block(x,y,w+.7,d+.7,Z,Z+.45,2)
        self.block(x,y,w+1,d+1,Z+.45,Z+1,1)

    def crown(self,x,y,z,r,h):
        self.turn(x,y,[(z,r*.66,2),(z+.16*h,r*.73,6),(z+.23*h,r*.69,2),
                       (z+.52*h,r*.9,6)],20)
        for i in range(12):
            t=i*math.pi/6
            p=x+r*.86*math.cos(t);q=y+r*.86*math.sin(t)
            top=z+h*(1 if i%2==0 else .82)
            self.turn(p,q,[(z+h*.43,r*.21,2),(z+h*.64,r*.23,2),(top,r*.035,6)],6)

def palace(a,g):
    a.block(0,0,96,74,g,3,1,8)
    a.hall(0,0,89,62,3,22)
    for side in (-1,1):
        for y in (-26,26):
            a.block(side*41,y,12,13,2.94,24,1,8)
            a.block(side*41,y,12.8,13.8,24,24.75,2)
            a.block(side*41,y,13.3,14.3,24.75,25.25,1)
            for j in (-1,0,1):
                X=side*41+j*3.7
                sign=1 if y>0 else -1
                a.panel(X-1.65*sign,X+1.65*sign,sign*32.61,5,22,6)
        for j in range(7):
            x=(j-3)*6.5
            a.panel(x-side*3,x+side*3,31.25*side,4,21.5,6)
        a.block(0,side*36,55,11.3,3.8,4.2,2)
        a.block(0,side*36,55,11.3,23,24,1)
        a.block(0,side*36,57,12.1,23.1,23.4,2)
    for s in (-1,1):
        a.hall(s*51,0,24,48,g,20)
        a.block(s*51,0,19,42,21,23,1)
        a.block(0,36*s,53,10,1,4,1,8)
        for i in range(3):a.block(0,(41.5+i)*s,46,1,g,3-i,14)
        for x in np.linspace(-24,24,12):a.column(x,38*s,4,24,1.08)
        for x in (-40,-35,-30,30,35,40):a.column(x,33*s,3,21,.76)
        a.block(0,s*35,53,11,24,26,1,8)
        a.block(0,s*35,54,12,26,26.52,2)
        a.block(0,s*35,55,13,26.52,27,1)
        for i in range(6):a.block(0,s*35,48-i*8,10,27+i*.66,27+(i+1)*.66,1)
        a.panel(-2.2*s,2.2*s,41.58*s,25.6,30.,10)
    a.turn(0,0,[(23,21,1),(26,21,1),(27,19,2),(32,19,1),(33,20,6)],24)
    if not a.lite:
        for i in range(24):
            t=i*math.pi/12
            a.block(math.cos(t)*19,math.sin(t)*19,1.2,1.2,27,32,2)
    a.dome(0,0,33,18,16,2,32)
    a.turn(0,0,[(48,.14,0),(55,.09,2)],6)
    a.panel(.1,6,0,51.8,54.75,9)
    a.panel(6,.1,-.02,51.8,54.75,9)

def navruz(a,g):
    a.hall(0,-42,106,31,g,19,6)
    a.hall(-2,-2,36,68,g,17,6)
    for x,y,r,z in ((-42,-42,15,20),(38,-42,15,20),(-2,-42,20,20),(-2,39,24,19)):
        if y==39:
            a.turn(x,y,[(g,23,0),(3,23,9),(4,19,2),(17,19,4),(18,24,1),(19,24,2)],24)
            for t in np.linspace(0,math.tau,24,endpoint=False):
                a.column(x+math.cos(t)*21,y+math.sin(t)*21,3,18,.55)
        a.turn(x,y,[(z,r,13),(z+1,r,2),(z+6,r*.61,3),(z+7,r*.69,2),(z+10,r*.4,3)],12)
        a.dome(x,y,z+10,r*.33,8 if r>=20 else 4,3,12)
    for s in (-1,1):
        for y in range(-22,26,5):a.column(-2+s*21,y,0,17,.64)
        a.block(-2+s*20,0,5,53,17,18,13)
        for i in range(7):
            x=26+i*4
            a.panel(min(s*x,s*(x+4)),max(s*x,s*(x+4)),-26.3,12,17,10)
            a.column(s*x,-25.5,0,18,.64)

def mosque(a,g):
    # West prayer hall and an open courtyard bounded by three arcades.
    a.hall(-48,-4,86,113,g,19,6)
    for y in (-51,43):a.hall(43,y,96,14,g,11,6)
    a.hall(84,-4,14,80,g,12,6)
    a.hall(84,-4,21,26,g,23,6)
    a.turn(-48,-4,[(20,24,0),(24,24,1),(25,23,2)],28)
    a.dome(-48,-4,25,22,18,3,28)
    for i in range(17):
        x,y=[(-80+16*j,k) for k in (-46,38) for j in range(5)][i] if i<10 else (12+20*((i-10)%4),-51 if i<14 else 43)
        a.dome(x,y,20 if i<10 else 12,6.7,7.8,3,12)
    for x in (-88,88):
        for y in (-57,49):
            a.turn(x,y,[(g,5.1,0),(10,5.1,1),(13,3.5,2),(42,2.7,0),(44,4.2,2),
                (46,4.2,1),(47,2.45,3),(58,2.2,1),(60,3.8,2),(62,3.8,1),(66,2.2,1)],12)
            a.dome(x,y,66,2.6,8,3,12)
    for y in (-19,11):
        a.turn(95,y,[(g,2,0),(17,1.6,1),(18,2.1,2),(21,.3,3)],8)
    if not a.lite:
        for y in (-42,34):
            for x in range(0,78,5):a.column(x,y,0,11,.52)
            a.block(38,y,81,4,11,12,2)

def flag(a,g):
    a.turn(0,0,[(g,2,0),(2,2,14),(3,1.38,1),(9,1.38,5),(10,1.02,6),(165,.32,0)],16)
    # Two-sided cloth on the mast, with a single continuous flag texture.
    def cloth(i,z):
        t=i/8
        return a.pt(.31+59*t,2.7*math.sin(3*math.pi*t),z-2*t+1.35*math.sin(2*math.pi*t))
    for i in range(8):
        p=[cloth(i,133),cloth(i+1,133),cloth(i+1,163),cloth(i,163)]
        a.q(p,16+i);a.q([p[1],p[0],p[3],p[2]],16+i)

def independence(a,g):
    a.turn(0,0,[(g,38,0),(6,38,1),(7,36,2),(18,34,1),(19,35,6),(27,25,1),
                (29,26,2),(30,24,1),(34,15,1),(39,12,6),(97,8,1),(103,12,2),(105,13,6)],32)
    for i in range(20):
        t=i*math.pi/10
        x,y=math.cos(t),math.sin(t)
        a.turn(33*x,33*y,[(6,2.9,1),(17,2.6,0),(19,2.3,2)],8)
        if i%2==0:
            u=np.array([y,x]);origin,axis=a.a,a.u
            a.wall(origin,np.array([[axis[0],-axis[1]],[axis[1],axis[0]]])@u)
            a.q([a.pt(-.8,12.15,39),a.pt(.8,12.15,39),a.pt(.48,8.15,97),a.pt(-.48,8.15,97)],7,2)
            a.wall(origin,axis)
    a.crown(0,0,105,16,16)

def somoni(a,g):
    for i in range(4):a.block(0,0,45-2*i,29-2*i,g if i==0 else i*.65,(i+1)*.65,14 if i%2 else 1)
    for s in (-1,1):
        a.block(13*s,-3,6,8,2.6,7,4)
        a.block(13*s,-3,4,5,7,24,2)
        a.block(13*s,-.46,2.2,.2,7,24,6)
        a.block(13*s,-3,5,6,22,24,6)
        # Paired bronze lions guarding the plinth.
        a.block(8*s,6,4.5,8,2.6,4.5,1,8)
        a.turn(8*s,6,[(4.5,1.4,0),(5.6,1.58,13),(6.8,1.1,13)],10,1.83)
        a.turn(8*s,8,[(5,1.1,0),(7,1.5,13),(8.6,1.05,13),(9,.46,13)],10)
        for x in (-1,1):a.block(8*s+x,9,.59,1.9,4.5,5.5,13)
    for i in range(16):
        t=i*math.pi/16;T=t+math.pi/16
        def p(t,r,y):return a.pt(math.cos(t)*r,y,24+math.sin(t)*r*.78)
        for y,Y in ((-.5,-5.5),(-5.5,-.5)):
            r,R=(11,15) if y>Y else (15,11)
            a.q([p(t,r,y),p(t,R,y),p(T,R,y),p(T,r,y)],7,2)
            a.q([p(t,R,y),p(t,R,Y),p(T,R,Y),p(T,R,y)],7,6)
    a.crown(0,-3,34,4.7,6)
    a.block(0,2,12,10,2.6,4,2)
    a.block(0,2,9,8,4,11,4,8)
    a.block(0,2,10,9,11,12,2)
    # Flared robe, sash, shoulders, face, headdress and sceptre.
    a.turn(0,2,[(12,3,2),(13,3.1,2),(19,1.55,2),(19.4,1.7,6),(23,2.46,2),
                (23.8,1.3,6),(24,.72,2),(25.7,1.18,6),(26.5,1.12,2)],12,.71)
    a.crown(0,2,26,1.5,1.9)
    a.block(0,-2,.23,.21,31.2,34,6)
    a.turn(2.15,2,[(17.9,.55,2),(19.3,.72,6),(22.86,.77,2),(23.12,.31,2)],8)
    a.turn(-2.6,2,[(20.6,.65,2),(22.9,.75,2),(23.18,.27,6)],8)
    a.block(0,2.91,.33,.43,24.58,25.23,6)
    a.block(0,2.89,1.28,.24,24.17,24.45,2)
    a.turn(0,2,[(18.9,1.7,0),(19.5,1.78,6)],12,.78)
    for i in range(-2,3):
        a.q([a.pt(i*.9-.13,4.24-abs(i)*.247,12.5),a.pt(i*.9+.13,4.24-abs(i)*.247,12.5),
             a.pt(i*.48+.06,3.23-abs(i)*.12,19),a.pt(i*.48-.06,3.23-abs(i)*.12,19)],7,6)
    a.panel(-2.1,2.1,6.05,5.6,9.8,11)
    for i in range(12):
        t=(i-6)*.18;T=t+.18
        def edge(theta,r):return a.pt(r*math.sin(theta),-2,27+r*.70*math.cos(theta))
        q=[edge(t,6),edge(T,6),edge(T,6.4),edge(t,6.4)]
        a.q(q,7,6);a.q(q[::-1],7,6)
    for i in range(7):
        t=(i-3)*.36
        a.dome(6*math.sin(t),-2,26.8+4.2*math.cos(t),.46,.86,6,8)
    a.block(-2.8,2,2.35,1.5,21,22.65,2)
    a.block(-3.62,2,1.1,1.25,21,24,6)
    a.block(-4,2,.25,.25,17,27,2)
    a.dome(-4,2,27,.58,1,6,8)

MODELS=dict(nations=palace,navruz=navruz,mosque=mosque,flag=flag,somoni=somoni,independence=independence)

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    c=s.ring.mean(0);u=s.ring[1]-s.ring[0];u=u/np.linalg.norm(u)
    a.wall(c,u)
    MODELS[s.tj_form](a,-2.5)
    if tok:
        if s.tj_form=='nations':a.faces=a.faces[:-2]
        # Use the actual low-detail hard surfaces, omitting the fabric high above the street.
        if s.tj_form=='flag':a.faces=a.faces[:-16]
        pts=np.asarray([p for p,t,k in a.faces],float)
        pts[:,:,2]+=lo
        m.quads(pts,np.broadcast_to(gehomes.UV[7],(len(pts),4,2)).copy(),np.zeros(len(pts),np.int64),[tok])
    else:
        pts,t,k=zip(*a.faces)
        p=np.asarray(pts,float);p[:,:,2]+=lo
        a.faces=list(zip(p,t,k))
        a.flush(m,mats)
def city(m,s,r,z0,base,lite,mats,kit=Kit,style=None):
    a=kit(lite)
    k=armenia.seed(s);form=style or s.tj_form
    top=base+s.height
    edges=np.roll(r,-1,axis=0)-r
    sizes=np.linalg.norm(edges,axis=1)
    front=int(np.argmax(sizes))
    glass=(k//23)%3
    n=max(1,s.floors or 1)
    for i,(p,edge,L) in enumerate(zip(r,edges,sizes)):
        if L<.001:continue
        a.wall(p,edge/L)
        a.panel(0,L,0,z0,base+.34,8,14)
        W=max(1,round(L/(12 if form in ('ministry','crown','hotel') else 8)))
        H=max(1,round(n/4))
        if lite:W=min(6,W);H=min(5,H)
        face={'ministry':4,'mall':glass,'hotel':5,'glass':glass,'crown':4+k//991%2}[form]
        for j in range(W):
            tile=face
            if form=='glass' and j%4==k%4:tile=3 if k%2 else (glass+1)%3
            if form in ('hotel','crown') and W>=3 and abs(j*2+1-W)<=1:tile=glass
            x,X=j*L/W,(j+1)*L/W
            for h in range(H):
                z=base+.34+(s.height-.34)*h/H
                a.panel(x,X,0,z,base+.34+(s.height-.34)*(h+1)/H,tile)
            if L<6 or lite or W>26:continue
            if j:a.block(x,.1,.38,.34,base,top,2 if form=='glass' else 1)
            if form=='mall' and (j+k)%3==1:a.block((x+X)/2,.16,(X-x)*.63,.28,base+1,top-.52,1,8)
        if L<6:continue
        a.block(L/2,.075,L,.38,top-.68,top-.4,2)
        a.block(L/2,.15,L+.2,.5,top-.4,top+.28,1)
        if i!=front and (L<.8*sizes[front] or edge@edges[front]>=0):continue
        x=L/2
        if form=='ministry':
            span=min(44,L*.77)
            ht=base+min(18,s.height*.84)
            a.block(x,.6,span+1,1.55,ht,ht+.82,1,8)
            a.block(x,.64,span+1.15,1.65,ht+.82,ht+1,2)
            count=max(4,2*round(span/7))
            for X in np.linspace(x-span/2,x+span/2,count):a.column(X,1,base,ht,min(.38,span/count*.14))
            a.panel(x-1.45,x+1.45,.08,base+.1,base+min(5,s.height*.77),6)
            a.panel(x-1.1,x+1.1,1.5,ht-.6,ht+1.55,14 if style else 10)
            for side in (-1,1):
                X=x+side*span*.32
                a.panel(X-1,X+1,1.5,ht-2,ht-.15,9)
        else:
            span=min(11,L*.58)
            a.block(x,.18,span,.43,base,base+3.75,0,glass)
            a.block(x,.72,span+.4,1.64,base+3.65,base+3.95,2 if form!='mall' else 4)
            if form in ('mall','hotel'):
                a.block(x,.3,span,.64,base+4,base+5.55,0,12 if form=='hotel' else 13)
            if form=='crown' and not lite:
                for j in (-1,1):
                    X=x+L*.34*j
                    for h in range(1,n):
                        z=base+h*s.height/n
                        a.block(X,.4,min(4,L*.19),.95,z,z+.19,1)
                        a.block(X,.75,min(4,L*.19),.18,z+.19,z+1.12,0,glass)
    a.flush(m,mats)

def roof_detail(m,s,box,top,lite,mats):
    c,u,A,B=box
    a=Kit(lite);a.wall(c,u)
    k=armenia.seed(s)
    form=s.tj_form
    r=min(A*.44,B*.69,9.)
    if form in ('hotel','crown','glass'):
        color=3 if k%2 else 2
        for j in range(2+k//83%3):
            w=r*(1.83-.32*j)
            a.block(0,0,w,w*.81,top+j*1.5,top+j*1.5+1.27,0,k//23%3)
            a.block(0,0,w+.23,w*.81+.23,top+j*1.5+1.27,top+(j+1)*1.5,color)
        z=top+(2+k//83%3)*1.5
        if form!='glass':
            if k%2:a.crown(0,0,z,r*.62,3.3)
            else:a.dome(0,0,z,r*.52,4,2)
        else:a.turn(0,0,[(z,.36,1),(z+6,.07,2)],6)
    elif form=='ministry':
        a.turn(0,0,[(top,r*1.12,1),(top+1.8,r,1),(top+2,r,2)],12)
        a.dome(0,0,top+2,r,r*.79,2 if k%3 else 3)
    else:
        a.block(0,0,A*1.13,B*1.04,top,top+1.35,0,k%3)
        a.block(0,0,A*1.15,B*1.06,top+1.35,top+1.58,2)
    a.flush(m,mats)

def lamp(a,y,g):
    a.turn(0,y,[(g,.24,0),(g+.74,.24,15),(g+.87,.15,2),(g+5.8,.093,15),
                (g+6,.15,2),(g+6.4,.06,15)],8)
    for s in (-1,1):
        a.block(.46*s,y,.94,.095,g+5.21,g+5.34,2)
        a.turn(.93*s,y,[(g+5.25,.095,2),(g+5.47,.24,15),(g+6,.31,1),
                        (g+6.08,.34,2),(g+6.34,.065,15)],8)
        if not a.lite:
            for i in range(5):a.block(s*(.12+i*.17),y,.185,.08,g+4.55+.14*i,g+4.76+.14*i,15)
        for t in (-1,1):
            x=.48*s
            a.panel(x-.29*t,x+.29*t,y+.017*t,g+2.68,g+4.43,15)
        a.block(.45*s,y,.9,.063,g+4.43,g+4.49,2)

def street(a,j,lantern=lamp,flowers=(7,0,15)):
    h=j.height;w=j.width
    a.wall(j.c,j.u)
    if j.kind=='median':
        a.block(0,0,w,2*h,-.34,.11,16)
        for side in (-1,1):
            a.block(0,side*h,w,.14,-.21,.18,1)
            a.block(0,side*h*.72,w-.03,.39,.11,.42,8)
            if not a.lite:
                for i,c in enumerate(flowers):a.block((i-1)*1.5,side*h*.45,1.38,.36,.11,.27,c)
        if j.seed%6==2:lantern(a,0,.11)
        elif j.seed%2==0:
            a.turn(0,0,[(.11,.14,13),(.9,.14,13),(.91,.61,15),(2.3,.5,15),(3.3,.045,8)],8)
    elif j.kind=='lamp':lantern(a,-.42,h)
    elif j.kind=='rail':
        for x in (-w/2+.04,0,w/2-.04):
            a.block(x,-.28,.08,.08,h,h+1.04,15)
            a.block(x,-.28,.115,.115,h+1.04,h+1.13,2)
        for z in (.19,.9,1.):a.block(0,-.28,w,.065,h+z,h+z+.04,15)
        if not a.lite:
            for i in range(4):
                x=(i-1.5)*w/4
                for k in range(8):
                    def point(t,r):return a.pt(x+math.cos(t)*r,-.28,h+.55+math.sin(t)*r)
                    t=k*math.pi/4;T=t+math.pi/4
                    p=[point(t,.29),point(t,.355),point(T,.355),point(T,.29)]
                    a.q(p,7,2);a.q(p[::-1],7,2)
                a.block(x,-.28,.035,.045,h+.21,h+.91,15)
                a.block(x,-.28,.14,.09,h+.48,h+.62,2)
    elif j.kind=='square':
        a.block(0,0,w,w,-.28,.025,1)
        p=[a.pt(w*x/2,w*y/2,.03) for x,y in ((-1,1),(1,1),(1,-1),(-1,-1))]
        a.q(p,14 if j.seed%4==0 else 8,0 if j.seed%4==0 else 1)
    elif j.kind=='fountain':
        r=w*.5
        a.turn(0,0,[(-1,r,1),(.45,r,1),(.6,r,2),(.61,r*.93,1)],24)
        a.turn(0,0,[(.6,r*.92,3),(.64,r*.92,10)],24)
        a.turn(0,0,[(.64,.81,1),(2,.48,1),(2.46,r*.41,1),(2.64,r*.41,2),(2.68,r*.39,10)],16)
        a.turn(0,0,[(2.68,.18,0),(4.95,.07,0)],8)
        for i in range(10):
            t=math.tau*i/10
            x,y=math.cos(t)*r*.56,math.sin(t)*r*.56
            a.turn(x,y,[(.64,.12,10),(1.68+.55*(i%2),.055,0)],6)

def mesh(b,jobs,origin,lite=False,solid=False,kit=Kit,draw=street):
    if solid:return
    a=kit(lite)
    for j in jobs:
        start=len(a.faces)
        draw(a,j)
        p,t,k=zip(*a.faces[start:])
        pts=np.asarray(p,float)
        pts[:,:,2]+=j.z+((pts[:,:,:2]-j.c)@j.u)*(j.rise/j.width)
        pts[:,:,:2]-=origin
        a.faces[start:]=zip(pts,t,k)
    m=b.Mesh()
    a.flush(m,b.MATERIALS)
    p,u,t,mi,col=m.arrays()
    return p,u,t,mi,b.MATERIALS,col
