"""Low-poly Pamiri houses, mountainside farm plots and mapped roadside equipment."""
import math
import numpy as np
import armenia,gehomes,dushart

MAT='bne_tj_pamir'
COLORS='ffffff f8f4e7 283942 9b6946 674734 397273 40648a 8e3f32 c5a371 92a452 607937 784b33 b2afa4 e4ac3d 353a39 94b7be cbb698 a39884 695745 a4764c 889355 59632c b9ae91 dfd1b8'.split()
SIZE={'container':(6.,1.62,3.2),'hydro':(8.6,3.4,5.3),'fuel':(8.8,3.6,4.7),'felt':(5.4,2.7,3.8),
      'bridge':(10.,1.04,1.4),'terrace':(5.94,2.87,.4),'canal':(5.98,.53,.32)}

class Kit(dushart.Kit):
    def q(self,pts,t,c=0):self.faces.append((pts,7 if t==51 else t,c))
    def flush(self,m,mats):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        palette=[(mats.index(MAT),tuple(bytes.fromhex(t))+(255,)) for t in COLORS]
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.asarray(c,np.int64),palette)

def skylight(a,c,u,r,z):
    # Four successively smaller square timber frames turned through 45 degrees.
    a.wall(c,u)
    a.block(0,0,2*r,2*r,z-.06,z+.16,18,0)
    for i in range(4):
        a.wall(c,u)
        for s in (-1,1):
            a.block(0,s*(r-.085),r*2,.17,z+.16,z+.315,4 if i%2 else 3,3)
            a.block(s*(r-.085),0,.17,r*2-.34,z+.16,z+.315,3,3)
        a.block(0,0,r*2-.34,r*2-.34,z+.165,z+.26,18)
        z+=.155
        u=(u+np.array([-u[1],u[0]]))*.7071067811865476
        r*=.705
    a.block(0,0,2*r,2*r,z+.11,z+.17,15)

def rooftop(a,s,r,box,top,kind,k):
    import rusigns
    c,u,A,B=box
    # Avoid bridging a concave setback with a skylight or chimney.
    v=np.array([-u[1],u[0]])
    def fits(p,R):
        return all(rusigns.in_ring(p+u*x+v*y,r) for x in (-R,0,R) for y in (-R,0,R))
    if kind=='chid':
        size=min(B*.58,1.65)
        for shift in (0,.35,-.35):
            p=c+u*shift*A
            if size>=.99 and fits(p,size+.13):
                skylight(a,p,u,size,top)
                break
    if kind in ('chid','white') and A>3 and B>2:
        p=c+u*A*.71+v*B*.54
        if fits(p,.36):
            a.wall(p,u)
            a.block(0,0,.6,.6,top,top+.52,16,0)
            a.turn(0,0,[(top+.51,.11,14),(top+1.59,.11,14),(top+1.61,.23,12),(top+1.78,.025,14)],8)
        if kind=='white' and k%3==0 and fits(c,1.1):
            a.wall(c,u)
            for x in (-.78,.78):a.block(x,0,.057,.071,top,top+.53,14)
            for i in range(3):
                x=-1+i*.67
                a.q([a.pt(x,.64,top+.21),a.pt(x+.645,.64,top+.21),a.pt(x+.645,-.64,top+.83),a.pt(x,-.64,top+.83)],7,2)
    if kind=='office' and fits(c,1.7):
        a.wall(c,u);a.block(0,0,3.2,2.4,top,top+1.54,12,10)
    if kind in ('shed','derelict','hydro') and fits(c,1.3):
        a.wall(c,u)
        a.block(0,0,1.8,2.,top,top+1.25,17,12)
        a.turn(0,0,[(top+1.25,.43,12),(top+4,.32,18),(top+4.25,.37,11)],8)

