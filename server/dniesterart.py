"""Dniester civic buildings, Bender citadel and memorials. Local +y faces the street."""
import math
import numpy as np
import dniester as dn,mdcityart as md,moldova
MAT=dn.MAT
COLORS=md.COLORS[:16]+['a82e29','893b35','496038','56483a','557772','ead6ad','47525a','944a40','d9d2bc','326248']
class Kit(md.Kit):
    def flush(self,m,mats,tok=None):
        if tok is not None:return super().flush(m,mats,tok)
        if self.faces:moldova.tj.Kit.flush(self,m,mats,COLORS,MAT)

    def flag(self,x,y,z,h=5.4):
        self.block(x,y,.092,.092,z,z+h,5)
        for i in range(2):
            d=1 if i==0 else -1
            self.panel(x if not i else x+2.7,x+2.7 if not i else x,y+.021*d,z+h-1.49,z+h-.14,25)

    def rod(self,p,q,r,c):
        p=np.array(self.pt(*p));q=np.array(self.pt(*q))
        u=q-p;u/=np.linalg.norm(u)
        v=np.cross(u,[0,0,1] if abs(u[2])<.94 else [1,0,0]);v/=np.linalg.norm(v)
        w=np.cross(u,v)
        ring=[r*(s*v+t*w) for s,t in ((1,1),(-1,1),(-1,-1),(1,-1))]
        for i,k in enumerate(ring):
            j=ring[i-1]
            self.q([p+j,p+k,q+k,q+j],7,c)
        self.q([q+k for k in ring],7,c)

    def ball(self,x,y,z,r,h,c):
        self.turn(x,y,[(z+h*t,r*math.sqrt(1-t*t),c) for t in (-.95,-.6,0,.7,.94)],10)

# Local metres from the tower centres, in clockwise order. Gate tower faces south.
TOWERS=[(-34,-47,6.4,13,8),(3,-56,5,12,4),(39,-55,6.5,14,8),
        (42,-4,5.2,12,4),(37,52,7.2,13,12),(-5,56,6.7,14,4),
        (-46,52,7,15,10),(-45,5,5.1,12,4),(-12,84,6,12,4)]

def citadel(a,g,solid):
    o,u=a.a,a.u
    perimeter=TOWERS[:8]
    for i,(x,y,r,h,n) in enumerate(perimeter):
        X,Y,R,*_=perimeter[(i+1)%8]
        length=math.hypot(X-x,Y-y)
        orig=np.array(a.pt(x,y,0)[:2])
        a.wall(orig,(np.array(a.pt(X,Y,0)[:2])-orig)/length)
        # Stop short of the open gate portal.
        l=r*.72;end=length-R*.72
        a.block((l+end)/2,0,end-l,3.1,g,8.4,9,28)
        if not solid:
            a.block((l+end)/2,0,end-l,3.55,8.36,8.82,1,28)
            for j in np.arange(l+.64,end-.35,2.45):
                a.block(j,1.06,1.34,.91,8.8,10.07,9,28)
                if not a.lite:a.block(j,1.54,.16,.1,6.12,7.12,11)
        a.wall(o,u)
    for i,(x,y,r,h,n) in enumerate(TOWERS):
        if n==4:
            if i in (5,8):
                for d in (-1,1):a.block(x+4.32*d,y,4.1,10,g,6,9,28)
                a.block(x,y,12.74,10,6,h,9,28)
                if not solid:
                    for d in (-1,1):
                        a.block(x+d*2.46,y+5.17,.54,.4,.1,5.86,1)
                    a.block(x,y+5.17,5.46,.4,5.86,6.42,1)
            else:a.block(x,y,9,9,g,h,9,28)
            if not solid:
                a.block(x,y,12.95 if i in (5,8) else 9.6,10.44 if i in (5,8) else 9.6,h-.38,h,1)
                a.turn(x,y,[(h,r*1.37,5),(h+4.8,.38,5)],4)
                for j in (-1,1):
                    a.panel(x+2*j-.41,x+2*j+.41,y+(5.05 if i in (5,8) else 4.55),h-3.8,h-1.5,7,11)
        else:
            a.turn(x,y,[(g,r+.51,9),(h-1,r,9),(h,r+.5,1)],n)
            if solid:continue
            for j in range(n):
                def p(k,z,R):
                    t=k*math.tau/n
                    return a.pt(x+R*math.cos(t),y-R*math.sin(t),z)
                a.q([p(j,.05,r+.49),p(j+1,.05,r+.49),p(j+1,h-1,r+.065),p(j,h-1,r+.065)],28,9)
                a.q([p(j+.39,h-5,r+.28),p(j+.61,h-5,r+.28),p(j+.61,h-2,r+.28),p(j+.39,h-2,r+.28)],7,11)
            a.turn(x,y,[(h,r+.86,5),(h+.51,r+.86,23),(h+6,.22,23)],n)
    # Flank the passage with straight, solid walls parallel to the approach.
    for sign in (-1,1):
        p=np.array(a.pt(-5+sign*4.92,61,0)[:2])
        q=np.array(a.pt(-12+sign*4.92,79,0)[:2])
        L=np.linalg.norm(q-p)
        a.wall(p,(q-p)/L)
        a.block(L/2,0,L,1.73,g,4.8,9,28)
        a.wall(o,u)

