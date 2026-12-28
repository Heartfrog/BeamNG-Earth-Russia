"""Central Moldovan limestone and Soroca. Coordinates and neighborhood outline
from OpenStreetMap contributors (ODbL), Geofabrik Moldova. Units in metres.
"""
import math
from functools import lru_cache
import numpy as np
import moldova,mdcityart as md
from dniesterart import Kit as Sculpt

# ENU angle of local X, with the front facing 90 degrees clockwise.
SITES={
 'soroca':(48.161330,28.305270,56,52,52,23),
 'pestera':(47.3029285,28.9678849,24,5.4,5.4,12),
 'cave':(47.303122,28.967861,154,18,4.8,6),
 'bosie':(47.301371,28.979439,187,24,5,7),
 'maria':(47.3013653,28.9711504,1,19.6,11.2,22),
 'sanctuary':(47.300958,28.971671,22,24,21,2.3)}
HILL=[[48.1566468, 28.2839117], [48.1562388, 28.284481], [48.1581118, 28.2874387], [48.1563939, 28.2881637], [48.1552621, 28.2903412], [48.1550624, 28.2958778], [48.1582568, 28.2959302], [48.1585064, 28.2970824], [48.162499, 28.2973219], [48.1627935, 28.2970525], [48.1626188, 28.2952194], [48.1631029, 28.2952119], [48.1629382, 28.2955486], [48.1644104, 28.295414], [48.1647398, 28.2944787], [48.1646, 28.2901242], [48.165149, 28.286675], [48.1648296, 28.2865403], [48.1643705, 28.2888523], [48.1634876, 28.2887561], [48.1635362, 28.2878669], [48.1618835, 28.2874566], [48.1610846, 28.2918381], [48.1601327, 28.2902589], [48.1603183, 28.2898568], [48.1566468, 28.2839117]]

@lru_cache(4096)
def hillside(y,x):
    if y is None or x is None or not 48.155<y<48.1652 or not 28.283<x<28.298:return False
    return sum(1 for (a,b),(c,d) in zip(HILL,HILL[1:]) if (a>y)!=(c>y) and x<b+(y-a)*(d-b)/(c-a))%2==1

def mansion(s,lo,hi,k):
    if not s.md_hill or s.north_form or s.shop or s.md_mixed or s.min_h or s.deck or s.portal or s.steeple or s.holes or s.plain or s.fr_house or s.windows is False:return False
    if s.cls not in moldova.shared.HOME_CLASSES|moldova.shared.GENERIC or not 1<=(s.floors or 0)<=4:return False
    if hi-lo>4 or not 2.35<s.height/s.floors<4.6 or s.roof not in ('flat','hipped','gabled'):return False
    r=s.ring
    if not 4<=len(r)<=30:return False
    e=np.roll(r,-1,axis=0)-r
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if not (122 if s.floors==1 else 95)<=area<=600 or np.linalg.norm(e,axis=1).max()<7:return False
    if s.cls in moldova.shared.GENERIC and not s.md_residential and (area>310 or s.floors>2):return False
    return k//101%100<(44 if s.floors==1 else 88)

def sites(items,frame,box,own,elev,plan):
    import chisinau
    return chisinau.sites(items,frame,box,own,elev,plan,SITES)

class Kit(Sculpt):
    def flush(self,m,mats,tok=None):
        md.Kit.flush(self,m,mats,tok)

def arch(a,x,y,z,w,h,trim,shadow=None):
    # Segmental arch, viewed from local +Y. Optionally fill the recessed opening.
    r=w*.5; spring=z+h-r
    if shadow is not None:a.panel(x-r,x+r,y,z,spring,7,shadow)
    t=.12*w
    for side in (-1,1):
        p=x+side*(r+t*.5)
        a.panel(p-t*.5,p+t*.5,y+.022,z,spring,7,trim)
    n=5 if a.lite else 10
    def pt(i,R,dy=0):
        angle=math.pi*(1-i/n)
        return a.pt(x+R*math.cos(angle),y+dy,spring+R*math.sin(angle))
    for i in range(n):
        a.q([pt(i,r,.02),pt(i+1,r,.02),pt(i+1,r+t,.02),pt(i,r+t,.02)],7,trim)
        if shadow is not None:
            p,q=pt(i,r),pt(i+1,r)
            def base(j):return a.pt(x-r*math.cos(j*math.pi/n),y,spring-.015)
            a.q([base(i),base(i+1),q,p],7,shadow)

