"""Roadside near, distance and collision meshes. Positive local y faces the road."""
import math
import numpy as np
from mdcityart import Kit,MAT

# Full length, half depth and height
SIZE=dict(steel=(6.,.24,.84),block=(6.,.34,.85),ditch=(6.,.82,.24),
          culvert=(4.8,.85,.43),post=(.18,.10,1.06),paint=(.50,.25,1.26),
          stop=(4.6,1.16,3.),cafe=(7.6,2.8,4.1),fuel=(9.,3.3,5.2),
          stall=(3.5,1.32,2.7),memorial=(1.84,.86,2.4))
LIGHT={'post','paint','ditch','culvert'}

def draw(a,j,solid):
    name=j.kind;k=j.seed
    w=j.width;r=w/2
    if solid:
        if name in LIGHT:return
        if name=='fuel':
            for s in (-1,1):a.block(2.55*s,0,1.5,1.12,-.25,4.1)
            a.block(0,0,w,6.6,4.1,4.72)
        elif name=='stop':
            a.block(0,-.94,w,.2,-.22,2.6)
            for s in (-1,1):a.block((r-.1)*s,-.13,.18,1.61,-.2,2.6)
            a.block(0,0,w,2.25,2.55,2.91)
        else:
            depth,h=SIZE[name][1:]
            a.block(0,0,w,2*depth,-.32,h if name!='stall' else 1.12)
        return
    if name=='paint':
        a.turn(0,0,[(-.14,.221,1),(1.08+k%5*.035,.181,1)],8)
    elif name=='post':
        a.block(0,0,.155,.13,-.21,.65,0)
        a.block(0,0,.155,.13,.65,.93,11)
        a.block(0,0,.155,.13,.93,1.045,0)
        for s in (-1,1):a.block(0,.07*s,.083,.016,.72,.86,16 if s>0 else 1)
    elif name=='steel':
        for x in (-r*.5,r*.5):a.block(x,-.09,.15,.16,-.43,.76,5)
        if a.lite:a.block(0,0,w,.11,.42,.8,14)
        else:
            # Double wave pressed steel with folded returns.
            section=[(-.05,.41),(.093,.47),(.093,.53),(.0,.60),(.093,.67),(.093,.73),(-.05,.79)]
            for (y,z),(Y,Z) in zip(section,section[1:]):
                pts=[a.pt(-r,y,z),a.pt(r,y,z),a.pt(r,Y,Z),a.pt(-r,Y,Z)]
                a.q(pts,7,14 if Z>z and Y<=y else 5)
                a.q(pts[::-1],7,5)
            for x in (-r*.5,r*.5):a.block(x,.04,.042,.06,.58,.62,11)
    elif name=='block':
        for i in range(2):
            x=(i-.5)*r; col=(14,5,14,9)[(k+i)%4]
            a.block(x,0,r-.028,.66,-.37,.29,5)
            a.block(x,0,r-.044,.38,.29,.78,col)
            a.block(x,0,r-.044,.49,.29,.37,col)
            if not a.lite:
                for m in range(4):
                    dx=x+((k+31*m)%11-5)*.19
                    a.panel(dx-.07,dx+.08,.195,.375,.415+.026*((k+m)%5),7,5)
            if not a.lite:
                for pos in (-.36,.36):
                    a.panel(x+pos*r-.07,x+pos*r+.07,.197,.53,.68,7,1)
    elif name=='ditch':
        # Shallow banks with a recessed dark bed, keeping the underlying terrain intact.
        for s in (-1,1):
            a.block(0,.77*s,w,.1,-.24,.155,9,28)
            a.q([a.pt(-r,.72*s,.155),a.pt(r,.72*s,.155),a.pt(r,.21*s,.038),a.pt(-r,.21*s,.038)][::s],28,5)
        a.block(0,0,w,.425,-.19,.039,15)
    elif name=='culvert':
        # Headwalls and recessed pipe mouths flank the driveway, never across the wheel paths.
        for s in (-1,1):
            a.block(s*(r-.09),0,.18,1.68,-.28,.45,14,28)
            a.block(s*(r-.09),0,.22,1.7,.45,.52,1)
            for n in range(5):
                b,B=n*math.pi/5,(n+1)*math.pi/5
                y,Y=.36*math.cos(b),.36*math.cos(B)
                a.q([a.pt(s*(r+.004),y,-.04),a.pt(s*(r+.004),Y,-.04),
                     a.pt(s*(r+.004),Y,.04+.36*math.sin(B)),a.pt(s*(r+.004),y,.04+.36*math.sin(b))][::s],7,11)
    elif name=='stop':
        c=(3,10,7,15)[k%4]
        a.block(0,0,w,2.27,-.29,.12,14,28)
        a.block(0,-.94,w,.18,.12,2.55,1)
        for s in (-1,1):
            a.block(s*(r-.1),-.13,.2,1.61,.12,2.55,c)
            a.block(s*(r-.1),-.13,.22,1.67,.35,.52,1)
        for i in range(7):
            x=(i-3)*w/8
            a.panel(x-w/17,x+w/17,-.84,.74,2.42,7,c if i%2 else 8)
            if not a.lite:
                for z in (1.18,1.93):
                    a.q([a.pt(x+dx,-.82,z+dz) for dx,dz in ((0,-.31),(w/18,0),(0,.31),(-w/18,0))],7,6 if i%2 else 1)
        a.block(0,0,w,2.31,2.55,2.79,1)
        a.block(0,0,w,2.31,2.79,2.96,c)
        a.block(0,-.46,w*.7,.48,.5,.59,13)
        for s in (-1,1):a.block(s*w*.28,-.46,.12,.37,.12,.50,5)
    elif name=='memorial':
        a.block(0,0,1.8,1.56,-.27,.16,14,28)
        a.block(0,0,1.27,1.04,.16,.42,5)
        a.block(0,-.23,.92,.4,.42,2.08,11)
        a.panel(-.33,.33,-.021,.81,1.7,7,14)
        for z in (1.16,1.29,1.42):a.panel(-.22,.22,-.012,z,z+.034,7,5)
        for x in (-.38,-.21,.1,.25,.4):a.block(x,.32,.14,.16,.42,.53+abs(x)*.38,16 if x<.2 else 6)
    elif name=='cafe':
        a.block(0,-.55,w,4.43,-.34,3.05,1,28)
        a.block(0,-.55,w+.03,4.46,-.26,.46,13,29)
        a.panel(-.62,.62,1.7,.015,2.35,10)
        for s in (-1,1):
            x=2.13*s
            a.panel(x-1.06,x+1.06,1.7,.75,2.17,4)
            a.block(3.48*s,2.53,.14,.14,-.22,2.66,13)
            a.block(x,2.15,2.1,.48,.32,.52,13)
        a.block(0,2.14,w,1.27,2.5,2.66,16)
        a.block(0,0,w,5.6,3.05,3.21,13)
        for s in (-1,1):
            a.q([a.pt(-r,2.8*s,3.21),a.pt(r,2.8*s,3.21),a.pt(r-.8,0,4.08),a.pt(-r+.8,0,4.08)][::s],11,16 if k%2 else 3)
            a.q([a.pt(r*s,2.8,3.21),a.pt(r*s,-2.8,3.21),a.pt((r-.8)*s,-.01,4.08),a.pt((r-.8)*s,.01,4.08)][::s],11,13)
        a.block(0,2.86,4.6,.19,2.67,3.48,1)
        a.panel(-2.26,2.26,2.97,2.70,3.45,19)
    elif name=='fuel':
        c=(16,3,10)[k%3]
        for x in (-2.55,2.55):
            a.block(x,0,1.5,1.1,-.24,.21,14)
            a.block(x,-.23,.43,.44,.21,4.1,1)
            a.block(x,.14,1.,.46,.21,1.76,c)
            a.panel(x-.42,x+.42,.38,.96,1.55,7,11)
            for s in (-1,1):a.block(x+.59*s,.12,.077,.17,.41,1.5,11)
        a.block(0,0,w,6.6,4.1,4.25,1)
        a.block(0,0,w,6.6,4.25,4.62,c)
        a.block(0,0,w,6.6,4.62,4.72,6)
    elif name=='stall':
        c=(16,3,10)[k%3]
        a.block(0,.38,w-.34,.96,-.24,.91,13,11)
        for s in (-1,1):a.block(1.51*s,0,.09,.09,-.23,2.35,13)
        for i in range(7):
            x=(i-3)*.5
            a.block(x,0,.499,2.54,2.33,2.46,c if i%2 else 1)
            a.block(x,1.23,.499,.08,2.1,2.33,c if i%2 else 1)
        for i in range(4):
            x=(i-1.5)*.75
            a.block(x,.35,.72,.87,.91,1.07,2)
            col=(6,16,8,7)[(k+i)%4]
            if a.lite:a.block(x,.34,.65,.61,1.07,1.21,col)
            else:
                for d in (-.215,0,.215):
                    for y in (.14,.37,.60):
                        a.turn(x+d,y,[(1.07,.086,col),(1.16,.111,col),(1.23,.045,col)],6)
                a.block(x,.796,.71,.04,.96,1.035,13)

def mesh(b,jobs,origin,lite=False,solid=False):
    a=Kit(lite)
    for j in jobs:
        a.wall(j.c-origin,j.u)
        start=len(a.faces)
        draw(a,j,solid)
        for i in range(start,len(a.faces)):
            p,t,c=a.faces[i]
            p=np.asarray(p,dtype=float)
            p[:,2]+=j.z+j.rise*((p[:,:2]-(j.c-origin))@j.u)/j.width
            a.faces[i]=(p,t,c)
    if not a.faces:return
    m=b.Mesh()
    a.flush(m,b.MATERIALS,(b.MATERIALS.index(b.PANEL),(128,128,128,255)) if solid else None)
    p,u,t,mi,c=m.arrays()
    return p,u,t,mi,b.MATERIALS,c
