"""Caspian facades, port machinery and beach furniture. +Y faces out to the street or sea."""
import math
import numpy as np
import arkart,gehomes,dushart as du

MAT=arkart.MAT
SIGN='bne_tm_seaside'
COLORS=arkart.COLORS+'26a3b8 e9dfc6 ee7845 29648c e9b43d 994a37 487f91 f6f6f0 638638 3d682e e9bd79'.split()
LABELS=np.array([[((i%4*1024+6+1012*u)/4096,1-(i//4*128+123-118*v)/1024)
                 for u,v in ((0,0),(1,0),(1,1),(0,1))] for i in range(32)])

class Kit(arkart.Kit):
    def flush(self,m,mats):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        m.quads(np.asarray(p,float),arkart.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(k,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in COLORS])
    def sign(self,m,mats,x,y,z,w,index):
        h=w*.125
        self.block(x,y,w+.14,.18,z-.07,z+h+.07,2)
        q=[self.pt(x+dx*w,y+.1,z+dz*h) for dx,dz in ((-.5,0),(.5,0),(.5,1),(-.5,1))]
        m.quads(np.asarray([q],float),LABELS[[index]],np.zeros(1,np.int64),[(mats.index(SIGN),(255,255,255,255))])

def roof_site(r):
    """Pick an interior point and inscribed radius even on narrow, concave hotel wings."""
    p=r
    v=np.roll(r,-1,axis=0)-r
    u=np.linspace(.04,.96,13)
    grid=np.stack(np.meshgrid(u,u),axis=-1).reshape(-1,2)
    candidates=np.vstack((p.mean(0),p.min(0)+grid*np.ptp(p,axis=0)))
    delta=candidates[:,None]-p
    t=(delta*v).sum(2)/np.maximum(1e-9,(v*v).sum(1))
    d2=((delta-np.clip(t,0,1)[:,:,None]*v)**2).sum(2).min(1)
    a=delta[:,:,1]
    crosses=(a>0)!=(a>v[:,1])
    inside=((crosses&(delta[:,:,0]<a*(v[:,0]/np.where(v[:,1]!=0,v[:,1],1)))).sum(1)%2)>0
    d2[~inside]=0
    j=np.argmax(d2)
    return candidates[j],min(14.,math.sqrt(d2[j])*.86)

def crown(a,r,top,kind):
    c,R=roof_site(r)
    if R<2.3:return
    axis=np.roll(r,-1,axis=0)-r
    v=axis[np.argmax(np.linalg.norm(axis,axis=1))]
    a.wall(c,v/np.linalg.norm(v))
    if kind in ('pearl','terminal'):
        a.turn(0,0,[(top,R,1),(top+2,R,1),(top+2.4,R,2)],20)
        a.dome(0,0,top+2.4,R*.92,R*.62,3 if kind=='terminal' else 6)
    elif kind=='sail':
        for i in range(5):
            x=(i-2)*R*.31
            z=top+R*(.38+.24*i)
            a.block(x,0,R*.31,R*.86,top,z,0,1)
            a.block(x,0,R*.31,R*.89,z,z+.37,1)
        a.turn(.62*R,0,[(top+R,.14,1),(top+1.77*R,.068,2)],6)
    elif kind=='lagoon':
        a.turn(0,0,[(top,R*.8,1),(top+1,R,1),(top+4,R*.93,23),(top+4.4,R,1),
                    (top+4.8,R*.98,2),(top+5.4,R*.62,1)],24)
        if not a.lite:
            for t in np.arange(16)*math.tau/16:a.column(.94*R*math.cos(t),.94*R*math.sin(t),top+1,top+4.3,.15)
    else:
        for i in range(3):
            w=R*(1.5-.35*i)
            a.block(0,0,w,w*.73,top+i*1.75,top+i*1.75+1.47,0,0)
            a.block(0,0,w+.22,w*.73+.2,top+i*1.75+1.47,top+(i+1)*1.75,1)

def balconies(a,L,base,top,n,kind,glass,stride):
    # Thin swept slab with a separate glazed parapet. Both ends taper into the main facade.
    count=min(12,max(3,round(L/5)))
    first=2 if n>5 else 1
    step=stride*(2 if a.lite and n>6 else 1)
    for k in range(first,n,step):
        f=k/n
        z=base+(top-base)*f
        span=L*(.93-.30*f*f if kind=='sail' else .96)
        if kind=='terrace':span*=1-.24*(k//3)/max(1,n//3)
        start=(L-span)*(.86 if kind=='sail' else .5)
        def depth(t):
            if kind=='lagoon':return .35+1.3*math.sin(t*math.pi)**2
            if kind=='sail':return .4+1.02*math.sin(t*math.pi)
            if kind=='pearl':return .41+1.10*math.sin(t*math.pi*2)**2
            return 1.3
        for j in range(count):
            x=start+j*span/count;X=start+(j+1)*span/count
            y=depth(j/count);Y=depth((j+1)/count)
            def strip(h,H,tex,col):
                a.q([a.pt(x,y,h),a.pt(X,Y,h),a.pt(X,Y,H),a.pt(x,y,H)],tex,col)
            strip(z,z+.24,7,1)
            strip(z+.24,z+1.07,7,23 if glass==0 else 26)
            if not a.lite:
                strip(z+1.07,z+1.14,7,0)
                a.q([a.pt(x,y,z+.24),a.pt(X,Y,z+.24),a.pt(X,0,z+.24),a.pt(x,0,z+.24)],7,1)
                a.q([a.pt(x,0,z),a.pt(X,0,z),a.pt(X,Y,z),a.pt(x,y,z)],7,1)
        for x,t,side in ((start,0,-1),(start+span,1,1)):
            D=depth(t)
            a.block(x,D/2,.1,D,z,z+1.14,1)

def model(m,s,r,z0,base,lite,mats,sky=False):
    kind,index=s.tm_sea
    top=base+s.height
    a=Kit(lite)
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=int(np.argmax(lengths))
    n=max(1,int(s.floors))
    glass=(0,2,1,0)[index%4]
    accent=(23,26,29,2)[index%4]
    # Cap the number of swept sections on long, highly articulated footprints.
    segments=sum(min(12,max(3,round(L/5)))+3 for L in lengths if L>10)
    stride=max(1,math.ceil(segments*max(n-2,1)/1430))
    flat=kind in ('flats','villa')
    industrial=kind in ('shed','silo')
    for i,(p,v,L) in enumerate(zip(r,edges,lengths)):
        if L<.001:continue
        a.wall(p,v/L)
        a.panel(0,L,0,z0,base+.35,8,14)
        if industrial:
            a.panel(0,L,0,base+.35,top,7,30 if kind=='silo' else 14)
            if kind=='silo':
                a.panel(0,L,.026,top-1.15,top-.56,7,26)
            elif L>5:
                w=L/max(1,round(L/9))
                for x in np.arange(0,L-.01,w):
                    a.panel(x+.21,x+w-.21,.045,top-2.4,top-.79,0)
                    if not lite:a.block(x,.09,.19,.33,base,top,5)
                    if L>18 and i==front:
                        H=min(5.1,s.height*.55)
                        a.block(x+w/2,.1,w*.66,.3,base,base+H,4)
                        if not lite:
                            for z in np.arange(.25,H,.41):a.block(x+w/2,.28,w*.64,.085,base+z,base+z+.08,5)
                a.block(L/2,.19,L,.48,top-.53,top,26)
            continue
        tiled=kind=='terminal' or not flat
        bays=max(1,round(L/(14 if flat else 11)))
        rows=n if kind=='villa' else max(1,round(n/4))
        for j in range(bays):
            x,X=L*j/bays,L*(j+1)/bays
            tex=4 if flat else glass
            if tiled and kind=='terrace' and j%3==0:tex=4
            if kind=='villa':tex=16+index%4
            if L<2:tex=8
            z=base+.35
            for h in range(1 if sky else rows):
                Z=top if sky else base+.35+(s.height-.35)*(h+1)/rows
                a.panel(x,X,0,z,Z,tex,24 if flat and index==2 else 0)
                z=Z
            if j and not sky:a.block(x,.11,.33,.36,base,top,1)
        if L<2:continue
        a.block(L/2,.16,L,.43,top-.47,top-.22,accent,11)
        a.block(L/2,.14,L,.52,top-.22,top,1)
        if sky:continue
        if flat:
            if L<8:continue
            for j in range(bays):
                x=(j+.5)*L/bays
                w=min(5,L/bays*.46)
                a.block(x,.21,w,.68,base+.44,top-.52,0,glass)
                for d in (-1,1):a.block(x+d*w*.49,.35,.24,.69,base+.42,top-.53,accent)
                if not lite:
                    for k in range(1,min(n,24)):
                        z=base+k*s.height/n
                        a.block(x,.56,w+.2,.44,z,z+.28,1)
                        if index%2:a.block(x,.62,w+.15,.25,z+.28,z+.82,0)
            if i==front:
                a.panel(L/2-1.16,L/2+1.16,.65,base,base+min(3,s.height*.68),6)
                a.block(L/2,.63,4.2,1.47,base+min(3,s.height*.68),base+min(3,s.height*.68)+.22,accent)
        else:
            if L>10 and kind!='terminal' and n<=24:
                balconies(a,L,base,top,n,kind,glass,stride)
            elif L>4 and not lite:a.block(L*.12,.26,.39,.59,base,top,1)
            if i==front and L>7:
                w=min(22,L*.83)
                h=min(4.6,s.height*.40)
                a.block(L*.5,.8,w,2.4,base+h-.28,base+h,1)
                a.sign(m,mats,L*.5,2.12,base+h-.18,min(w,8*(s.height-h-.2)),index)
                for side in (-1,1):a.column(L*.5+side*.44*w,1.49,base,base+h-.28,.24)
                a.panel(L*.5-1.6,L*.5+1.6,.3,base,base+h-.3,6)
    color=5 if industrial else 29 if flat and index%2 else 1
    token=(mats.index(MAT),tuple(bytes.fromhex(COLORS[color]))+(255,))
    m.poly([(*p,top) for p in r],[gehomes.UV[7].mean(0)]*len(r),token)
    if not flat and not industrial:crown(a,r,top,kind)
    if kind=='silo':
        c,R=roof_site(r)
        a.wall(c,np.array([1.,0.]))
        a.turn(0,0,[(top,R,14),(top+2.05,R*.18,1),(top+2.4,R*.2,5)],16)
    a.flush(m,mats)

def crane(a,dock):
    # Trestle legs, travelling carriage, braced boom, pulleys and hanging hook.
    span=5.5 if dock else 7
    h=15 if dock else 22
    tint=27 if dock else 26
    for side in (-1,1):
        a.block(side*span,0,1.65,span*2.15,-1.5,1.4,5)
        for v in (-1,1):
            a.beam(side*span,span*.86*v,1,side*span*.7,v*span*.56,h, .76,tint)
            a.beam(side*span,span*.86*v,3,side*span*.73,-v*span*.5,h-2,.21,tint)
        a.block(0,side*span*.57,span*1.68,1.7,h-1.5,h+.1,tint)
    a.block(0,0,span*1.72,span*1.44,h,h+1.1,5)
    if dock:
        a.turn(0,0,[(h+1,4,5),(h+2,4,2),(h+5,3,27)],12)
        a.block(0,-3,6,7,h+5,h+9,27)
        a.block(0,1,4,3,h+6,h+9,0,1)
        for side in (-1,1):
            a.beam(2*side,0,h+5,.8*side,16,h+30,.54,tint)
            a.beam(2*side,-4,h+9,side,-4,h+20,.59,5)
            a.beam(side,-4,h+20,.8*side,16,h+30,.092,11)
        for j in range(7):
            t=j/7
            a.block(0,t*16,4.7-2.37*t,.7,h+5+t*25,h+5.68+t*25,27)
        a.block(0,16,2.4,1.2,h+29.4,h+30.6,5)
        a.block(0,16,.12,.12,h+5,h+30,11)
        a.block(0,16,1.2,1,h+4,h+5,27)
    else:
        a.block(0,-6.8,8.5,6.7,h+1,h+5,0,0)
        for s in (-1,1):
            a.block(3.1*s,6,1.2,44,h+1,h+2.8,26)
            a.block(3.1*s,6,1.26,44,h+2.8,h+3.25,27)
            a.beam(s*4,-4,h+2,s*2.8,-2,h+22,.67,tint)
            a.beam(s*4,4,h+2,s*2.8,-2,h+22,.67,tint)
            for y in (-15,15,27):
                a.beam(s*3.1,y,h+3,s*2.8,-2,h+21.6,.092,11)
            for x in (-2.5,2.5):a.block(x,12+s*.75,.11,.11,h-9,h+1,11)
        for y in range(-15,29,4):a.block(0,y,6,.46,h+1.55,h+2,26)
        a.block(0,12,7.8,3,h+.21,h+1,27)
        a.block(0,12,6.5,2.7,h-9.6,h-9,27)

def palm(a,x,y,h,seed):
    a.turn(x,y,[(-.72,.22,13),(.51,.2,13),(h,.115,13)],6)
    for i in range(7 if a.lite else 12):
        t=seed+2.4*i
        c,s=math.cos(t),math.sin(t)
        def leaf(r,w,z):return a.pt(x+r*c-w*s,y+r*s+w*c,h+z)
        tip=-.61 if i<7 else .58
        for sign in (-1,1):
            f=[leaf(0,0,0),leaf(1,0,.84),leaf(2.25,0,tip),leaf(1.15,sign*.26,.52)]
            a.q(f,7,31+i%2);a.q(f[::-1],7,31+i%2)

def bench(a,x,y,lounge=False):
    a.block(x,y,1.91,.59,.4,.54,33)
    for sign in (-1,1):a.block(x+sign*.77,y,.13,.55,-.54,.41,5)
    if lounge:
        a.block(x+.68,y,.54,.61,.53,.78,1)
        a.block(x,y,1.91,.62,.54,.62,0)
    else:a.block(x,y-.25,1.91,.12,.54,.99,13)

def street(a,j):
    a.wall(j.c,j.u)
    k=j.seed;kind=j.kind
    if kind in ('gantry','dock'):crane(a,kind=='dock')
    elif kind=='boxes':
        for i in range(3):
            y=(i-1)*3.1
            for n in range(1+(k+i*7)%3):
                z=n*2.61
                tint=(25,26,28,29,30,23)[(k+i*5+n*3)%6]
                a.block(0,y,12.18,2.46,z if n else -.85,z+2.59,tint)
                if not a.lite:
                    for side in (-1,1):
                        for x in (-5.9,-3,-1,1,3,5.9):a.block(x,y+1.24*side,.08,.07,z+.07,z+2.51,tint)
                        for t in (-.85,.85):a.block(6.1*side,y+t,.08,.08,z+.16,z+2.44,5)
    elif kind=='light':
        a.turn(0,0,[(-1.2,1.4,1),(2,1.4,1),(2.6,1,25),(8,.77,0),(12,.66,25),(16,.54,0),
                    (16.3,1.39,1),(16.6,1.38,5),(16.7,.89,5),(18.4,.89,6),(19,.14,25)],12)
    elif kind=='palm':palm(a,0,0,5+k%4*.54,k)
    elif kind=='lamp':
        a.turn(0,0,[(-.5,.24,1),(.48,.24,26),(.7,.135,2),(4.6,.082,0),(4.8,.24,26),
                    (5.35,.31,0),(5.54,.09,26)],8)
    elif kind=='seat':
        bench(a,0,0)
        for side in (-1,1):
            a.turn(side*1.52,0,[(-.51,.34,1),(.68,.46,1),(.75,.48,26),(.98,.37,31),(1.22,.14,32)],8)
    elif kind=='shade':
        a.turn(0,0,[(-.6,.06,1),(2.6,.06,0)],6)
        def point(i,r,z):return a.pt(r*math.cos(i*math.pi/6),r*math.sin(i*math.pi/6),z)
        for i in range(12):
            q=[point(i,1.88,2),point(i+1,1.88,2),point(i+1,.055,2.62),point(i,.055,2.62)]
            a.q(q,7,1 if i%2 else 23+k%4);a.q(q[::-1],7,1 if i%2 else 23+k%4)
        for y in (-1,1):bench(a,0,y,True)
    elif kind=='boards':
        a.block(0,0,4.4,1,-.58,.21,13)
        for i in range(5):
            x=i*.79-1.58
            a.turn(x,0,[(.2,.28,1),(.46,.35,23+i),(1.6,.35,23+i),(1.88,.33,0),
                        (2.34,.3,23+i),(2.94,.06,23+i)],8,.3)
    elif kind=='cabana':
        for x in (-2.6,2.6):
            for y in (-1.85,1.85):a.block(x,y,.19,.19,-.78,2.8,1)
            a.block(x,0,.27,4.4,2.8,2.99,13)
        for i in range(12):a.block(0,-2.1+i*.38,6.1,.25,2.98,3.14,33)
        for side in (-1,1):bench(a,side*1.42,.7,True)
        a.block(0,-1.84,5,.10,1.94,2.8,23)

def mesh(b,jobs,origin,lite=False,solid=False):
    return du.mesh(b,jobs,origin,lite,solid,Kit,street)
