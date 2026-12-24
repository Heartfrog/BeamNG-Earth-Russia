"""Street-level modules. +Y points out of the storefront towards the road."""
import math
import numpy as np
import gehomes
from geroadart import Job

MAT='bne_kz_street'
COLORS='ffffff 136291 eeba44 213640 a8c3c8 247f73 ba392e f7e6bf 825535 7b923b 8c9697 45b3c1 d58129 423631 d3cdc0 32653a'.split()
UV=np.array([[((i%4*512+8+496*x)/2048,1-(i//4*256+248-240*y)/2048)
              for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(32)])
# Width, half depth, top clearance in metres.
SIZE={'glass':(3.9,.74,2.95),'mosaic':(3.9,.74,3.),'remote':(3.8,.74,3.),
      'ad':(5.4,.24,6.),'board':(1.8,.16,2.8),'fruit':(3.8,1.45,3.),
      'kiosk':(3.6,1.74,3.5),'store':(6.,2.7,3.8),'tea':(8.6,3.45,5.),
      'grill':(7.2,3.18,4.35),'market':(13.,4.6,5.4),'play':(8.,3.,3.7),'court':(8.,3.,3.2)}
def draw(a,j,solid):
    kind,c,u,g,w,rise,index,k=j
    a.wall(c,u)
    W=w/2;D=SIZE[kind][1]
    color=(1,5,6,11)[k%4]
    def box(x,X,y,Y,z,Z,col=0,t=7):a.box(x,X,y,Y,z,Z,t,col,True)
    def post(x,y,h,col=3,r=.045):box(x-r,x+r,y-r,y+r,-.19,h,col)
    def bench(x,y,z,width):
        for side in (-1,1):post(x+side*width*.38,y,z,3,.068)
        box(x-width/2,x+width/2,y-.21,y+.21,z,z+.075,8,6)
        box(x-width/2,x+width/2,y-.23,y-.18,z+.08,z+.47,8,6)
    def shade(x,X,y,Y,z,Z,col,t=7):
        # Open canopy with a finished soffit and fascia.
        pts=[a.pt(x,Y,Z),a.pt(X,Y,Z),a.pt(X,y,z),a.pt(x,y,z)]
        a.q(pts,t,col)
        down=np.array(pts)-[0.,0.,.09]
        a.q(down[::-1],7,7)
        for i in range(4):a.q([down[i-1],down[i],pts[i],pts[i-1]],7,col)
    def counter(x,y,size,seed):
        box(x-size,x+size,y-.42,y+.42,-.13,.77,8,6)
        for i in range(4):
            X=x-size+i*size*.5
            col=(6,9,12,15)[(i+seed)%4]
            box(X+.015,X+size*.5-.015,y-.39,y+.39,.78,1.,col)
            if not a.lite:
                for r in range(3):
                    v=X+size*.25+(r-1)*size*.124
                    cy=y-.18+.14*r
                    for side in range(5):
                        def pt(n,R,h):
                            t=n*math.tau/5
                            return a.pt(v+R*math.cos(t),cy-R*math.sin(t),h)
                        a.q([pt(side,.13,1.),pt(side+1,.13,1.),pt(side+1,.052,1.15),pt(side,.052,1.15)],7,col)
                box(X+.01,X+size*.5-.01,y+.39,y+.415,.78,.946,8,6)
    if kind in ('glass','remote','mosaic'):
        modern=kind=='glass'
        if solid:
            box(-W,W,-D,-D+.17,-.18,2.5)
            for x in (-W+.1,W-.1):box(x-.1,x+.1,-D+.17,D-.19,-.18,2.5)
            return
        box(-W,W,-D,D,-.23,.06,14,0)
        wall=4 if modern else 0 if kind=='remote' else 1+k%2
        box(-W+.05,W-.05,-D,-D+.13,.06,2.43,0,wall)
        for side in (-1,1):
            x=side*(W-.092)
            box(x-.084,x+.084,-D+.13,D-.12,.06,2.44,3 if modern else 14,0)
            for s in (-1,1):
                y=(D-.13)*s
                pts=[a.pt(x+s*.09,y,.19),a.pt(x+s*.09,-y,.19),
                     a.pt(x+s*.09,-y,2.36),a.pt(x+s*.09,y,2.36)]
                a.q(pts,4 if modern else wall)
            if modern:post(x,D-.13,2.46,3,.055)
        if modern:
            for x in (-W*.45,W*.45):post(x,-D+.16,2.44)
            box(-W,W,-D,D,2.43,2.56,3)
            box(-W,W,D-.05,D,2.56,2.65,11)
        else:
            shade(-W,W,-D,D,2.54,2.76 if kind=='mosaic' else 2.58,1 if kind=='mosaic' else 14,0)
            box(-W,W,-D,D,2.4,2.49,14,0)
            if kind=='mosaic':
                for s in (-1,1):
                    x=s*W
                    a.q([a.pt(x,s*D,2.49),a.pt(x,-s*D,2.49),a.pt(x,-s*D,2.65-s*.11),a.pt(x,s*D,2.65+s*.11)],0)
                box(-W,W,D-.12,D,2.49,2.675,1)
            if kind=='mosaic':a.panel(-W,W,D+.012,2.4,2.67,3)
        bench(-W*.17,-.29,.46,W*1.18)
        if modern:
            box(W*.54,W*.86,-D+.14,-D+.18,1.01,2.08,3)
            for n in range(8):
                a.panel(W*.56,W*.83,-D+.19,1.08+n*.115,1.14+n*.115,7,7 if n else 2)
        x=0 if kind=='remote' else -.39*W
        box(x-.76,x+.76,D-.07,D+.036,2.36,2.77,1)
        a.panel(x-.745,x+.745,D+.051,2.37,2.76,16)
    elif kind in ('ad','board'):
        z,Z=(3.02,5.71) if kind=='ad' else (1.47,2.48)
        post(0,0,z,3,.149 if kind=='ad' else .065)
        if solid:return
        tile=int(index) if index else 20+k%12
        box(-W,W,-.11,.11,z,Z,3)
        for s in (-1,1):a.panel(-s*(W-.046),s*(W-.046),s*.127,z+.05,Z-.05,tile)
        if kind=='ad':
            box(-1.32,1.32,-.12,.12,z-.18,z,10)
            for x in (-1.88,0,1.88):box(x-.21,x+.21,-.21,.21,Z,Z+.1,10)
    elif kind in ('play','court'):
        box(-W,W,-D,D,-.29,.045,12 if kind=='play' else 14,0)
        if solid:
            if kind=='play':box(-2.93,-1.35,-1.85,-.28,0,1.32)
            return
        bench(2.4,-2.22,.45,2.12)
        if kind=='court':
            for x in (-2.8,.43):bench(x,-2.22,.45,2.1)
            for x in (-1.35,1.35):
                post(x,.71,.81,3,.14)
                box(x-.88,x+.88,.12,1.3,.81,.93,8,6)
                for y in (-.25,1.7):box(x-.9,x+.9,y-.16,y+.16,.045,.49,5)
            for x in (-3.84,3.84):
                for y in (-2.85,2.85):post(x,y,2.64,1,.074)
            for y in (-2.85,2.85):box(-W,W,y-.08,y+.08,2.62,2.76,1,3)
            for x in np.linspace(-3.84,3.84,9 if not a.lite else 5):box(x-.08,x+.08,-3,3,2.76,2.88,8)
        else:
            for x in (-2.87,-1.43):
                for y in (-1.8,-.34):post(x,y,2.69,1,.061)
            box(-2.96,-1.34,-1.88,-.26,1.21,1.34,2)
            box(-2.88,-1.42,-1.84,-1.76,1.35,2.16,1,3)
            for y,z,Y,Z in [(-2.,2.72,-1.08,3.36),(-1.08,3.36,-.16,2.72)]:
                shade(-3.06,-1.24,y,Y,z,Z,6)
            shade(-2.56,-1.74,-.26,2.13,1.34,.25,2)
            for x in (-2.62,-1.68):shade(x-.069,x+.069,-.26,2.13,1.45,.36,6)
            for x in (.19,3.47):post(x,.84,2.49,5,.075)
            box(.07,3.58,.76,.92,2.49,2.61,2)
            for x in (1.,2.63):
                for dx in (-.3,.3):box(x+dx-.018,x+dx+.018,.82,.86,.59,2.49,3)
                box(x-.38,x+.38,.6,1.08,.52,.62,6)
    elif kind in ('fruit','market'):
        big=kind=='market'
        n=3 if big else 1
        h=3.49 if big else 2.29
        for i in range(n):
            x=-W+w*(i+.5)/n
            L=w/(2*n)
            if solid:
                box(x-L+.25,x+L-.25,D-1.24,D-.4,-.13,1.)
                continue
            for side in (-1,1):
                for y in (-D+.13,D-.13):post(x+side*(L-.14),y,h,5 if big else 8,.068)
            for y,z,Y,Z in [(-D,h,0,h+L*.42),(0,h+L*.42,D,h)]:
                shade(x-L,x+L,y,Y,z,Z,5 if big else color,6)
            box(x-L,x+L,D-.19,D,h-.45,h,1 if big else color)
            for side in (-1,1):
                a.panel(x-side*(L-.09),x+side*(L-.09),side*(D+.014),h-.46,h,
                        (15,14,19)[i] if big else (15 if k%2 else 19))
            counter(x,D-.82,L-.25,k+i)
            if big:
                counter(x,-D+.82,L-.25,k+i+2)
                box(x-L+.2,x+L-.2,-D+.16,-D+.24,1.1,2.31,0,5)
            else:
                for nstripe in range(7):
                    X=x-L+nstripe*2*L/7
                    shade(X,X+2*L/7,D-.82,D,h+.41,h+.05,color if nstripe%2 else 7)
    else:
        porch=kind in ('tea','grill')
        y=D-(1.63 if porch else .48)
        h=3.12 if porch else 2.91
        if solid:
            box(-W+.12,W-.12,-D+.14,y,-.2,h)
            return
        sign={'tea':12,'grill':13,'store':18 if k%2 else 8,'kiosk':(8,9,17)[k%3]}[kind]
        box(-W+.12,W-.12,-D+.14,y,-.25,h,7 if porch else 14,0)
        box(-W+.1,W-.1,-D+.12,y+.02,-.18,.3,8 if porch else 3)
        for s in (-1,1):
            l,r=sorted((s*.61,s*(W-.28)))
            a.panel(l,r,y+.037,.55,2.14,4 if porch else 5)
            for X in np.linspace(.61,W-.28,4 if porch else 2):
                box(s*X-.04,s*X+.04,y+.04,y+.11,.52,2.19,8 if porch else 3)
        box(-.56,.56,y,y+.079,.02,2.22,3)
        a.panel(-.48,.48,y+.09,.2,2.14,4)
        box(-.44,-.39,y+.09,y+.16,.84,1.22,2)
        if porch:
            box(-W+.12,W-.12,-D+.14,D-.14,h,h+.155,8)
            roof=5 if kind=='tea' else 6
            for Y,z,B,Z in [(-D,h+.17,0,h+1.13),(0,h+1.13,D,h+.17)]:
                shade(-W,W,Y,B,z,Z,roof,6)
            for s in (-1,1):
                x=W*s
                a.q([a.pt(x,D*s,h+.17),a.pt(x,-D*s,h+.17),a.pt(x,-.04*s,h+1.11),a.pt(x,.04*s,h+1.11)],6,8)
                for X in (W-.19,1.46):post(s*X,D-.18,h+.14,8,.098)
                bench(s*(W+1.46)/2,D-1.17,.5,W-2.02)
                box(s*(W+1.46)/2-.48,s*(W+1.46)/2+.48,D-.71,D-.21,-.13,.84,8,6)
            box(-W,W,D-.27,D,h-.37,h+.16,8)
            a.panel(-W,W,D+.01,h-.36,h+.16,3)
        else:
            box(-W,W,-D,D,h-.63,h+.17,color)
            box(-W,W,-D,D,h+.17,h+.25,3)
        l=min(W-.08,1.89)
        box(-l,l,D-.1,D+.042,h-.69,h+.12,3)
        a.panel(-l,l,D+.057,h-.67,h+.11,sign)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)

def attach(bld,jobs,box):
    import kzhighart
    return kzhighart.attach(bld,jobs,box,mesh,SIZE)
