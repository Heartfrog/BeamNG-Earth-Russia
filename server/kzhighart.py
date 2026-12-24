"""Low-poly Kazakhstan roadside kit. Local +Y faces the road."""
import math
import numpy as np
import gehomes
from geroadart import Job

MAT='bne_kz_highways'
COLORS='ffffff 887358 394448 88402e e7d9b8 416968 bf9a64 815439 949a97 393634 181c1c 2c5779 b24732 e3e4db c8903e 556458'.split()
# Nominal width along frontage, half depth, height.
SIZE={'lorry':(15.4,1.4,4.1),'cafe':(11,4,5),'motel':(16,5,8),'fuel':(12,4,6),'pylon':(2.8,.4,5),
      'rest':(6,2.5,4),'shelter':(4,1.65,3.4),'truck':(1.3,.3,3.7),
      'wire':(12,.12,1.4),'drift':(12,.9,2.2),'concrete':(8,.45,1.1),
      'culvert':(3.4,.84,1.2),'advance':(.42,.15,2.3),'cafe_sign':(2.8,.3,3.5),'motel_sign':(2.8,.3,3.5)}

def build(a,j,solid):
    kind,c,u,g,w,rise,H,k=j
    a.wall(c,u)
    W=w/2;D=SIZE[kind][1]
    roof=(3,5,11,15)[k%4]
    def box(x,X,y,Y,z,Z,col=0,t=7):a.box(x,X,y,Y,z,Z,t,col,True)
    def slat(x,X,y,Y,z,Z,thick,col,t=7):
        # A sloping timber board with a closed profile.
        A=np.array([a.pt(x,y,z),a.pt(X,Y,Z),a.pt(X,Y,Z+thick),a.pt(x,y,z+thick)])
        normal=np.array([0.,thick*.6,0.]) if x!=X else np.array([thick*.6,0.,0.])
        d=normal[0]*np.r_[u,0.]+normal[1]*np.r_[u[1],-u[0],0.]
        a.q(A+d,t,col);a.q((A-d)[::-1],t,col)
        for i in range(4):a.q([A[i]-d,A[i-1]-d,A[i-1]+d,A[i]+d],t,col)
    def pitched(z,h,depth):
        for sign in (-1,1):
            x=(W+.12)*sign
            p=[a.pt(-x,sign*depth,z),a.pt(x,sign*depth,z),a.pt(x,0,z+h),a.pt(-x,0,z+h)]
            a.q(p,1,roof)
            a.q([np.array(q)-[0,0,.1] for q in p[::-1]],7,2)
            box(-W-.12,W+.12,sign*depth-.055,sign*depth+.055,z-.16,z,2)
            if kind=='cafe':
                a.q([a.pt(x,depth,z-.16),a.pt(x,-depth,z-.16),a.pt(x,-.05,z+h-.05),a.pt(x,.05,z+h-.05)][::sign],0,4)
    if kind=='lorry':
        # Static trailer and short cab. Keep the collision envelope inside the occupied bay.
        if solid:
            box(-7.42,7.42,-1.22,1.22,-.13,3.81,2)
            return
        cab=(11,12,13,5)[k%4]
        box(-7.3,7.36,-.94,.94,.66,1.17,9)
        box(-7.43,4.05,-1.24,1.24,1.21,3.98,(13,8,11)[k%3],1)
        box(4.47,7.43,-1.21,1.21,1.13,3.44,cab)
        box(4.56,7.12,-1.12,1.12,3.44,3.83,cab)
        box(7.43,7.5,-1.13,1.13,2.25,3.21,2)
        box(7.42,7.57,-1.19,1.19,.53,1.16,8)
        box(7.42,7.49,-.81,.81,1.16,2.03,9)
        for s in (-1,1):
            box(5.24,7.29,s*1.23-.016,s*1.23+.016,2.19,3.23,2)
            box(-7.44,4.06,s*1.25-.01,s*1.25+.01,1.25,1.35,14)
            box(7.57,7.62,s*.94-.16,s*.94+.16,.77,1.,0)
            box(-7.54,-7.29,s*.85-.23,s*.85+.23,.81,1.05,12)
            for x in (-6.3,-5.02,-3.74,3.35,6.1):
                def wheel(i,r,y):
                    t=math.pi*i/4
                    return a.pt(x+math.cos(t)*r,y*s,.53+math.sin(t)*r)
                for i in range(8):
                    for r,R,col in ((.025,.28,8),(.28,.56,10)):
                        a.q([wheel(i,r,1.23),wheel(i,R,1.23),wheel(i+1,R,1.23),wheel(i+1,r,1.23)][::s],7,col)
                    a.q([wheel(i,.56,1.23),wheel(i,.56,.77),wheel(i+1,.56,.77),wheel(i+1,.56,1.23)][::s],7,10)
    elif kind in ('cafe','motel'):
        motel=kind=='motel';h=6.42 if motel else 3.32
        box(-W,W,-D,D-.5,-.55,h,4 if motel else 6,0 if motel else 6)
        if solid:return
        box(-W-.03,W+.03,-D-.025,D-.46,-.43,.44,8,0)
        if motel:
            box(-W-.15,W+.15,-D-.14,D-.24,h,h+.45,roof,1)
            box(-W-.09,W+.09,-D-.13,D-.27,3.1,3.3,8)
        else:
            pitched(h,1.28,D+.12)
            box(W-2,W-1.42,-1.8,-1.12,h,h+1.72,1,6)
        for s in (-1,1):
            y=D-.45 if s>0 else -D-.04
            for level in range(2 if motel else 1):
                for x in ([-6,-3.8,-1.45,1.45,3.8,6] if motel else [-3.87,-1.94,1.94,3.87]):
                    if s>0 and motel and abs(x)<2 and not level:continue
                    a.panel((x-.8)*s,(x+.8)*s,y,.85+level*3.1,2.49+level*3.1,4)
            if not a.lite:
                a.wall(c+u*W*s,np.array([-u[1],u[0]])*s)
                for level in range(2 if motel else 1):
                    for x in (-1.75,1.75):a.panel(x-.74,x+.74,.055,.87+level*3.1,2.4+level*3.1,4)
                a.wall(c,u)
        a.panel(-.74,.74,D-.41,.1,2.42,5)
        box(-1.18,1.18,D-.47,D+.13,-.29,.16,8,0)
        box(-2.85,2.85,D-.55,D+.32,2.52,2.68,roof)
        box(-2.49,2.49,D+.17,D+.31,2.64,3.78,0,13 if motel else 12)
        for x in (-2.65,2.65):box(x-.06,x+.06,D-.01,D+.12,-.3,2.56,2)
    elif kind=='fuel':
        box(-W,W,-D,D,4.78,5.65,5)
        for x in (-3,3):
            box(x-.76,x+.76,-2.4,2.4,-.48,.24,8,0)
            box(x-.31,x+.31,-.4,.4,.22,4.8,13)
            for y in (-1.45,1.45):
                box(x-.42,x+.42,y-.28,y+.28,.24,1.92,5)
                if not solid:
                    box(x-.44,x+.44,y-.29,y+.29,1.1,1.75,13)
                    box(x-.45,x+.45,y-.3,y+.3,1.31,1.6,10)
        if not solid:
            for s in (-1,1):a.panel(-2.3*s,2.3*s,(D+.02)*s,4.8,5.62,14)
            box(-W-.02,W+.02,-D-.02,D+.02,4.72,4.8,14)
            box(-W+.45,W-.45,-D+.4,D-.4,5.65,5.81,8,1)
    elif kind in ('pylon','truck','advance','cafe_sign','motel_sign'):
        if solid:return
        if kind=='advance':
            box(-.05,.05,-.05,.05,-.42,2.1,8)
            box(-W,W,.055,.1,.52,2.23,0,7+min(3,max(1,k)))
        else:
            z=3.6 if kind=='pylon' else 2.12
            for x in ((0,) if kind=='truck' else (-W*.7,W*.7)):
                box(x-.07,x+.07,-.07,.07,-.54,z+.15,8)
            tile={'truck':11,'pylon':14,'cafe_sign':12,'motel_sign':13}[kind]
            box(-W,W,-.09,.09,z,z+(1.3 if kind=='truck' else .88),0,tile)
            if kind=='pylon':
                box(-W,W,-.1,.1,1.29,z,5)
                for i in range(3):
                    box(-W+.24,W-.24,-.13,.13,1.63+i*.63,2.1+i*.63,9)
                    for x in (-.74,.07,.47,.87):box(x-.09,x+.09,-.14,.14,1.77+i*.63,1.97+i*.63,14)
    elif kind in ('rest','shelter'):
        rest=kind=='rest'
        for x in (-W+.25,W-.25):
            for y in (-D+.29,D-.29):box(x-.08,x+.08,y-.08,y+.08,-.47,2.68,7 if rest else 2)
        if not rest:
            box(-W,W,-D,-D+.14,-.34,2.58,5,1)
            for x in (-W,W):box(x-.06,x+.06,-D,.18,-.23,2.6,5,1)
        if not solid:
            pitched(2.64,1.0 if rest else .5,D)
            if rest:box(-1.64,1.64,D-.11,D+.1,2.38,3.05,0,15)
        for y in ((-1,1) if rest else (-.86,)):
            box(-1.54,1.54,y-.26,y+.26,.44,.56,6,2)
            for x in (-1.1,1.1):box(x-.09,x+.09,y-.22,y+.22,-.35,.44,2)
        if rest:
            box(-1.55,1.55,-.47,.47,.78,.91,1,2)
            for x in (-1,1):box(x-.1,x+.1,-.39,.39,-.32,.81,7)
    elif kind in ('wire','drift'):
        wind=kind=='drift'
        n=math.ceil(w/(3.4 if wind else 4.1))
        for x in np.linspace(-W,W,n+1):
            box(x-.062,x+.062,-.075,.075,-.42,2.08 if wind else 1.32,7 if wind else 8,0)
            if wind and not solid and not a.lite:slat(x,x,-.83,-.06,-.17,1.51,.115,1)
        if solid:
            box(-W,W,-.025,.025,.19,1.92 if wind else 1.22,8)
        elif wind:
            for i in range(7):box(-W,W,.08,.144,.29+i*.258,.438+i*.258,(1,7,6)[(k+i)%3],2)
        else:
            for z in (.37,.76,1.15):box(-W,W,.08,.104,z,z+.022,2)
    elif kind=='concrete':
        n=max(1,round(w/3))
        for i in range(n):
            x=-W+w*i/n+.018;X=x+w/n-.036
            box(x,X,-.39,.39,-.45,.24,8,0)
            box(x+.07,X-.07,-.23,.23,.24,.87,0,3 if (k+i)%4==0 else 0)
            if not solid:
                for dx in (x+.36,X-.36):box(dx-.08,dx+.08,-.06,.06,.87,.94,9)
    elif kind=='culvert':
        box(-W,W,-.57,-.3,-.65,1.06,8,0)
        for s in (-1,1):
            box(s*1.5-.15,s*1.5+.15,-.36,.72,-.62,.77,8,0)
        if not solid:
            for i in range(12):
                r=i*math.pi/12;R=r+math.pi/12
                def pt(t,b,y):return a.pt(b*math.cos(t),y,-.18+b*math.sin(t))
                a.q([pt(r,.025,-.27),pt(r,.78,-.27),pt(R,.78,-.27),pt(R,.025,-.27)],7,10)
                a.q([pt(r,.78,-.24),pt(r,.97,-.24),pt(R,.97,-.24),pt(R,.78,-.24)],0,13)
                a.q([pt(r,.78,-.28),pt(R,.78,-.28),pt(R,.78,-.24),pt(r,.78,-.24)],7,9)
            box(-W-.04,W+.04,-.64,-.15,1.06,1.17,13,0)

