"""Karakum low-poly pieces. Local positive Y faces traffic."""
import math
import numpy as np
import dushart,gehomes
MAT='bne_tm_desert'
FIRE='bne_tm_ember'
COLORS='ffffff e9d5ac c49861 965d36 65452e 493530 231e1e b8b1a1 314d4c 686f39 919652 908674 9b4530 155844 d59737 b69a72 8c795f 514139 373335 9f8c75 edc37d'.split()
SIZE=dict(marker=(.2,.17,1.14),wind=(8.93,.28,1.4),stock=(8.95,.2,1.19),barrier=(4.94,.53,.84),
          warning=(1,.2,3.3),camel=(3,1,2.5),cafe=(9,5,4),stop=(4.5,2.4,3),fuel=(12,8,6),
          depot=(14,8,6),truck=(18,10,4),pipe=(15,1.2,2.4),ledge=(15,3,5),track=(8,3,.05),
          yurt=(5.8,5.8,3.2),home=(9,7,3.5),saxaul=(2,2,3),scrub=(1.2,1.2,.68),
          coal=(1,1,.5),vent=(1,1,.7),rim=(3,2,1.3))
LIGHT={'crust','track','scrub','saxaul','camel','rim','coal','vent','ledge'}
class Kit(dushart.Kit):
    def q(self,p,t,c=0):self.faces.append((p,7 if t==51 else t,c))
    def stem(self,x,y,z,X,Y,Z,r,R,c):
        def ring(x,y,z,r):return [self.pt(x+i*r,y+j*r,z) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]
        p,q=ring(x,y,z,r),ring(X,Y,Z,R)
        for i in range(4):self.q([p[i-1],p[i],q[i],q[i-1]],7,c)
        self.q(q,7,c)
    def lump(self,x,y,z,w,d,h,c):
        self.turn(x,y,[(z,w*.26,c),(z+h*.29,w*.5,c),(z+h*.69,w*.46,c),(z+h,w*.22,c)],8,d/w)

