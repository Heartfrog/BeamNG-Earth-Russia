"""Moldovan abbey, parish and cultural hall models. Local X runs along each site."""
from functools import lru_cache
import math
import numpy as np
import mdnorth,moldova,chisinau
from mdcentral import Kit,arch,cross

# Use the same tile owner and overlap removal as other Moldovan landmarks.
@lru_cache(1)
def data():return mdnorth.read('md_culture')

@lru_cache(1)
def index():
    cells={}
    for i,kind,y,x,angle,w,d in data()[0]:
        key=kind+'_'+str(i)
        H=18 if kind=='gate' else 57 if kind=='curchi' else 39 if kind=='hincu' else 27 if kind=='george' else (
            12 if kind in ('hall','wing') else max(6,min(28,.96*w)))
        cells.setdefault((int(y*50),int(x*50)),{})[key]=(y,x,angle,w,d,H)
    return cells

def nearby(frame,box):
    x0,y0,x1,y1=box
    lat,lon,_=frame.enu_to_geodetic(np.array([x0-225,x1+225]),np.array([y0-225,y1+225]),0.)
    for i in range(int(min(lat)*50)-1,int(max(lat)*50)+2):
        for j in range(int(min(lon)*50)-1,int(max(lon)*50)+2):
            yield i,j

@lru_cache(2048)
def domestic(y,x,angle,w,d):
    a=math.radians(angle)
    v=np.array([[u*w,v*d] for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))])
    dy,dx=(v@np.array([[math.sin(a),math.cos(a)],[math.cos(a),-math.sin(a)]])).T
    return moldova.zone(y,x) and moldova.inside(y+dy/111120,x+dx/(111320*math.cos(math.radians(y))))

def sites(items,frame,box,own,elev,plan):
    table={key:p for cell in nearby(frame,box) for key,p in index().get(cell,{}).items()
           if domestic(*p[:5])}
    if not table:return items
    return chisinau.sites(items,frame,box,own,elev,plan,table,'md_culture')

def drum(a,x,y,z,r,h,wall,metal,style=0):
    # Ring, drum, curved cap, lantern and finial.
    a.turn(x,y,[(z,r,wall),(z+h*.08,r*1.07,1),(z+h*.13,r*1.07,1),
        (z+h*.16,r*.9,wall),(z+h*.45,r*.9,wall),(z+h*.49,r*1.05,1)],16)
    if not a.lite and r>1.1:
        o,u=a.a,a.u
        for i in range(8):
            t=math.tau*i/8
            v=u*math.cos(t)+np.array([-u[1],u[0]])*math.sin(t)
            a.wall(o+np.array([x*u[0]+y*u[1],x*u[1]-y*u[0]])+np.array([v[1],-v[0]])*r*.912,v)
            arch(a,0,.01,z+.18*h,r*.31,h*.225,1,4)
        a.wall(o,u)
    crown=[(.49,1.09),(.63,1.),(.74,.77),(.81,.38)] if style==0 else (
        [(.49,.81),(.58,.99),(.66,.97),(.74,.61),(.83,.23)] if style==1 else
        [(.49,1.12),(.52,1.04),(.82,.16)])
    a.turn(x,y,[(z+h*t,r*R,metal) for t,R in crown]+[(z+.85*h,r*.21,metal),
        (z+.92*h,r*.21,1),(z+.94*h,r*.28,metal),(z+h,.09*r,metal)],16)
    cross(a,x,y,z+h,.115*h)

def hip(a,x,y,W,D,z,h,col):
    # Ridge parallel to local X.
    ridge=max(.048,W*.5-D*.38)
    for s in (-1,1):
        def p(dx,dy,dz):return a.pt(x+dx,y+dy,z+dz)
        a.q([p(-W/2,s*D/2,0),p(W/2,s*D/2,0),p(ridge,0,h),p(-ridge,0,h)][::s],7,col)
        a.q([p(s*W/2,D/2,0),p(s*W/2,-D/2,0),p(s*ridge,-.025,h),p(s*ridge,.025,h)][::s],7,col)

def facade(a,L,z,Z,n,wall,entry=False):
    w=L/n
    for i in range(n):
        x=(i+.5)*w-L/2
        a.panel(x-w*.5,x+w*.5,0,z,Z,28,wall)
        door=entry and i==n//2
        if not a.lite:
            a.block(x-w*.5+.17,.12,.37,.29,z,Z,1)
            a.block(x-w*.5+.17,.17,.56,.39,Z-.58,Z-.25,1)
        sill=z+(.08 if door else .24*(Z-z))
        width=min(w*.56,2.14 if door else 1.55)
        if a.lite:a.panel(x-width/2,x+width/2,.05,sill,Z-1.08,7,13 if door else 4)
        else:
            arch(a,x,.059,sill,width,Z-sill-1.03,1,13 if door else 4)
            a.block(x,.092,.074,.11,sill,Z-1.07,2 if door else 1)
            if not door:a.block(x,.133,width,.09,Z-2.1,Z-2.,1)
    a.block(0,.12,L+.25,.53,Z-.29,Z+.08,1)
    a.block(0,.04,L+.17,.25,z-.27,z+.17,14)