def cross(a,x,y,z,size=1.):
    a.block(x,y,.115*size,.115*size,z,z+1.62*size,2)
    a.block(x,y,.96*size,.102*size,z+.94*size,z+1.07*size,6)

def fortress(a,solid):
    # The covered east-southeast footpath leads through the square tower.
    # Two concentric faces and a roof walk leave a real circular court.
    n=32 if solid or a.lite else 60
    def pt(t,r,z):return a.pt(r*math.sin(t),r*math.cos(t),z)
    angles=np.linspace(.17,math.tau-.17,n+1)
    for i,(l,r) in enumerate(zip(angles,angles[1:])):
        for R,b,e in [(18.95,l,r),(15.15,r,l)]:
            for z,Z in ([(-3,11.7)] if solid or a.lite else [(-3,2.1),(2.1,5.3),(5.3,8.5),(8.5,11.7)]):
                a.q([pt(b,R,z),pt(e,R,z),pt(e,R,Z),pt(b,R,Z)],28,9)
        a.q([pt(l,18.95,11.7),pt(r,18.95,11.7),pt(r,15.15,11.7),pt(l,15.15,11.7)],7,1)
        if solid:continue
        if i%2==0:
            a.q([pt(l,19,11.69),pt(r,19,11.69),pt(r,19,12.54),pt(l,19,12.54)],28,9)
            a.q([pt(r,18,11.69),pt(l,18,11.69),pt(l,18,12.54),pt(r,18,12.54)],28,9)
            a.q([pt(l,19,12.54),pt(r,19,12.54),pt(r,18,12.54),pt(l,18,12.54)],7,1)
            for t,R,S in [(l,18,19),(r,19,18)]:
                a.q([pt(t,R,11.69),pt(t,S,11.69),pt(t,S,12.54),pt(t,R,12.54)],7,9)
        if not a.lite:
            for R,b,e,z,Z,c in [(19.06,l,r,2,2.24,14),(19.04,l,r,10.65,10.97,1),(15.12,r,l,6.1,6.42,13)]:
                a.q([pt(b,R,z),pt(e,R,z),pt(e,R,Z),pt(b,R,Z)],7,c)
            if i%2:
                t=(l+r)*.5
                a.q([pt(t-.009,19,7),pt(t+.009,19,7),pt(t+.009,19,8.3),pt(t-.009,19,8.3)],7,11)
    for j in range(1,5):
        t=math.tau*j/5
        x=20.1*math.sin(t);y=20.1*math.cos(t)
        a.turn(x,y,[(-3,4.83,9),(1.7,4.67,9),(14.9,4.45,9),(15.35,4.75,1)],20)
        if solid:continue
        N=10 if a.lite else 20
        def tower(i,R,h):
            u=i*math.tau/N
            return a.pt(x+R*math.cos(u),y-R*math.sin(u),h)
        for i in range(N):
            for z,Z in [(1.72,6),(6,10.4),(10.4,14.91)]:
                R=4.695-(z-1.7)*.0167;S=4.695-(Z-1.7)*.0167
                a.q([tower(i,R,z),tower(i+1,R,z),tower(i+1,S,Z),tower(i,S,Z)],28,9)
                if not i%2:
                    a.q([tower(i+.4,R+.04,z+1.55),tower(i+.6,R+.04,z+1.55),tower(i+.6,R+.04,z+2.68),tower(i+.4,R+.04,z+2.68)],7,11)
        a.turn(x,y,[(15.34,5.12,13),(15.66,5.12,13),(21.95,.16,16),(22.55,.065,2)],20)
    for sign in (-1,1):a.block(3.62*sign,19.9,2.84,10.7,-3,5.7,9,28)
    a.block(0,19.9,10.08,10.7,5.7,16.4,9,28)
    if solid:return
    for face in (-1,1):
        if face<0:
            o,u=a.a,a.u
            a.wall(np.array(a.pt(0,39.8,0)[:2]),-u)
        arch(a,0,25.32,0,4.4,5.72,1)
        for i in (-1,0,1):arch(a,2.72*i,25.31,11.74,1.15,2.26,1,11)
        a.block(0,25.39,10.36,.48,9.56,9.97,1)
        if face<0:a.wall(o,u)
    a.block(0,19.9,10.75,11.34,16.28,16.68,13)
    for L in a.sides(0,19.9,11.4,11.4):
        a.q([a.pt(-5.7,0,16.68),a.pt(5.7,0,16.68),a.pt(.16,-5.54,23),a.pt(-.16,-5.54,23)],7,16)
    a.block(0,19.9,.17,.17,22.9,24.7,2)

