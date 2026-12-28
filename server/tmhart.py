"""Turkmen brickwork, earthen ruins and civic sculpture. All dimensions in metres."""
import math
import numpy as np
import armenia,gehomes,silkart

MAT='bne_tm_heritage'
COLORS=silkart.COLORS+['bb8051','b27d55','ce9964','d19a57','b48862','8b5535','ffcf62','8d6729']

class Kit(silkart.Kit):
    def flush(self,m,mats,tok=None):
        if tok is not None:return super().flush(m,mats,tok)
        p,t,k=zip(*self.faces)
        palette=[(mats.index(MAT),tuple(bytes.fromhex(c))+(255,)) for c in COLORS]
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.array(k,np.int64),palette)

    def sides(self,w,d):
        origin,u=self.a,self.u
        for x,y,angle,L in [(0,d/2,0,w),(w/2,0,90,d),(0,-d/2,180,w),(-w/2,0,270,d)]:
            t=math.radians(angle)
            self.wall(self.pt(x,y,0)[:2],(u[0]*math.cos(t)-u[1]*math.sin(t),u[1]*math.cos(t)+u[0]*math.sin(t)))
            yield L
            self.wall(origin,u)

def kutlug(a,g,h,r):
    # Continuous taper with projecting relief belts. No lantern on the surviving shaft.
    n=24
    rb=lambda t:r*(1-.83*t)
    a.turn(0,0,[(g,r,36),(0,r,36)],n)
    for j in range(16):
        b,t=j/16,(j+1)/16
        a.band(0,0,rb(b),rb(t),b*h,t*h,0,n,c=(16,37,29,37)[j%4])
        if j in (0,2,4,7,10,13,15):
            R=rb(t)
            a.turn(0,0,[(t*h-.48,R+.11,36),(t*h-.41,R+.19,40),(t*h-.13,R+.16,38),(t*h,R+.06,36)],n)

def mausoleum(a,w,d,g,h,k,key):
    if key=='turabek':
        y=-.18*d;r=.49*w
        for z,Z,t,c in [(g,.58*h,0,29),(.58*h,.62*h,2,0),(.62*h,.78*h,0,16),(.78*h,.81*h,3,0)]:
            a.band(0,y,r,r,z,Z,t,12,c=c)
        a.turn(0,y,[(.8*h,r*.99,19),(.86*h,r*.86,37),(.92*h,.16*r,29)],12)
        # Fragment of the former outer drum behind the inner vault.
        for i in range(5):
            t=math.pi*(i-2)/7
            z=h*(.91+.09*(1-abs(i-2)/2))
            a.block(math.sin(t)*r*.85,y-math.cos(t)*r*.83,3.3,2.5,.78*h,z,36,0)
        a.brick(0,.22*d,.7*w,.33*d,g,.61*h)
        a.arch(0,.395*d,.96*w,.2*d,g,h-.24,1,.58,10)
        a.panel(-w*.27,w*.27,.386*d,.05,.85*h,9)
        return
    san=key=='sanjar'
    tek=key=='tekesh'
    z=h*(.63 if san else .48 if tek else .54)
    a.brick(0,0,.96*w,.96*d,g,z,29 if san else 16)
    for L in a.sides(.96*w,.96*d):
        a.row(0,.035,L*.93,.05,z*.71,6,step=L/(3 if san else 2))
        if san:
            a.block(0,.18,L*.31,.48,g,z*.69,29,0)
            a.panel(-.136*L,.136*L,.44,.03,z*.68,6)
            a.panel(-.054*L,.054*L,.465,.04,z*.26,5)
            a.block(0,.1,L,.45,z*.706,z*.738,36)
            a.row(0,.04,L*.97,z*.74,z-.14,15,L*.22)
            for x in (-.47*L,.47*L):a.block(x,.26,.045*L,.77,g,z+.21,16,0)
        else:a.row(0,.06,L,.8*z,z-.13,2 if tek or k%2 else 0,4)
    r=min(w,d)*.435
    if tek:
        a.band(0,0,r,r,z,z+.15*h,1)
        a.band(0,0,r*1.05,.12,z+.15*h,h,7,48,.09,28)
        a.turn(0,0,[(h-.1,.13,8),(h,.12,8)],8)
    elif san:
        a.turn(0,0,[(z,r,36),(z+.055*h,r,29),(z+.067*h,r*1.035,36),(.8*h,r*.94,21),
                    (.89*h,r*.78,21),(.965*h,r*.49,21),(h,r*.13,21)],32)
    else:
        a.cupola(0,0,z,r,h-z,28 if k%4==1 else 29,k%3==1)
        a.panel(-.21*w,.21*w,.48*d+.085,.02,z*.87,6)

