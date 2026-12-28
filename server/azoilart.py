"""Local, metre-scale industrial kits. x along frontage, y towards the back."""
import math
import numpy as np
import gehomes
from geheritage import lid,band,rectangle
from geculture import ring

MAT='bne_az_industry'
SIZES={'jack':(6,4,10),'rig':(5,5,27),'tank':(10,10,17),'plant':(13,9,24),
       'rack':(12,2,4),'shed':(11,7,10),'flare':(4,4,38),'stack':(4,4,34),
       'grid':(9,7,10),'crane':(14,7,32),'containers':(12,8,9)}
def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None,custom=None,material=MAT):
    a=gehomes.Kit(lite)
    solid=tok is not None
    A,B,H=size or SIZES.get(kind,(length*.5,.45,2.4))
    colors=['414242','87766a','c4c0ae','9b482c','dd9a35','e3e0cf','396769','ffffff',
            '787e78','7b3528','426488','b8a388','292f30','998975']
    paint=(3,6,8,10,9)[k%5]
    metal=(2,8,11)[k//31%3]
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,-Y,-y,z,Z,t,col,True)
    def tube(p,q,r,col=0,n=4):
        start=np.asarray(p,float);end=np.asarray(q,float)
        d=end-start;d/=np.linalg.norm(d)
        v=np.array([-d[1],d[0],0.]) if abs(d[2])<.98 else np.array([1.,0.,0.])
        if abs(d[2])>=.98:v-=d*d[0]
        v*=r/np.linalg.norm(v);w=np.cross(d,v)
        angles=np.arange(n)*2*math.pi/n+math.pi/4
        profile=np.cos(angles[:,None])*v+np.sin(angles[:,None])*w
        for i in range(n):
            p,q=profile[i-1],profile[i]
            a.q([start+p,start+q,end+q,end+p],7,col)
    def silo(x,y,r,h,col,tex=1,base=-.35,rad=None):
        n=8 if lite else 16
        p=ring(np.array([x,y]),np.array([1.,0.]),r,n)
        R=p if rad is None else np.array([x,y])+(p-[x,y])*rad/r
        band(a,p,base,R,h,tex,col);lid(a,R,h,col)
    def lattice(h,r,T,levels):
        if solid:
            band(a,rectangle(np.zeros(2),np.array([1.,0.]),r,r),-.45,
                 rectangle(np.zeros(2),np.array([1.,0.]),T,T),h,7)
            return
        corners=((-1,-1),(1,-1),(1,1),(-1,1))
        def pt(i,t):
            w=r+(T-r)*t
            x,y=corners[i%4]
            return (x*w,y*w,t*h)
        for i in range(4):
            tube(pt(i,0),pt(i,1),.18,0)
            x,y=pt(i,0)[:2]
            box(x-.36,x+.36,y-.36,y+.36,-.75,.25,1)
            for j in range(levels):
                l=j/levels;b=(j+1)/levels
                tube(pt(i,b),pt(i+1,b),.09,1)
                tube(pt(i,l),pt(i+1,b),.079,0)
                if not lite:tube(pt(i+1,l),pt(i,b),.075,3)
        box(-T-.55,T+.55,-T-.55,T+.55,h,h+.32,3)
    if custom:
        custom(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal)
    elif kind=='jack':
        # Static alternative to the client's animated well.
        box(-4.6,4.6,-1.65,1.65,-.45,.3,8,1)
        box(-3.95,-1.4,-1,1,.3,2.2,paint,0)
        z=6.15+(k%5-2)*.49
        for y in (-.73,.73):
            for x in (-1.2,2.1):tube((x,y,.2),(.4,y,6.15),.21,6)
            tube((-3,y,12.3-z),(-2.2,y,2.5),.095,2)
            tube((-2.2,y,2.5),(-3.6,y,1.5),.36,3)
        tube((-4,0,12.3-z),(4.45,0,z),.48,paint)
        for y in (-.71,.71):
            tube((-1.2,y,.8),(1.55,y,3.2),.084,1)
            tube((2.1,y,.8),(-.42,y,3.2),.084,1)
        tube((.4,-.97,6.15),(.4,.97,6.15),.41,3,8)
        tube((4.2,0,z+.3),(4.86,0,z-.7),.52,4)
        box(4.1,4.89,-.45,.45,z-1.32,z+.68,4)
        for x,X,lo,hi in ((3.9,4.16,-.91,.58),(3.68,3.91,-.49,.51),(4.89,5.05,-.94,.33)):
            box(x,X,-.45,.45,z+lo,z+hi,4)
        tube((4.8,0,z-1.1),(4.8,0,.2),.095,0)
        box(4.5,5.1,-.4,.4,-.35,.95,3)
    elif kind=='rig':
        h=19+k%7
        lattice(h,3.7,.65,5 if lite else 8)
        if not solid:
            box(-2.4,2.4,-2.4,2.4,h*.61,h*.61+.23,1)
            tube((0,0,0),(0,0,h),.16,8)
            box(-1,1,-.56,.56,h+.31,h+1.1,4)
    elif kind=='tank':
        r=min(A,B)*.975
        h=H*.78 if size else H*(.57+.042*(k%6))
        silo(0,0,r,h,5 if k%3 else 2,3 if k%2 else 1)
        if not solid:
            silo(0,0,r*1.012,h+.21,8,7,h-.13)
            silo(0,0,r*.99,h+min(1.4,r*.14),metal,7,h+.22,.28*r)
            if not lite:
                for z in (.27,h*.48):silo(0,0,r*1.007,z+.11,1,7,z)
                for x in (-.38,.38):box(x-.045,x+.045,-r-.21,-r-.09,-.1,h+1,0)
                for z in np.arange(.3,h+.98,.48):box(-.38,.38,-r-.21,-r-.13,z,z+.05,8)
                for i in range(16):
                    def p(j,z):return (r*.95*math.cos(j*math.pi/8),r*.95*math.sin(j*math.pi/8),h+z)
                    tube(p(i,.28),p(i,1.16),.053,4)
                    tube(p(i,1.16),p(i+1,1.16),.05,4)
    elif kind=='shed':
        h=H*.81
        box(-A,A,-B,B,-.65,h,metal,0)
        base=rectangle(np.zeros(2),np.array([1.,0.]),A,B)
        ridge=rectangle(np.zeros(2),np.array([1.,0.]),A,.05)
        for j in range(4):
            i=(j+1)%4
            a.q([(*base[j],h),(*base[i],h),(*ridge[i],H),(*ridge[j],H)],0,paint if j%2==0 else metal)
        lid(a,ridge,H,paint)
        if not solid:
            for side in (-1,1):
                y=B*side
                for i in range(max(1,int(A/5))):
                    x=-A+(i+.5)*2*A/max(1,int(A/5))
                    box(x-1.93,x+1.93,y-.06,y+.06,0,h*.68,paint,5)
                box(-A+.18,A-.18,y-.07,y+.07,h*.74,h*.95,7,4)
            a.panel(-2,2,B+.1,h+.07,h+.86,9,7)
            for x in np.arange(-A+.2,A,4):
                for y in (-B,B):box(x-.09,x+.09,y-.11,y+.11,-.1,h,1)
            for side in (-1,1):
                a.wall((side*A,0.),(0.,side))
                for z in (h*.28,h*.66):
                    for j in range(max(1,round(B/4))):
                        w=2*B/max(1,round(B/4))
                        a.panel(j*w-B+.28,(j+1)*w-B-.28,.045,z,z+h*.18,4,7)
            a.wall((0.,0.),(1.,0.))
    elif kind in ('pipe','rack','fence'):
        count=max(1,math.ceil(A*2/(3.2 if kind=='fence' else 7)))
        for i in range(count+1):
            x=A*(2*i/count-1);z=dz*x/(2*A)
            box(x-.092,x+.092,-.10,.10,z-.62,z+1.94,1)
            if kind!='fence':box(x-.15,x+.15,-B,B,z+1.44,z+1.63,1)
        if kind=='fence':
            for j in range(count):
                l=A*(2*j/count-1);r=l+A*2/count
                for y in (-.05,.05):
                    f=[(x,y,z+dz*x/(2*A)) for x,z in ((l,-.16),(r,-.16),(r,1.86),(l,1.86))]
                    a.q(f if y<0 else f[::-1],0,3 if k%3 else 8)
        else:
            for y in ((0,) if kind=='pipe' else (-1.27,-.43,.43,1.27)):
                tube((-A,y,2-dz/2),(A,y,2+dz/2),.42,metal if y<=0 else 3,6 if lite else 8)
                if not lite:tube((-.13,y,2),(.13,y,2),.48,0,8)
    elif kind=='plant':
        box(-12,12,-7,7,-.65,.24,8,11)
        for i,(x,y,h) in enumerate([(-8,2,21),(-2,2,14),(4,2,18),(9,2,11)]):
            silo(x,y,1.85,h,metal,1)
            if solid:continue
            for j in range(4, int(h),5):silo(x,y,2.14,j+.27,3,7,j)
            for dp in (-.48,.48):
                tube((x+dp,2,h),(x+dp,2,h+1.6),.27,2,6)
                tube((x+dp,2,h+1.6),(x+dp,-4+dp,h+1.6),.27,2,6)
                tube((x+dp,-4+dp,h+1.6),(x+dp,-4+dp,3+dp),.27,2,6)
        for dp in (-.48,.48):tube((-11,-4+dp,3+dp),(11,-4+dp,3+dp),.35,2,6)
        for x in (-10,-5,0,5,10):box(x-.19,x+.19,-5,-3,.2,2.41,0)
        if not solid:
            for z in (5,9):
                tube((-8,2,z),(9,2,z),.31,3,6)
            box(-10,11,4.04,5.4,5.1,5.37,4)
            for x in (-9,-3,3,10):box(x-.1,x+.1,4.29,4.51,.2,5.2,0)
    elif kind=='flare':
        lattice(23,2.25,.62,5)
        silo(0,0,.45,33,0,7)
        silo(0,0,.72,34,9,7,32.2)
    elif kind=='stack':
        for j in range(6):
            silo(0,0,2.8-j*.27,5.5*(j+1),3 if j%2 else 5,1,5.5*j if j else -.7,2.8-(j+1)*.27)
        silo(0,0,1.23,33.66,12,7,33)
    elif kind=='grid':
        box(-8,8,-6,6,-.5,.24,8,11)
        for x in (-5,0,5):
            box(x-1.55,x+1.55,-1.9,1.9,.24,3.12,6,0)
            if solid:continue
            for y in (-4,4):box(x-.12,x+.12,y-.12,y+.12,.2,8.4,8)
            box(x-.14,x+.14,-4.4,4.4,8.1,8.4,8)
            for y in (-1.3,0,1.3):
                silo(x,y,.19,4.6,1,7,3.12)
                if not lite:
                    for z in (3.4,3.8,4.2):silo(x,y,.32,z+.14,5,7,z)
                tube((x,y,4.6),(x,y,8.2),.045,0)
        if not solid:
            for y in (-1.3,0,1.3):tube((-5,y,8.25),(5,y,8.25),.075,0)
    elif kind=='containers':
        for i in range(3):
            for j in range(4):
                x=i*6.42-9.65;y=j*2.75-5.5
                for n in range(1+((k+i*13+j*19)%3)):
                    z=n*2.6
                    box(x,x+6.09,y,y+2.44,z if n else -.45,z+2.58,(3,6,10,8,9)[(k+i+j*3+n)%5],8)
    elif kind=='crane':
        for x in (-6,6):
            for y in (-4,4):
                tube((x,y,-.8),(x*.74,y*.86,17),.81,4)
                box(x-1.1,x+1.1,y-.81,y+.81,-.52,1.5,0)
                tube((x,y,1),(x*.1,y*.86,16),.26,4)
        box(-13,13,-4.1,4.1,16.5,17.8,4)
        if not solid:
            for y in (-3.5,3.5):
                tube((-4,y,17),(-2,y,29),.47,4)
                tube((-2,y,29),(5,y,17),.39,4)
                for x in (-13,13):tube((-2,y,29),(x,y,17.6),.11,0)
            box(-3,.2,-2,2,18,21,6,0)
            box(3,6,-4,-1,13.8,16.4,7,4)
            for x in (8,10):tube((x,0,17),(x,0,9),.07,0)
            box(7,11,-1,1,8.6,9,4,6)
    p,t,idx=zip(*a.faces)
    xyz=np.array(p,float)
    xyz[:,:,:2]=xyz[:,:,:2]@np.array([u,[-u[1],u[0]]])+c
    xyz[:,:,2]+=g
    if solid:m.quads(xyz,np.zeros((len(t),4,2)),np.zeros(len(t),np.int64),[tok])
    else:m.quads(xyz,gehomes.UV[list(t)],np.array(idx,np.int64),[(mats.index(material),tuple(bytes.fromhex(x))+(255,)) for x in colors])
