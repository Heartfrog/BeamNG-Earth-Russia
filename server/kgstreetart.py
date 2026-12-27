"""Kyrgyz shelter, retail and forecourt modules. Local +Y faces the street."""
import numpy as np
import geroads,kzhighart,kzstreetart as shared
from geroadart import Job
MAT='bne_kg_street'
SIZE={k:shared.SIZE[k] for k in ('kiosk','fruit','tea','ad','board')}
SIZE.update(mosaic=(3.9,.74,3.08),wing=(3.9,.74,3.16),fuel=(10.8,3.7,6.4),
            pylon=(1.38,.21,4.9),fascia=(14.,8.61,1.1))
LIGHT={'fascia'}
COLORS=shared.COLORS+['cc382f','18619a','08725c','e7c581','632c24','a8bc68']
MURALS=(1,2,10,11)
FUEL=(13,14,18)
UV=shared.UV.copy()
# Keep solid tints on the blank strip at the right of atlas cell 7.
UV[7]=[(.982,.8),(.991,.8),(.991,.83),(.982,.83)]
UV=np.concatenate((UV,np.array([[
    ((1544+496*(31+290*i+254*x)/1024)/2048,1-(264+240*(372-232*y)/512)/2048)
    for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(3)])))

def draw(a,j,solid):
    kind,c,u,g,w,rise,index,k=j
    a.wall(c,u)
    W=w/2
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    def roof(x,X,z,Z,d,col):
        top=[a.pt(x,d,z),a.pt(X,d,Z),a.pt(X,-d,Z),a.pt(x,-d,z)]
        under=np.array(top)-[0.,0.,.15]
        a.q(top,0,col);a.q(under[::-1],0,14)
        for i in range(4):a.q([under[i-1],under[i],top[i],top[i-1]],7,col)
    if kind in ('ad','board','kiosk','tea','fruit'):
        shared.draw(a,j,solid)
        if solid:return
        if kind=='tea':
            # Two raised carpeted platforms, turned porch posts and a carved valance.
            for side in (-1,1):
                mid=side*2.88
                box(mid-1.19,mid+1.19,1.92,3.36,-.28,.26,8,6)
                a.panel(mid-1.18,mid+1.18,3.37,.015,.27,3)
                for x in (side*1.46,side*(W-.19)):
                    for z in (.16,.41,2.4,2.59):
                        box(x-.14,x+.14,3.13,3.41,z,z+.085,19)
                if not a.lite:
                    for i in range(7):
                        x=mid+(i-3)*.356
                        h=.13+.025*i*(6-i)
                        box(x-.105,x+.105,3.18,3.29,2.48-h,2.48,8)
                    for x in (mid-.25,mid+.25):
                        box(x-.09,x+.09,2.89,3.06,.84,.94,7)
        if kind=='kiosk':
            for s in (-1,1):
                l,r=sorted((s*.63,s*(W-.08)))
                box(l,r,1.28,1.71,.84,.93,3)
            box(-W+.08,W-.08,1.31,1.72,2.12,2.23,7)
            if not a.lite:
                for x in (-1.4,-.97,.97,1.4):
                    box(x-.15,x+.15,1.32,1.54,.93,1.2,(2,6,9,11)[int(abs(x)*6+k)%4])
        if kind=='fruit' and not a.lite:
            for s in (-1,1):
                for n in range(2+(k%2)):
                    box(s*1.27-.42,s*1.27+.42,-1.08,-.44,n*.36,n*.36+.34,8,6)
                for i in range(4):
                    x=s*(.19+i*.41)
                    box(x-.09,x+.09,.4,.61,1.02,1.19,15 if k%2 else 12)
        return
    if kind in ('mosaic','wing'):
        wall=int(index) if index else MURALS[k%4]
        color=(1,6,11,5)[MURALS.index(wall)]
        D=.74
        box(-W,W,-D,D,-.36,.06,14,0)
        box(-W,W,-D,-D+.16,.06,2.49,0,0)
        for s in (-1,1):
            x=s*(W-.09)
            box(x-.09,x+.09,-D+.16,.53,.06,2.46,14,0)
            if not solid:
                for side in (-1,1):
                    X=x+side*.096
                    a.q([a.pt(X,side*.52,.17),a.pt(X,-side*.56,.17),
                         a.pt(X,-side*.56,2.38),a.pt(X,side*.52,2.38)],wall)
        if solid:
            box(-W,W,-D,D,2.46,2.62)
            return
        a.panel(-W+.17,W-.17,-.569,.14,2.43,wall)
        a.panel(W-.06,-W+.06,-.751,.15,2.45,wall)
        box(-W,W,-D,D,2.44,2.56,14,0)
        if kind=='wing':
            roof(-W,0,3.05,2.64,D,color);roof(0,W,2.64,3.05,D,color)
        else:
            roof(-W,-W*.58,2.62,2.95,D,color)
            roof(-W*.58,W*.58,2.95,2.95,D,color)
            roof(W*.58,W,2.95,2.62,D,color)
        box(-W*.47,W*.47,.59,.74,2.31,2.79,color)
        a.panel(-W*.46,W*.46,.751,2.33,2.78,16)
        for s in (-1,1):box(s*W*.48-.072,s*W*.48+.072,-.49,-.12,.05,.51,3)
        box(-W*.71,W*.71,-.48,-.045,.51,.59,8,6)
        box(-W*.71,W*.71,-.52,-.47,.68,.92,8,6)
        if not a.lite:
            for s in (-1,1):
                x=s*(W-.25)
                box(x-.055,x+.055,.44,.54,.06,2.44,color)
        return
    col=16+k%3
    label=FUEL[k%3]
    if kind=='pylon':
        box(-W*.72,W*.72,-.16,.16,-.36,4.74,3)
        if solid:return
        box(-W,W,-.17,.17,3.9,4.8,col)
        for s in (-1,1):
            a.panel(-s*W,s*W,s*.181,3.96,4.75,label)
            for n in range(3):
                if s==1:box(-W*.7,W*.7,-.17,.17,1.76+.64*n,2.26+.64*n,col)
                a.panel(-s*.442,s*.442,s*.179,1.8+.64*n,2.22+.64*n,34-n)
        return
    if kind in ('fuel','fascia'):
        D=3.56 if kind=='fuel' else float(index)
        z=4.74 if kind=='fuel' else 0.
        if kind=='fuel':
            box(-W,W,-D,D,z,z+.76,6 if solid else 0)
            for s in (-1,1):
                x=s*2.95
                box(x-.69,x+.69,-2.54,2.54,-.5,.17,14,0)
                box(x-.26,x+.26,-.34,.34,.17,z,0)
                for t in (-1,1):
                    y=t*1.39
                    box(x-.49,x+.49,y-.36,y+.36,.17,1.94,col)
                    if not solid:
                        box(x-.51,x+.51,y-.38,y+.38,.95,1.82,0)
                        box(x-.52,x+.52,y-.39,y+.39,1.28,1.65,3)
                        if not a.lite:
                            for side in (-1,1):
                                X=x+side*.56
                                box(X-.038,X+.038,y-.05,y+.05,.41,1.41,13)
        if solid:return
        if kind=='fuel' and k%3==1:
            for x in (-W+.26,W-.26):
                box(x-.19,x+.19,-D,D,z+.76,z+1.13,col)
        if kind=='fuel' and k%3==2:
            roof(-W,0,z+.94,z+1.61,D,col)
            roof(0,W,z+1.61,z+.94,D,col)
        # The fascia variant wraps the outer edge of BeamNG.Earth's default slab.
        for s in (-1,1):
            box(-W-.055,W+.055,s*D-.06,s*D+.06,z+.05,z+.73,col)
            box(s*W-.06,s*W+.06,-D+.06,D-.06,z+.05,z+.73,col)
            box(-W-.058,W+.058,s*D-.067,s*D+.067,z+.1,z+.19,2)
            half=min(1.98,W*.78)
            box(-half,half,s*D-.077,s*D+.077,z+.19,z+1.03,col)
            a.panel(-s*half,s*half,s*(D+.09),z+.2,z+1.,label)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)

def attach(bld,jobs,box):
    import sys
    return geroads.attach(bld,jobs,box,kit=sys.modules[__name__])