def civic(a,g,solid,name):
    parliament=name=='council'
    house=name=='soviets'
    W,D,H=(99,19,30) if parliament else (84,24,17.8) if house else (92,30,15)
    a.block(0,0,W,D,g,H,14 if parliament else 21,28)
    if not parliament:
        for side in (-1,1):a.block(side*(W/2-9),-D*.53,18,D*.78,g,H-.52,21,28)
        a.block(0,D/2+2,36,4,g,2,14)
    if solid:return
    a.block(0,0,W+.96,D+.9,H-.55,H+.23,1)
    for j,L in enumerate(a.sides(0,0,W,D)):
        bays=round(L/(3.14 if parliament else 3.75))
        w=L/bays
        for i in range(bays):
            x=(i+.5-bays/2)*w
            if not j and abs(x)<5:a.panel(x-w*.43,x+w*.43,.1,.6,4.1,10)
            else:a.panel(x-w*.36,x+w*.36,.09,1.1,3.83,4)
            for f in range(7 if parliament else 3):
                z=4.5+f*(H-5.1)/(7 if parliament else 3)
                a.panel(x-w*.39,x+w*.39,.14,z,z+(2.43 if parliament else 2.84),8)
                if parliament:a.box(x-.47*w,x+.47*w,.06,.26,z+2.44,z+3.13,26,17)
            a.block(x-.46*w,.21,.48,.48,4.2,H-.52,0)
        a.block(0,.42,L,.97,4.08,4.52,1)
    if parliament:
        for sign in (-1,1):
            a.block(18*sign,D/2+.58,6.4,1.14,g,H+1,17,26)
        a.block(0,D/2+1,25,3.2,4,4.72,17)
        a.block(0,0,44,14,H,H+1,14)
    else:
        a.block(0,D/2+2.45,39,6.2,H-2,H+.42,1,28)
        for x in np.linspace(-16,16,8):
            a.turn(x,D/2+4.16,[(2,.94,1),(2.71,.78,1),(H-2.7,.66,0),(H-2,1.06,1)],10)
        for j in range(5):a.block(0,D/2+4.42+j*.47,36,.58,-.5,2-j*.4,14)
        if house:
            for i in range(3):a.block(0,1,28-i*6,13-i*2,H+i*2,H+(i+1)*2,1,28)
            a.block(0,0,9,8,H+6,H+11,21,28)
            for x in (-2,0,2):a.panel(x-.51,x+.51,4.05,H+6.5,H+10.45,4)
            a.turn(0,0,[(H+11,6,5),(H+14,.16,5)],4)
        else:
            for x in range(-16,17,4):
                a.panel(x-1.8,x+1.8,D/2+5.6,H-1.93,H+.18,30)
            a.block(0,0,31,19,H,H+2,1)
    a.flag(-2,0,H+(14 if house else 2))
    for x in (-32,32):
        a.block(x,D/2+.69,2.7,.12,5.1,H-1.1,17)
        a.block(x,D/2+.79,2.7,.12,H*.54,H*.66,25)