def mosque(a,w,d,g,h,k):
    village=min(w,d)<19
    z=h*(.47 if village else .44)
    r=min(w,d)*(.29 if village else .235)
    a.brick(0,0,w*.86,d*.8,g,z,(25,1,21)[k%3])
    for L in a.sides(w*.86,d*.8):
        a.row(0,.04,.95*L,.14*z,.84*z,8 if not village else 6,step=max(2,z*.47))
        a.row(0,.055,L,.88*z,z-.04,2,6)
    a.cupola(0,0,z+.33,r,h-z-.33,41 if k%3==0 else (28,27)[k%2],not village and k%2)
    a.portal(0,.41*d,min(w*.38,z),.01,z*1.1,9)
    for i in range(1 if village else 4 if w>38 else 2):
        X=w*(.43 if i%2 else -.43)
        Y=d*(.39 if i<2 else -.39)
        a.spire(X,Y,g,h*(1.13 if village else 1.19),min(w,d)*(.066 if village else .052),'tile')
    if w>33 and not village:
        for s in [-1,1]:a.cupola(s*w*.308,0,z+.33,.109*min(w,d),h*.219,41 if k%3==0 else 28)

def ruin(a,w,d,g,h,k,key):
    # Irregular, battered walls. Neighboring sections share cross sections, with exposed ends.
    def run(L,b,H,seed,broken=False):
        n=max(4,round(L/2.7))
        def course(j):
            f=(math.sin(j*2.1+seed)+math.sin(.7*j+seed))*.19
            top=H*(.65+f)
            if broken:top*=min(1,abs(j/n-.33)*3+.1)
            x=L*(j/n-.5)
            return [a.pt(x,b*.55,g),a.pt(x,-b*.55,g),a.pt(x,-b*.29,top),a.pt(x,b*.29,top)]
        p=course(0)
        a.q(p,7,36)
        for j in range(n):
            q=course(j+1)
            for i in (1,2,3):a.q([p[i],q[i],q[(i+1)%4],p[(i+1)%4]][::-1],7,37 if i==2 else 39)
            p=q
        a.q(p[::-1],7,36)
    if key=='rampart':
        run(w,d,h,k)
        if w>12 and k%3==0:a.turn(0,0,[(g,3.55,36),(h*.7,2.8,36),(h,2.35,39)],10)
        return
    if key in ('greater','lesser'):
        small=key=='lesser'
        a.block(0,0,.94*w,.94*d,g,h*.22,36)
        for j,L in enumerate(a.sides(.88*w,.88*d)):
            run(L,h*.26,h,k+j,small or j==2)
            n=round(L/(2.25 if small else 2.85))
            for i in range(n):
                x=L*((i+.5)/n-.5)
                H=h*(.89+.11*math.sin(1.7*i+j))
                if small or j==2:H*=.35+.65*min(1,abs(i/n-.34)*3)
                r=L/n*.56
                a.turn(x,0,[(g,r*1.37,36),(.23*h,r*1.17,36),(H-.25,r*.91,37),(H,r*.75,39)],10)
        for s in (-1,1):a.block(s*w*.22,0,1.7,d*.81,g,h*.53,39)
        return
    if key=='round':
        a.band(0,0,w*.48,w*.46,g,h,7,24,c=39)
        a.band(0,0,w*.46,w*.37,h,h+.03,7,24,c=37)
        a.band(0,0,w*.37,w*.35,h+.03,g,7,24,c=36)
    else:
        for j,L in enumerate(a.sides(w,d)):run(L,2.35,h,k+j,True)
        if key=='hall':
            for x in (-.22*w,.22*w):
                for y in (-.22*d,.22*d):a.turn(x,y,[(g,1.7,36),(1,1.6,37),(1.2,1.1,39),(h,1,37)],12)
        else:
            for x in np.arange(-.5*w+10,.5*w-4,10):
                a.block(x,-.22*d,1.4,.54*d,g,1.5+.6*math.sin(x),39)
            a.block(0,.04*d,w*.97,1.47,g,1.33,36)

