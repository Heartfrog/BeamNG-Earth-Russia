"""Low-poly Tashkent. Local +Y faces the street. Landmark coordinates in metres."""
import math
import numpy as np
import armenia,dushart as du,gehomes

MAT='bne_uz_tashkent'
class Kit(du.Kit):
    def flush(self,m,mats):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(k,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in du.COLORS])

    def arc(self,x,y,r,z,Z,t,n=24,start=0,end=math.tau,depth=0):
        # Ring walls and roof deck. A nonzero inner radius creates a real open terrace.
        if self.lite:n=max(6,n//2)
        def pt(a,R,h):return self.pt(x+R*math.cos(a),y-R*math.sin(a),h)
        for a,b in zip(np.linspace(start,end,n+1)[:-1],np.linspace(start,end,n+1)[1:]):
            self.q([pt(a,r,z),pt(b,r,z),pt(b,r,Z),pt(a,r,Z)],t)
            if depth:
                self.q([pt(b,depth,z),pt(a,depth,z),pt(a,depth,Z),pt(b,depth,Z)],t)
                self.q([pt(a,r,Z),pt(b,r,Z),pt(b,depth,Z),pt(a,depth,Z)],7,1)
        if depth:
            for a,l,h in [(start,depth,r),(end,r,depth)]:
                self.q([pt(a,l,z),pt(a,h,z),pt(a,h,Z),pt(a,l,Z)],7,1)

    def beam(self,x,y,z,X,Y,Z,r,c):
        def ring(a,b,h):return [self.pt(a+i*r,b+j*r,h) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]
        p,q=ring(x,y,z),ring(X,Y,Z)
        for i in range(4):self.q([p[i-1],p[i],q[i],q[i-1]],7,c)
        self.q(q,7,c)

def tower(a,g):
    a.turn(0,0,[(g,9,1),(9,9,1),(88,5,1),(92,13,1),(95,14,2),(101,14,4),
                (103,15,1),(109,15,3),(111,15,1),(115,12,5),(118,10,1),(123,6,1),
                (176,4,1),(178,8,1),(186,8,4),(190,4,1),(218,3,1)],20)
    for i in range(3):
        t=math.tau*i/3+math.pi/2
        x,y=55*math.cos(t),55*math.sin(t)
        a.turn(x,y,[(g,5,1),(3,4,5),(5,3,1)],8)
        a.beam(x,y,2,x*.044,y*.044,92,2.38,1)
        a.beam(x*.72,y*.72,27,0,0,67,.45,5)
        a.beam(x*.38,y*.38,57,0,0,28,.45,5)
    if not a.lite:
        for z,r in [(94,14.1),(103,15.1),(178,8.1)]:
            for i in range(24):
                t=math.tau*i/24
                a.block(r*math.cos(t),r*math.sin(t),.43,.43,z,z+7,1)
    for i in range(15):
        z=218+i*9
        r=3.22-i*.17
        a.turn(0,0,[(z,r,1),(z+9,r-.17,7 if i%2 else 0)],8)
        if i in (0,2,4,7):a.turn(0,0,[(z,r+1,1),(z+1,r+1,5)],8)
    a.turn(0,0,[(353,.7,1),(365,.5,7),(375,.15,1)],8)

def hotel(a,g):
    # Two splayed wings and a continuous geometric concrete sunshade.
    o,u=a.a,a.u
    a.block(0,-6,27,26,g,67,1,4)
    for sign in [-1,1]:
        center=np.array(a.pt(sign*20,0,0)[:2])
        angle=sign*math.radians(19)
        a.wall(center,np.array([math.cos(angle)*u[0]+math.sin(angle)*u[1],
                                math.cos(angle)*u[1]-math.sin(angle)*u[0]]))
        a.block(0,0,44,18,g,69,1,4)
        for side in (-1,1):
            for i in range(3):
                for j in range(2):
                    x=-22+22*j
                    a.panel(x,x+22,side*9.16,7+i*20,27+i*20,6) if side>0 else a.panel(x+22,x,side*9.16,7+i*20,27+i*20,9)
            for j in range(-22,23,11):
                a.block(j,side*9.2,.48,.6,6,68,1)
        a.block(0,0,44.4,19.4,67,69,1)
        a.block(0,0,44.4,19.4,5.5,7,1)
        a.wall(o,u)
    a.block(0,6,27,10,g,5,0,0)
    a.block(0,11,31,5,5,5.6,1)
    a.block(0,-4,31,2,66.8,71.5,1)
    a.panel(-15,15,-2.95,68.2,71.45,11)

def chorsu(a,g):
    a.turn(0,0,[(g,43,1),(3,43,1),(4,44,2),(8,44,4),(9,46,1),(10,46,3)],40)
    a.arc(0,0,43.2,.4,3,0,32)
    a.arc(0,0,44.1,4,8,9,32)
    n=24 if a.lite else 48
    for j in range(n):
        t,T=j*math.tau/n,(j+1)*math.tau/n
        def pt(a0,r,h):return a.pt(math.cos(a0)*r,-math.sin(a0)*r,h)
        rings=[(46,10),(42,16),(37,21),(28,26),(17,30),(6,32)]
        for i,((r,z),(R,Z)) in enumerate(zip(rings,rings[1:])):
            a.q([pt(t,r,z),pt(T,r,z),pt(T,R,Z),pt(t,R,Z)],10 if i in (0,2,4) else 7,0 if i%2==0 else (3 if j%2 else 10))
        if not a.lite and j%2==0:
            a.block(44*math.cos(t),-44*math.sin(t),1.15,1.15,g,9,1)
    a.turn(0,0,[(31.8,6.2,2),(32.6,6,2),(33,5,3)],16)

def pearly(a,g):
    # Paired, offset curved wings around an open level at every third storey.
    a.block(0,0,13,12,g,54,1,4)
    for side in (-1,1):
        x=side*9.7
        a.turn(x,0,[(g,17.8,1),(3,17.8,1),(3.6,18.5,1)],20)
        t=0 if side>0 else math.pi
        for i in range(5):
            z=i*9.8+3.6
            a.arc(x,0,18.5,z,z+6.7,4 if i%2 else 6,12,t-1.81,t+1.81,6.2)
            a.arc(x,0,19,z+6.7,z+7.25,7,12,t-1.81,t+1.81,6.2)
            a.arc(x,0,18.9,z+7.25,z+8,9,12,t-1.81,t+1.81,18.5)
            for alpha in np.linspace(t-1.76,t+1.76,7):
                a.block(x+16*math.cos(alpha),-16*math.sin(alpha),.8,.8,z+7.25,z+9.8,1)
        a.arc(x,0,19,52.6,53.6,7,12,t-1.81,t+1.81,6.2)

def congress(a,g):
    a.block(0,0,77,98,g,24,0,4)
    a.block(0,0,85,110,g,2,1)
    a.block(0,0,85,111,23,26,1)
    a.block(0,0,86,112,26,26.45,2)
    a.block(0,0,84,110,26.45,28,0)
    for sign in [-1,1]:
        for x in np.linspace(-39,39,13):a.column(x,52*sign,2,23,1.15)
        for y in np.linspace(-45,45,13):a.column(40.4*sign,y,2,23,1.05)
    for i in (-1,0,1):a.panel(i*12-5,i*12+5,49.08,2,20,0)
    a.turn(0,0,[(28,32,1),(29,32,1),(30,31,2),(33.5,27,0),(36.2,19,1),(38.7,6,0),(39.2,2,2),(40.2,.4,2)],32)

def friendship(a,g):
    a.block(0,-22,114,108,g,31,1,8)
    a.block(0,44,125,60,g,23,0,1)
    a.block(0,0,133,157,22.8,25,1)
    a.block(0,0,132,156,25,28,0,9)
    a.block(0,0,134,158,28,29,1)
    a.block(0,-15,88,101,31,34,14)
    for side in [-1,1]:
        for x in np.linspace(-63,63,19):
            a.block(x,side*75,2.45,5,g,23,1)
            a.block(x,side*75,4.8,6,18,23,1,9)
            a.block(x,side*76,5.8,6.2,28.96,32.5,1,6)
        for y in np.linspace(-68,68,19):
            a.block(side*63,y,4,3,g,23,1)
            a.block(side*63,y,6,5,19,23,1,9)
            a.block(side*64,y,5.6,5.8,28.96,32.5,1,6)

def globe(a,g):
    a.turn(0,0,[(g,10,1),(1,10,14),(1.3,8,1),(2.2,6,5),(9,4,15),(9.6,4.4,2)],16)
    a.turn(0,0,[(13.25+3.75*math.sin(t),max(.08,3.75*math.cos(t)),6 if i%2 else 2)
                for i,t in enumerate(np.linspace(-math.pi/2,math.pi/2,11))],20)
    # Raised copper relief on the globe and the smaller grouping on the plinth.
    for i,(l,r) in enumerate([(-2.5,-1.6),(-2.5,-1.1),(-2.5,.08),(-2.4,2.45),(-1.94,1.74),(-.8,.8),(-.45,.5)]):
        z=14.46-i*.38
        for x in np.arange(l,r,.17):
            y=math.sqrt(max(.1,3.75**2-x**2-(z-13.25)**2))
            a.block(x,y,.18,.36,z-.19,z+.19,13)
    a.block(0,7,5,4,1,1.7,1)
    a.turn(0,7,[(1.7,1.72,13),(2.6,1.54,13),(3.6,1.12,2),(5.3,.69,13),(5.7,.41,13)],10)
    a.turn(0,7.2,[(5.5,.42,13),(6.1,.61,13),(6.6,.34,2)],8)
    a.turn(.45,8,[(3.5,.53,13),(4.3,.55,13),(4.85,.22,2)],8)

def highrise(a,x,y,w,d,z,Z,t,trim):
    a.block(x,y,w,d,z,Z,4)
    rows=max(1,round((Z-z)/(32 if a.lite else 15)))
    o,u=a.a,a.u
    for i in range(4):
        v=np.array([-u[1],u[0]])
        axis=(u,v,-u,-v)[i]
        L,D=(w,d) if i%2==0 else (d,w)
        a.wall(np.array(a.pt(x,y,0)[:2]),axis)
        n=max(2,round(L/(18 if a.lite else 10)))
        for j in range(n):
            X=L*(j/n-.5)
            for k in range(rows):
                a.panel(X,X+L/n,D/2+.05,z+(Z-z)*k/rows,z+(Z-z)*(k+1)/rows,t)
            if j and not a.lite:a.block(X,D/2,.3,.42,z,Z,trim)
        for sign in (-1,1):a.block(sign*(L/2-.38),D/2,.76,.64,z,Z,trim)
        a.wall(o,u)
    a.block(x,y,w+.6,d+.6,Z-.6,Z,trim)

def nest(a,g):
    a.block(0,0,181,59,g,7,1,4)
    for s,h in [(-1,91),(1,75)]:
        highrise(a,s*78,0,22,42,7,h,1,1)
        highrise(a,s*53,-19*s,55,18,7,25,2,1)
    highrise(a,0,0,41,43,7,229,0,1)
    for i,(x,y,h) in enumerate([(-10,10,246.5),(10,10,236.5),(-10,-10,256.5),(10,-10,246.5)]):
        highrise(a,x,y,19.8,19.8,229,h,1,1)
    highrise(a,0,0,16,14,256.5,266.5,2,1)

def skyline(a,g,key):
    w,d,h,t={'hilton':(45,30,90,2),'aloqa':(50,43,100,0),'bomi':(54,37,160,1)}[key]
    highrise(a,0,0,w,d,g,10,4,1)
    if key=='bomi':
        highrise(a,-12,0,26,31,10,145,0,5)
        highrise(a,13,0,23,34,10,h,1,1)
    else:
        highrise(a,0,0,w-4,d-5,10,h-5,t,1)
        highrise(a,0,0,w*.81,d*.76,h-5,h,t,2)
        if key=='aloqa':
            for j in range(1,6):a.block(0,0,w-3.3,d-4.2,10+j*14,11+j*14,1)

MODELS={'television':tower,'uzhotel':hotel,'chorsu':chorsu,'pearl':pearly,
        'congress':congress,'friendship':friendship,'globe':globe,'nest':nest}

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    u=s.ring[1]-s.ring[0]
    a.wall(s.ring.mean(0),u/np.linalg.norm(u))
    if s.uz_form in MODELS:MODELS[s.uz_form](a,-2.5)
    else:skyline(a,-2.5,s.uz_form)
    p,t,k=zip(*a.faces)
    pts=np.asarray(p,float);pts[:,:,2]+=lo
    if tok is not None:
        m.quads(pts,np.broadcast_to(gehomes.UV[7],(len(pts),4,2)).copy(),np.zeros(len(pts),np.int64),[tok])
    else:
        a.faces=list(zip(pts,t,k))
        a.flush(m,mats)

def city(m,s,r,z0,base,lite,mats):
    form=s.uz_form
    if form!='palace':
        du.city(m,s,r,z0,base,lite,mats,Kit,form)
        return
    a=Kit(lite)
    k=armenia.seed(s)
    Z=base+s.height
    for p,q in zip(r,np.roll(r,-1,axis=0)):
        L=np.linalg.norm(q-p)
        if L<.1:continue
        a.wall(p,(q-p)/L)
        a.panel(0,L,0,z0,base+.47,8,14)
        n=max(1,round(L/10))
        for i in range(n):
            x=i*L/n
            a.panel(x,x+L/n,0,base+.47,Z,1)
            a.panel(x,x+L/n,.36,base+s.height*.39,Z-.6,6 if k%2 else 9)
            a.block(x,.18,.64,1.1,base,Z,1)
        a.block(L/2,.2,L,1.1,Z-.58,Z+.15,1)
        a.block(L/2,.23,L,.75,base+s.height*.34,base+s.height*.39,1)
        if L>18:a.block(L/2,.65,min(16,L*.5),1.8,base+2.9,base+3.18,2)
    a.flush(m,mats)

def roof(m,s,box,top,lite,mats):
    c,u,A,B=box
    a=Kit(lite);a.wall(c,u)
    k=armenia.seed(s)
    r=min(A*.48,B*.72,11.)
    if s.uz_form in ('crown','glass','hotel'):
        for i in range(2+k%3):
            w=(2.2-.34*i)*r
            a.block(0,0,w,w*.68,top+i*1.7,top+i*1.7+1.5,0,k//23%3)
            a.block(0,0,w+.2,w*.68+.2,top+i*1.7+1.5,top+(i+1)*1.7,1 if s.uz_form=='glass' else 2)
    elif s.uz_form=='ministry':
        a.turn(0,0,[(top,r,1),(top+1,r,1),(top+1.4,r,2)],16)
        a.dome(0,0,top+1.4,r,.55*r,3)
    else:a.block(0,0,1.12*A,1.18*B,top,top+1.5,14,8)
    a.flush(m,mats)

def lantern(a,y,g):
    a.turn(0,y,[(g,.23,1),(g+.86,.21,15),(g+.97,.15,2),(g+5.73,.095,15),(g+6,.17,2),(g+6.42,.04,15)],8)
    for s in (-1,1):
        a.beam(0,y,g+4.42,s*.94,y,g+5.37,.052,15)
        a.block(s*.5,y,1,.094,g+5.35,g+5.46,2)
        a.turn(s*.94,y,[(g+5.4,.18,2),(g+5.6,.34,1),(g+6,.21,0),(g+6.14,.06,2)],8)

def street(a,j):
    if j.kind!='metro':
        du.street(a,j,lantern,(3,0,8))
        return
    a.wall(j.c,j.u)
    a.block(0,0,6,3.5,-.45,.07,11)
    for side in (-1,1):
        a.block(0,side*1.69,6,.22,-.44,.83,1,8)
        for x in (-2.75,0,2.75):
            a.block(x,side*1.6,.14,.14,.8,2.87,5)
        a.panel(-2.7*side,2.7*side,side*1.6,.83,2.7,2)
        a.panel(-.65*side,.65*side,side*1.71,1.24,2.54,15)
    a.block(0,0,6.3,3.72,2.72,2.95,15)
    a.block(.28,0,5.4,3,.07,2.66,11)
    for i in range(4):a.block(-2.95+i*.21,0,.21,3.1,.07,.15+i*.12,14)
    a.panel(-1.48,1.48,1.53,.12,2.62,0)

def mesh(b,jobs,origin,lite=False,solid=False):
    return du.mesh(b,jobs,origin,lite,solid,Kit,street)
