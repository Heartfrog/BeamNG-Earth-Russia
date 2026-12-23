"""Street-facing classical bays. Coordinates are approximate centre anchors, radii in km."""
import math
import numpy as np
from works import UV,Kit
MAT='bne_heritage'
PAINT='eac179 a7c9b4 dba292 aac4d4 e9ce9b ecc6ad b4c9cc d7be91'.split()
CENTRES=((55.753,37.621,4.3),(59.933,30.322,4.8),(43.117,131.887,1.55),
 (56.327,44.002,2),(55.792,49.114,1.8),(57.626,39.893,1.6),(56.838,60.606,1.4),
 (52.283,104.29,1.7),(56.486,84.95,1.6),(53.19,50.095,1.7),(47.22,39.72,1.6),
 (51.53,46.03,1.6),(58.52,31.28,1.25),(54.51,36.26,1.3),(64.54,40.52,1.1),
 (56.13,40.406,1.3),(56.86,35.91,1.5),(57.82,28.33,1.2),(48.47,135.061,1.4))
def district(lat,lon,year):
    if lat is None or lon is None or (year and year>=1930):return False
    return any(((lat-y)*111)**2+((lon-x)*111*math.cos(math.radians(y)))**2<r*r for y,x,r in CENTRES)
def choose(s,lo,hi):
    if not getattr(s,'historic',False) or s.cls not in ('','building','residential','apartments','mixed_use','house','commercial','office','hotel','retail'):return False
    if not 2<=(s.floors or 0)<=7 or (s.shop and s.historic<3) or s.ps_yard is not None or s.plain or s.windows is False or s.deck or s.portal or s.steeple or s.min_h or hi-lo>4:return False
    if s.roof not in ('flat','hipped','gabled','mansard') or not 2.5<=s.height/s.floors<=5:return False
    r=s.ring
    if not 4<=len(r)<=80:return False
    e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    return 85<=area<=4600 and min(L)>.22 and max(L)>=8 and sum(L)*s.floors<2000 and (s.historic>=2 or int(s.seed*1000000007)%100<68)