def parish(a,kind,k,solid):
    # The bell tower stands at the west end. Keep chapel ridges low.
    chapel=kind=='chapel'
    old=kind=='dormition'
    wall={'summer':1,'dormition':9,'winter':0}.get(kind,(0,1,9,0,1)[k%5])
    roof={'summer':3,'dormition':5,'winter':15}.get(kind,(3,15,5,10,16)[k//7%5])
    cap=6 if k%4==1 and not old else roof
    a.block(-.4,0,18.9,8.6,-4,6.45,wall,28)
    a.turn(8,0,[(-4,3.8,wall),(6.31,3.8,wall)],16)
    if not chapel:a.block(2.35,0,6.2,11.22,-4,6.8,wall,28)
    if not chapel and not old:a.block(-9,0,5.2,6.,-4,10.38,wall,28)
    if solid:return
    hip(a,-.4,0,19.5,9.28,6.46,2.43,roof)
    a.turn(8,0,[(6.31,4.02,roof),(7.88,.55,roof)],16)
    for j,L in enumerate(a.sides(-.4,0,18.95,8.67)):
        if j<2:facade(a,L,.44,6.43,6,wall)
        elif j==3 and (chapel or old):facade(a,L,.44,6.43,3,wall,True)
    if not chapel:
        for j,L in enumerate(a.sides(2.35,0,6.24,11.28)):
            if j<2:facade(a,L,.46,6.78,3,wall)
        hip(a,2.35,0,6.68,11.69,6.81,2.01,roof)
    drum(a,2.35,0,7.36,2.19 if chapel else 3.15,6.36 if chapel else 8.3,wall,cap,2 if old else k%2)
    if old:
        drum(a,-5.2,0,7.76,1.69,5.46,wall,roof,2)
        return
    if chapel:return
    for j,L in enumerate(a.sides(-9,0,5.28,6.08)):
        facade(a,L,.36,6.5,1,wall,j==3)
        arch(a,0,.054,7.13,1.92,2.58,1,11)
        for s in (-1,1):a.block((L*.5-.32)*s,.05,.49,.32,6.51,10.15,1)
    a.block(-9,0,5.89,6.61,10.02,10.5,1)
    drum(a,-9,0,10.51,2.8,8.04,wall,cap,2 if k%3 else 1)

def cathedral(a,kind,solid):
    red=kind=='curchi'
    metal=15 if red else 6 if kind=='hincu' else 3
    wall=16 if red else 1
    for w,d,H in ((23.3,8.16,8.45),(11.8,14.94,9.36)):
        a.block(0,0,w,d,-3,H,wall,28)
        if solid:continue
        for j,L in enumerate(a.sides(0,0,w+.08,d+.08)):
            if (w>20 and j>=2) or (w<20 and j<2):
                facade(a,L,.5,H,3,wall,True)
                a.block(0,.16,L+.54,.69,H-.68,H-.45,1)
                for s in (-1,1):
                    a.block(s*L*.214,.48,.57,.66,.25,H-.49,1)
                    a.block(s*L*.214,.48,.82,.86,H-1.02,H-.47,1)
                if not a.lite:arch(a,0,.11,H-.28,L*.42,L*.25,1,wall)
            elif w>20:facade(a,L,.56,H,7,wall)
        hip(a,0,0,w+.6,d+.63,H+.08,2.26,metal)
    if solid:return
    for i in (-1,1):
        for j in (-1,1):
            x=i*5.26;y=j*5.31
            a.turn(x,y,[(-2,1.84,wall),(8.75,1.84,wall),(9.05,2.03,1)],12)
            drum(a,x,y,9.,1.85,6.47,wall,metal,1)
    drum(a,0,0,9.55,5.25,13.34,wall,metal,0)

def gateway(a,solid):
    # Keep the access road and its west-side turn clear below the upper span.
    for side in (-1,1):
        x=side*6.65
        a.block(x,.48,4.1,4.14,-3,7.03,16,28)
        if not solid:
            a.block(x,.48,4.36,4.45,.05,.64,9)
            a.block(x,.48,4.52,4.52,6.36,6.83,1)
            for j,width in enumerate(a.sides(x,.48,4.19,4.2)):
                if j<2:arch(a,0,.02,.67,1.85,3.85,1,13)
                for k in (-1,1):a.block(k*1.84,.09,.37,.18,.66,6.41,1)
    a.block(0,.48,17.42,4.18,6.92,8.63,16,28)
    if solid:return
    a.block(0,.48,17.7,4.64,8.37,8.76,1)
    hip(a,0,.48,17.98,4.99,8.77,1.58,15)
    a.block(0,.48,4.11,4.1,8.71,12.92,16,28)
    for j,L in enumerate(a.sides(0,.48,4.23,4.23)):
        arch(a,0,.035,10.02,1.34,2.49,1,11)
        for k in (-1,1):a.block(1.86*k,.06,.36,.33,9.76,12.82,1)
    a.block(0,.48,4.42,4.42,12.66,13,1)
    drum(a,0,.48,12.94,2.,4.1,16,15,1)

def sun(a,x,z,r):
    for i in range(16):
        def p(t,R):return a.pt(x+r*R*math.cos(t*math.tau/16),.143,z+r*R*math.sin(t*math.tau/16))
        a.q([p(i,.12),p(i+.17,.74),p(i+.54,1.),p(i+.95,.36)],7,(6,7,10,9)[i%4])

def hall(a,w,d,h,wing,k,solid):
    wall=(1,9,14,1)[k%4]
    a.block(0,0,w,d,-3,h,wall,28)
    if solid:return
    for j,L in enumerate(a.sides(0,0,w+.08,d+.08)):
        bays=min(32,max(3,round(L/(2.86 if wing else 3.92))))
        W=L/bays
        if wing:
            for f in range(2):
                for i in range(bays):
                    x=(i+.5-bays/2)*W
                    z=f*h*.5
                    if W>1.36:
                        if f==0 and not j:arch(a,x,.09,z+.16,W*.66,h*.43,9,13 if i==bays//2 else 4)
                        else:a.panel(x-W*.24,x+W*.24,.08,z+.78,z+h*.5-.54,4)
            a.block(0,.04,L,.28,h*.47,h*.51,1)
            continue
        pattern=not j and L>17 and bays>=5
        for i in range(bays):
            x=(i+.5-bays/2)*W
            if pattern and i in (0,bays-1):
                a.panel(x-W*.48,x+W*.48,.061,.31,h-.56,7,(15,16,3)[k%3])
                if not a.lite:sun(a,x,h*.54,min(W*.44,h*.28))
                continue
            entry=not j and abs(i-(bays-1)*.5)<1.38
            a.panel(x-W*.38,x+W*.38,.057,.27 if entry else 1.13,h*.47,10 if entry else 8)
            a.panel(x-W*.38,x+W*.38,.065,h*.53,h-.82,8,8)
            a.block(x-W*.45,.18,.26,.38,.15,h,1)
        if not j:
            if L>16 and k%3:
                for x in np.linspace(-L*.27,L*.27,6):
                    a.block(x,.87,.37,.52,-.24,h-.48,1)
                a.block(0,.68,L*.63,1.48,h-.64,h-.21,9)
            a.block(0,.65,L*.64,1.54,h*.46,h*.53,14)
            for x in (-L*.29,L*.29):a.block(x,1.11,.34,.36,-.22,h*.46,1)
    if wing:hip(a,0,0,w+.67,d+.76,h,2.53,3 if k%2 else 5)
    else:
        a.block(0,0,w+.49,d+.49,h-.36,h+.13,5)
        a.block(0,-d*.13,w*.65,d*.47,h+.12,h+2.22,14,28)
        a.block(0,-d*.13,w*.65+.42,d*.47+.33,h+2.2,h+2.46,5)

def model(m,s,g,lite,mats,tok=None):
    kind,num=s.md_culture.split('_')
    k=int(num);a=Kit(lite)
    a.wall(np.zeros(2),np.array([1.,0.]))
    u=s.ring[1]-s.ring[0];w=np.linalg.norm(u);u=u/w
    d=np.linalg.norm(s.ring[2]-s.ring[1])
    solid=tok is not None
    if kind=='gate':
        gateway(a,solid)
        scale=[1,1,1]
    elif kind in ('hall','wing'):
        hall(a,w,d,6.8 if kind=='wing' else min(12.,max(6.5,w*.29)),kind=='wing',k,solid)
        scale=[1,1,1]
    elif kind in ('curchi','hincu','george'):
        cathedral(a,kind,solid)
        scale=[w/24,d/16,s.height/24.42]
    else:
        parish(a,kind,k,solid)
        scale=[w/24,d/(9.5 if kind=='chapel' else 12),s.height/(14.5 if kind=='chapel' else 19.98)]
    p,t,c=zip(*a.faces)
    pts=np.asarray(p)*scale
    pts[:,:,:2]=pts[:,:,:2]@np.array([u,[-u[1],u[0]]])+s.ring.mean(0)
    pts[:,:,2]+=g
    a.faces=list(zip(pts,t,c))
    a.flush(m,mats,tok)
