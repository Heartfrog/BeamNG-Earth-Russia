"""Azerbaijani street and mountain details using the shared roads atlas."""
import math
import numpy as np

def build(a,j,solid):
    kind,c,u,g,w,_,h,k=j
    a.wall(c,u)
    X=w*.5
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    def strut(x,z,r,s,y,thick,col):
        length=math.hypot(r-x,s-z)
        dx=(s-z)*thick/length;dz=(x-r)*thick/length
        pts=[a.pt(x-dx,y,z-dz),a.pt(x+dx,y,z+dz),a.pt(r+dx,y,s+dz),a.pt(r-dx,y,s-dz)]
        a.q(pts,7,col);a.q(pts[::-1],7,col)
    if solid:
        if kind=='az_wall':box(-X,X,-.44,.28,-.54,h)
        elif kind=='az_block':box(-X,X,-.31,.31,-.35,.77)
        return
    if kind in ('az_kerb','az_rail','az_lamp'):
        # The native walk supplies both the kerb and its physical step.
        for i in range(4):
            x=-X+i*w/4
            box(x,x+w/4,-.135,.019,.004,h+.012,13 if i%2 else 0)
        if kind=='az_rail':
            for x in (-X,0,X-.05):
                box(x,x+.055,-.31,-.24,h,h+1.04,13)
                box(x-.014,x+.07,-.32,-.23,h+1.04,h+1.11,11)
            for z in (.18,.88,1.):box(-X,X,-.305,-.24,h+z,h+z+.045,13)
            if not a.lite:
                for x in np.linspace(-X, X,5)[:-1]:
                    m=x+w/8;r=x+w/4
                    for l,t,b,v in [(x,.53,m,.88),(m,.88,r,.53),(x,.53,m,.18),(m,.18,r,.53)]:
                        strut(l,h+t,b,h+v,-.27,.023,13)
                    strut(x,.53+h,r,.53+h,-.27,.018,13)
                    box(m-.05,m+.05,-.31,-.23,h+.48,h+.58,11)
        if kind=='az_lamp':
            box(-.18,.18,-.59,-.23,h,h+.58,13)
            box(-.086,.086,-.50,-.32,h+.58,h+6.2,13)
            for z in (.54,.76,4.75,5.95):box(-.125,.125,-.54,-.28,h+z,h+z+.09,11)
            for side in (-1,1):
                x=side*.93
                strut(0,h+4.82,x,h+5.65,-.41,.05,13)
                box(min(x,0),max(x,0),-.46,-.36,h+5.6,h+5.7,13)
                box(x-.17,x+.17,-.58,-.24,h+5.7,h+6.21,6)
                for dx in (-.16,.16):box(x+dx-.02,x+dx+.02,-.598,-.22,h+5.7,h+6.21,13)
                box(x-.23,x+.23,-.64,-.18,h+6.21,h+6.3,13)
                box(x-.1,x+.1,-.51,-.31,h+6.3,h+6.42,11)
    elif kind=='az_median':
        box(-X,X,-h,h,-.28,.115,9,3)
        for side in (-1,1):
            y=side*h
            box(-X,X,y-.075,y+.075,-.23,.17,1,1)
            box(-X+.04,X-.04,y*.62-.24,y*.62+.24,.115,.38,18)
        if k%3==0:
            box(-.085,.085,-.085,.085,.11,1.04,3)
            # Two tiers of tapered cypress foliage.
            for z,r,H in [(.63,.58,2.2),(1.63,.44,1.89)]:
                for i in range(6):
                    t=i*math.pi/3;s=t+math.pi/3
                    a.q([a.pt(math.cos(v)*q,math.sin(v)*q,b) for v,q,b in
                         [(s,r,z),(t,r,z),(t,.085,z+H),(s,.085,z+H)]],7,17+i%2)
        elif not a.lite:
            for i in range(5):
                x=(i-2)*.66
                box(x-.21,x+.21,-.25,.25,.115,.29,8 if k%2 else 7)
    elif kind=='az_entry':
        for side in (-1,1):
            y=side*1.45
            box(-X,X,y-.18,y+.18,-.36,1.05,0,4)
            box(-X-.06,X+.06,y-.22,y+.22,1.05,1.17,4)
            box(X-.48,X,y-.19,y+.19,1.17,2.4,0,5)
            box(-X,-X+.34,y-.14,y+.14,1.17,2.4,5)
        box(X-.21,X,-1.29,1.29,-.17,2.6,13)
        box(-X-.22,X+.2,-1.82,1.82,2.63,2.84,4,5)
        box(-X-.22,X+.2,-1.75,1.75,2.4,2.63,5)
        for i in range(7):
            x=-X+i*w/7
            box(x,x+w/7,-1.26,1.26,-.21,.025+.021*(7-i),1 if i<3 else 2)
    elif kind=='az_span':
        # Span uses the highest sampled road surface as datum.
        box(-X,X,-1.34,1.34,5.98,6.45,1,0)
        for side in (-1,1):
            y=side*1.31
            for z in (6.45,7.46,8.95):box(-X,X,y-.075,y+.075,z,z+.10,5)
            n=math.ceil(w/2.7)
            for i in range(n+1):
                x=-X+i*w/n
                box(x-.06,x+.06,y-.06,y+.06,6.55,8.95,5)
                if i<n and not a.lite:strut(x,6.55,x+w/n,8.94,y,.052,5)
        box(-X,X,-1.53,1.53,9.05,9.19,19)
        for x in (-X,X):
            box(x-1.16,x+1.16,-1.54,1.54,-2.6,5.98,0,4)
            box(x-1.25,x+1.25,-1.62,1.62,5.65,5.98,4)
            for side in (-1,1):
                y=side*1.56
                box(x-.73,x+.73,y-.018,y+.018,.24,5.43,19)
                for z in (1.86,3.6):box(x-.75,x+.75,y-.034,y+.034,z,z+.08,5)
    elif kind=='az_fascia':
        box(-X,X,-.04,.135,-.83,-.035,0,0)
        box(-X,X,.135,.195,-.39,-.245,4)
        box(-X,X,.135,.18,-.76,-.66,5)
    elif kind=='az_wall':
        box(-X,X,-.44,.28,-.64,h,0,4)
        box(-X,X,-.49,.39,h,h+.16,4)
        box(-X,-X+.36,.28,.45,-.65,h,0,5)
        box(-X+.36,X,.28,.35,h-.38,h-.26,4)
        if not a.lite:
            for i in range(4):
                x=-X+.64+i*(w-.6)/4
                box(x,x+.52,.285,.31,h-.22,h-.045,0,5)
    elif kind=='az_block':
        box(-X+.045,X-.045,-.32,.32,-.42,.23,1,3)
        box(-X+.11,X-.11,-.195,.195,.23,.78,0,0)
        for x in (-X+.31,X-.31):box(x,x+.12,.196,.21,.53,.69,8)
    elif kind=='az_portal':
        for x in (-X-.78,X+.78):
            box(x-.73,x+.73,-.67,.48,-1,h+.78,0,4)
            for z in (.1,h-.45):box(x-.76,x+.76,-.73,.61,z,z+.27,4)
            box(x-.19,x+.19,.49,.57,.38,h-.45,0,5)
        box(-X-1.59,X+1.59,-.74,.64,h+.045,h+1.15,0,5)
        box(-X-1.71,X+1.71,-.86,.79,h+1.15,h+1.37,4)
        for i,col in enumerate((18,16,10)):
            box(-1.28,1.28,.64,.67,h+.2+i*.26,h+.46+i*.26,col)
        for i in (-1,1):
            for x in np.arange(1.65,X,1.15)*i:box(x-.14,x+.14,.64,.71,h+.22,h+.97,4)
