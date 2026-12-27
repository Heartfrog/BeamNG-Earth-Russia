"""Karakalpakstan. Original low-poly vessels, field structures and eroded earthworks."""
import math
import numpy as np
import silkart,gehomes,issykart,armenia,sughdart
MAT='bne_uz_aral'
COLORS=issykart.COLORS+['d2b48c','c6a471','ad794e','39332d','7b402c','496662','aa7651','7a7341','797e46','5b6239','bd8a56','ddb885','697570','bf744d']
SIZE={'wall':(15,2.6,9),'camp':(6,3.65,5),'quay':(12,2.25,9),'pen':(19,6.4,4)}
LIGHT=('canal','salt','saxaul','drift')

class Kit(silkart.Kit):
    def block(self,x,y,w,d,z,Z,c=0,t=7):
        start=len(self.faces)
        super().block(x,y,w,d,z,Z,c,t)
        if t!=7:
            for i in range(start,len(self.faces)):
                p,_,col=self.faces[i]
                self.faces[i]=p,t,col

    def flush(self,m,mats,tok=None):
        if not self.faces:return
        if tok is not None:return sughdart.Kit.flush(self,m,mats,tok)
        p,t,k=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.asarray(k,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(c))+(255,)) for c in COLORS])
    def rod(self,p,q,r,col=16):
        p=np.array(p);q=np.array(q)
        u=q-p;u=u/np.linalg.norm(u)
        v=np.cross(u,[0,1,0] if abs(u[1])<.85 else [1,0,0])
        v*=r/np.linalg.norm(v);w=np.cross(u,v)
        for l,h in ((v,-w),(-w,-v),(-v,w),(w,v)):
            self.q([self.pt(*(p+l)),self.pt(*(p+h)),self.pt(*(q+h)),self.pt(*(q+l))],7,col)

def ship(a,A,B,g,k,solid):
    h=min(2.8,B*.84+.66)
    top=(1,5,4,1)[k%4]
    # Hull stations from squared stern to raked stem, with a recessed open hold.
    sections=[(-1,.56,.22),(-.84,.93,.12),(-.53,1,.06),(-.12,1,0),(.34,1,.04),(.67,.84,.19),(.9,.43,.39),(1,.045,.57)]
    def pt(i,side,level):
        x,r,s=sections[i]
        X=A*x*(.78,1,1,1)[level]
        R=B*r*(.54,.91,1,.9)[level]
        return a.pt(X,R*side,(g,.5*h,h+s,h+s)[level])
    for i in range(len(sections)-1):
        for side in (1,-1):
            for n,t in enumerate((1,top,1)):
                p=[pt(i,side,n),pt(i+1,side,n),pt(i+1,side,n+1),pt(i,side,n+1)]
                a.q(p if side>0 else p[::-1],t)
                if n==1 and not solid:a.q(p[::-1],1,0)
        a.q([pt(i,1,1),pt(i+1,1,1),pt(i+1,-1,1),pt(i,-1,1)],1,18)
    for end in (0,-1):
        for n in (0,1):
            q=[pt(end,1,n),pt(end,-1,n),pt(end,-1,n+1),pt(end,1,n+1)]
            a.q(q[::-1] if end==0 else q,1)
            if not solid and n==1:a.q(q if end==0 else q[::-1],1)
    if not solid and not a.lite:
        for i in range(len(sections)-1):
            for side in (1,-1):
                a.rod((A*sections[i][0],side*B*sections[i][1]*.94,h+sections[i][2]),
                      (A*sections[i][0]*.98,side*B*sections[i][1]*.89,h*.5),.047)
    if A<5.8 or k%5==0:
        for x in (-.48,-.18,.13,.46):a.block(x*A,0,.13,B*1.86,h*.61,h*.68,0,1)
        return
    cabin=-.46*A
    a.block(cabin,0,A*.64,B*1.6,h*.46,h+.76,0,1)
    a.block(cabin,0,A*.46,B*1.33,h+.76,h+2.32,0,4 if k%3 else 1)
    a.block(cabin,0,A*.52,B*1.47,h+2.32,h+2.47,0,1)
    a.turn(-.79*A,0,[(h*.49,.25,16),(h+2.84,.25,16),(h+3.04,.31,15)],8)
    if solid:return
    for side in (-1,1):
        for i in (-1,0,1):
            x=cabin+i*.14*A
            a.panel(x-side*A*.056,x+side*A*.056,side*B*.674,h+1.46,h+2.12,15)
        for i in (-1,1):
            x=cabin+side*A*.233
            y=i*.32*B
            a.q([a.pt(x,y+side*.26*B,h+1.46),a.pt(x,y-side*.26*B,h+1.46),
                 a.pt(x,y-side*.26*B,h+2.12),a.pt(x,y+side*.26*B,h+2.12)],15)
        if not a.lite:
            for x in np.linspace(-.11,.41,6):a.block(A*x,B*.94*side,.08,.12,h*.52,h+.12,16)
            a.rod((-.17*A,side*.85*B,h+.44),(.56*A,side*.85*B,h+.59),.04)
            for x in (-.17,.16,.56):a.rod((x*A,side*.85*B,h*.52),(x*A,side*.85*B,h+.58),.046)
    if k%4:
        peak=h+4.12+A*.18
        a.rod((.49*A,0,h*.49),(.52*A,0,peak),.096)
        a.rod((.52*A,-.59*B,peak-.78),(.52*A,.59*B,peak-.78),.06)
        a.rod((.52*A,0,peak),(.94*A,0,h+.37),.025)
        a.rod((.52*A,0,peak),(-.37*A,0,h+2.37),.022)

