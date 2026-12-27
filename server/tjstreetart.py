"""Tajik frontages. Local positive Y faces the street."""
import math,sys
import numpy as np
import geroads,kgstreetart as kg,kzstreetart as kz,kzhighart
from geroadart import Job
MAT='bne_tj_street'
MURALS=kg.MURALS
COLORS=kg.COLORS+['397531','94b936','d49035','8a472b','6e3038','4c9293','8ac7ce','1b544d']
SIZE=dict(kg.SIZE,**{k:kz.SIZE[k] for k in ('court','play','glass')})
SIZE.update(bakery=SIZE['kiosk'],dried=SIZE['fruit'],melon=(5.2,1.62,3.3),
            fountain=(1.36,.61,2.28),channel=(6.,.33,.25))
LIGHT={'channel','fascia'}

def draw(a,j,solid):
    kind,c,u,g,w,rise,index,k=j
    a.wall(c,u)
    W=w/2
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    if kind in ('glass','court','play'):
        kz.draw(a,j,solid)
        if not solid and kind=='glass':
            # A weatherproof ad case and a patterned strip on the glazed rear wall.
            box(-W+.18,-.84,-.60,-.55,1.28,1.96,3)
            a.panel(-W+.16,-.86,-.54,1.31,1.93,20+k%12)
            a.panel(-.70,.70,-.595,2.05,2.28,3)
        return
    if kind=='channel':
        if solid:return
        box(-W,W,-.33,.33,-.19,.025,13)
        if k%6:box(-W,W,-.23,.23,.025,.058,27)
        for y in (-.28,.28):
            box(-W,W,y-.05,y+.05,.02,.161,14,0)
            if not a.lite:box(-W,W,y-.053,y+.053,.16,.18,0,0)
        return
    if kind=='fountain':
        box(-W,W,-.58,.59,-.29,.14,14,0)
        box(-.52,.52,-.51,-.24,.14,1.86,7,0)
        box(-.5,.5,-.24,.51,.14,.56,5)
        if solid:return
        box(-.58,.58,-.56,-.18,1.81,1.96,1)
        box(-.46,.46,-.51,-.20,1.96,2.065,2)
        a.panel(-.455,.455,-.223,.66,1.775,2 if k%2 else 3)
        box(-.48,.48,-.23,.52,.56,.61,27)
        box(-.55,.55,.47,.57,.54,.7,7,0)
        for x in (-.5,.5):box(x-.05,x+.05,-.24,.47,.54,.7,7,0)
        box(-.044,.044,-.239,.203,1.19,1.27,10)
        box(-.044,.044,.135,.203,1.09,1.2,10)
        if not a.lite:box(-.012,.012,.152,.18,.606,1.09,28)
        a.panel(-.44,.44,.575,.22,.51,3)
        return
    if kind in ('melon','dried','fruit'):
        # Striped cloth, slatted crates, trays of apricots, prunes and raisins.
        box(-W+.14,W-.14,.28,1.32,-.17,.78,8,6)
        if solid:return
        color={'melon':5,'dried':16,'fruit':1}[kind]
        for x in (-W+.12,W-.12):
            for y in (-1.16,1.18):box(x-.048,x+.048,y-.048,y+.048,-.25,2.505,8)
        for i in range(9):
            left=-W+i*w/9
            right=left+w/9
            col=color if i%2==0 else 7
            for y,Y,z,Z in [(-1.35,0.,2.41,2.97),(0.,1.40,2.97,2.41)]:
                pts=[a.pt(left,Y,Z),a.pt(right,Y,Z),a.pt(right,y,z),a.pt(left,y,z)]
                a.q(pts,7,col);a.q(pts[::-1],7,col)
            box(left,right,1.35,1.41,2.21 if i%2 else 2.15,2.42,col)
        label={'melon':27,'dried':19,'fruit':15}[kind]
        box(-1.1,1.1,1.33,1.43,1.94,2.49,color)
        a.panel(-1.08,1.08,1.441,1.95,2.47,label)
        n=5 if kind=='melon' else 4
        step=(w-.32)/n
        for r in range(n):
            x=-W+.16+step*(r+.5)
            box(x-step*.48,x+step*.48,.3,1.34,.78,.947,8,6)
            box(x-step*.46,x+step*.46,.34,1.31,.947,.998,22 if kind=='melon' else (24,25,26,12)[r] if kind=='dried' else (6,9,12,15)[r])
            if a.lite:continue
            if kind=='melon':
                for X,y,z in [(x-.19,.96,1.12),(x+.19,.93,1.12),(x,.61,1.19)]:
                    for i in range(8):
                        def pt(idx,R,Z):
                            angle=math.tau*idx/8
                            return a.pt(X+math.cos(angle)*R,y-math.sin(angle)*R*1.2,z+Z)
                        for R,Z,U,V in ((.09,-.14,.183,0),(.183,0,.078,.15)):
                            a.q([pt(i,R,Z),pt(i+1,R,Z),pt(i+1,U,V),pt(i,U,V)],7,22+i%2)
                    box(X-.067,X+.067,y-.068,y+.068,z+.13,z+.154,22)
            else:
                for h in range(3):
                    col=(24,25,26,12)[r] if kind=='dried' else (6,9,12,15)[r]
                    box(x-.31+h*.038,x+.31-h*.038,.46+h*.065,1.2-h*.065,.995+h*.046,1.045+h*.046,col)
        return
    if kind=='bakery':
        j=j._replace(kind='kiosk',seed=k-k%3+2)
    elif kind=='kiosk':
        j=j._replace(seed=k-k%3+(1 if k%9==1 else 0))
    kg.draw(a,j,solid)
    if solid:return
    if kind=='tea':
        for side in (-1,1):
            x=side*2.82
            a.panel(x-1.21,x+1.21,3.407,2.56,2.725,3)
            for X in (side*1.46,side*(W-.19)):
                for h in (1.10,1.82):box(X-.112,X+.112,3.132,3.399,h,h+.058,2)
    if kind=='bakery':
        for x in (-1.46,-.99,.99,1.46):
            box(x-.168,x+.168,1.56,1.7,.933,1.13,24)
            box(x-.09,x+.09,1.7,1.715,.978,1.095,2)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,kg.UV)

def attach(bld,jobs,box):
    return geroads.attach(bld,jobs,box,kit=sys.modules[__name__])