def draw(m,s,r,z0,top,lite,materials):
    a=Kit(lite)
    seed=int(s.seed*1000000007)
    style=seed//100%5 if s.floors>=4 else seed//100%3
    if s.historic==3:style=5
    if s.historic==4:style=6
    colors=['fff8e9',PAINT[seed//300%8],'b7a996','ffffff','57504a']
    if style==5:colors[1]=('f0ceaa','acd0c1','e7b7a9','e4ce8d','b6c7d9')[seed%5]
    if style==6:colors[1]=('f3dbac','e4c68e','ead6bf','dad1b3')[seed%4]
    if s.historic==5:
        style=1
        colors[1]=('e8b899','efdda7','acd1c9','dbb3ac')[seed%4]
    if s.historic==6:
        style=4
        colors[1]=('f7e8c7','efe2ad','f4ecd9')[seed%3]
    if s.historic==7:
        style=3
        colors[0]='efd79c'
    if style==3:colors[1]='a75941'
    if style==4 and s.historic!=6:colors[1]='aac4b6'
    e=np.roll(r,-1,axis=0)-r
    edges=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and edges[s.front]>=8 else int(edges.argmax())
    H=s.height;z=top-H;h=H/s.floors
    for j,L in enumerate(edges):
        a.wall(r[j],e[j]/L)
        n=max(1,round(L/3.05))
        w=L/n
        a.panel(0,L,0,z0,z+.29,14)
        a.panel(0,L,0,z+h,top,0,1)
        for i in range(n):
            x=w*i;c=x+w/2
            a.panel(x,x+w,0,z+.29,z+h,1,0 if style!=2 else 1)
            if w<1.85:continue
            d=min(.95,w*.335)
            for f in range(s.floors):
                y=z+f*h
                door=j==front and not f and i==n//2
                arch=not f or (style==3 and f==1) or (style==4 and f==s.floors-1) or (style==1 and f==s.floors-1)
                t=9 if door else (6 if arch else 3)+(seed+7*i+j+f)%3
                sill=y+(.17 if arch else .19)*h
                head=y+.86*h
                a.panel(c-d,c+d,.06,z if door else sill,head,t,3)
                if j==front and style==3 and f>=1 and i%2==0:
                    a.box(x+.01,x+.19,0,.23,y,y+h,2,0)
                    if not lite:a.box(x,x+.26,0,.3,y+h-.22,y+h,0,0)
                if j==front and style==4 and f==s.floors-1 and i%3==1:
                    for step in range(3):
                        half=d+.32-step*.25
                        a.box(c-half,c+half,-.19,.26,top+step*.29,top+(step+1)*.29,0,1,True)
                if style==6 and j==front and i%2==0 and f>=1:
                    # Giant order pilasters with stepped bases and capitals.
                    a.box(x+.02,x+.33,.01,.31,y,y+h,0,0)
                    if f==1:a.box(x-.04,x+.39,0,.41,y+.08,y+.45,0,0)
                    if f==s.floors-1:a.box(x-.08,x+.43,0,.43,top-.86,top-.6,0,0)
                if lite or j!=front:continue
                if s.historic==5 and f==1 and i%3==1 and i!=n//2:
                    a.box(c-d-.08,c+d+.08,0,.85,sill-.25,sill-.1,0,0)
                    a.box(c-d-.08,c+d+.08,.8,.85,sill+.52,sill+.58,0,4)
                    for post in np.linspace(c-d,c+d,8):a.panel(post-.03,post+.03,.81,sill-.1,sill+.52,0,4)
                if style==4 and f>1 and i%3==1:
                    a.box(c-d-.12,c+d+.12,0,.66,sill-.22,sill-.08,0,0)
                    a.box(c-d-.12,c+d+.12,.57,.66,sill-.08,sill+.47,13,0,True)
                if not door:a.box(c-d-.08,c+d+.08,.01,.21,sill-.10,sill,0,0)
                if f==1 and not arch:
                    a.box(c-d-.09,c+d+.09,0,.24,head,head+.11,0,0)
                    if style!=2:
                        a.q([a.pt(c-d-.08,.23,head+.11),a.pt(c+d+.08,.23,head+.11),a.pt(c+.09,.23,head+.4),a.pt(c-.09,.23,head+.4)],0,0)
                if arch:a.box(c-.115,c+.115,.065,.18,head-.2,head+.08,0,0)
        if L<2:continue
        if j==front and s.historic==5:
            # Segmented street parapets over the otherwise continuous footprint.
            bays=max(1,round(L/10))
            for bay in range(bays):
                c=L*(bay+.5)/bays
                w=min(2.6,L/bays*.36)
                a.box(c-w,c+w,-.41,.16,top,top+.52,0,1,True)
                a.box(c-w-.07,c+w+.07,-.45,.19,top+.52,top+.66,0,0,True)
                for side in (-1,1):
                    x=c+side*(w-.14)
                    a.box(x-.14,x+.14,-.4,.18,top+.66,top+.95,0,0,True)
                a.box(c-.96,c+.96,-.36,.12,top+.66,top+1.53,0,1,True)
                a.box(c-1.06,c+1.06,-.42,.17,top+1.53,top+1.67,0,0,True)
                a.panel(c-.34,c+.34,.165,top+.71,top+1.46,6,3)
            for x in np.arange(.3,L-.2,.65):a.box(x-.08,x+.08,.12,.38,top-.53,top-.2,0,0)
            a.box(0,L,0,.44,top-.24,top+.05,0,0)
        if j==front and s.historic==6:
            a.box(0,L,0,.46,top-.32,top-.1,0,0)
            a.box(0,L,-.15,.16,top,top+.36,0,0,True)
            if L>=10:
                c=L/2
                a.box(c-2.8,c+2.8,-.18,.2,top+.36,top+.59,0,0,True)
                for y in (-.14,.14):
                    pts=[a.pt(c-2.72,y,top+.59),a.pt(c+2.72,y,top+.59),
                         a.pt(c+.15,y,top+1.45),a.pt(c-.15,y,top+1.45)]
                    a.q(pts if y>0 else pts[::-1],0,1)
                for side in (-1,1):
                    x=c+side*2.78
                    a.q([a.pt(x,-.18,top+.59),a.pt(x,.18,top+.59),
                         a.pt(c,.18,top+1.5),a.pt(c,-.18,top+1.5)][::side],0,0)
            for x in np.linspace(.21,L-.21,n+1):a.box(x-.1,x+.1,0,.24,z+.29,z+h-.13,0,0)
        if j==front and style==5:
            # A rhythm of stepped market-house gables along long frontages.
            bays=max(1,round(L/11))
            span=L/bays
            for bay in range(bays):
                mid=span*(bay+.5)
                for level in range(4):
                    radius=span*(.37-.075*level)
                    a.box(mid-radius,mid+radius,-.36,.18,top+level*.48,top+(level+1)*.48,0,1,True)
                    a.box(mid-radius-.05,mid+radius+.05,-.4,.25,top+(level+1)*.48-.09,top+(level+1)*.48,0,0,True)
                a.panel(mid-.31,mid+.31,.27,top+.25,top+1.25,6,3)
        if style==6:
            a.box(0,L,0,.46,top-.56,top-.33,0,0)
            if not lite and j==front:
                for x in np.arange(.22,L-.21,.52):a.box(x-.10,x+.10,0,.36,top-.77,top-.56,0,0)
                for x in np.arange(.18,L-.14,1.1):a.box(x-.08,x+.08,-.05,.24,top,top+.57,0,0,True)
                a.box(0,L,-.08,.27,top+.57,top+.71,0,0,True)
        a.box(0,L,0,.22,z+h-.12,z+h+.08,0,0)
        a.box(0,L,0,.31,top-.22,top,0,0)
        if lite:continue
        a.box(0,L,0,.16,top-.41,top-.23,13,0)
        if j==front or L>10:
            for x in ([0,L-.4] if style!=0 or n<5 else [0,w*2-.2,L-2*w-.2,L-.4]):
                a.box(x,x+.4,0,.14,z+h+.08,top-.42,12 if style==0 else 2,0)
                a.box(x-.06,x+.46,0,.2,top-.62,top-.42,0,0)
        if j==front and style!=1:
            c=(n//2+.5)*w
            a.box(c-1.38,c+1.38,0,.94,z+h+.09,z+h+.26,0,0)
            a.box(c-1.4,c+1.4,0,.97,z+h+1.08,z+h+1.15,0,4)
            for x in np.linspace(c-1.34,c+1.34,13):a.panel(x-.026,x+.026,.93,z+h+.26,z+h+1.08,0,4)
    p,t,c=zip(*a.faces)
    m.quads(np.asarray(p,float),UV[list(t)],np.asarray(c,np.int64),[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors])