def statue(a,g,h):
    # Rings lofted along each muscle group. Coordinates in the horse's sagittal plane.
    z=h-4.96
    a.block(0,0,7.2,5.6,g,.43,18)
    a.block(0,0,6.5,5,.43,.7,8)
    a.block(0,0,5.7,3.8,.7,z-.31,25)
    a.block(0,0,6.1,4.2,z-.31,z,42)
    for s in (-1,1):
        a.panel(-1.46*s,1.46*s,s*1.925,.82,3.75,12)
    def loft(y,profile,col=41):
        n=6 if a.lite else 10
        prev=None
        for i,(x,b,r,t) in enumerate(profile):
            dx,dz=np.subtract(profile[min(i+1,len(profile)-1)][:2],profile[max(0,i-1)][:2])
            T=math.atan2(dz,dx)
            def point(j):
                angle=j*math.tau/n
                off=r*math.sin(angle)
                return a.pt(x+off*math.sin(T),y+t*math.cos(angle),z+b-off*math.cos(T))
            ring=[point(j) for j in range(n)]
            if prev:
                for j in range(n):a.q([prev[j-1],prev[j],ring[j],ring[j-1]],7,col)
            else:
                for j in range(1,n-2,2):a.q([ring[0],ring[j+2],ring[j+1],ring[j]],7,col)
            prev=ring
        for j in range(1,n-2,2):a.q([ring[0],ring[j],ring[j+1],ring[j+2]],7,col)
    loft(0,[(-1.79,2.38,.22,.21),(-1.38,2.37,.65,.59),(-.72,2.36,.64,.56),(.17,2.33,.7,.57),(.92,2.43,.78,.6),(1.39,2.5,.46,.38),(1.48,2.58,.22,.2)])
    loft(0,[(.76,2.55,.63,.47),(1.16,3.23,.48,.37),(1.3,3.9,.37,.28),(1.56,4.33,.24,.23)])
    loft(0,[(1.31,4.29,.25,.21),(1.65,4.21,.4,.32),(1.97,4.02,.28,.22),(2.37,3.78,.2,.2),(2.46,3.75,.13,.14)])
    loft(0,[(-1.53,2.63,.17,.17),(-1.99,2.33,.23,.21),(-2.12,1.33,.26,.19),(-2.54,.56,.09,.06)],42)
    for s in (-1,1):
        loft(s*.16,[(1.51,4.42,.118,.09),(1.59,4.67,.11,.065),(1.68,4.93,.02,.02)])
        loft(s*.35,[(-1.31,2.47,.48,.27),(-1.05,1.73,.34,.22),(-1.48,1.04,.15,.142),(-1.54+s*.3,.21,.1,.11),(-1.49+s*.3,0,.17,.16)])
        knee,toe=((1.87,1.76), (1.41,1.04)) if s>0 else ((.96,1.09),(1.2,.19))
        loft(s*.36,[(.99,2.47,.369,.25),(1.09,1.88,.226,.188),(*knee,.15,.131),(*toe,.097,.1),(toe[0]+.07,toe[1]-.19,.16,.15)])