def statue(a,g,solid,key):
    if key=='memorial':
        a.block(0,0,10,4.8,g,1.08,14,28)
        a.q([a.pt(5,2.4,1.08),a.pt(31,2.4,.02),a.pt(31,-2.4,.02),a.pt(5,-2.4,1.08)],28,14)
        for side in (1,-1):
            face=[a.pt(5,side*2.4,g),a.pt(31,side*2.4,g),a.pt(31,side*2.4,.02),a.pt(5,side*2.4,1.08)]
            a.q(face if side==1 else face[::-1],28,14)
        a.block(0,0,6.5,3.35,1.08,2.68,18)
        if solid:return
        for d in (-1,1):
            a.block(0,d*1.61,6.65,.48,1.13,2.36,11)
            for j in range(5):
                x=(j-2)*1.28
                for i in range(10):
                    def point(t,r):return a.pt(x+r*math.cos(t),d*1.9,1.78+r*math.sin(t))
                    l=i*math.pi/5;r=l+math.pi/5
                    face=[point(l,.49),point(r,.49),point(r,.14),point(l,.14)]
                    a.q(face if d>0 else face[::-1],7,18)
        a.turn(0,0,[(2.68,1.7,18),(3.52,1.43,18),(3.93,.92,18)],12,.83)
        a.rod((1.18,0,3.21),(5.83,0,3.77),.115,18)
        return
    horse=key=='suvorov'
    h={'suvorov':4.94,'granite':7.75,'plinth':3.45,'bust':2.8}[key]
    w=6.3 if horse else 1.24 if key=='bust' else 2.75
    d=3.25 if horse else w
    a.block(0,0,w+1,d+.9,g,.53,14)
    a.block(0,0,w,d,.53,h,17 if key=='granite' else 5,26)
    if solid:return
    a.block(0,0,w+.24,d+.24,h-.24,h,17 if key=='granite' else 5)
    a.block(0,d/2+.035,w*.55,.1,h*.44,h*.69,2)
    if horse:
        # Group low-sided volumes into a single bronze silhouette.
        bronze=19
        def mass(x,y,z,w,d,H):
            a.turn(x,y,[(h+z+H*t,w*math.sqrt(1-t*t),bronze)
                        for t in (-.97,-.62,.15,.71,.97)],12,d/w)
        mass(-.03,0,2.12,1.91,.56,.69)
        mass(-1.29,0,2.21,.84,.63,.81)
        mass(1.12,0,2.26,.72,.59,.86)
        a.rod((1.14,0,h+2.22),(1.81,0,h+3.6),.42,bronze)
        mass(1.98,0,3.75,.59,.36,.46)
        a.rod((2.21,0,h+3.75),(2.81,0,h+3.26),.235,bronze)
        mass(2.74,0,3.28,.33,.28,.26)
        def limb(points,radii):
            for p,q,r in zip(points,points[1:],radii):
                a.rod((*p[:2],p[2]+h),(*q[:2],q[2]+h),r,bronze)
        limb([(-1.84,0,2.55),(-2.37,0,2.16),(-2.62,0,1.19),(-3.,0,.87)],[.23,.19,.13])
        for side in (-1,1):
            y=side*.36
            limb([(1.81,y*.4,3.93),(1.69,y*.56,4.31)],[.088])
            x=-1.43+side*.37
            limb([(-1.28,y,2.03),(-1.05,y,1.41),(x-.28,y,.89),(x,y,.12),(x+.23,y,.07)],[.24,.17,.108,.132])
            limb([(1.24,y,2.34),(1.52,y,1.78),(2.02,y,2.13 if side>0 else 1.53),
                  (2.46,y,1.62 if side>0 else .8),(2.58,y,1.44 if side>0 else .65)],[.18,.14,.091,.132])
            limb([(0,0,2.87),(.46,side*.61,2.51),(.13,side*.73,1.68),(.51,side*.73,1.65)],[.21,.144,.115])
        a.turn(-.11,0,[(h+2.64,.54,bronze),(h+3.6,.38,bronze),(h+4.08,.54,bronze),(h+4.27,.26,bronze)],10)
        mass(-.07,0,4.55,.31,.32,.42)
        mass(-.1,0,4.83,.45,.4,.14)
        limb([(-.02,-.3,4.1),(.64,-.43,4.34),(1.29,-.51,4.92),(1.56,-.54,5.16)],[.157,.116,.075])
        limb([(.01,.31,4.),(.24,.63,3.57),(.9,.61,3.33)],[.16,.115])
        limb([(-.28,0,4.04),(-.94,0,3.29),(-1.65,0,2.79)],[.31,.23])
        limb([(.89,.61,3.33),(2.49,.27,3.47)],[.037])
    else:
        k=0.56 if key=='bust' else 1.21 if key=='granite' else 1
        a.turn(0,0,[(h,.93*k,19),(h+2.4*k,.67*k,19),(h+2.72*k,.72*k,19)],8,.74)
        a.ball(0,0,h+3.11*k,.41*k,.5*k,19)
        a.rod((-.55*k,0,h+2.4*k),(-1.57*k,.21*k,h+2.76*k),.18*k,19)
        a.rod((.5*k,0,h+2.5*k),(.89*k,.06*k,h+1.04*k),.21*k,19)

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    e=s.ring[1]-s.ring[0]
    a.wall(s.ring.mean(0),e/np.linalg.norm(e))
    key=s.dn_form
    if key=='citadel':citadel(a,-4.,tok is not None)
    elif key in dn.SQUARES:statue(a,-1.8,tok is not None,key)
    else:civic(a,-2.5,tok is not None,key)
    p,t,c=zip(*a.faces)
    pts=np.array(p);pts[:,:,2]+=lo
    a.faces=list(zip(pts,t,c))
    a.flush(m,mats,tok)