def building(m,s,r,box,lo,hi,lite,mats):
    a=Kit(lite);k=armenia.seed(s);kind=s.pam_use
    east=kind=='white'
    home=east or kind=='chid'
    derelict=kind=='derelict'
    shop=kind in ('fuel','container')
    edges=np.roll(r,-1,axis=0)-r;lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>3.55 else int(lengths.argmax())
    floor=s.height/s.floors;top=hi+s.height
    trim=(6,5,4,7)[k//19%4]
    wall=1 if east else (0,0,2,1)[k//31%4] if home else 10 if kind=='office' else 12 if shop or kind=='shed' else 11
    col=0 if not shop else (6,5,7,12,8)[k//47%5]
    if kind=='chid' and wall==0:col=(0,23,22)[k//71%3]
    base=hi+.36
    for j,(p,e,L) in enumerate(zip(r,edges,lengths)):
        if L<.05:continue
        a.wall(p,e/L)
        main=j==front
        n=min(24,max(1,round(L/(3.24 if home or kind=='office' else 4.7))))
        w=L/n
        for i in range(n):
            x=i*w;X=x+w;cx=x+w/2
            # Masonry runs right into the hillside under a level living floor.
            a.panel(x,X,0,lo-2.6,base,0,0)
            if hi-lo>.85 and not lite:
                for step in range(1,math.ceil((hi-lo)/1.3)+1):
                    z=base-step*1.3
                    a.box(x,X,-.05,.12,z,z+.14,0,17)
                a.box(x,x+min(.35,w*.3),-.08,.29,lo-1.,base,0,0)
            for f in range(s.floors):
                z=hi+f*floor;Z=z+floor
                a.panel(x,X,0,base if not f else z,Z,wall,col)
                if w<1.48:continue
                door=main and not f and i==n//2
                if door:
                    span=min(w*.38,.61 if home else 1.35)
                    cap=z+min(2.15 if home else 3.25,floor*.76)
                    a.box(cx-span-.08,cx+span+.08,.012,.13,z+.1,cap+.08,7,trim)
                    a.panel(cx-span,cx+span,.15,z+.18,cap,3 if home or shop else 4,0 if home else 12)
                    if not lite:
                        a.block(cx+.31,.18,.078,.065,z+.86,z+1.09,8)
                        a.block(cx,.34,2*span+.35,.83,lo-.4,z+.18,17,0)
                        if hi-lo>.52 and home:
                            # Keep all steps within the door landing's setback.
                            direction=-1 if cx>=L/2 else 1
                            run=min(max(cx,L-cx)-span-.22,1.28*(hi-lo+.18))
                            count=min(int(run/.23),math.ceil((hi-lo+.18)/.21))
                            for step in range(count):
                                xstep=cx+direction*(span+.175+run*(step+.5)/count)
                                a.block(xstep,.38,run/count,.74,lo-.39,z+.18-(hi-lo+.18)*(step+1)/(count+1),17,0)
                    if kind in ('office','hydro','container','fuel'):
                        a.block(cx,.52,min(w,3.6),1.12,cap+.1,cap+.24,trim)
                    if shop or kind=='hydro':
                        a.panel(cx-w*.46,cx+w*.46,.155,cap+.26,min(Z-.04,cap+.92),
                                9 if kind=='fuel' else 14 if kind=='hydro' else 8)
                elif not home or (main or L>6 and (i+j+k)%4!=0):
                    span=min(w*.33,.66 if home else 1.22)
                    z1=z+floor*(.33 if home else .26);z2=z+floor*.78
                    a.box(cx-span-.09,cx+span+.09,.015,.11,z1-.085,z2+.09,7,trim if not derelict else 18)
                    a.panel(cx-span,cx+span,.126,z1,z2,6 if derelict else 13 if shop else 5)
                    if not lite:a.block(cx,.14,2*span+.32,.24,z1-.13,z1-.045,16)
                if kind=='office':a.block(cx,.055,w,.19,Z-.25,Z-.13,17)
        a.block(L*.5,.055,L+.08,.36,top-.22,top+.015,18 if home else 14)
        if home:
            a.box(0,L,-.21,.15,top+.015,top+.21,wall,col,True)
            if main and not lite and not east:
                for X in np.linspace(.3,L-.3,max(2,int(L/.77))):
                    a.block(X,.21,.14,.28,top-.24,top-.075,4)
        if derelict and not lite:
            for i in range(n):
                if (i+j+k)%3:a.block(w*(i+.5),0,.17,.25,top,top+.42+(i%3)*.21,11)
    a.flush(m,mats)
    # Use a flat earth cap on the actual footprint, including non-rectangular compounds.
    c,u,A,B=box
    uv=gehomes.UV[2 if home else 12]
    unit=np.column_stack(((r-c)@u/(2*A),(r-c)@np.array([-u[1],u[0]])/(2*B)))+.5
    m.poly([(x,y,top) for x,y in r],uv[0]+unit*(uv[2]-uv[0]),(mats.index(MAT),(242,236,225,255)))
    a=Kit(lite)
    rooftop(a,s,r,box,top,kind,k)
    a.flush(m,mats)

def detail(a,j,solid):
    k=j.seed;kind=j.kind;W=j.width/2
    a.wall(j.c,j.u)
    def block(x,y,w,d,z,Z,c,t=7):
        a.box(x-w/2,x+w/2,y-d/2,y+d/2,z,Z,t,c,True)
    if kind=='bridge':
        block(0,0,W*2,1.54,-.22,0,18,3)
        for s in (-1,1):
            block(0,s*.73,W*2,.12,-.39,-.13,14)
            for x in np.linspace(-W+.13,W-.13,max(2,math.ceil(W*.87)+1)):
                block(x,s*.73,.083,.095,-.15,1.01,18)
            for z in (.52,.97):block(0,s*.73,W*2,.08,z,z+.069,4)
        if not (solid or a.lite):
            for x in np.arange(-W+.17,W,.35):block(x,0,.031,1.52,.001,.012,14)
        return
    if kind in ('terrace','canal'):
        if solid:return
        if kind=='canal':
            block(0,0,2*W,.8,-.66,.035,5)
            for s in (-1,1):block(0,.43*s,2*W,.15,-.76,.17,17,0)
        else:
            block(0,0,W*2,5.65,-2.05,.03,0,0)
            block(0,0,W*2-.02,5.61,.03,.056,19,2)
            block(0,2.76,W*2,.2,.04,.19,0,0)
            for i in range(6):
                y=-2.29+i*.89
                block(0,y,W*2-.07,.61,.05,.15+.032*(i%2),(9,10,20,21)[k%4])
        return
    if kind=='container':
        col=(7,6,5,8,12)[k%5]
        block(0,0,5.94,2.53,-.4,2.57,col,12)
        if solid:return
        block(0,0,6.,2.68,2.57,2.71,14)
        a.panel(-2.57,1.,1.32,.49,1.99,13)
        a.panel(1.29,2.45,1.32,.07,2.12,3)
        block(-.82,1.31,3.75,.54,1.92,2.06,col)
        a.panel(-2.25,.56,1.36,2.08,2.53,8 if k%3 else 15)
        for x in (-2.86,2.86):block(x,1.27,.16,.12,-.08,2.62,14)
        return
    if kind=='fuel':
        block(-2.62,-.69,3.43,3.12,-.51,2.7,12,12)
        block(1.93,1.46,3.82,1.2,-.42,.19,17,0)
        for x in (1.,2.88):
            block(x,1.46,.58,.56,.19,1.7,7)
            block(x,1.46,.66,.62,1.27,1.92,1)
            block(x,1.8,.43,.07,1.42,1.72,14)
        for x in (-.5,4.03):block(x,.31,.15,.15,-.42,3.56,6)
        block(1.75,.4,5.06,4.38,3.56,3.81,6)
        if solid:return
        a.panel(-4,-2.41,.91,1,2.22,5)
        a.panel(-2.17,-1.16,.91,.08,2.2,3)
        a.panel(-.78,4.27,2.61,3.18,3.78,9)
        for x in (.51,1.6,2.69):
            block(x,-2.18,.89,1.04,-.32,1.16,11,12)
            block(x,-2.18,.96,1.1,.71,.84,12)
        return
    if kind=='hydro':
        block(-1.34,-.4,5.64,4.83,-1.,3.62,12,10)
        block(-1.34,-.4,5.9,5.13,3.62,3.94,5)
        block(2.72,.17,2.46,3.97,-1.,.86,17,0)
        if solid:return
        a.panel(-3.72,-1.96,2.04,1,2.74,5)
        a.panel(-1.62,.71,2.04,0,2.81,4)
        a.panel(-2.,.32,2.05,2.9,3.5,14)
        for i in range(2):
            x=2.1+1.23*i
            for j0 in range(8):
                def p(t,y):return a.pt(x+.49*math.cos(t),y,1.32+.49*math.sin(t))
                t=j0*math.pi/4;T=t+math.pi/4
                a.q([p(t,3),p(t,-3),p(T,-3),p(T,3)],7,5)
            for y in (-2.69,.11,2.5):block(x,y,1.02,.15,.82,1.88,14)
            block(x,2.99,.86,.05,.9,1.76,2)
        block(-1.32,-.3,2.1,1.05,3.94,4.74,17,12)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,detail,MAT,COLORS,gehomes.UV)

def attach(bld,box,jobs):
    import kzhighart
    for crop in (False,True):
        group=[j for j in jobs if (j.kind in ('terrace','canal'))==crop]
        for i in range(0,len(group),18):
            boxes=bld[1] if bld else []
            bld=kzhighart.attach(bld,group[i:i+18],box,mesh,SIZE)
            if crop and bld:bld=bld[0],boxes,bld[2]
    return bld