def factory(a,A,B,g,k):
    h=5.35+(k%3)*.62
    n=max(3,min(13,round(A*.4)));w=2*A/n
    for i in range(n):
        x=-A+w*(i+.5)
        for s in (-1,1):
            y=s*(B-.18)
            a.block(x-w*.5+.16,y,.32,.36,g,h,24)
            if (i+k+s)%4:
                a.block(x,y,w-.32,.29,g,h*.36,0,12)
                if (i+s+k)%5:a.panel(x-s*(w*.5-.18),x+s*(w*.5-.18),y+s*.16,h*.36,h-.52,8,24)
                a.block(x,y,w-.27,.31,h-.5,h,0,1)
        a.block(x-w*.5+.16,0,.24,2*B,h-.21,h+.02,16)
        if (k+i)%3:
            a.block(x,0,w,2*B,h+.02,h+.16,0,1 if i%2 else 4)
        elif not a.lite:
            for j in (-1,1):
                a.rod((x-w/2,j*B,h),(x+w*.3,j*B*.26,h-1.3),.11)
                a.rod((x-w/2,j*B,h),(x-w/2,0,h+1.2),.1)
                a.rod((x-w/2,j*B*.5,h),(x-w/2,j*B*.5,h+.6),.07)
        if i%3==0:
            for j in (-1,1):
                a.block(x+w*.3,j*(B-.48),w*.25,.35,-.38,1.16,0,10)
    a.block(-A,0,.23,2*B,g,h,0,12)
    a.block(A-.13,0,.26,B*1.9,g,h*.6,0,12)
    r=min(1.,B*.24)
    a.turn(-A+1.45*r,-B+1.5*r,[(g,r,14),(h+4.5,r*.69,16),(h+5,r*.73,14)],10)

def model(m,s,box,lo,hi,lite,mats,tok):
    c,u,A,B=box(s.ring)
    a=Kit(lite);a.wall(c,u)
    k=armenia.seed(s)
    if s.uz_farm=='wreck':
        ship(a,A,B,lo-hi-1.1,k,tok is not None)
    else:factory(a,A*.94,B*.93,lo-hi-1.4,k)
    p,t,k=zip(*a.faces)
    p=np.asarray(p,float);p[:,:,2]+=hi
    a.faces=list(zip(p,t,k))
    a.flush(m,mats,tok)

def wall(a,L,k,h):
    n=4 if a.lite else 8
    for i in range(n):
        def face(i,side,top):
            z=h*(.73+.12*math.sin(i*2.43+k)+.15*math.cos(i*.82+k))
            return a.pt(-L+2*L*i/n,side*(.83 if top else 1.67),z if top else -1.85)
        for side in (1,-1):
            q=[face(i,side,0),face(i+1,side,0),face(i+1,side,1),face(i,side,1)]
            a.q(q if side==1 else q[::-1],12)
        a.q([face(i,1,1),face(i+1,1,1),face(i+1,-1,1),face(i,-1,1)],0)
    for i in (0,n):
        p=[face(i,1,0),face(i,-1,0),face(i,-1,1),face(i,1,1)]
        a.q(p if i==0 else p[::-1],0)
    if k%3:
        a.turn(-L+.9,0,[(-1.72,2.46,13),(h*.9,1.78,14),(h*1.01,1.61,13),(h*1.13,1.49,13)],12)

