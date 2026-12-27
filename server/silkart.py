"""Silk Road mesh kit. X runs along the main facade and positive Y points out."""
import math
import numpy as np
import armenia,sughdart,gehomes
MAT='bne_uz_silk'
COLORS=sughdart.COLORS+['1664a1','11afaf','edcb91','b88350','427885','143e73','c39c66','e4b16d']

class Kit(sughdart.Kit):
    def flush(self,m,mats,tok=None):
        if not self.faces:return
        if tok is not None:return super().flush(m,mats,tok)
        p,t,k=zip(*self.faces)
        palette=[(mats.index(MAT),tuple(bytes.fromhex(c))+(255,)) for c in COLORS]
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.array(k,np.int64),palette)

    def band(self,x,y,r,R,z,Z,t,n=16,flute=0,c=0):
        if self.lite:n=max(8,n//2)
        def pt(i,r,h):
            a=math.tau*i/n
            f=r*(1-flute*(i%2))
            return self.pt(x+f*math.cos(a),y-f*math.sin(a),h)
        for i in range(n):
            self.q([pt(i,r,z),pt(i+1,r,z),pt(i+1,R,Z),pt(i,R,Z)],t,c)

    def cupola(self,x,y,z,r,H,c,flute=False):
        # Tiled drum, bulbous shell and metal finial.
        n=40 if flute else 20
        self.band(x,y,r*.88,r*.88,z,z+.23*H,2,n)
        self.band(x,y,r*.92,r*.92,z+.23*H,z+.28*H,3,n)
        profile=((.28,.91),(.44,1.04),(.62,.95),(.79,.64),(.91,.15),(.93,.016))
        for (a,b),(u,v) in zip(profile,profile[1:]):
            self.band(x,y,b*r,v*r,z+a*H,z+u*H,7,n,.081 if flute else 0,c)
        self.turn(x,y,[(z+.89*H,.08*r,8),(z+.945*H,.08*r,8),(z+H,.012*r,8)],8)

    def spire(self,x,y,g,H,r,style):
        n=20
        clay=style in ('kalyan','clay')
        short=style=='kalta'
        def section(z,Z,a,b,t,c=0):self.band(x,y,r*a,r*b,g+(H-g)*z,g+(H-g)*Z,t,n,c=c)
        if short:
            for i in range(14):section(i/14,(i+1)/14,1-.28*i/14,1-.28*(i+1)/14,(1,7,2,3,7,2,7)[i%7],28 if i%7 in (1,4,6) else 0)
            self.turn(x,y,[(H-.46,r*.73,5),(H,r*.73,6)],20)
            return
        bands=13 if clay else 10
        for i in range(bands):
            a,b=i*.78/bands,(i+1)*.78/bands
            taper=.64 if clay else .58
            t=(0 if i%2 else 7) if clay else (1,7,3,7,2)[i%5]
            section(a,b,1-taper*a,1-taper*b,t,29 if clay else (28 if i%5==1 else 27) if t==7 else 0)
            if not self.lite and (clay or i%2):
                rr=(1-taper*b)*r+.051
                self.turn(x,y,[(g+(H-g)*b-.12,rr,19),(g+(H-g)*b+.05,rr,20 if clay else 8)],n)
        section(.78,.82,.56,.81,2 if not clay else 0,0 if not clay else 29)
        section(.82,.86,.81,.84,3 if not clay else 2)
        section(.86,.94,.78,.78,14,0)
        if clay:self.turn(x,y,[(.94*H,r*.82,16),(.966*H,r*.82,16),(H,r*.72,29)],16)
        else:self.dome(x,y,H-.06*(H-g),r*.78,.06*(H-g),28,16)

    def arch(self,x,y,w,d,g,H,t=1,gap=.58,texture=10):
        # A real pointed void. Collision uses the same piers and soffit.
        r=w*gap/2
        spring=H*.52
        for sign in (-1,1):
            X=x+sign*(w*.5+r)*.5
            self.block(X,y,w*.5-r,d,g,H,29 if t==0 else 0,t)
            if not self.lite and t!=0:
                for side in (1,-1):
                    self.panel(X-side*(w*.5-r)*.38,X+side*(w*.5-r)*.38,y+side*(d/2+.03),.3,H*.79,texture)
        n=8 if self.lite else 14
        def pt(i,side,top=False):
            u=2*i/n-1
            Z=H if top else spring+.34*H*(1-abs(u)**1.24)**.53
            return self.pt(x+r*u,y+side*d*.5,Z)
        for i in range(n):
            for side in (1,-1):
                q=[pt(i,side),pt(i+1,side),pt(i+1,side,True),pt(i,side,True)]
                self.q(q if side==1 else q[::-1],t,29 if t==0 else 0)
            self.q([pt(i,1),pt(i,-1),pt(i+1,-1),pt(i+1,1)],7,6 if t!=0 else 19)
        self.block(x,y,w+.18,d+.17,H,H+.24,8 if t!=0 else 16)
        self.panel(x-w*.49,x+w*.49,y+d*.5+.053,H*.89,H-.07,2 if t!=0 else 0,0 if t!=0 else 16)

def court(a,w,d,g,H,k,kind,city):
    # Four separate ranges around open sky. The entrance wing stops at both portal jambs.
    brick=29 if city=='Bukhara' else 16 if city=='Khiva' else 21
    inn=kind=='caravan'
    palace=kind=='khudayar'
    bibi=kind=='bibi'
    grand=kind in ('ulugh','sher','tilla','bibi','kmosque','mirarab')
    depth=min(w*.22,d*.19,12. if grand else 9.)
    height=min(.47*H if grand else .62*H,14.5)
    gap=min(w*.38,29. if bibi else 24.)
    gateH=min(.79*H,w*.69) if not inn else min(.85*H,w*.54)
    z=height
    for sign in (-1,1):
        a.brick(sign*(w+gap)/4,d/2-depth/2,(w-gap)*.5,depth,g,z,brick)
        a.brick(sign*(w-depth)/2,0,depth,d-2*depth,g,z-.22,brick)
    a.brick(0,-(d-depth)/2,w,depth,g,z+.12,brick)
    # Corner pilasters and a glazed frieze break up the long brick returns.
    for sign in (-1,1):
        X=sign*(w/2+.044)
        def strip(Y,Z,t):
            a.q([a.pt(X,-sign*d*.499,Y),a.pt(X,sign*d*.499,Y),a.pt(X,sign*d*.499,Z),a.pt(X,-sign*d*.499,Z)][::-1],t)
        strip(z-.8,z-.2,3 if grand or palace else 2)
        if not a.lite:
            for y in np.linspace(-d*.44,d*.44,max(3,round(d/7))):
                a.block(X,y,.48,.77,g,z-.87,brick,0)
                a.block(X,y,.61,.91,z-.94,z-.76,20)
    a.row(0,-d/2-.061,w,z-.7,z-.14,2,8,-1)
    a.arch(0,d/2-depth/2,gap,depth,g,gateH,0 if inn else 1 if k%2 else 2,.52,9 if kind=='sher' else 10+k%3)
    levels=1 if inn or height<6.6 else 2
    tile=15 if inn else 6 if palace else 8
    for j in range(levels):
        low,high=z*j/levels+.1,z*(j+1)/levels-.18
        for s in (-1,1):
            a.row(s*(w+gap)/4,d/2+.04,(w-gap)*.5,low,high,tile,5.4)
            a.row(s*(w+gap-2*depth)/4,d/2-depth-.04,max(.5,(w-gap)*.5-depth),low,high,tile,5.4,-1)
        a.row(0,-d/2+depth+.04,w-2*depth,low,high,tile,5.4)
        for s in (-1,1):
            x=s*(w*.5-depth-.045)
            n=max(1,round((d-2*depth)/5.4))
            for i in range(n):
                y=(d-2*depth)*((i+.5)/n-.5)
                r=(d-2*depth)*.48/n*s
                a.q([a.pt(x,y+r,low),a.pt(x,y-r,low),a.pt(x,y-r,high),a.pt(x,y+r,high)],tile)
    for s in (-1,1):
        if not inn:
            a.row(s*(w+gap)/4,d/2+.065,(w-gap)*.5,z-.4,z+.26,3 if palace else 2,8)
        if grand or palace or city in ('Samarkand','Khiva'):
            r=min(depth*.24,2.6)
            h=H if kind=='ulugh' else H*.87 if kind=='sher' else H*.72
            a.spire(s*(w/2-r),d/2-r,g,h,r,'tile')
        if not a.lite and (inn or palace):
            x=s*(w/2-depth-1)
            for y in np.linspace(-d/2+depth,d/2-depth,6):a.timber(x,y,0,z,.18)
            a.block(x+s*.45,0,2.24,d-2*depth,z,z+.34,4)
    if kind in ('bibi','kmosque'):
        r=min(w*.174,15)
        a.brick(0,-d*.5+r+1,r*2.14,r*2.1,g,H*.43,brick)
        a.cupola(0,-d*.5+r+1,H*.43,r,.57*H,28,True)
        for s in [-1,1]:
            a.cupola(s*(w/2-depth*.53),0,z,depth*.53,H*.32,27)
            a.spire(s*(w/2-2),-d/2+2,g,H*.71,2.35,'tile')
    elif kind in ('sher','mirarab'):
        for s in (-1,1):a.cupola(s*w*.31,d*.37,z+.25,w*.112,H-z-.25,28 if kind=='sher' else 27,True)
    elif kind=='tilla':
        a.cupola(-w*.36,0,z,w*.109,H-z,28)
    elif kind=='ulugh':
        for s in (-1,1):a.spire(s*(w/2-2),-d/2+2,g,H*.78,2,'tile')
    elif palace:
        for s in (-1,1):
            a.spire(s*(gap/2+.65),d/2-1,g,H,1.24,'tile')
            a.row(s*(w+gap)/4,d/2+.1,(w-gap)*.5,.18,z-.5,9,5)
            span=(w-gap)*.5
            for i in range(6):
                x=s*(gap/2+span*(i+.5)/6)
                a.block(x,d/2+.22,.35,.66,g,z+.66,0,2)
                a.block(x,d/2+.23,.63,.71,z+.65,z+1.04,8)
            a.row(s*(w+gap)/4,d/2+.14,span,z-1.38,z-.42,3,5)
        a.block(0,d/2,gap,1.23,gateH+.2,gateH+1.84,0,1)
        a.row(0,d/2+.64,gap*.99,gateH+.27,gateH+1.82,2,5)
    elif not inn:
        a.cupola(0,-d*.5+depth/2,z+.48,depth*.45,H-z-.48,27 if k%2 else 28)

def tomb(a,w,d,g,H,k,kind):
    amir=kind=='amir'
    D=min(w*.76,d*.57) if amir else min(w,d)*.93
    y=-d*.5+D*.55
    a.brick(0,y,D,D,g,H*.39,16)
    a.row(0,y+D*.5+.04,D,.1,H*.39,8,5)
    a.cupola(0,y,H*.39+.4,D*.42,H*.61-.4,28 if amir or k%2 else 27,True)
    a.arch(0,d/2-1.2,w*(.42 if amir else .84),2.3,g,H*.55,1,.6,10+k%3)
    if amir:
        for s in (-1,1):
            a.spire(s*w*.414,y,g,H*.71,1.98,'tile')
            a.brick(s*w*.46,0,w*.07,d,g,5)
            a.brick(s*w*.35,d*.5-1,w*.27,2,g,5)

def bazaar(a,w,d,g,H,k):
    # Cross-shaped passage with tall central trading dome and satellite domes.
    short=min(w,d)
    gap=min(9,short*.39)
    for x in (-1,1):
        for y in (-1,1):
            a.brick(x*(w+gap)*.25,y*(d+gap)*.25,(w-gap)/2,(d-gap)/2,g,.44*H,29)
            r=(short-gap)*.195
            a.dome(x*(w+gap)*.25,y*(d+gap)*.25,.44*H+.36,r,.22*H,29 if k%2 else 16,12)
    a.block(0,0,w,d,.44*H+.32,.49*H+.5,29)
    for side in (-1,1):
        for s in (-1,1):
            a.row(s*(w+gap)*.25,side*(d/2+.04),(w-gap)/2,.13,H*.44,15,10,side)
    a.dome(0,0,.49*H+.5,short*.24,.51*H-.5,29,24)
    origin,u=a.a,a.u
    for i in range(4):
        v=np.array([-u[1],u[0]])
        a.wall(origin,(u,v,-u,-v)[i])
        D=d if i%2==0 else w
        a.arch(0,D/2-1.35,gap*1.4,2.6,g,H*.67,0,.69)
        if i<2:
            for s in (-1,1):a.dome(s*short*.3,0,H*.49+.5,short*.098,H*.16,16,10)
    a.wall(origin,u)

def ramp(a,w,d,h,g,tower):
    a.block(0,0,w+.12,d,g,h-.4,16,0)
    a.block(0,0,w+.16,d+.18,h-.45,h,19)
    n=max(1,round(w/1.95))
    for j in range(n):
        x=w*((j+.5)/n-.5)
        a.block(x,0,w*.52/n,d,h,h+.83,16)
    if tower:
        r=d*.96
        a.turn(-w/2,0,[(g,r*1.24,16),(h*.77,r,16),(h*.85,r*1.06,19),(h+1.13,r*1.06,16)],12)
        if a.lite:a.turn(-w/2,0,[(h+1.13,r,16),(h+2,r,16)],8)
        else:
            for j in range(9):
                t=j*math.tau/9
                a.block(-w/2+r*.95*math.cos(t),r*.95*math.sin(t),r*.38,r*.38,h+1.13,h+2,16)

def gate(a,w,d,g,H,ark):
    # Keep the complete axial lane open, including the rear of the long east gate.
    gap=7.6 if ark else 6.7
    width=min(w,gap*1.65)
    if d>17:
        for side in (-1,1):a.brick(side*(w+gap)/4,0,(w-gap)/2,d,g,7.1,16)
        a.block(0,0,w,d,7.46,8.2,16)
    else:
        for side in (-1,1):a.brick(side*(w+gap)/4,-1,(w-gap)/2,d-3,g,H*.61,16)
    for side in (-1,1):
        r=min((w-gap)*.234,7.1 if ark else 3.8)
        x=side*(gap/2+r*1.25)
        a.turn(x,d/2-r,[(g,1.22*r,16),(H*.7,.9*r,16),(H*.78,r,19),(H*.86,r,16)],18)
        if ark:
            a.row(x,d/2+.04,1.43*r,H*.73,H*.83,14,9)
            a.timber(x,d/2-.31,H*.85,H*.97,.21)
            a.block(x,d/2-r,2*r,2*r,H*.97,H,4)
    a.arch(0,d/2-1.7,width,3.2,g,H*.91,0,gap/width)
    if not ark:
        for side in (-1,1):
            a.block(side*(gap*.5+1.02),d/2,1.8,.65,g,H*.78,16,0)
            a.panel(side*(gap*.5+1.02)-.71,side*(gap*.5+1.02)+.71,d/2+.34,1,H*.76,3)
    if not ark:a.row(0,d/2+.06,width,H*.79,H*.9,2,5)

def model(m,s,box,lo,hi,lite,mats,tok=None):
    from silkroad import SITES,GATES,WALL
    kind=s.uz_silk;city=s.uz_district
    k=armenia.seed(s)
    if kind in SITES or kind in WALL:
        c=s.ring.mean(0);u=s.ring[1]-s.ring[0]
        w=np.linalg.norm(u);u=u/w;d=np.linalg.norm(s.ring[2]-s.ring[1]);H=s.height
    else:
        c,u,A,B=box(s.ring)
        w,d=1.85*A,1.85*B
        H=min(30,max(9 if kind=='market' else 8,s.height*1.24+math.sqrt(w*d)*.31))
        if kind=='market':H=max(10.8,min(H,19))
    a=Kit(lite);a.wall(c,u)
    g=lo-hi-1.7
    if kind in WALL:ramp(a,w,d,H,g,s.uz_ramp[1])
    elif kind in GATES:gate(a,w,d,g,H,kind=='ark')
    elif kind in ('kalta','khodja','kalyan'):a.spire(0,0,g,H,w*.5,kind)
    elif kind in ('market','sarrofon','zargaron','telpak'):bazaar(a,w,d,g,H,k)
    elif kind.startswith('zinda') or kind in ('amir','tomb'):tomb(a,w,d,g,H,k,kind)
    elif kind.startswith('oq'):
        sign=1 if kind=='oqwest' else -1
        for i in range(5):
            x=sign*((i+.5)/5-.5)*w
            z=H*(.68,.84,1,.96,.79)[i]
            a.brick(x,0,w/5,d*(.86+.03*i),g,z-.36,19)
            a.panel(x-w*.094,x+w*.094,d*(.43+.015*i)+.04,2,z*(.9 if i%2 else .72),1 if i%2 else 2)
        a.spire(-sign*w*.32,d*.32,g,H*.88,w*.14,'tile')
    elif kind=='mosque':
        h=H*.44
        a.brick(0,-d*.08,w*.94,d*.8,g,h,29)
        a.cupola(0,-d*.1,h+.36,min(d,w)*.32,H-h-.36,28 if city!='Bukhara' else 27)
        a.arch(0,d*.36,w*.4,d*.18,g,h*1.4,1)
        a.panel(-w*.115,w*.115,d*.32+.06,.05,h*.97,6)
        for sign in (-1,1):a.row(sign*w*.33,d*.32+.05,w*.252,.16,h*.94,8,4)
        if w>=17:a.spire(-w*.42,d*.36,g,H*.92,min(1.2,w*.055),'tile')
    else:court(a,w,d,g,H,k,kind,city)
    pts,t,k=zip(*a.faces)
    p=np.asarray(pts,float);p[:,:,2]+=hi
    if kind in WALL:
        p[:,:,2]+=np.clip(((p[:,:,:2]-c)@u)/w,-.5,.5)*s.uz_ramp[0]
    a.faces=list(zip(p,t,k))
    a.flush(m,mats,tok)

def shops(m,s,r,z0,top,lite,mats):
    k=armenia.seed(s)
    a=Kit(lite)
    city=s.uz_district
    dark=city=='Kokand'
    trim=4 if dark else 20
    col={'Samarkand':(21,29,1),'Kokand':(21,1,34),'Bukhara':(29,16,34),'Khiva':(16,19,33),'Shahrisabz':(34,19,29)}[city][k//91%3]
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>3.5 else int(lengths.argmax())
    base=top-s.height
    n=max(1,min(s.floors,int(s.height/2.6)))
    h=s.height/n
    for j,(v,L) in enumerate(zip(edges,lengths)):
        if L<.05:continue
        a.wall(r[j],v/L)
        bays=max(1,min(25,round(L/(3.05+.23*(k%5)))))
        w=L/bays
        face=j==front
        for i in range(bays):
            x=i*w
            a.panel(x,x+w,0,z0,top,0,col)
            if w<1.65:continue
            for f in range(n):
                z=base+f*h
                door=face and f==0 and (i==bays//2 or s.uz_silk=='shop' and (i+k)%3==0)
                a.panel(x+.24,x+w-.24,.045,z+(.04 if door else .59),z+h-.46,5 if door else 4)
                if face and not lite and not door:
                    for p in (x+.18,x+w-.18):a.block(p,.09,.24,.16,z+.5,z+h-.42,trim)
            if face:
                y=.74+.09*(k%3)
                z=base+min(2.48,h-.38)
                a.q([a.pt(x,y,z),a.pt(x+w,y,z),a.pt(x+w,0,z+.37),a.pt(x,0,z+.37)],13,(1,21,29,28,34)[(k//31+i)%5])
                a.panel(x,x+w,y,z-.2,z,3 if dark else 7,(4,5,19,11)[(i+k)%4] if not dark else 0)
                if dark or s.uz_silk=='inn' or i%2==0:a.timber(x+.1,y-.13,base-.23,z,.094)
        a.block(L/2,.045,L,.23,top-.11,top+.11,trim)
        if face:
            a.row(L/2,.18,L,top-.44,top-.12,1 if dark else 3,4)
            if dark and n>1:
                a.block(L/2,.53,L,1.2,base+h,base+h+.18,4)
                a.row(L/2,1.16,L,base+h+.16,base+h+.97,4,3.4)
    a.flush(m,mats)

def mesh(b,jobs,origin,lite=False,solid=False):
    if solid:return
    a=Kit(lite)
    for p,t,c in jobs:
        a.q(p-np.array([*origin,0.]),t,c)
    m=b.Mesh()
    a.flush(m,b.MATERIALS)
    p,u,t,mi,col=m.arrays()
    return p,u,t,mi,b.MATERIALS,col
