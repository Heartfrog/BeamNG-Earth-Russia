"""Armenian residential façades. Keep this profile independent of other countries' street assets."""
from functools import lru_cache
import numpy as np
import arcade,gehomes,russian

MAT='bne_am_homes'
# Rose, apricot, volcanic grey, charcoal and pale limestone tones.
TUFF='e09683 f1b6a2 c97662 d69b87 f4c092 c88762 b65943 665852 494446 34343b bcb1a1 e7d1b4 ffebd2 b08570'.split()
PALETTES={
 'Yerevan':(0,0,1,2,3,4,5,11,12),'Shirak':(9,8,9,7,6,4,5),
 'North':(7,10,11,5,13,3),'Sevan':(7,10,11,5,8,3),
 'Valley':(4,5,2,3,6,11,13),'South':(5,6,7,10,13,11,2)}
HOUSES=('cottage','veranda','manor','farm','basalt','lodge')
FLATS=('rose','gallery','slab','patchwork','pilaster','bay','terrace','tower')
@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (38.8<y<41.35 and 43.4<x<46.7):return ''
    if russian.borders().at(float(y),float(x))!='AM':return ''
    if 40.08<y<40.27 and 44.36<x<44.66:return 'Yerevan'
    if y>40.48 and x<44.18:return 'Shirak'
    if y>40.58:return 'North'
    if x>44.92 and y>39.87:return 'Sevan'
    return 'South' if x>45.22 or y<39.66 else 'Valley'

def seed(s):return int(s.seed*1000000007)
GENERIC={'',None,'building','yes','unknown'}
HOME_CLASSES={'house','detached','residential','bungalow','cabin','dacha','semidetached_house',
              'terrace','townhouse','semi_detached','single_family','farmhouse'}
FLAT_CLASSES={'apartments','apartment','residential','mixed_use','residential_commercial','multifamily'}

def family(s,lo,hi,residential,courtyard=False):
    # Shared Armenian and Azerbaijani residential eligibility and rates.
    if s.min_h or (s.holes and not courtyard) or s.deck or s.portal or s.fr_house or s.steeple or s.plain or s.windows is False:return ''
    n=s.floors or 0
    if not 1<=n<=32 or not (2.15 if n<=2 else 2.3)<=s.height/n<=4.6 or hi-lo>(3.0 if n<=2 else 4.5):return ''
    if s.roof not in ('flat','hipped','gabled','skillion') or len(s.ring)>56:return ''
    e=np.roll(s.ring,-1,axis=0)-s.ring
    L=np.linalg.norm(e,axis=1)
    area=abs(s.ring[:,0]@e[:,1]-s.ring[:,1]@e[:,0])*.5
    if min(L)<.24 or max(L)<5 or sum(L)*n>3800:return ''
    k=seed(s)
    generic=s.cls in GENERIC
    tagged=(generic and residential) or s.cls in HOME_CLASSES|FLAT_CLASSES
    if not tagged and not generic:return ''
    # Large low-rise apartment blocks need repeated bays instead of a villa roof.
    block=n>=3 or (n==2 and area>300 and (s.cls in FLAT_CLASSES or residential or generic))
    if not block:
        if not 37<=area<=560:return ''
        if not tagged:
            # A small one-storey outbuilding or a large plain hall is ambiguous.
            if not (52 if n==1 else 43)<=area<=(265 if n==1 else 300):return ''
            if k%100>=(85 if n==1 else 93):return ''
        return 'house'
    else:
        if area<62:return ''
        if n>3 and s.cls in HOME_CLASSES-FLAT_CLASSES:return ''
        if not tagged:
            if area>(630 if n==2 else 1650) or k%100>=(76 if n==2 else 94):return ''
        return 'flat'

