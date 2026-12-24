"""Street façades for central Yerevan and Gyumri. Distances in metres."""
import math
import numpy as np
import arcade,armenia as am,gehomes

MAT='bne_am_heritage'
CENTRES=(('Yerevan',40.1814,44.5137,1.65,1975),('Shirak',40.7856,43.8408,1.22,1945))
RETAIL={'commercial','shop','retail','restaurant','cafe','bakery','mixed_use','residential_commercial'}
HOMES={'house','detached','apartments','residential','terrace','townhouse','semidetached_house'}
GENERIC={'','yes','building',None}
STYLES=('rose_arcade','colonnade','loggia','boulevard','black_house','iron_gallery','stepped_house','market_row')

def district(zone,y,x,year):
    for city,lat,lon,radius,cutoff in CENTRES:
        if zone!=city or (year and year>cutoff):continue
        distance=math.hypot((y-lat)*111.2,(x-lon)*84.5)
        if distance<=radius*(1.35 if year else 1):
            return 'dated' if year else 'core' if distance<radius*.62 else 'edge'
    return ''

def choose(s,lo,hi):
    if not s.am_zone or not s.am_core or s.holes or s.deck or s.portal or s.min_h or s.steeple or s.fr_house:return ''
    gy=s.am_zone=='Shirak'
    n=s.floors or 0
    if not 1<=n<=(3 if gy else 7) or not 2.45<=s.height/n<=5.3 or hi-lo>2.1:return ''
    if s.roof not in ('flat','gabled','hipped','mansard') or s.plain or s.windows is False:return ''
    k=am.seed(s)
    retail=s.cls in RETAIL or (s.cls in GENERIC|HOMES and (s.am_commercial or (s.shop and k//167%3==0)))
    if not retail and s.cls not in GENERIC|HOMES:return ''
    if not gy and n<3 and not retail and s.am_core!='dated':return ''
    if len(s.ring)>64:return ''
    e=np.roll(s.ring,-1,axis=0)-s.ring
    L=np.linalg.norm(e,axis=1)
    area=abs(s.ring[:,0]@e[:,1]-s.ring[:,1]@e[:,0])*.5
    if not 48<=area<=(960 if gy else 3200) or min(L)<.35 or max(L)<6.5 or sum(L)*n>1650:return ''
    if retail and area>1050 and n<=2:return ''
    rate=86 if retail else 74 if s.cls in HOMES or s.am_residential else 44
    if s.am_core!='dated' and k%100>=rate*(.56 if s.am_core=='edge' else 1):return ''
    if retail:return 'market_row' if gy else 'boulevard'
    if gy:return ('black_house','stepped_house','iron_gallery' if n>1 else 'black_house')[k//103%3]
    return ('rose_arcade','colonnade','loggia')[k//103%3]

def uv(i):
    x=i%4*512
    y,h=(i//4*128,128) if i<16 else (512+(i-16)//4*512,512)
    return [((x+5+502*u)/2048,1-(y+h-5-(h-10)*v)/2048) for u,v in ((0,0),(1,0),(1,1),(0,1))]
UV=np.concatenate((gehomes.UV,[uv(i) for i in range(28)]))

class Kit(arcade.Kit):
    def flush(self,m,materials,colors):
        p,t,c=zip(*self.faces)
        t=np.asarray(t)
        t=np.where(t==51,7,t)
        palette=[(materials.index(mat),tuple(bytes.fromhex(x))+(255,)) for mat in (am.MAT,MAT) for x in colors]
        m.quads(np.asarray(p,float),UV[t],np.asarray(c,np.int64)+(t>=16)*len(colors),palette)

def arch(a,c,r,base,spring,rise,trim,tile,contrast):
    # Radial joints, a shadowed inner reveal and fanlight behind a projecting stone surround.
    thick=min(.24,r*.23)
    a.panel(c-r,c+r,.043,base,spring,tile,4)
    for x in (c-r-thick,c+r):
        if a.lite:a.panel(x,x+thick,.11,base,spring,7,trim)
        else:
            a.box(x,x+thick,.01,.18,base,spring,1,trim)
            a.box(x-.04,x+thick+.04,.02,.235,spring-.1,spring,7,trim)
    count=5 if a.lite else 11
    def point(t,d,y):return a.pt(c+(r+d)*math.cos(t),y,spring+(rise+d)*math.sin(t))
    for i in range(count):
        l=math.pi*(1-i/count);u=math.pi*(1-(i+1)/count)
        key=i==count//2
        D=thick+(.075 if key else 0)
        Y=.205 if key else .18
        color=2 if key or (contrast and i%2) else trim
        a.q([point(l,D,Y),point(l,0,Y),point(u,0,Y),point(u,D,Y)],7,color)
        a.q([point(l,0,.044),a.pt(c+r*math.cos(l),.044,spring-.002),a.pt(c+r*math.cos(u),.044,spring-.002),point(u,0,.044)],7,3)
        if not a.lite:
            a.q([point(l,0,Y),point(l,0,.044),point(u,0,.044),point(u,0,Y)],7,7)
            a.q([point(l,D,.006),point(l,D,Y),point(u,D,Y),point(u,D,.006)],7,trim)
            if i and i%2:
                a.q([point(l+.014,0,.061),a.pt(c-.014,.061,spring),a.pt(c+.014,.061,spring),point(l-.014,0,.061)],7,2)

def iron(a,x,X,z):
    d=.74
    a.box(x,X,.01,d+.07,z-.12,z+.05,7,1)
    a.box(x,X,d-.055,d,z+.9,z+.97,7,3)
    if a.lite:
        a.panel(x,X,d,z+.13,z+.32,7,3)
        return
    a.panel(x,X,d,z+.13,z+.19,7,3)
    for p in (x,X-.06):
        a.box(p,p+.06,.02,d,z+.88,z+.96,7,3)
        a.box(p,p+.06,.02,d*.7,z-.29,z-.12,7,1)
    count=max(3,round((X-x)/.36))
    for i,p in enumerate(np.linspace(x,X-.045,count+1)):
        a.panel(p,p+.045,d+.008,z+.035,z+.93,7,3)
        if i==count:break
        for j in range(6):
            def ring(t,R):
                return a.pt(p+.022+(X-x-.045)/count*.5+R*.147*math.cos(t),d+.016,z+.54+R*.352*math.sin(t))
            l=j*math.pi/3;r=l+math.pi/3
            a.q([ring(l,1),ring(r,1),ring(r,.78),ring(l,.78)],7,3)

def pediment(a,c,w,top):
    # Relief in the centre of a shallow triangular stone gable.
    for side in (-1,1):
        x,X=sorted((c,c+side*w))
        zl=top+(1.34 if x==c else .17)
        zr=top+(1.34 if X==c else .17)
        a.q([a.pt(x,.17,top),a.pt(X,.17,top),a.pt(X,.17,zr),a.pt(x,.17,zl)],1,1)
        a.q([a.pt(x,-.12,zl),a.pt(X,-.12,zr),a.pt(X,-.12,top),a.pt(x,-.12,top)],1,0)
        a.q([a.pt(x,.22,zl),a.pt(X,.22,zr),a.pt(X,.22,zr+.13),a.pt(x,.22,zl+.13)],7,2)
        a.q([a.pt(x,.22,zl+.13),a.pt(X,.22,zr+.13),a.pt(X,-.12,zr+.13),a.pt(x,-.12,zl+.13)],7,2)
    a.panel(c-.46,c+.46,.21,top+.08,top+1.,33,2)

def crown(a,c,w,top,k,gy):
    for i in range(3):
        span=w*(1-.19*i)
        a.box(c-span,c+span,-.16,.2,top+i*.27,top+(i+1)*.27,1,0,True)
        a.box(c-span-.06,c+span+.06,-.2,.25,top+(i+1)*.27-.07,top+(i+1)*.27,7,1,True)
    a.panel(c-.31,c+.31,.266,top+.09,top+.71,32+k%4,2 if gy else 1)

def draw(m,s,ring,z0,top,lite,materials,kind):
    a=Kit(lite)
    k=am.seed(s);gy=s.am_zone=='Shirak'
    retail=kind in ('market_row','boulevard')
    colors=am.finish(s.am_zone,'basalt' if gy else 'rose',k)
    colors[0]=am.TUFF[(9,8,9,7)[k//31%4] if gy else (0,1,2,3,0,4)[k//31%6]]
    colors[1]=('bc6547','d49863','a85d44','d9b88b')[k//13%4] if gy else ('db9680','ffdab9','bc7058','f0b49a')[k//13%4]
    colors[2]='f5cca0' if gy else 'ffe3c5'
    colors[3]='292527'
    if kind=='colonnade':colors[1]='ffd3ab'
    if kind=='rose_arcade':colors[1]='ffc69c'
    n=s.floors
    g=top-s.height
    h=(s.height-.12)/n
    edges=np.roll(ring,-1,axis=0)-ring;L=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(L)) and L[s.front]>5 else int(L.argmax())
    for j,length in enumerate(L):
        if length<.001:continue
        a.wall(ring[j],edges[j]/length)
        main=j==front
        corner=not main and length>=.72*L[front] and abs(edges[front]@edges[j])<.35*length*L[front]
        ornate=main or corner
        count=max(1,round(length/(3.17 if gy else 3.85)))
        w=length/count
        a.panel(0,length,0,z0,g+.12,3,7)
        for dz,reach,H,col in [(-.35,.14,.14,1),(-.21,.25,.16,0),(-.05,.34,.12,1)]:
            a.box(0,length,.006,reach,top+dz,top+dz+H,7,col)
        if main and kind=='colonnade':
            pediment(a,length/2,min(5.8,length*.42),top+.07)
        if main and kind in ('stepped_house','market_row','rose_arcade'):
            crown(a,length/2,min(length*.33,2.45 if gy else 4.5),top+.07,k,gy)
        for b in range(1,n):
            if gy or b in (1,n-1) or kind=='loggia':
                Z=g+.12+h*b
                a.box(0,length,.008,.19,Z-.12,Z-.015,7,1)
        if ornate and not lite:
            for p in np.arange(.18,length-.13,.49 if gy else .64):
                a.box(p,p+.12,.13,.232,top-.42,top-.29,7,2 if gy else 1)
        for i in range(count):
            x=i*w;X=x+w;c=x+w*.5
            key=k//19+i*101+j*17
            if ornate and w>=2.25:
                for p in ([x+.04,X-.25] if i==count-1 else [x+.04]):
                    if kind=='colonnade' or (gy and i in (0,count-1)) or (i%3==0 and kind=='boulevard'):
                        start=g+.12+(h if kind=='colonnade' and n>2 else 0)
                        if kind=='colonnade':
                            mid=p+.105
                            a.box(mid-.26,mid+.26,.01,.38,start,top-.38,7,1)
                            if not lite:
                                for dx in (-.15,0,.15):
                                    a.panel(mid+dx-.024,mid+dx+.024,.392,start+.38,top-.88,7,0)
                            for z in (start,top-.83):
                                a.box(mid-.36,mid+.36,.01,.45,z,z+.33,7,2)
                                a.box(mid-.42,mid+.42,.01,.50,z+.33,z+.44,7,1)
                        else:
                            a.box(p,p+.21,.01,.17,start,top-.37,1,1)
                            for z in (start,top-.59):
                                a.box(p-.04,p+.25,.01,.24,z,z+.19,7,2)
            for b in range(n):
                lo=g+.12+b*h;hi=lo+h
                a.panel(x,X,0,lo,hi,0 if gy or b else 1,0)
                if w<1.55:continue
                entry=main and not b and i==(count//2 if not gy or count<3 else k%count)
                store=retail and ornate and not b
                raised=ornate and b and (kind=='iron_gallery' or (kind=='loggia' and (i+k)%3!=1)
                        or (kind in ('black_house','stepped_house','market_row') and i==count//2)
                        or (not gy and b==1 and i%2==0))
                curved=entry or store or (ornate and (not b or kind=='loggia' or
                    (b==n-1 and kind in ('rose_arcade','colonnade','stepped_house','boulevard'))))
                r=min(w*(.336 if store or entry or not gy and not b else .237),1.42)
                base=lo+(.02 if entry or raised else .26 if store else .66)
                tile=36+key%4 if entry else 40+(key//5)%4
                if curved:
                    rise=min(.74*r,h*.29)
                    if entry:rise=min(rise,max(.16,h-2.56))
                    spring=hi-.64-rise
                    arch(a,c,r,base,spring,rise,1,tile,gy and (key%2==0 or entry))
                else:
                    cap=hi-.67
                    a.panel(c-r,c+r,.046,base,cap,tile,4)
                    if ornate:
                        a.box(c-r-.13,c+r+.13,.01,.15,cap,cap+.14,7,1)
                        for p in (c-r-.092,c+r):
                            a.panel(p,p+.092,.055,base,cap,7,1)
                if raised:
                    left=.035 if kind=='iron_gallery' else .23
                    iron(a,x+left,X-left,lo+.02)
                elif not entry:
                    a.box(c-r-.08,c+r+.08,.012,.155,base-.083,base,7,1)
                if store and (not entry or h>2.8):
                    # Two bays share a tenant, with distinct shop names down each street.
                    name=(k//47+5*(i//2)+j*3)%16
                    span=min(1.46,w*.405)
                    a.box(c-span,c+span,.04,.28,hi-.61,hi-.14,7,3)
                    a.panel(c-span+.025,c+span-.025,.295,hi-.588,hi-.163,16+name,4)
                    if not lite and not entry and key%3!=0:
                        for t in range(8):
                            l=c-r+2*r*t/8;u=l+2*r/8
                            a.q([a.pt(l,.88,hi-1.02),a.pt(u,.88,hi-1.02),a.pt(u,.16,hi-.66),a.pt(l,.16,hi-.66)],7,2 if t%2 else 5)
                elif ornate and not lite and w>=2.5 and b and not curved:
                    a.panel(c-.15,c+.15,.18,hi-.52,hi-.22,32+(k+i)%4,2)
    pitched=gy and n<=2 and s.am_pitch and s.roof=='flat' and len(ring)==4 and min(L)>3.8 and k%4!=0
    if pitched and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(L*np.roll(L,1))))<.08:
        am.russian.pitched(a,ring,top,True,11,1,0,False,roof_col=5)
    else:pitched=False
    a.flush(m,materials,colors)
    return pitched