def detail(a,j,solid):
    a.wall(j.c,j.u)
    k=j.seed;L=j.width/2
    if j.kind=='camp':
        issykart.yurt(a,j.c,j.u,L,0.,-.53,k,solid)
        if not solid:
            # Wide woven lower band and a carved timber entrance.
            for i in range(16):
                t=i*math.pi/8
                def pt(t,z):return a.pt((L+.048)*math.sin(t),(L+.048)*math.cos(t),z)
                a.q([pt(t,.42),pt(t+math.pi/8,.42),pt(t+math.pi/8,.78),pt(t,.78)],2+k%2)
    elif j.kind=='wall':wall(a,L,k,j.height)
    elif j.kind=='quay':
        a.block(0,0,2*L,3.9,-1.45,.42,0,11)
        for x in (-L+.55,L-.55):
            for y in (-1.4,1.4):a.turn(x,y,[(.4,.19,15),(.98,.19,16),(1.12,.29,15)],8)
        a.block(-1,0,2.1,2.1,.38,2.2,0,1)
        a.turn(-1,0,[(2.19,.84,15),(2.42,.84,16)],10)
        a.block(-1,0,2.68,1.68,2.42,4.4,0,4)
        a.panel(-2.2,.17,.86,3.34,4.22,15)
        for side in (-1,1):
            a.rod((-.42,.66*side,2.52),(4.62,.14*side,7.46),.17)
            a.rod((-1.96,.63*side,4.24),(-1.38,.37*side,6.33),.13)
            a.rod((-1.38,.37*side,6.33),(4.62,.14*side,7.46),.058,15)
        a.rod((4.62,0,7.46),(4.62,0,2.63),.04,15)
        a.block(4.62,0,.33,.33,2.3,2.72,16)
        for i in range(3):a.turn(-4.3,.83*(i-1),[(.42,.37,16),(1.53,.37,16 if i%2 else 17)],10)
    elif j.kind=='pen':
        a.block(-4.,-4.,10.,4.,-.6,2.62,0,12)
        a.block(-4.,-4.,10.34,4.33,2.62,2.81,0,1)
        a.panel(-5.3,-2.7,-1.96,.02,2.26,10)
        for y in (-5.8,5.8):
            for x in np.linspace(-9,9,8):a.block(x,y,.14,.14,-.6,1.59,3)
            for z in (.6,1.25):a.block(0,y,18,.11,z,z+.16,2)
        for x in (-9,9):
            for y in (-3.94,3.94):a.block(x,y,.19,3.75,-.55,1.52,0,0)
        a.block(5,4,4,1,-.3,.68,24)
        a.block(5,4,3.72,.8,.68,.73,17)
    elif j.kind=='canal':
        D=j.height*.5
        for side in (-1,1):
            for l,r,z,Z,col in ((0,.68,.046,.046,17),(.68,.91,.046,.52,13),(.91,1.06,.52,-.18,12)):
                q=[a.pt(-L,side*r*D,Z),a.pt(L,side*r*D,Z),a.pt(L,side*l*D,z),a.pt(-L,side*l*D,z)]
                a.q(q if side==1 else q[::-1],7 if l==0 else 13,col)
    elif j.kind=='saxaul':
        h=j.height
        a.rod((0,0,-.38),(.12,.04,h*.5),.14,3)
        for i in range(4 if a.lite else 7):
            t=i*2.4+k
            x,y=.33*h*math.sin(t),.29*h*math.cos(t)
            z=h*(.61+.36*(i%3)/2)
            a.rod((.1,0,.36*h),(x,y,z),.066,3)
            r=h*(.14+.025*(i%3))
            a.turn(x,y,[(z-r,.14*r,20),(z,r,21),(z+.73*r,.41*r,19+(i+k)%3)],6,.75)
    elif j.kind in ('salt','drift'):
        # Broken contour sunk into the terrain, no rectangular decal edges.
        for i in range(10):
            def p(m,r,z):
                t=m*math.pi/5
                f=L*r*(.83+.14*math.sin(3*t+k))
                return a.pt(f*math.cos(t),-(.62 if j.kind=="salt" else .21)*f*math.sin(t),z)
            z=.046 if j.kind=='salt' else .19
            a.q([p(i,1,-.12),p(i+1,1,-.12),p(i+1,.76,z),p(i,.76,z)],6 if j.kind=='salt' else 13)
        for i in range(1,9,2):a.q([p(m,.76,z) for m in (0,i,i+1,i+2)],6 if j.kind=='salt' else 13)

def mesh(b,jobs,origin,lite=False,solid=False):
    a=Kit(lite)
    for j in jobs:
        if solid and j.kind in LIGHT:continue
        i=len(a.faces)
        detail(a,j,solid)
        p,t,c=zip(*a.faces[i:])
        p=np.asarray(p,float)
        p[:,:,2]+=j.z+((p[:,:,:2]-j.c)@j.u)*(j.rise/j.width)
        p[:,:,:2]-=origin
        a.faces[i:]=zip(p,t,c)
    if not a.faces:return
    m=b.Mesh()
    a.flush(m,b.MATERIALS)
    p,u,t,i,c=m.arrays()
    return p,u,t,i,b.MATERIALS,c