def belfry(a,solid):
    a.block(0,0,4.9,4.9,-3.3,4.34,9,28)
    for i in (-1,1):
        for j in (-1,1):a.block(i*1.79,j*1.79,.78,.78,4.3,7.55,1,28)
    a.block(0,0,4.56,4.56,7.54,8.25,9,28)
    if solid:return
    a.block(0,0,5.15,5.15,4.1,4.52,1)
    a.block(0,0,5,5,8,8.35,1)
    for L in a.sides(0,0,4.9,4.9):
        arch(a,0,.04,-.22,1.48,3.18,1,13)
        arch(a,0,-.24,4.5,2.8,3.16,1)
    a.turn(0,0,[(6,.62,2),(6.18,.59,2),(6.45,.41,13),(7.02,.34,2),(7.22,.095,2),(7.7,.095,11)],12)
    a.turn(0,0,[(8.35,2.5,3),(8.64,2.23,3),(9.9,1.38,3),(10.4,.46,3),(10.76,.22,2)],12)
    cross(a,0,0,10.7)

def church(a,solid):
    a.block(1.1,0,13,8.4,-4,6.7,1,28)
    a.block(1.1,0,6.4,10.9,-4,7.2,1,28)
    a.turn(6.4,0,[(-4,3.55,1),(6.45,3.55,1)],16)
    a.block(-7.15,0,5.16,5.52,-4,12.12,1,28)
    if solid:return
    a.block(1.1,0,13.38,8.75,6.54,7.04,15)
    a.block(1.1,0,6.93,11.24,7.18,7.52,3)
    a.turn(6.4,0,[(6.45,3.74,3),(8,.52,3)],16)
    for i,L in enumerate(a.sides(1.1,0,6.4,10.9)):
        if i>1:continue
        for x in (-1.89,0,1.89):arch(a,x,.04,1.62,1.18,4.1,9,4)
        a.block(0,.063,6.42,.19,.18,.72,14)
    for i,L in enumerate(a.sides(-7.15,0,5.16,5.52)):
        arch(a,0,.05,8.32,1.95,3.17,9,11)
        if i==3:arch(a,0,.06,0,2.04,4.05,9,13)
        for z in (5.83,7.9,11.81):a.block(0,.04,L+.37,.48,z,z+.3,9)
        for s in (-1,1):a.block(s*(L*.5-.31),.06,.52,.33,.32,11.83,1,28)
    for x,z,r in [(-7.15,12.12,2.68),(1.1,7.52,3.15)]:
        a.turn(x,0,[(z,r*1.14,3),(z+.8,r*.86,3),(z+3.05,r*.86,1),(z+3.37,r*.96,9),
                    (z+3.65,r,3),(z+4.81,r*.84,3),(z+5.9,r*.42,3),(z+6.5,.36,15),
                    (z+7.25,.26,2)],16)
        for i in range(8):
            t=math.tau*i/8;u=a.u;o=a.a
            p=a.pt(x+r*.87*math.sin(t),r*.87*math.cos(t),0)
            a.wall(np.array(p[:2]),math.cos(t)*u+math.sin(t)*np.array([-u[1],u[0]]))
            arch(a,0,.025,z+1.13,.69,1.52,9,4)
            a.wall(o,u)
        cross(a,x,0,z+7.2,1.14)

