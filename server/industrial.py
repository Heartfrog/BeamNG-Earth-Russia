"""Clutter for mapped freight and production sites. Dimensions in metres."""
import math
OUTSKIRTS=('garages','garage','car_repair','auto_repair','service','transformer_tower')
CLASSES=OUTSKIRTS+('industrial','factory','manufacture','warehouse','hangar','depot','works','storage_tank')
# Half width, half depth, height, tile cap and separation.
SIZES={'freight':(6.4,2.6,5.6,2,44),'pipes':(3.6,1.8,2.2,2,32),
       'tanks':(4.3,2.3,6.6,1,95),'watch':(3.6,1.9,3.6,1,78),
       'panels':(5.1,.65,2.5,3,27),'powerbox':(2.25,1.55,3.3,2,52)}
RATES={'GE':(56,43,24,41,58,41),'UA':(63,48,31,41,62,44),'RU':(68,48,33,38,64,43),'BY':(62,52,30,43,58,46)}

def draw(a,kind,g,k,col,box):
    detail=not (col or a.lite)
    paint=(5,7,4,8,11)
    w,h,*_=SIZES[kind]
    box(-w,w,-h,h,-.42,.05,11)
    if kind=='freight':
        for i,(x,y,z) in enumerate([(-6.15,-2.48,.05),(.1,-2.48,.05),(-6.15,.06,.05),
                                     (.1,.06,.05),(-6.15,-2.48,2.64)][:3+k%3]):
            c=paint[(k//7+i*3)%5]
            box(x,x+6.05,y,y+2.42,z,z+2.59,c)
            if col:continue
            for Y in (y-.025,y+2.42):
                for Z in (z,z+2.47):box(x,x+6.05,Y,Y+.025,Z,Z+.12,1)
                if detail:
                    for j in range(1,17):
                        X=x+j*.355
                        box(X,X+.055,Y,Y+.025,z+.12,z+2.47,c)
            for X in (x-.035,x+6.05):
                for t in (.23,.97,1.44,2.18):box(X,X+.035,y+t,y+t+.045,z+.1,z+2.49,2)
    elif kind=='pipes':
        for x in (-2.45,2.15):box(x,x+.3,-1.68,1.68,.05,.34,3)
        if col:
            box(-3.45,3.45,-1.54,1.54,.34,1.86)
            return
        for j in range(3):
            for i in range(4-j):
                y=(i-1.5+.5*j)*.76
                z=g+.71+j*.66
                a.tube((-3.4,y,z),(3.4,y,z),.37,11 if k%2 else 3)
                for x in (-3.39,3.39):
                    a.tube((x-.02,y,z),(x+.02,y,z),.375,2)
                    # Recessed dark ends.
                    for t in range(8):
                        def rim(n,r):
                            angle=n*math.pi/4
                            return a.pt(x,y+r*math.cos(angle),z+r*math.sin(angle))
                        face=[rim(t,.36),rim(t+1,.36),rim(t+1,.015),rim(t,.015)]
                        a.q(face if x>0 else face[::-1],0,1)
    elif kind=='tanks':
        for x in (-2,2):
            if col:
                box(x-1.58,x+1.58,-1.58,1.58,.05,6.05,2)
                continue
            n=12 if detail else 8
            def pt(i,r,z):
                t=math.tau*i/n
                return a.pt(x+r*math.cos(t),r*math.sin(t),g+z)
            for i in range(n):
                for z,Z,r,R,c in [(.05,.48,1.8,1.8,1),(.48,4.85,1.7,1.7,2),
                                  (4.85,5.32,1.7,1.7,paint[k%5]),(5.32,5.8,1.7,1.7,0),
                                  (5.8,6.22,1.7,.23,11)]:
                    a.q([pt(i,r,z),pt(i,R,Z),pt(i+1,R,Z),pt(i+1,r,z)],0,c)
            box(x-.24,x+.24,-.24,.24,6.18,6.49,1)
            if detail:
                for X in (x-.28,x+.28):box(X,X+.05,1.71,1.79,.15,6.15)
                for j in range(17):box(x-.28,x+.33,1.79,1.83,.44+j*.33,.48+j*.33,11)
    elif kind=='panels':
        # Four precast panels with raised diamond relief.
        box(-5,5,-.1,.1,.05,2.16,2)
        for j in range(5):
            x=-5+j*2.5
            box(x-.095,x+.095,-.21,.21,.05,2.24,11)
            box(x-.1,x+.1,-.47,.47,.05,.38,11)
        if detail:
            for j in range(16):
                for t in range(3):
                    x=-4.6875+j*.625
                    z=g+.53+t*.63
                    for side in (-1,1):
                        offsets=[(-.3,0),(0,-.305),(.3,0),(0,.305)]
                        def diamond(scale,y):
                            return [a.pt(x+dx*scale,y*side,z+dz*scale) for dx,dz in offsets]
                        outer,top=diamond(1,.106),diamond(.14,.19)
                        for i in range(4):
                            q=[outer[i-1],outer[i],top[i],top[i-1]]
                            a.q(q if side==1 else q[::-1],0,2)
                        a.q(top if side==1 else top[::-1],0,2)
    elif kind=='powerbox':
        box(-2,2,-1.35,1.35,.05,.47,11)
        box(-1.91,1.91,-1.22,1.22,.47,2.78,paint[k%5])
        box(-2.08,2.08,-1.4,1.4,2.78,2.97,1)
        if not col:
            for x in (-.91,.91):
                box(x-.83,x+.83,1.22,1.27,.52,2.66,2)
                box(x-.15,x+.15,1.27,1.29,1.38,1.65,6)
                if detail:
                    for z in (.73,2.24):
                        for t in range(4):
                            Z=z+t*.078
                            box(x-.66,x+.66,1.27,1.31,Z,Z+.04,1)
    else:
        # Prefab guard cabin, yellow/black concrete blocks and an open pedestrian gap.
        box(-3.3,.35,-1.56,1.49,.05,2.94,2)
        box(-3.5,.55,-1.75,1.75,2.94,3.16,paint[k%5])
        if not col:
            for Y in (-1.61,1.49):
                for x in (-3.08,-2.11):box(x,x+.89,Y,Y+.05,1.16,2.49,8)
            box(-.91,.12,1.49,1.56,.11,2.53,5)
            box(-.77,-.02,1.56,1.58,1.37,2.35,8)
            box(-.99,.22,1.49,1.79,.05,.17,11)
            box(-3.36,-3.3,-1.15,1.15,1.16,2.49,8)
        for y in (-1.37,1.04):
            box(1.6,3.5,y,y+.33,.05,.77,6)
            if detail:
                for i in range(3):
                    X=1.78+.59*i
                    box(X,X+.22,y-.012,y+.342,.07,.75,1)
