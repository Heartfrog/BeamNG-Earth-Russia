"""Sparse rural house replacements. Keep the original wall footprint and yard collision."""
import zlib
import numpy as np
import arcade,russian

MAT='bne_decay'
UV=np.array([[((i%4*512+4+504*x)/2048,1-(i//4*512+508-504*y)/1024)
              for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(8)])
RATES={'Carpathians':21,'South':18,'Coast':13,'Polissia':14,'Podillia':13,
       'Belarus':10,'Karelia':12,'Siberia':11}

def pick(s):
    seed=russian.seed(s)
    chance=zlib.crc32(f'ruin/{seed}'.encode())%1000
    if chance>=RATES.get(s.ru_zone,7):return None
    stone=72 if s.ru_zone in ('South','Coast','BlackSea','Podillia') else 24 if s.ru_zone in ('Carpathians','Karelia','Polissia','Siberia') else 45
    return int(zlib.crc32(f'masonry/{seed}'.encode())%100<stone)

def prepare(items,frame,box):
    for s,_,_ in items:s.decay=None
    if not items or len(items)>45 or any((s.floors or 0)>2 for s,_,_ in items):return
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    if not russian.older_area(float(lat),float(lon)) or not russian.interior(frame,box):return
    eligible=[]
    for s,lo,hi in items:
        if not s.ru_site or (s.ru_zone or '').startswith('GE_') or s.cls not in ('house','detached','residential','dacha','cabin','bungalow'):continue
        if s.floors!=1 or not 2.3<=s.height<=4.2 or hi-lo>1.1 or len(s.ring)!=4:continue
        if s.shop or s.holes or s.min_h or s.portal or s.deck or s.fr_house or s.steeple or s.historic:continue
        if s.roof not in ('flat','gabled','hipped','skillion') or s.windows is False:continue
        if isinstance(s.rural,tuple) and (s.rural[2]>4.5 or s.rural[3]):continue
        e=np.roll(s.ring,-1,axis=0)-s.ring
        L=np.linalg.norm(e,axis=1)
        if min(L)<4.3 or max(L)>15 or L[0]*L[1]>145:continue
        u=e/L[:,None]
        if np.max(np.abs((u*np.roll(u,1,axis=0)).sum(1)))>.14:continue
        variant=pick(s)
        if variant is not None:eligible.append((russian.seed(s),s,variant))
    if eligible:
        _,s,variant=min(eligible,key=lambda row:row[0])
        s.decay=variant

def draw(m,s,ring,z0,top,lite,materials):
    k=russian.seed(s)
    wall=s.decay
    g=top-s.height
    a=arcade.Kit(lite)
    r=np.asarray(ring)
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    j=int(lengths.argmax())
    front=s.front if s.front in range(4) else j
    for i,L in enumerate(lengths):
        a.wall(r[i],edges[i]/L)
        n=max(2,round(L/2.7))
        a.panel(0,L,0,z0,g+.18,1,1)
        for b in range(n):
            x=b*L/n;X=(b+1)*L/n;c=(x+X)/2
            a.panel(x,X,0,g+.18,top,wall)
            if i==front and b==n//2:
                a.panel(c-.56,c+.56,.035,g-.05,g+2.09,6)
            elif (k+i+b)%5 or i==front:
                a.panel(c-.56,c+.56,.038,g+.72,g+1.96,4+(k+i+b)%2)
                if not lite:
                    a.box(c-.64,c+.64,0,.14,g+.64,g+.72,7)
        if not lite:a.box(0,L,0,.08,top-.14,top,7)
    A,B,C,D=np.roll(r,-j,axis=0)
    ridge=[(A+D)/2,(B+C)/2]
    h=min(2.45,min(lengths)*(.25 if wall else .37))
    # Dark loft floor beneath the missing roofing, with closed gable ends.
    a.q([(*p,top-.16) for p in (A,B,C,D)],7,2)
    for x,y,peak in ((B,C,ridge[1]),(D,A,ridge[0])):
        a.q([(*x,top),(*y,top),(*(peak+(y-x)*.002),top+h),(*(peak+(x-y)*.002),top+h)],wall)
    if wall:
        axis=(B-A)/lengths[j]
        a.wall(ridge[0]+(ridge[1]-ridge[0])*.19,axis)
        cap=top+h+.72
        a.box(-.34,.34,-.3,.3,top-.12,cap,1,0,True)
        a.box(-.39,.39,-.35,.35,cap,cap+.13,1,1,True)
    gap=2+k%3
    for side,(x,y,left,right) in enumerate(((A,B,*ridge),(C,D,*ridge[::-1]))):
        def point(i,t):
            f=i/8
            sag=max(0,1-abs((8-i if side else i)-gap-1)/2.5)
            xy=(x*(1-f)+y*f)*(1-t)+(left*(1-f)+right*f)*t
            return (*xy,top+h*t*(1-.43*sag))
        for i in range(8):
            missing=(gap<=i<gap+2) if not side else (i==7-gap)
            if missing:
                if not lite:
                    for f in (i+.06,i+.57):
                        a.q([point(f,0),point(f+.09,0),point(f+.09,1),point(f,1)],7)
                continue
            end=.62 if (i+side+k)%7==0 else 1
            sheet=2+int((k+i+side)%4==0 or wall and i%3==0)
            if not wall and (i+k)%4!=0:sheet=0
            a.q([point(i,0),point(i+1,0),point(i+1,end),point(i,end)],sheet)
    p,t,c=zip(*a.faces)
    m.quads(np.asarray(p,float),UV[[7 if i==51 else i for i in t]],np.asarray(c,np.int64),
            [(materials.index(MAT),col+(255,)) for col in ((255,255,255),(142,136,125),(65,61,56))])