def city(m,s,r,z0,top,lite,mats):
    a=Kit(lite)
    k=moldova.shared.seed(s);base=top-s.height
    form=s.dn_form
    works=form=='works';hall=form=='hall'
    shade=(14,24,9,1,7)[k%5]
    n=min(s.floors,max(1,round(s.height/3.6))) if works else s.floors
    h=(top-base)/n
    edges=np.roll(r,-1,axis=0)-r
    Ls=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and Ls[s.front]>5 else int(Ls.argmax())
    for j,(p,v,L) in enumerate(zip(r,edges,Ls)):
        if L<.04:continue
        a.wall(p,v/L)
        a.panel(0,L,0,z0,base+.19,28,5)
        bays=max(1,round(L/(6.5 if works else 3.76+.19*(k%4))))
        w=L/bays
        main=j==front
        for i in range(bays):
            x=i*w;X=x+w
            for f in range(n):
                z=base+.19+h*f;Z=z+h-.19
                a.panel(x,X,0,z,min(top,z+h),29 if works and k%2 else 3 if works else 28,shade)
                if w<1.6:continue
                if f==0 and form=='store' and (main or L>=10):
                    a.panel(x+.14,X-.14,.04,z,z+.69*h,10 if i%3==0 else 8)
                    a.box(x+.04,X-.04,0,.33,z+.69*h,z+.91*h,(12,13,16,17,18,19)[(k+i+j)%6])
                elif works:
                    if not f and main and i%4==0:
                        a.box(x+.38,X-.38,0,.21,z,z+.83*h,11,20 if k%3 else 5)
                        a.block(x+w/2,.24,.07,.11,z,z+.83*h,11)
                    else:a.panel(x+.32,X-.32,.047,z+.38*h,z+.85*h,8,14)
                elif f==0 and i==bays//2:
                    a.panel(x+.32,X-.32,.05,z,z+.83*h,10)
                    a.box(x,X,0,.84,z+.83*h,z+.89*h,7,14)
                else:
                    a.panel(x+.34,X-.34,.06,z+.19*h,z+.82*h,8 if hall else 4)
                    if hall and f and i%4==0:a.box(x+.06,X-.06,.08,.27,z,z+h,30)
            if w>=2 and form!='store':a.block(x+.11,.24,.28,.48,base,top,14 if works else 1)
        a.block(L/2,.21,L,.46,top-(.13 if form=='store' else .38),top+.07,5 if works else 1)
        if works and main and L>13:a.box(L/2-3,L/2+3,0,.19,top-.1,top+1.23,24)
        if hall and main and L>=15:
            a.flag(L/2,.1,top)
            a.block(L/2,.51,L*.48,1.35,base+h-.35,base+h,1)
            for sign in (-1,1):a.panel(L/2+sign*L*.27-1.1,L/2+sign*L*.27+1.1,.55,base+.26,top-.41,25)
    a.flush(m,mats)