def ledge(a,x,y,z,w,d,h,k):
    # Tilted facets with broken edges. Use the unpatterned limestone swatch
    # so the cliff never acquires regular brick courses.
    outline=[(-.44,.4),(-.18,.53),(.31,.48),(.5,.27),(.47,-.42),(-.24,-.54),(-.51,-.25),(-.52,.14)]
    def ring(Z,s):
        return [a.pt(x+s*w*u+.076*math.sin(i+k),y+s*d*v+.081*math.sin(i*2+k),
                     Z+.11*math.cos(i+k)+.28*u*math.sin(k)) for i,(u,v) in enumerate(outline)]
    top=ring(z+h,.81);mid=ring(z+h*.66,1.);bottom=ring(z,.87)
    for i in range(8):
        for l,r,c in ((bottom,mid,14 if k%3 else 9),(mid,top,9 if k%4 else 1)):
            a.q([l[i-1],l[i],r[i],r[i-1]],7,c)
    for pts in (top,list(reversed(bottom))):
        a.q([pts[0],pts[1],pts[2],pts[3]],7,9)
        a.q([pts[0],pts[3],pts[4],pts[5]],7,9)
        a.q([pts[0],pts[5],pts[6],pts[7]],7,9)

def cliff(a,solid,long):
    # Stone skirts key into the bank. Openings are exterior recesses only.
    n=8 if long else 6
    for i in range(n):
        x=(i-(n-1)*.5)*3
        y=(.21,.14,.32,.13,-.14,.19,.11,.08)[i]
        high=(4.5,5.1,5.84,5.55,5.06,4.14,5.3,3.34)[i]+(.4 if long else 0)
        if i==n-1:high-=.9
        a.block(x,y-1.05,2.99,3.1,-8,high-.33,9,7)
        if solid:
            if i not in (0,n-1):a.block(x,1.23,3,1.91,-1.0,.32,14)
            continue
        ledge(a,x,y-.72,high-.94,4.12,4.12,1.41,i+41)
        ledge(a,x-.05,y-.42,2.86 if high>3.8 else high-1.08,3.93,3.31,1.1,i+2)
        if i in (0,n-1):
            for j in range(3):ledge(a,x,y-.08,j*1.15-.58,3.34,3.86,1.69,i+j)
            continue
        if not a.lite:
            for j in range(2):
                ledge(a,x-1.46,y+.26,j*1.28+.22,.98,1.67,1.7,i*8+j)
            ledge(a,x,y-.04,-1.44,3.92,3.4,1.49,i+63)
            ledge(a,x,y-.51,high-.13,3.15,2.92,.42,i+11)
        gate=i==n//2
        w=1.35 if gate else .67+.11*(i%3)
        z=.29 if gate else 1.21
        arch(a,x,y+.535,z,w,2.48 if gate else 1.32,1 if gate else 14,11)
        if gate:
            for side in (-1,1):a.panel(x+.58*side-.064,x+.58*side+.064,y+.58,z,z+1.84,7,13)
            cross(a,x,y+1.54,3.48,.86)
            a.block(x,y+.86,.14,1.39,3.42,3.55,13)
        else:
            a.block(x,y+.59,.044,.04,z,z+1.18,13)
        a.block(x,1.23,3,1.91,.08,.32,14,28)
        a.rod((x,.32,-1.57),(x,1.97,.12),.096,13)
        a.block(x,2.07,.12,.12,.29,1.24,13)
        for Z in (.65,1.17):a.block(x,2.07,3,.11,Z,Z+.069,13)