def mesh(b,jobs,origin,lite=False,solid=False,render=build,material=MAT,palette=COLORS,uv=gehomes.UV):
    a=gehomes.Kit(lite)
    for j in jobs:
        start=len(a.faces)
        render(a,j,solid)
        if len(a.faces)==start:continue
        p,t,i=zip(*a.faces[start:])
        xyz=np.asarray(p,float)
        xyz[:,:,2]+=j.z+((xyz[:,:,:2]-j.c)@j.u)*(j.rise/j.width)
        xyz[:,:,:2]-=origin
        a.faces[start:]=zip(xyz,t,i)
    if not a.faces:return
    m=b.Mesh()
    p,t,i=zip(*a.faces)
    colors=[(b.MATERIALS.index(material),tuple(bytes.fromhex(c))+(255,)) for c in palette]
    m.quads(np.asarray(p,float),uv[list(t)],np.array(i,np.int64),colors)
    p,u,t,i,c=m.arrays()
    return p,u,t,i,b.MATERIALS,c

def attach(bld,jobs,box,mesh=mesh,sizes=SIZE):
    if not jobs:return bld
    import buildings as b,roads
    pieces,boxes,col=bld or ([],[],None)
    if len(pieces)>=roads.BLD_PARTS_MAX:return bld
    origin=np.array(box[:2])
    near=mesh(b,jobs,origin)
    if near is None or len(near[0])>56000:return bld
    far=mesh(b,jobs,origin,True)
    solid=mesh(b,jobs,origin,True,True)
    if solid is not None:col=b._concat([col,solid]) if col is not None else solid
    guards=[]
    for j in jobs:
        w,d,h=sizes[j.kind]
        r=abs(j.u)*(j.width/2+.15)+abs(j.u[::-1])*(d+.35)
        guards.append([*(j.c-r),j.z-1,*(j.c+r),j.z+h+.5])
    return [*pieces,near+(far,)],[*boxes,*guards],col
