"""Turkmen road furniture. All lettering is baked into a single padded atlas."""
import sys
import numpy as np
import geroads,kzhighart,kzstreetart as kz,kgstreetart as kg,tjstreetart as tj,uzstreetart as uz
from geroadart import Job
MAT='bne_tm_street'
SIZE={k:uz.SIZE[k] for k in ('ad','board','tea','play','court','melon','fruit','kiosk','bakery','pylon','fuel','fascia','bazaar','glass','wing')}
SIZE.update(concrete=kz.SIZE['remote'],pharmacy=SIZE['kiosk'],dining=SIZE['tea'],carpet=uz.SIZE['textile'],
            flag=(2.6,.32,6.5),banner=(1.34,.25,5.85))
LIGHT={'fascia'}
MURALS=kg.MURALS
ADS=tuple(range(20,32))+tuple(range(48,60))
COLORS=uz.COLORS.copy()
for i,c in {1:'047549',2:'e5ae40',5:'12674d',11:'cbb16b',16:'155485',17:'007551',18:'9c2534'}.items():COLORS[i]=c
# Tiles 32..34 are the pump labels cut from cell 7. Second page starts at 35.
UV=np.concatenate((uz.UV[:35],kz.UV.copy()))
UV[35:,:,1]*=.5
# gehomes.Kit reserves 51 for plain tint. Give the car service billboard a free slot.
UV[60]=UV[51]
UV[61]=UV[47][[1,0,3,2]]
ADS=tuple(60 if i==51 else i for i in ADS)

def draw(a,j,solid):
    kind,c,u,g,w,rise,index,k=j
    a.wall(c,u)
    W=w/2
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    if kind in ('flag','banner'):
        flag=kind=='flag'
        p=.09-W if flag else 0.
        box(p-.066,p+.066,-.066,.066,-.32,6.25 if flag else 5.69,0)
        box(p-.16,p+.16,-.16,.16,-.32,.43,1)
        if solid:return
        if flag:
            box(p-.107,p+.107,-.107,.107,6.25,6.46,2)
            for side in (-1,1):
                # Reverse the cloth with the hoist remaining at the pole.
                left,right=(p+.069,W) if side==1 else (W,p+.069)
                a.panel(left,right,side*.012,4.44,6.07,47 if side==1 else 61)
        else:
            for z in (2.29,5.44):box(-W,W,-.09,.09,z,z+.1,2)
            for side in (-1,1):
                a.panel(-W*side,W*side,side*.092,2.385,5.445,43+k%4)
                box(-W,W,side*.09-.01,side*.09+.01,5.52,5.59,1)
        return
    if kind=='glass':
        # White piers, green folded fascia and an inset glazed windscreen.
        box(-W,W,-.74,.74,-.23,.065,14,0)
        box(-W,W,-.74,-.62,.065,2.48,0,4)
        for side in (-1,1):
            x=(W-.07)*side
            box(x-.068,x+.068,-.62,.59,.065,2.46,0,4)
            if not solid:
                for y in (-.57,.60):
                    box(x-.076,x+.076,y-.061,y+.061,.06,2.48,0)
                    box(x-.079,x+.079,y-.064,y+.064,.18,.36,1)
        box(-W,W,-.74,.74,2.45,2.61,0)
        if solid:return
        box(-W,W,-.74,.74,2.61,2.87,1)
        box(-W,W,.71,.757,2.46,2.51,2)
        half=min(.94,W*.65)
        box(-half,half,.748,.805,2.44,2.92,1)
        a.panel(-half,half,.818,2.452,2.91,16)
        for x in (-W*.52,W*.52):box(x-.048,x+.048,-.51,-.24,.06,.48,3)
        box(-W*.72,W*.72,-.53,-.12,.47,.56,8,6)
        box(-W*.72,W*.72,-.55,-.48,.62,.94,8,6)
        a.panel(-W+.15,W-.15,-.602,2.03,2.31,3)
        if W>1.28:
            box(-W+.16,-W+1.55,-.61,-.544,1.08,1.88,1)
            a.panel(-W+.19,-W+1.52,-.532,1.12,1.84,ADS[k%len(ADS)])
        return
    if kind=='concrete':
        kz.draw(a,j._replace(kind='remote'),solid)
        if not solid:
            a.panel(-W+.22,W-.22,-.59,1.01,2.19,1 if k%2 else 10)
            box(-W,W,.68,.745,2.31,2.37,5)
        return
    if kind in ('wing','fuel','pylon','fascia','kiosk','pharmacy'):
        if kind in ('kiosk','pharmacy'):j=j._replace(kind='kiosk',seed=k-k%3+int(kind=='pharmacy'))
        kg.draw(a,j,solid)
        if not solid and kind=='wing':
            for x in (-W+.29,W-.29):box(x-.042,x+.042,.55,.66,.1,2.39,2)
        return
    start=len(a.faces)
    remap={}
    if kind=='carpet':
        uz.draw(a,j._replace(kind='textile'),solid)
    elif kind=='dining':
        uz.draw(a,j._replace(kind='tea'),solid)
        remap={12:35}
    else:
        uz.draw(a,j,solid)
        if kind=='melon':remap={27:39}
    if remap:a.faces[start:]=[(q,remap.get(t,t),i) for q,t,i in a.faces[start:]]
    if not solid and kind=='bazaar':
        # Crown the trading hall with a shallow octagonal lantern.
        for i in range(8):
            def pt(n,r,z):
                angle=n*np.pi/4
                return a.pt(r*np.cos(angle),-r*np.sin(angle),z)
            for r,R,z,Z,col in ((1.17,.84,5.18,5.46,2),(.84,.36,5.46,5.70,1),(.36,.04,5.70,5.76,2)):
                a.q([pt(i,r,z),pt(i+1,r,z),pt(i+1,R,Z),pt(i,R,Z)],7,col)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)

def attach(bld,jobs,box):
    return geroads.attach(bld,jobs,box,kit=sys.modules[__name__])