def draw(a,j):
    a.wall(j.c,j.u)
    k,i,w=j.kind,j.seed,j.width
    b=a.block
    if k=='crust':
        grid=j.height
        stride=2 if a.lite else 1
        for row,(P,Q) in enumerate(zip(grid,grid[1:])):
            for n in range(0,len(P),stride):
                # Irregular bands of charred material around a dark basin.
                band=row+1.6*math.sin(n*math.tau/12)+1.4*math.cos(n*math.tau/32)
                shade=6 if band<10 else 18 if band<19 else 17
                a.q([P[n-stride],Q[n-stride],Q[n],P[n]],9,shade)
    elif k in ('rim','ledge','coal','vent'):
        h=(2.6 if k=='ledge' else .77 if k=='rim' else .23)*(.82+.33*math.cos(i))
        c=(15+i%2 if k=='ledge' else 17+i%3 if k=='rim' else 6)
        a.turn(0,0,[(-h*1.94,w*.5,c),(.08,w*.58,c),(h*.66,.46*w,c),(h,.28*w,c)],8,min(.79,3/w))
        if k in ('vent','coal') and (k=='vent' or i%3==0):
            a.lump(.02,0,h*.83,w*.6,w*.29,.27 if k=='vent' else .13,len(COLORS))
    elif k in ('saxaul','scrub'):
        tree=k=='saxaul'
        if tree:a.stem(0,0,-.44,.12,0,.92,.125,.056,5)
        for n in range(4 if a.lite else 7):
            t=n*2.4+i
            x,y=math.sin(t)*1.07,math.cos(t)*1.07
            h=1.48+.77*math.sin(n*3+i) if tree else .04+.18*math.sin(n+i)
            if tree:a.stem(.09,0,.63,x*.81,y*.81,h+.03,.061,.019,4)
            if tree and not a.lite:
                for s in (-1,1):a.stem(.81*x,.81*y,h,x+.23*s,y+.22*s,h+.45,.027,.014,4)
            if not tree:x*=.48;y*=.48
            a.lump(x,y,h-.11,.76 if tree else .5,.49,.49 if tree else .52,9+(i+n)%2)
    elif k=='camel':
        c=2+i%2
        a.lump(0,0,.95,1.91,.72,.79,c)
        for s in (-1,1):
            a.lump(s*.35,0,1.54,.7,.52,.55 if i%2 else .44,c)
            for y in (-.19,.19):
                x=.63*s
                a.stem(x+y,y,-.11,x-.13*s,y,.58,.056,.077,4)
                a.stem(x-.13*s,y,.55,x,y,1.35,.073,.128,c)
        a.stem(.78,0,1.13,1.06,0,1.68,.15,.13,c)
        a.stem(1.05,0,1.6,1.03,0,2.24,.137,.102,c)
        a.lump(1.16,0,2.11,.55,.26,.27,c)
        a.lump(1.38,0,2.12,.21,.24,.15,4)
        for s in (-1,1):
            a.stem(.97,s*.074,2.29,.91,s*.091,2.46,.047,.014,4)
            if not a.lite:b(1.13,s*.126,.053,.02,2.24,2.3,6)
        a.stem(-.98,0,.64,-.83,0,1.49,.021,.044,4)
        if i%2:b(0,0,.99,.73,1.23,1.6,0,6)
    elif k=='yurt':
        for z,Z,r,R,t,c in [(-.65,.22,2.86,2.86,7,4),(.22,.42,2.86,2.86,6,0),(.42,1.71,2.86,2.86,7,1),
                             (1.71,1.96,2.86,2.89,6,0),(1.96,2.97,2.89,.65,7,1),(2.97,3.13,.65,.65,7,4)]:
            n=12 if a.lite else 20
            for q in range(n):
                def p(u,r,z):return a.pt(r*math.cos(math.tau*u/n),-r*math.sin(math.tau*u/n),z)
                a.q([p(q,r,z),p(q+1,r,z),p(q+1,R,Z),p(q,R,Z)],t,c if Z!=2.97 or q%3 else 0)
        b(0,2.72,1.05,.46,-.23,1.91,4,10)
        a.turn(0,0,[(3.12,.68,4),(3.2,.22,4)],12)
    elif k in ('wind','stock'):
        z=.92 if k=='stock' else 1.27-(i%4)*.11
        for x in np.linspace(-w*.48,w*.48,5):b(x,0,.098,.15,-.54,z+.09,4)
        for p in np.linspace(.15,z,3 if k=='stock' else 7):b(0,.09,w,.044,p,p+(.023 if k=='stock' else .092),16 if k=='wind' else 5)
    elif k=='pipe':
        for x in (-w*.35,w*.35):
            b(x,0,.25,.43,-.94,1.08,7);b(x,0,.35,1.14,.95,1.16,5)
        for n in range(10):
            def p(x,j):
                t=j*math.tau/10
                return a.pt(x,.48*math.cos(t),1.57+.48*math.sin(t))
            a.q([p(-w/2,n),p(w/2,n),p(w/2,n+1),p(-w/2,n+1)],8,7 if n>4 else 16)
    elif k=='track':
        for y in (-.86,.86):b(0,y,w,.54,-.08,.033,15,8)
    elif k=='marker':
        h=1.06-.09*(i%4)
        b(0,0,.17,.15,-.45,h,0);b(0,0,.177,.16,h-.32,h-.09,6)
        b(0,0,.179,.17,h-.26,h-.155,12)
    elif k=='barrier':
        b(0,0,w,.57,-.45,.24,11,9);b(0,0,w,.36,.24,.81,7,9)
        for x in (-w/3,0,w/3):a.panel(x-w*.12,x+w*.12,.19,.26,.79,8,1 if x else 18)
    elif k=='warning':
        b(0,0,.09,.09,-.54,2.86,7)
        b(0,0,1,.065,2.23,3.23,0,5)
    elif k=='stop':
        b(0,0,4.5,2.39,-.46,.14,11)
        b(0,-1,4.5,.22,.14,2.7,7,6)
        for x in (-2.1,2.1):b(x,-.16,.23,1.82,.14,2.72,7,8)
        b(0,-.65,3.76,.56,.15,.58,7)
        b(0,0,4.56,2.4,2.64,2.94,1)
        a.panel(-1,1,1.21,2.64,2.94,3)
    elif k=='fuel':
        b(0,-3,10,2,-.55,3.17,7,11)
        for x in (-3.3,3.3):
            b(x,.4,.51,.52,-.55,4.77,0)
            b(x,.4,2.9,1.28,-.56,.27,11)
            for s in (-1,1):
                b(x+s,.4,.56,.63,.27,1.94,13)
                b(x+s,.4,.61,.67,1.27,1.89,0)
                b(x+s,.74,.48,.07,1.45,1.78,8)
        b(0,.61,12,6.63,4.5,5.17,13)
        b(0,.61,12.03,6.66,4.39,4.51,1)
        a.panel(-2.2,2.2,3.94,4.51,5.16,0)
    elif k=='truck':
        b(0,0,w,10,-.64,.083,16,9)
        for x in (-6,0,6):
            b(x,0,.13,8,.083,.097,1)
        for x in (-3,3):
            b(x,-.77,2.42,6,.74,3.82,7 if x>0 else 1)
            b(x,3.12,2.41,1.75,.58,2.72,12 if x>0 else 8)
            a.panel(x-1.12,x+1.12,4,1.61,2.52,11)
            b(x,4.02,2.44,.18,.61,.83,18)
            b(x,4.,1.26,.065,.85,1.51,18,10)
            for s in (-1,1):b(x+.89*s,4.04,.41,.12,.94,1.19,1)
            for y in (-3,-2,2.97):b(x,y,2.47,.77,.08,.86,6)
    elif k in ('home','cafe','depot'):
        d=SIZE[k][1];z=4.7 if k=='depot' else 3.03
        b(0,-.45,w-.22,d-.95,-.76,z,2 if k=='home' else 1,8)
        b(0,-.3,w,d-.59,z,z+.24,16 if k=='home' else 13)
        y=d/2-.91
        for x in (-.28*w,.28*w):a.panel(x-1,x+1,y,.8,2.22,11)
        b(0,y,3.8 if k=='depot' else 1.18,.12,-.24,z-.58,4,10)
        if k!='home':a.panel(-.31*w,.31*w,y+.09,z-.62,z+.02,2 if k=='depot' else 1)
        if k=='home':
            for x in (-4,4):b(x,d/2-.1,.16,.16,-.61,2.53,4)
            b(0,d/2-.62,w,1.24,2.5,2.64,4)

def mesh(b,jobs,origin,lite=False,solid=False,render=draw,skip=LIGHT):
    a=Kit(lite or solid)
    for j in jobs:
        if solid and j.kind in skip:continue
        start=len(a.faces)
        render(a,j)
        p,t,c=zip(*a.faces[start:])
        xyz=np.asarray(p,float)
        xyz[:,:,2]+=j.z+((xyz[:,:,:2]-j.c)@j.u)*(j.rise/j.width)
        xyz[:,:,:2]-=origin
        a.faces[start:]=zip(xyz,t,c)
    if not a.faces:return
    m=b.Mesh()
    p,t,c=zip(*a.faces)
    palette=[(b.MATERIALS.index(MAT),tuple(bytes.fromhex(v))+(255,)) for v in COLORS]
    palette.append((b.MATERIALS.index(FIRE),(255,255,255,255)))
    m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.array(c,np.int64),palette)
    p,u,t,i,c=m.arrays()
    return p,u,t,i,b.MATERIALS,c
