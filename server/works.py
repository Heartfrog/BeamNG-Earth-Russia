import numpy as np
import arcade,ps_flats,village,pale,business
MAT='bne_works'
NAMES=('Pastel','Depot','Workshop','Hangar','Extended flats')
PAINT='f8dfb9 d6e8dc e3daf0 f4cdc1 d4e5f5 eee9d0 f6dba9 bcded8 eecfd7 d3dfbe d6d5ea f7e8d8'.split()
STEEL='426584 57766e 92473b 57616c 357680'.split()
UV=np.array([[((t%4+(17+478*x)/512)/4,1-(t//4+(495-478*z)/512)/4) for x,z in [(0,0),(1,0),(1,1),(0,1)]] for t in range(16)])
def choose(s,lo,hi):
    industry=s.cls in ('industrial','warehouse','manufacture','factory','hangar')
    f=s.floors or 0
    if not industry and (s.cls not in ('','building','yes',None,'apartments','residential') or not 3<=f<=24 or not s.windows or s.plain or not 2.4<=s.height/f<=4.1):return None
    if s.min_h or s.holes or s.fr_house or s.deck or s.portal or s.steeple or hi-lo>min(5,s.height*.35):return None
    if s.roof not in ('flat','gabled','hipped','skillion') or len(s.ring)>64:return None
    if ps_flats.eligible(s,lo,hi) or any(mod.choose(s,lo,hi) is not None for mod in (village,pale,business,arcade)):return None
    r=s.ring;e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if min(L)<.4 or max(L)<5.8 or area<38:return None
    if industry:
        if area<60 or not 3.1<=s.height<=40 or sum(L)>700:return None
        return 3 if s.cls=='hangar' else 2 if s.cls in ('factory','manufacture') or (s.cls=='industrial' and f>1) else 1
    if sum(L)>450 or sum(L)*f>4200 or area>3500 or s.shop:return None
    if np.min(np.ptp(r@np.stack((-e[:,1]/L,e[:,0]/L)),axis=0))<3:return None
    if f==3 and int(s.seed*1000000007)%4==0:return None
    return 0 if f<=6 else 4

class Kit(arcade.Kit):
    def q(self,pts,t,c=0):super().q(pts,0 if t==51 else t,c)

def draw(m,s,r,z0,top,lite,materials,k):
    a=Kit(lite)
    seed=int(s.seed*1000000007)
    colors=['ffffff',PAINT[seed%12],STEEL[(seed//13)%5],'535961','ccd2d3','a04f3c']
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>=(5 if k==0 else 8) else int(lengths.argmax())
    H=s.height;base=top-H
    for j,L in enumerate(lengths):
        a.wall(r[j],e[j]/L)
        a.panel(0,L,0,z0,base+.34,11)
        n=max(1,round(L/[3.2,7,5,6][k]))
        w=L/n
        floors=s.floors if not k else max(1,round(H/4.6)) if k==2 else 1
        h=H/floors
        for i in range(n):
            x=i*w;X=x+w;c=x+w*.5
            for f in range(floors):
                z=base+h*f
                a.panel(x,X,0,z+(.34 if not f else 0),z+h,[0,4,5,4][k],[1,4,0,4][k])
                if w<1.35:continue
                if not k:
                    if not f and j==front and i==n//2:
                        a.panel(c-.69,c+.69,.046,base,base+2.15,10)
                        if not lite:a.box(c-1,c+1,0,.82,base+2.16,base+2.29,0,3)
                    else:
                        d=min(.91,w*.33)
                        a.panel(c-d,c+d,.044,z+.25*h,z+.83*h,1+(seed+17*i+7*j+f*f+f//2)%3)
                elif k==2:
                    if j==front and i==n//2 and not f:
                        a.panel(x+.45,X-.45,.06,base,base+h*.83,7)
                    else:a.panel(x+.36,X-.36,.05,z+h*.23,z+h*.84,6)
                    if not lite:a.box(x,x+.23,0,.15,z,z+h,0,5)
                elif j!=front or k==1 and i%3==0 and n>1:
                    a.panel(x+.4,X-.4,.05,top-H*.35,top-H*.15,8 if i%3==0 else 6)
                    if j==front:a.panel(c-.66,c+.66,.06,base,base+min(2.2,H*.6),10)
                elif k==1:
                    D=min(2.1,w*.35);Z=base+min(4.1,H*.72)
                    a.panel(c-D,c+D,.05,base,Z,7)
                    a.panel(c-.36,c+.36,.06,Z+.1,Z+.8,12+i%4)
                    if not lite:
                        for q in [c-D-.2,c+D]:a.box(q,q+.2,0,.22,base,Z,9)
                        a.box(x+.1,X-.1,0,1.25,Z+.01,Z+.1,0,2)
        if k:
            a.panel(0,L,.032,top-.31,top,0,2)
            if k==3 and j==front:
                for i in range(4):
                    x=L*(.08+.21*i)
                    a.panel(x,x+.21*L-.04,.08,base,base+.82*H,4,2)
                    a.panel(x+.12,x+.21*L-.16,.115,base+.5*H,base+.65*H,6)
                a.box(.06*L,.94*L,0,.38,base+.82*H,base+.82*H+.17,0,3)
    if k and len(r)==4 and s.roof=='flat' and min(lengths)>4 and np.max(abs((e*np.roll(e,1,axis=0)).sum(1)))<.2:
        j=int(lengths.argmax());L=lengths[j];D=lengths[(j+1)%4]
        a.wall(r[j],e[j]/L)
        if k==2:
            for i in range(2):
                x=L*(.18+i*.12)
                a.box(x,x+.85,-D*.65,-D*.65+.85,top,top+5,5,0,True)
                for z in (3,4.4):a.box(x-.03,x+.88,-D*.65-.03,-D*.65+.88,top+z,top+z+.4,0,0,True)
        elif k==3:
            for i in range(10):
                y,Y=-D*i/10,-D*(i+1)/10
                z,Z=[top+min(3,D*.16)*np.sin(np.pi*t/10) for t in (i,i+1)]
                a.q([a.pt(0,y,z),a.pt(L,y,z),a.pt(L,Y,Z),a.pt(0,Y,Z)],4,2)
                for x in [0,L]:
                    pts=[a.pt(x,y,top-.02),a.pt(x,Y,top-.02),a.pt(x,Y,Z),a.pt(x,y,z)]
                    a.q(pts if x else pts[::-1],0,2)
        else:a.box(.35*L,.65*L,-D*.6,-D*.4,top,top+.8,8,4,True)
    p,t,c=zip(*a.faces)
    m.quads(np.asarray(p,float),UV[list(t)],np.asarray(c,np.int64),[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors])