def civic(a,w,d,g,h,k,key):
    if key=='horse':statue(a,g,h)
    elif key=='memory':
        a.block(0,0,4,3,g,.32,18)
        a.block(0,0,3.3,2.3,.32,.59,7)
        for s in (-1,1):
            a.block(s*.49,0,.88,.83,.59,h+.68*s,25)
            a.block(s*.49,.44,.16,.08,1,h-.6,8)
        a.block(0,.53,1.6,.25,1.7,3,18)
        for j in range(4):
            L=(1.05,.71,.96,.61)[j]
            a.panel(-L/2,L/2,.663,2.68-.18*j,2.72-.18*j,7,41)
        a.turn(0,.96,[(.56,.52,18),(.8,.36,18),(1.23,.09,14)],10)
    elif key=='culture':
        a.block(0,-.1*d,w,d*.78,g,h*.89,21,0)
        a.row(0,.292*d,w*.94,.48,h*.79,4,3)
        a.block(0,.38*d,w*.98,d*.23,h*.8,h,25)
        a.block(0,.38*d,w*.99,d*.24,g,.34,16)
        for X in np.linspace(-w*.46,w*.46,10):a.column(X,.45*d,.31,h*.8,min(.53,w*.018))
        a.block(0,.43*d,.21*w,.13*d,.35,h*.91,5)
        a.panel(-.092*w,.092*w,.5*d,.39,h*.884,12)
        a.row(0,.5*d,w*.97,h*.91,h,3,5)
    elif key=='enclosure':
        for x in (-5,5):a.block(x,0,.4,7.8,g,1.12,16,0)
        a.block(0,-3.73,9.62,.37,g,1.1,29,0)
        for s in (-1,1):a.block(2.83*s,3.71,3.96,.39,g,.94,29,0)
        for i in range(3 if k%3 else 2):
            x=-3.18+3*i
            a.block(x,0,1.29,2.4,g,.38,21)
            a.block(x,-1,.69,.33,.33,1.45,25)
        if not k%3:
            a.brick(3,0,2.59,2.58,g,1.67)
            a.cupola(3,0,2.,1.17,1.5,29)

def model(m,s,box,lo,hi,lite,mats,tok=None):
    kind,fid,rise=s.tm_culture
    if fid is not None:
        c=s.ring.mean(0)
        u=s.ring[1]-s.ring[0]
        w=np.linalg.norm(u);u=u/w
        d=np.linalg.norm(s.ring[2]-s.ring[1])
        h=s.height
    else:
        c,u,A,B=box(s.ring)
        w,d=1.89*A,1.89*B
        h=min(50,max(s.height,min(w,d)*.89,7.))
        if kind=='minaret':h=max(16,h)
        if kind=='caravan':h=min(14,h)
    a=Kit(lite);a.wall(c,u)
    k=armenia.seed(s)
    g=lo-hi-1.05
    if kind in ('kutlug','minaret'):kutlug(a,g,h,min(w,d)*.5)
    elif kind=='stump':
        r=min(w,d)*.49
        a.band(0,0,r,r*.83,g,h*.91,0,24,c=29)
        a.turn(0,0,[(h*.84,r*.87,36),(h*.93,r*.87,37),(h,.71*r,39)],24)
    elif kind in ('sanjar','turabek','tekesh','tomb'):mausoleum(a,w,d,g,h,k,kind)
    elif kind=='mosque':mosque(a,w,d,g,h,k)
    elif kind in ('caravan','dayahatyn'):silkart.court(a,w,d,g,h,k,'caravan','Mary')
    elif kind in ('rampart','rooms','round','hall','greater','lesser'):ruin(a,w,d,g,h,k,kind)
    else:civic(a,w,d,g,h,k,kind)
    pts,t,colors=zip(*a.faces)
    p=np.asarray(pts,float)
    p[:,:,2]+=hi
    if rise:p[:,:,2]+=np.clip(((p[:,:,:2]-c)@u)/w,-.5,.5)*rise
    a.faces=list(zip(p,t,colors))
    a.flush(m,mats,tok)