def choose(s,lo,hi):
    z=s.am_zone
    if not z or s.am_commercial:return ''
    match=family(s,lo,hi,s.am_residential)
    if not match:return ''
    k=seed(s);n=s.floors
    if match=='house':
        pool=HOUSES+{'North':('lodge','veranda','lodge'),'Shirak':('basalt','basalt','manor'),
             'Sevan':('cottage','farm'),'Valley':('farm','veranda'),'South':('manor','basalt'),'Yerevan':('manor','veranda')}[z]
    else:
        pool=FLATS[:6] if n<=5 else FLATS[:7] if n<=10 else ('tower','terrace','bay','tower','pilaster')
        if z=='Yerevan' and n<=10:pool+=('rose','pilaster','bay')
    return pool[k//101%len(pool)]

def finish(z,kind,k):
    options=PALETTES[z]
    if kind=='basalt':options=(7,8,9)
    if kind=='rose':options=(0,1,2,3,4)
    if kind=='tower':options=(10,11,12,1)
    tone=options[k//17%len(options)]
    trim=(4,5,6,11)[k//79%4] if tone in (7,8,9) else (7,8,2,13)[k//79%4]
    return [TUFF[tone],TUFF[trim],'fff0d5','474044','ffffff',
            ('883e30','a5543e','40665b','626674','7f3237')[k//31%5],
            ('75432c','975c3c','614534','446461')[k//61%4],'767373','b7c1be','d7aa46','576b39']

class Kit(arcade.Kit):
    def flush(self,m,materials,colors):
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(c,np.int64),
                [(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors])

def arch(a,x,X,y,top,r,col):
    # Segmented half-round stone surround over a real door or window.
    theta=np.linspace(np.pi,0,11)
    def p(t,d):return a.pt((x+X)/2+((X-x)/2+d)*np.cos(t),y,top+(r+d)*np.sin(t))
    for l,h in zip(theta,theta[1:]):a.q([p(l,.14),p(h,.14),p(h,0),p(l,0)],7,col)

def balcony(a,x,X,lo,hi,d,mode,k):
    lite=a.lite
    if lite:
        # A single front and two cheeks keep the projection in the low detail mesh.
        opaque=mode in ('bay','enclosed','glass')
        H=hi if opaque else lo+1.03
        if opaque:
            a.panel(x,X,d,lo,lo+.62,1,1)
            a.panel(x,X,d,lo+.62,H,9 if mode=='enclosed' else 8,4)
        else:
            a.panel(x,X,d,lo,lo+.18,7,7)
            a.panel(x,X,d,lo+.18 if mode=='solid' else lo+.82,H,7,6 if mode=='wood' else 1)
        for xx,p,q in [(x,0,d),(X,d,0)]:
            a.q([a.pt(xx,p,lo),a.pt(xx,q,lo),a.pt(xx,q,H),a.pt(xx,p,H)],7,7)
        return
    # Polygonal bay with a wider centre pane and two chamfered cheeks.
    if mode=='bay':
        cut=min(.55,(X-x)*.21)
        pts=[(x,0),(x+cut,d),(X-cut,d),(X,0)]
        for (l,p),(r,q) in zip(pts,pts[1:]):
            for z,Z,t,col in [(lo,lo+.67,1,1),(lo+.67,hi-.15,8,4),(hi-.15,hi,7,2)]:
                a.q([a.pt(l,p,z),a.pt(r,q,z),a.pt(r,q,Z),a.pt(l,p,Z)],t,col)
        a.q([a.pt(u,v,lo) for u,v in pts[::-1]],7,7)
        a.q([a.pt(u,v,hi) for u,v in pts],7,7)
        return
    wood=mode=='wood'
    col=6 if wood else 7
    a.box(x,X,.005,d+.05,lo,lo+.14,7,col)
    if mode in ('enclosed','glass'):
        h=lo+(.33 if mode=='glass' else 1.02)
        a.box(x,X,.01,d,lo+.14,h,2,1 if k%3 else 0)
        a.box(x+.025,X-.025,.01,d-.03,h,hi-.13,8 if mode=='glass' else 9,4)
        a.box(x,X,.01,d,hi-.13,hi,7,col)
        return
    if mode=='solid':
        a.box(x,X,d-.11,d,lo+.14,lo+1.04,14 if k%2 else 1,0,True)
    else:
        for z in (.23,1.0):a.panel(x,X,d,lo+z,lo+z+.065,7,6 if wood else 3)
        n=max(3,round((X-x)/.33))
        for i,p in enumerate(np.linspace(x,X-.05,n+1)):
            a.panel(p,p+.05,d+.008,lo+.14,lo+1.02,7,6 if wood else 3)
            if i<n and k%3==0:
                c=p+(X-x)/n*.5
                a.q([a.pt(c-.09,d+.014,lo+.63),a.pt(c,d+.014,lo+.43),a.pt(c+.09,d+.014,lo+.63),a.pt(c,d+.014,lo+.83)],7,6 if wood else 3)
    if mode=='iron' and k%7==0:
        # Staggered planter boxes and leaves sit just inside the railing.
        a.box(x+.18,x+1.05,d-.25,d+.04,lo+.79,lo+1.01,7,5)
        for j in range(3):
            p=x+.18+.27*j
            a.box(p,p+.3,d-.21,d+.03,lo+1.,lo+1.16+.085*((k+j)%3),7,10)
    if mode in ('solid','iron') and k%9==0:
        for j in range(6):
            l=x+(X-x)*j/6;r=x+(X-x)*(j+1)/6
            a.q([a.pt(l,d+.06,hi-.46),a.pt(r,d+.06,hi-.46),a.pt(r,.04,hi-.14),a.pt(l,.04,hi-.14)],7,2 if j%2 else 5)
    for p in (x,X-.075):
        a.q([a.pt(p,.02,lo+.98),a.pt(p,d,lo+.98),a.pt(p,d,lo+1.065),a.pt(p,.02,lo+1.065)],7,6 if wood else 3)
        if wood:a.box(p,p+.075,d-.09,d,lo+.14,hi,7,6,True)
        elif not lite:a.panel(p,p+.075,d-.04,lo+.14,lo+1.04,7,3)

def draw(m,s,r,z0,top,lite,materials,kind):
    k=seed(s);a=Kit(lite);n=s.floors
    colors=finish(s.am_zone,kind,k)
    g=top-s.height;h=(s.height-.15)/n
    e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and L[s.front]>4.8 else int(L.argmax())
    house=kind in HOUSES
    stone={'basalt':1,'farm':3,'slab':1,'tower':1,'lodge':3,'manor':2}.get(kind,k//19%3)
    for j,length in enumerate(L):
        if length<.001:continue
        a.wall(r[j],e[j]/length)
        main=j==front
        count=max(1,round(length/(2.84 if house else 3.34)))
        w=length/count
        a.panel(0,length,0,z0,g+.15,3,7)
        a.box(0,length,0,.16,top-.11,top+.03,7,1)
        if kind in ('rose','basalt','manor','pilaster','gallery'):
            a.box(0,length,0,.22,top-.29,top-.13,7,2)
        if kind in ('gallery','rose','tower','slab') and n>2:
            for b in range(1,n,3 if kind=='tower' else 1 if kind=='gallery' else n):
                z=g+.15+h*b
                a.box(0,length,.006,.12,z-.09,z+.06,7,1)
        for i in range(count):
            x=i*w;X=x+w;c=x+w/2
            key=(k+2654435761*(i+1)+j*982451653)&0xffffffff
            accent=(kind in ('pilaster','tower','manor') and (i==0 or i==count-1))
            if w>2 and kind in ('pilaster','manor','basalt','rose') and (i%2==0 or main):
                a.box(x,x+.17,0,.14,g+.15,top-.12,0,2 if kind=='pilaster' else 1)
            for b in range(n):
                lo=g+.15+b*h;hi=lo+h
                v=(key^(b*2246822519))%997
                door=main and i==count//2 and not b
                shop=main and not b and s.shop and not door
                wall=1 if accent or (not b and kind in ('rose','gallery','manor','tower')) else 0
                a.panel(x,X,0,lo,hi,stone,wall)
                if w<1.42:continue
                depth=.74+.12*(key//11%4)
                mode=''
                if b and w>2 and (main or (not house and length>12 and length>=.6*max(L))):
                    rhythm=(i+k//37)%3 if count>=3 else i
                    if kind=='patchwork' and rhythm!=2:mode=('iron','solid','enclosed','enclosed','glass')[v%5]
                    elif kind=='slab' and rhythm==1:mode=('solid','enclosed')[v%2]
                    elif kind in ('bay','manor') and i in (0,count-1):mode='bay'
                    elif kind in ('rose','pilaster','basalt') and rhythm==0:mode='iron' if kind!='pilaster' or v%3 else 'enclosed'
                    elif kind in ('gallery','veranda','lodge'):mode='wood' if kind!='gallery' else 'iron'
                    elif kind=='tower' and rhythm!=1:mode='glass'
                    elif kind=='terrace' and (i+b//3)%3!=1:mode='iron' if b%3 else 'solid'
                    elif kind=='cottage' and i==count//2:mode='wood'
                shared=kind in ('gallery','veranda','lodge')
                margin=.015 if shared else .16
                if mode:
                    if shared:depth=1.12
                    balcony(a,x+margin,X-margin,lo,hi,depth,mode,v)
                    if mode in ('bay','glass','enclosed'):continue
                span=min(w*.34,1.18 if kind=='tower' else .88)
                low=lo+(.01 if door or mode else .38 if shop else .72)
                cap=lo+h*(max(.72,min(.88,1.97/h)) if door else .72 if shop else .79)
                if door:
                    a.panel(c-span,c+span,.042,low,cap,10,4)
                    for p in (c-span-.12,c+span):a.box(p,p+.12,.012,.15,low,cap,7,2)
                    if kind in ('rose','manor','basalt','gallery','pilaster') and hi-cap>.65:
                        arch(a,c-span-.06,c+span+.06,.151,cap,.46,2)
                    else:a.box(c-span-.12,c+span+.12,.02,.68,cap,cap+.12,7,1)
                elif shop:
                    a.panel(x+.15,X-.15,.04,low,cap,8,4)
                    a.panel(x+.12,X-.12,.08,cap+.035,hi-.16,12+key%2,4)
                else:
                    pane=8 if kind=='tower' else 5 if kind in ('lodge','farm','basalt') else 4+(v//17)%3
                    a.panel(c-span,c+span,.037,low,cap,pane,4 if v%5 else 8)
                    if not lite and not mode and (n<10 or b<3):
                        a.box(c-span-.08,c+span+.08,.01,.17,low-.09,low,7,2 if kind!='farm' else 1)
                        if kind in ('basalt','manor'):arch(a,c-span,c+span,.085,cap,.31,2)
                        if not house and v%11==0 and b:a.box(c-.41,c+.41,.015,.33,lo+.12,lo+.56,15,4)
            if main and house and kind in ('farm','lodge','veranda','cottage'):
                reach=1.32 if kind!='cottage' else .79
                a.q([a.pt(x,reach,top-.38),a.pt(X,reach,top-.38),a.pt(X,0,top-.02),a.pt(x,0,top-.02)],11,5)
                if n==1 and not lite:
                    a.box(x,x+.1,reach-.15,reach-.05,z0,top-.35,7,6,True)
                    if i==count-1:a.box(X-.1,X,reach-.15,reach-.05,z0,top-.35,7,6,True)
    pitched=house and len(r)==4 and s.roof in ('gabled','hipped') and min(L)>3
    if house and s.am_pitch and s.roof=='flat' and len(r)==4 and min(L)>4 and k%5:
        # Unmapped roofs only. A skewed footprint keeps the original roof.
        pitched=max(abs((e*np.roll(e,1,axis=0)).sum(1)/(L*np.roll(L,1))))<.08
    if pitched:
        hip=s.roof=='hipped' or (s.roof=='flat' and kind not in ('lodge','cottage'))
        russian.pitched(a,r,top,hip,11,stone,0,kind in ('lodge','cottage'),roof_col=5)
    a.flush(m,materials,colors)
    return pitched