def ruins(a,solid):
    for j,L in enumerate(a.sides(0,0,20,17)):
        count=round(L/2.2)
        for i in range(count):
            if i in (2+j,3+j) or j==2 and i>9:continue
            x=(i+.5-count*.5)*L/count
            height=.46+((i*3+j*2)%7)*.123
            a.block(x,0,L/count,1.39,-2.4,height,9,28)
            if not solid and not a.lite:
                a.block(x-.16,-.06,1.55,1.09,height,height+.19,14,28)
        if j!=1:a.turn(-L/2,0,[(-2.8,2.2,9),(1.9,1.97,9),(2.05,1.88,14)],12)
    for s in (-1,1):a.block(4*s,1,1.24,8,-2,.65,9,28)

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    e=s.ring[1]-s.ring[0]
    a.wall(s.ring.mean(0),e/np.linalg.norm(e))
    key=s.md_form
    if key in ('cave','bosie'):cliff(a,tok is not None,key=='bosie')
    else:{'soroca':fortress,'pestera':belfry,'maria':church,'sanctuary':ruins}[key](a,tok is not None)
    p,t,c=zip(*a.faces)
    pts=np.array(p);pts[:,:,2]+=lo
    a.faces=list(zip(pts,t,c))
    a.flush(m,mats,tok)


