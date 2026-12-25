"""Eastern Kyrgyz lodging and alpine village modules, in metres."""
import math
import numpy as np
import armenia,azerbaijan,gehomes,russian

MAT='bne_kg_issyk'
STAYS=('felt','sanatorium','lagoon','terraces','pavilion','lodge')
SIZE={'shade':(5.4,2.7,3.),'small':(5.4,2.7,3.9),'big':(6.8,3.4,4.7)}
COLORS='ffffff f9edd0 8b563a 463b32 317388 983932 a8cdd5 396050 d39b62 514d45 e1b65b d8d8d1'.split()

class Kit(azerbaijan.Kit):
    material=MAT

def yurt(a,c,u,r,g,low,k,solid):
    a.wall(c,u)
    n=12 if a.lite else 20
    h=g+1.85+.1*r
    crown=h+r*.45
    trim=(3,2,3,3,2)[k%5]
    felt=(0,1,0,11)[k//7%4]
    band=(5,4,7,5)[k%4]
    step=2*math.pi/n
    def arc(i,R,z):
        t=(i-.5)*step
        return a.pt(math.sin(t)*R,math.cos(t)*R,z)
    def shell(r0,r1,z,Z,t,col):
        for i in range(n):
            a.q([arc(i,r0,z),arc(i+1,r0,z),arc(i+1,r1,Z),arc(i,r1,Z)],t,col)
    shell(r+.06,r+.06,low,g+.1,0,3)
    shell(r,r,g+.095,h,9,felt)
    shell(r,r*.22,h,crown,9,felt)
    shell(r*.22,r*.22,crown,crown+.14,7,3)
    for i in range(0,n,2):
        a.q([arc(i,r*.22,crown+.14),arc(i+1,r*.22,crown+.14),
             arc(i+2,r*.22,crown+.14),a.pt(0,0,crown+.14)],7,9)
    if solid:return
    shell(r+.06,r,g+.1,g+.12,7,2)
    shell(r+.018,r+.018,g+.15,g+.29,7,band)
    shell(r+.023,r+.023,h-.37,h-.04,trim,0)
    shell(r+.03,r+.03,h-.06,h+.015,7,band)
    shell(.24*r,.22*r,crown-.05,crown+.02,7,band)
    if not a.lite:
        shell(r+.018,r+.018,g+.88,g+.929,7,3)
        for i in range(0,n,2):
            def strap(j,t):return arc(j+.02*t,1.01*r,h+.014)
            a.q([strap(i,-1),strap(i,1),arc(i+.07,.21*r,crown+.026),arc(i-.07,.21*r,crown+.026)],7,band)
            a.q([arc(i-.02,r+.032,g+.14),arc(i+.02,r+.032,g+.14),strap(i,1),strap(i,-1)],7,3)
        for p in (-.16,0,.16):
            a.box(-r*.19,r*.19,p-.026,p+.026,crown+.14,crown+.17,7,8,True)
    a.box(-.62,.62,r-.18,r+.095,g+.03,g+1.96,7,2,True)
    a.panel(-.535,.535,r+.111,g+.09,g+1.87,10)
    a.box(-.69,.69,r-.06,r+.18,g+1.86,g+2.02,trim,0,True)
    a.box(-.7,.7,r-.03,r+.44,g-.16,g+.11,7,2,True)

def single(m,s,box,z0,g,lite,mats,tok=None):
    a=Kit(lite)
    c,u,A,B=box
    yurt(a,c,u,B*.96,g,z0,armenia.seed(s),tok is not None)
    if tok is None:a.flush(m,mats,COLORS)
    else:m.quads(np.asarray([p for p,_,_ in a.faces]),np.zeros((len(a.faces),4,2)),np.zeros(len(a.faces),np.int64),[tok])

def parasol(a,j,solid):
    a.wall(j.c,j.u)
    shade=(4,7,5,8)[j.seed%4]
    a.box(-.05,.05,-.29,-.19,-.24,2.58,7,3,True)
    for side in (-1,1):
        x=side*1.02
        a.box(x-.38,x+.38,-.88,1.17,.25,.37,7,11,True)
        for y in (-.68,.91):a.box(x-.33,x+.33,y-.06,y+.06,-.17,.25,7,11,True)
        if not solid:
            a.box(x-.34,x+.34,-.87,1.13,.37,.44,7,shade,True)
            q=[a.pt(x-.35,-.23,.44),a.pt(x+.35,-.23,.44),a.pt(x+.35,-.92,.94),a.pt(x-.35,-.92,.94)]
            a.q(q,7,shade);a.q(q[::-1],7,11)
    if solid:return
    def rim(i,r,h):
        return a.pt(math.sin(math.pi*i/6)*r,math.cos(math.pi*i/6)*r-.24,h)
    for i in range(12):
        col=shade if i%2 else 0
        q=[rim(i,1.76,2.04),rim(i+1,1.76,2.04),rim(i+1,.045,2.55),rim(i,.045,2.55)]
        a.q(q,7,col);a.q(q[::-1],7,col)
        a.q([rim(i,1.76,1.89),rim(i+1,1.76,1.89),rim(i+1,1.76,2.04),rim(i,1.76,2.04)],7,col)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    def camp(a,j,collision):
        if j.kind=="shade":return parasol(a,j,collision)
        yurt(a,j.c,j.u,j.width*.5,0.,-.88,j.seed,collision)
    return kzhighart.mesh(b,jobs,origin,lite,solid,camp,MAT,COLORS,gehomes.UV)

def gallery(a,x,X,z,h,style,col,last=False):
    # Projecting slab, low parapet, and inset uprights.
    d=1.04 if style in ('lodge','terraces') else .78
    rail=15 if style in ('lodge','pavilion') else 8 if style=='lagoon' else 7
    a.box(x,X,.01,d,z-.06,z+.095,7,col)
    a.box(x+.014,X-.014,d-.085,d,z+.11,z+.98,rail,0 if rail!=7 else col,True)
    if a.lite:return
    a.box(x,X,d-.14,d+.015,z+.98,z+1.05,7,3 if rail==15 else 0,True)
    a.box(x,x+.085,.035,d-.09,z+.095,z+1.,7,col,True)
    a.box(X-.085,X,.035,d-.09,z+.095,z+1.,7,col,True)
    if not last and style in ('sanatorium','pavilion','lodge'):
        a.box(x,x+.115,d-.2,d-.09,z+1.,z+h-.08,7,col,True)

def hotel(m,s,r,z0,top,lite,mats):
    a=Kit(lite);k=armenia.seed(s);style=s.kg_local
    small=style in ('pavilion','lodge')
    colors=COLORS[:]
    colors[1]=('fbf7e8','efe4d4','fff7dc','e4eaee')[k//37%4]
    colors[4]=('34768b','498477','915540','4274a3','c99053')[k//43%5]
    colors[7]=('31594e','763a32','35556e','555864')[k//17%4]
    colors[2]=('c69264','ad7e56','865943','dec49c')[k//53%4]
    v=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(v,axis=1)
    main=s.front if s.front in range(len(r)) and L[s.front]>4 else int(L.argmax())
    base=top-s.height+.12;h=(top-base)/s.floors
    compact=lite or L.sum()*s.floors>820
    for j,l in enumerate(L):
        if l<.1:continue
        a.wall(r[j],v[j]/l)
        a.panel(0,l,0,z0,base,1)
        n=max(1,min(52,round(l/(3.1 if small else 3.65))));w=l/n
        long=l>=max(5.3,L.max()*.54)
        a.box(0,l,0,.2,top-.14,top+.04,7,2 if small else 0)
        for i in range(n):
            x=i*w;X=x+w;mid=(x+X)*.5
            entrance=j==main and i==n//2
            vertical=not small and n>=5 and i%7==2 and not entrance
            for f in range(s.floors):
                z=base+f*h
                wood=small and (f>0 or style=='lodge')
                a.panel(x,X,0,z,z+h,0 if wood else 1 if small else 7,2 if wood else 1 if not small else 0)
                if w<1.48:continue
                if f==0 and entrance:
                    span=min(1.08,w*.4)
                    a.panel(mid-span,mid+span,.04,z-.08,z+h-.59,5)
                    a.box(x,X,0,1.15,z+h-.57,z+h-.43,7,3 if small else 4,True)
                    a.panel(x+.09,X-.09,1.17,z+h-.54,z+h-.13,13 if small or not s.kg_lake else 12)
                    for side in (-1,1):
                        p=mid+side*(w*.5-.11)
                        a.box(p-.075,p+.075,.84,.99,z-.39,z+h-.57,7,2 if small else 0,True)
                    continue
                if vertical:
                    a.panel(x+.1,X-.1,.055,z,z+h,6 if style=='sanatorium' else 8,0)
                    continue
                glass=style=='lagoon' or (f==0 and not small)
                a.panel(x+.22,X-.22,.045,z+(.18 if glass else .53),z+h-.35,8 if glass else 4,6 if (k+i+7*f)%6==0 else 0)
                if f and long and (style!='terraces' or (i+f)%4!=0):
                    if compact:
                        a.panel(x,X,.48,z+.06,z+.96,15 if small else 8 if style=='lagoon' else 7,0 if small else 6)
                        if not lite:
                            a.box(x,X,.02,.51,z-.06,z+.075,7,0)
                            a.box(x,x+.115,.05,.5,z+.07,z+.96,7,0)
                    else:gallery(a,x,X,z,h,style,2 if small else 4 if style=='terraces' else 0,f==s.floors-1)
                elif small and not lite:
                    a.box(x+.12,X-.12,.03,.17,z+h-.35,z+h-.18,2,0,True)
            if long and not compact and style in ('sanatorium','lagoon'):
                a.box(x,x+.13,0,.28,base,top,7,4 if style=='lagoon' else 0,True)
        if not small and long:
            for f in range(1,s.floors+1):
                z=base+f*h
                a.box(0,l,.03,.26,z-.15,z-.08,7,4 if style=='sanatorium' else 0)
        if not small and j==main and l>10:
            x=l*(n//2+.5)/n
            # An entry canopy and a raised stair head break up the slab silhouette.
            a.box(x-2.76,x+2.76,.06,1.33,base+h-.12,base+h+.07,7,4,True)
            if style=='lagoon':
                a.box(x-1.84,x+1.84,-2.8,.41,top-.06,top+1.92,8,6,True)
                a.box(x-2.01,x+2.01,-2.95,.58,top+1.9,top+2.13,7,0,True)
            if style=='sanatorium':
                a.box(x-3.2,x+3.2,-1.64,.15,top,top+.84,6,0,True)
                a.box(x-3.28,x+3.28,-1.72,.23,top+.82,top+.94,7,4,True)
    pitch=small and simple(r) and (s.roof in ('hipped','gabled') or s.kg_pitch)
    if pitch:
        hip=s.roof=='hipped' or (s.kg_pitch and style=='pavilion')
        russian.pitched(a,r,top,hip,11,0,2,style=='lodge',roof_col=4 if style=='pavilion' else 7)
        if not hip and style=='lodge':attic(a,r,top,True)
    a.flush(m,mats,colors)
    return pitch

def attic(a,r,top,chimney):
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    j=int(lengths.argmax())
    rise=min(4.5,min(lengths)*.42)
    for side in ((j+1)%4,(j+3)%4):
        mid=lengths[side]*.5
        a.wall(r[side],e[side]/lengths[side])
        size=min(.73,.28*rise)
        a.box(mid-size,mid+size,0,.11,top+.17*rise,top+.62*rise,7,1,True)
        a.panel(mid-size+.09,mid+size-.09,.125,top+.17*rise+.09,top+.62*rise-.09,4)
        if not a.lite:
            for p in (mid-size-.17,mid+size+.17):
                a.box(p-.14,p+.14,.015,.14,top+.17*rise,top+.62*rise,0,4,True)
    if chimney:
        a.wall(r.mean(0),e[j]/lengths[j])
        x=lengths[j]*.27
        a.box(x-.32,x+.32,-.59,.04,top,top+rise+.74,1,0,True)
        a.box(x-.41,x+.41,-.68,.13,top+rise+.72,top+rise+.89,7,3,True)

def simple(r):
    if len(r)!=4:return False
    e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    if min(L)<3.3:return False
    v=e/L[:,None]
    return np.max(abs((v*np.roll(v,1,axis=0)).sum(1)))<.09

def alpine(m,s,r,base,top,lite,mats,kind,front,gable):
    """Add plinths, carved window hoods, shutters and upper wood galleries to existing housing."""
    import kyrgyzstan as kg
    a=Kit(lite);k=armenia.seed(s)
    v=np.roll(r,-1,axis=0)-r
    colors=COLORS[:]
    colors[4]=('28718e','317666','3d73a7','8c4b34','25495e')[k//43%5]
    colors[2]=('885e3b','74503c','624432','ad8056')[k//31%4]
    if gable and simple(r):attic(a,r,top,k%3!=0)
    ornate=s.kg_zone=='Karakol' or k//91%3==1
    h=(top-base)/s.floors
    for j,e in enumerate(v):
        l=np.linalg.norm(e)
        if l<2.4:continue
        a.wall(r[j],e/l)
        n=kg.bay_count(l,True,k);w=l/n
        for i in range(n):
            x=i*w;X=x+w;c=x+w/2
            door=j==front and i==n//2
            if not door:a.panel(x,X,.04,base-.19,base+.49,1)
            a.panel(x,X,.18,top-.275,top-.095,2 if ornate else 0,0 if ornate else 2)
            if w<2.05:continue
            for f in range(s.floors):
                z=base+h*f
                if door and not f:continue
                if f and j==front and not ornate:
                    gallery(a,x,X,z,h,'lodge',2,f==s.floors-1)
                if lite:continue
                half=min(.86,w*.305)
                if ornate:
                    for side in (-1,1):
                        p=c+side*(half+.16)
                        a.box(p-.105,p+.105,.08,.2,z+.68,z+h-.45,0,4,True)
                    a.box(c-half-.27,c+half+.27,.09,.24,z+h-.49,z+h-.28,2,0,True)
                elif j==front:
                    a.box(x,x+.13,.03,.17,z,z+h-.16,7,2,True)
        if not ornate:
            for p in (0,l-.22):a.box(p,p+.22,.01,.2,base-.12,top-.15,0,2,True)
    a.flush(m,mats,colors)
