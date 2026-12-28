"""Moldova. Shared street modules with local texture, roof and shop variants."""
import sys,math
import numpy as np
import kzhighart,geroads,kgstreetart as kg,kzstreetart as kz,tmstreetart as tm,moldova
from geroadart import Job
MAT='bne_md_street'
SIZE={**kg.SIZE,'glass':tm.SIZE['glass'],'concrete':tm.SIZE['concrete'],'banner':tm.SIZE['banner'],
      'market':kz.SIZE['market'],'auto':(7.9,3.7,4.6),'dining':kz.SIZE['tea'],'pastry':kz.SIZE['tea'],
      'grocery':kz.SIZE['store'],'bakery':kz.SIZE['kiosk'],'pharmacy':kz.SIZE['kiosk'],
      'fountain':(1.78,.81,2.65),'bins':(3.7,.86,1.72),'flowers':(3.3,.65,.76),'pipe':(11.,.24,3.25)}
LIGHT={'fascia','flowers'}
UV=tm.UV.copy()
COLORS=tm.COLORS.copy()
for i,c in enumerate('faf8f0 255e93 f6be36 293944 92bdc4 17685c b8392c f9e8cc 774730 65944b 7a8386 359ba0 eb7833 3a2f32 c9c0b0 365832 be342c 14609c 168162'.split()):COLORS[i]=c
# The shared kit aliases cells 60 and 61. Restore the ordinary grid on page two.
UV[35:]=kz.UV
UV[35:,:,1]*=.5
MURALS=kg.MURALS
EAST=1<<32
RUSSIAN=dict(zip([8,9,*range(12,20),*range(35,41)],range(43,59)))
RUSSIAN.update({20+i:59+i%8 for i in range(12)})