def palette(colors,k,grand):
    colors[0]=('f6e5c3','f8eed8','e9d5af','fff2d4')[k//71%4]
    colors[1]=('247687','30685c','376095','80503e')[k//79%4]
    colors[2]='fff8e1'
    colors[12]='bdab85'
    if grand:
        colors[0]=('fff1cf','ecd0bb','f1f5f6','f7d7a0','e3ebd7')[k//11%5]
        colors[1]=('aa8050','e9ddbd','925b46','cfac7b')[k//53%4]
        colors[5]=('acb7bf','6b3b3e','456c69','566e86','ced3d5')[k//17%5]

def frontage(a,L,base,top,h,k,entry,w,main,grand):
    if L<.63:return
    a.box(0,L,.012,.105,base-.49,base+.17,28,12)
    a.box(0,L,.008,.119,top-.34,top-.162,7,2)
    if not a.lite and (main or L>=3.15):
        for x in (.14,L-.14):
            a.box(x-.135,x+.135,.014,.148,base+.17,top-.35,28,2)
            for z in np.arange(base+.34,top-.56,.56):
                a.panel(x-.143,x+.143,.153,z,z+.073,7,12)
    if grand:
        for z in np.arange(base+h,top-.1,h):
            a.box(0,L,.02,.22,z-.22,z+.04,7,2)
    if not main or L<4.3:return
    c=(entry+.5)*w
    depth=1.24 if grand else 1.04
    end=top-.28 if grand else base+h-.38
    short=not grand and k//17%3==0 and L>8
    left,right=(max(.13,c-1.4*w),min(L-.13,c+1.4*w)) if grand or short else (.13,L-.13)
    a.box(left,right,0,depth+.18,base-.51,base+.033,28,12,True)
    a.box(left-.12,right+.12,0,depth+.26,end,end+.25,7,1,True)
    if grand and top-base>h*1.5:
        a.box(left,right,.018,depth-.16,base+h-.21,base+h,7,2,True)
        a.box(left,right,depth-.37,depth-.19,base+h+.69,base+h+.82,7,1,True)
        if not a.lite:
            for x in np.arange(left+.12,right-.03,.32):
                a.box(x-.045,x+.045,depth-.319,depth-.235,base+h,base+h+.7,7,2)
    cols=[left+.16]+[x for x in np.arange(w,L-.01,w) if left+.9<x<right-.9]+[right-.16]
    for x in cols:
        if abs(x-c)<.77:continue
        r=.172 if grand else .105
        a.box(x-r,x+r,depth-r,depth+r,base+.03,end,28,2,True)
        if a.lite:continue
        for z,Z,R,C in [(base,base+.61,r+.058,12),(end-.31,end-.12,r+.057,1),(end-.12,end,r+.128,2)]:
            a.box(x-R,x+R,depth-R,depth+R,z,Z,7,C,True)
        if not grand:
            a.panel(x-.065,x+.065,depth+r+.01,base+.66,end-.35,7,1)
            for z in (end-.54,base+.84):
                a.q([a.pt(x+dx,depth+r+.02,z+dz) for dx,dz in [(0,-.12),(.059,0),(0,.12),(-.059,0)]],7,2)
    if grand:
        r=min(c-left,right-c,2.65)
        if r>.75:
            for side in (-1,1):
                x=c+side*r
                a.q([a.pt(c,depth+.27,end+.24),a.pt(x,depth+.27,end+.24),
                     a.pt(c+side*.025,depth+.27,end+1.24),a.pt(c,depth+.27,end+1.24)][::side],7,2)
                for i in range(7):
                    X=c+(x-c)*(i+.5)/7
                    z=end+1.25-(i+.5)/7
                    a.box(X-r/14,X+r/14,0,depth+.34,z,z+.16,7,1,True)
    elif not a.lite:
        if k//23%2:
            for l,r in zip(cols,cols[1:]):
                if r-l<1.28:continue
                # Carved spandrels over a shaded gallery.
                for sign in (-1,1):
                    x=l if sign==1 else r
                    a.q([a.pt(x+sign*dx,depth+.055,end+dz) for dx,dz in
                         [(0,-.71),(.15,-.71),(.67,.01),(0,.01)]][::sign],28,2)
        for x,X in zip(cols,cols[1:]):
            if x<c<X:continue
            a.box(x,X,depth-.055,depth+.05,base+.56,base+.66,7,1,True)
            for m in np.arange(x+.26,X-.11,.245):
                a.box(m-.029,m+.029,depth-.024,depth+.024,base+.04,base+.56,7,1,True)

def surround(a,c,d,sill,cap,w,k,grand):
    r=min(.15,w*.5-d-.04)
    if r<.035:return
    for sign in (-1,1):
        x=c+sign*(d+r*.5)
        a.box(x-r*.5,x+r*.5,.02,.123,sill,cap,28,2)
    a.box(c-d-r,c+d+r,.03,.19,sill-.11,sill,7,12)
    a.box(c-d-r,c+d+r,.03,.17,cap,cap+.145,7,1)
    a.box(c-.093,c+.093,.12,.2,cap-.095,cap+.20,7,2)
    if not grand and w>2.14 and k%3:
        for sign in (-1,1):
            x=c+sign*(d+r+.144)
            a.panel(x-.139,x+.139,.055,sill,cap,0,1)

def crown(a,r,edges,Ls,front,top,k,colors,m,mats,lite):
    # Bays lie on the longest street-facing wall. Keep turrets close to the footprint.
    L=Ls[front]
    if L<7:front=int(Ls.argmax());L=Ls[front]
    art=Kit(lite)
    art.wall(r[front],edges[front]/L)
    radius=min(1.65,L*.133)
    side=k//19%3
    for i,x in enumerate((radius,L-radius)):
        if side==i and k//43%2:continue
        R=radius*(1 if i==side else .86)
        y=-R*.69
        z=top+1.38+.29*(k//17%5)
        art.turn(x,y,[(top-.91,R,0),(top,R,0),(top+.13,R*1.09,1),(z,R,0),(z+.16,R*1.13,2)],12)
        if not lite:
            for j in range(6,12):
                def pt(t,h):
                    t=math.tau*t/12
                    return art.pt(x+R*1.1*math.cos(t),y-R*1.1*math.sin(t),h)
                art.q([pt(j+.23,top+.38),pt(j+.77,top+.38),pt(j+.77,z-.23),pt(j+.23,z-.23)],7,3)
        rounded=(k//13)%2
        cap=[(z+.16,R*1.19,5),(z+.59,R*1.16,5),(z+1.5,R*.78,5),(z+2.28,.12,5)] if rounded else [(z+.16,R*1.23,5),(z+2.8,.095,5)]
        art.turn(x,y,cap+[(cap[-1][0]+.48,.054,9)],12)
    moldova.tj.Kit.flush(art,m,mats,colors,moldova.MAT)