def draw(a,j,solid):
    east=j.seed>=EAST
    j=j._replace(seed=j.seed%EAST)
    name,c,u,z,w,rise,idx,k=j
    a.wall(c,u)
    W=w*.5
    def box(x,X,y,Y,z,Z,col=0,t=7):a.box(x,X,y,Y,z,Z,t,col,True)
    start=len(a.faces)
    mapping={}
    if name=='fountain':
        if solid:
            box(-.58,.58,-.58,.58,-.19,.95)
            return
        moldova.well(a,c,u,w,1.53,k,0.)
        palette={0:14,1:8,2:7,3:3,4:0,5:(1,6,5,11)[k%4],6:8,7:3,11:4,12:10}
        a.faces[start:]=[(q,{28:0,11:7,20:3}.get(t,t),palette[i]) for q,t,i in a.faces[start:]]
    elif name=='flowers':
        if solid:return
        box(-W,W,-.62,.62,-.24,.25,14,0)
        box(-W+.09,W-.09,-.54,.54,.25,.28,13)
        for i in range(7):
            x=(i-3)*.44
            box(x-.215,x+.215,-.49,.49,.28,.44,15 if i%2 else 9)
            for m in (-1,1):
                X=x+m*.065
                h=.53+.037*((k+i*m)%4)
                col=(6,0,2,12)[(k+i)%4]
                if a.lite:box(X-.14,X+.14,m*.23-.135,m*.23+.135,.42,h,col)
                else:
                    for n in range(6):
                        def petal(t,r,H):
                            v=t*math.pi/3
                            return a.pt(X+math.cos(v)*r,m*.23-math.sin(v)*r,H)
                        a.q([petal(n,.073,.40),petal(n+1,.073,.40),petal(n+1,.16,h),petal(n,.16,h)],7,col)
                        a.q([petal(n,.16,h),petal(n+1,.16,h),petal(n+1,.051,h+.037),petal(n,.051,h+.037)],7,col)
                    box(X-.051,X+.051,m*.23-.051,m*.23+.051,h+.006,h+.047,2)
    elif name=='bins':
        if solid:
            box(-W,W,-.72,.58,-.2,1.28)
            return
        box(-W,W,-.85,.85,-.21,.09,14,0)
        box(-W,W,-.8,-.71,.09,1.58,10,0)
        for side in (-1,1):
            x=side*(W-.055)
            box(x-.05,x+.05,-.71,.65,.09,1.19,10,0)
        for i in range(3):
            x=(i-1)*1.13;col=(5,1,2) [i] if k%2 else 15
            box(x-.47,x+.47,-.53,.45,.21,1.13,col)
            box(x-.51,x+.51,-.59,.5,1.13,1.25,3)
            box(x-.17,x+.17,.45,.48,.72,.95,7)
            for side in (-1,1):
                X=x+side*.37
                box(X-.062,X+.062,-.31,.32,.09,.22,3)
                if not a.lite:box(X-.03,X+.03,.45,.49,.32,1.06,col)
    elif name=='pipe':
        for x in (-W+.13,0,W-.13):
            box(x-.056,x+.056,-.12,-.008,-.33,2.88,10)
            if not solid:box(x-.098,x+.098,-.17,.15,2.74,2.82,2)
        if solid:
            box(-W,W,-.08,.12,2.83,3.)
            return
        for i in range(8):
            def pt(x,n):
                t=n*math.pi/4
                return a.pt(x,.04+.094*math.cos(t),2.92+.094*math.sin(t))
            a.q([pt(-W,i),pt(W,i),pt(W,i+1),pt(-W,i+1)],7,2)
        for side in (-1,1):
            x=(W-.09)*side
            box(x-.09,x+.09,-.05,.13,.32,2.99,2)
            for h in (.25,1.12,2.69):box(x-.109,x+.109,-.07,.15,h,h+.08,8)
    elif name=='auto':
        box(-W,W,-3.6,3.42,-.35,3.83,14,0)
        if solid:return
        box(-W,W,-3.7,3.64,3.83,4.06,3)
        for x in (-1.87,1.87):
            box(x-1.64,x+1.64,3.42,3.48,-.18,3.18,3)
            box(x-1.53,x+1.53,3.48,3.51,-.14,3.1,1 if k%2 else 10)
            for i in range(1,9):box(x-1.53,x+1.53,3.51,3.53,i*.35,i*.35+.035,3)
            for dx in (-.94,0,.94):box(x+dx-.39,x+dx+.39,3.53,3.55,1.83,2.22,4,4)
        box(-2.6,2.6,3.58,3.65,3.24,4.28,6)
        a.panel(-2.54,2.54,3.664,3.29,4.22,38)
    elif name=='banner':
        box(-.07,.07,-.068,.068,-.33,5.59,3)
        if solid:return
        for h in (2.48,5.47):box(-W,W,-.08,.08,h,h+.075,2)
        for s in (-1,1):a.panel(-W*s,W*s,s*.083,2.55,5.47,42)
    elif name in ('dining','pastry','market','grocery','fruit'):
        typ={'dining':'tea','pastry':'tea','grocery':'store'}.get(name,name)
        kz.draw(a,j._replace(kind=typ),solid)
        if name=='pastry':mapping={12:35}
        if name=='grocery':mapping={8:36,18:36}
        if name=='market':mapping={14:19,19:36}
        if name=='fruit':mapping={19:15}
    elif name in ('pharmacy','kiosk','bakery'):
        kg.draw(a,j._replace(kind='kiosk'),solid)
        mapping=dict.fromkeys((8,9,17),{'pharmacy':9,'kiosk':8,'bakery':17}[name])
    elif name in ('concrete','glass'):
        tm.draw(a,j,solid)
        # Replace the inherited poster with a local campaign.
        if name=='glass':mapping={t:20+k%12 for t in tm.ADS}
    else:kg.draw(a,j,solid)
    if not solid and name in ('mosaic','wing'):
        # Close the gap between the cast slab and the sloping roof skin.
        for side in (-1,1):
            x=side*(W-.124)
            top=2.91 if name=='wing' else 2.57
            box(x-.053,x+.053,-.65,.49,2.55,top,14,0)
            x=side*W*.56
            box(x-.045,x+.045,-.66,.49,2.55,2.76 if name=='wing' else 2.81,14,0)
    if not solid and name in ('market','fruit'):
        # Clear the eaves even at shallow camera angles.
        top=3.36 if name=='market' else 2.27
        for i in range(start,len(a.faces)):
            q,t,color=a.faces[i]
            if t in (14,15,19):
                pts=np.array(q)
                # Give the lettering enough height to read at driving speed.
                pts[:,2]=top+1.68*(pts[:,2]-pts[:,2].max())
                a.faces[i]=(pts,t,color)
        d=SIZE[name][1]
        for s in (-1,1):
            y=s*(d-.09)
            box(-W,W,y-.069,y+.069,top-.79,top+.02,8,6)
    if not solid and name=='dining':
        for i in range(start,len(a.faces)):
            q,t,color=a.faces[i]
            if t==6 and color==5:a.faces[i]=(q,t,6)
        for x in (-2.62,2.62):
            box(x-.52,x+.52,3.09,3.36,.84,.99,15)
            for dx in (-.34,0,.34):box(x+dx-.11,x+dx+.11,3.11,3.35,.99,1.14,6 if dx else 0)
    if mapping or east:
        for i in range(start,len(a.faces)):
            q,t,color=a.faces[i]
            t=mapping.get(t,t)
            a.faces[i]=(q,RUSSIAN.get(t,t) if east else t,color)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)

def attach(bld,jobs,box):
    return geroads.attach(bld,jobs,box,kit=sys.modules[__name__])
