"""Bishkek and Chüy façades and public space modules, in metres."""
import numpy as np
import armenia,azerbaijan,gehomes

MAT='bne_kg_city'
PUBLIC=('ministry','mural','palace')
SHOPS=('grocer','bakery','pharmacy','canteen')
MARKETS=('containers','bazaar')
COLORS='ffffff f5edd8 303b43 c69448 37586e a54232 317877 e3b554 70757a 863b34 53694d ccc7b8 704936 2d527c b25e33 5c8285'.split()
SIZE={'lamp':(1.85,.43,6.9),'kiosk':(3.7,1.58,3.45),'plaza':(10.,5.,.1),
      'portal':(5.,1.65,3.),'row':(14.,2.15,5.8),'seat':(5.,.9,1.1)}

class Kit(azerbaijan.Kit):
    material=MAT

def bays(length,kind):
    span=2.85 if kind in MARKETS else 3.8 if kind in PUBLIC else 3.25
    return max(1,min(64,round(length/span)))

def container(a,x,X,z,Z,k,stack,open_shop):
    # A shutter, display or corrugated cargo doors. Unit colours are independent.
    w=X-x
    col=(4,5,6,7,8,9,13,14,15)[k%9]
    h=min(2.95,(Z-z)*.52) if stack else Z-z
    if stack:
        a.panel(x+.018,X-.018,.083,z+h,Z-.06,11,(5,13,8,6,14)[k//7%5])
        a.box(x,X,.01,.13,z+h-.06,z+h+.06,7,2)
    a.panel(x+.025,X-.025,.055,z+.04,z+h-.10,9 if open_shop else 11,col)
    if open_shop:
        H=z+min(2.45,h*.78)
        if k%4 and w>1.6:
            a.panel(x+.12,X-.12,.079,z+.14,H,8,0)
            a.panel(x+.18,x+w*.43,.10,z+.03,H,10,0)
        a.box(x,X,.035,.57,H-.025,H+.085,7,col,True)
        a.panel(x+.06,X-.06,.59,H+.02,H+min(.53,h*.20),12+k//11%4,0)
        if not a.lite:a.box(x+.06,X-.06,.52,.58,H+.02,H+min(.53,h*.20),7,col,True)
    if not a.lite:
        a.box(x,x+.072,.015,.117,z,Z,7,2)
        a.box(x,X,.025,.12,Z-.10,Z,7,col)

def draw(m,s,r,z0,top,lite,mats):
    a=Kit(lite)
    k=armenia.seed(s)
    kind=s.kg_local
    n=s.floors
    base=top-s.height
    h=s.height/n
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>3 else int(lengths.argmax())
    tint=(4,5,6,13)[k//13%4]
    for j,L in enumerate(lengths):
        if L<.1:continue
        a.wall(r[j],e[j]/L)
        main=j==front
        a.panel(0,L,0,z0,base+.09,7,8)
        a.panel(0,L,0,base+.09,top,7,2 if kind in MARKETS else 1)
        if L<1.4:continue
        count=bays(L,kind)
        w=L/count
        if kind in MARKETS:
            for i in range(count):
                container(a,i*w,(i+1)*w,base,top,k+j*97+i*31,
                          s.height>=4.45,main or (L>lengths.max()*.64 and (k+j)%3!=0))
            if kind=='bazaar':a.box(0,L,.02,.84,top-.09,top+.09,7,tint,True)
            continue
        civic=kind in PUBLIC
        canopy=1.08 if main and kind=='palace' else .31
        a.box(0,L,.005,canopy,top-.35,top+.05,7,1 if civic else tint,True)
        if civic:a.panel(0,L,.035,base,base+.42,0,8)
        if main and kind=='palace':
            a.box(-.13,L+.13,.03,1.21,top-.07,top+.43,7,11,True)
            a.panel(0,L,1.23,top,top+.37,6,0)
        # Reserve one uninterrupted wall panel for a multi-storey ceramic mural.
        mural=civic and count>=2 and ((not main and L<lengths.max()*.72 and kind=='ministry' and k%3==0) or
                                      (main and count>=5 and kind=='mural'))
        span=max(1,min(count//2,round(s.height*.78/w))) if mural else 0
        if span:
            a.box(0,w*span,.01,.23,base+.43,top-.37,7,11,True)
            a.panel(.12,w*span-.12,.26,base+.57,top-.48,1,0)
        for i in range(span,count):
            x=i*w;X=x+w
            door=main and i==count//2
            for f in range(n):
                lo=base+h*f;hi=lo+h
                entry=not f and door
                if not civic and not f:
                    a.panel(x+.1,X-.1,.06,lo+(.02 if entry else .29),hi-.96,10 if entry else 8,0)
                    if main:
                        a.box(x,X,.02,.64,hi-1.,hi-.89,7,tint,True)
                        if door:a.panel(x+.06,X-.06,.093,hi-.84,hi-.32,2+SHOPS.index(kind),0)
                        else:a.panel(x+.08,X-.08,.072,hi-.84,hi-.34,7,tint)
                    continue
                a.panel(x+.14,X-.14,.05,lo+(.05 if entry else .52),hi-.46,10 if entry else 8,0)
                if f and civic:
                    a.box(x,X,.02,.23,lo-.14,lo+.33,6 if kind=='palace' else 7,0 if kind=='palace' else 11)
            if civic:
                for p in ([x,x+.5*w] if kind=='ministry' and not door else [x]):
                    a.box(p,p+.21,.02,.56 if kind=='ministry' else .35,base-.18,top-.33,7,1,True)
                if door:
                    a.box(x-.27,X+.27,.04,1.58,base+h-.54,base+h-.29,7,11,True)
                    a.panel(x-.23,X+.23,1.59,base+h-.52,base+h-.3,6,0)
                elif kind=='palace' and main:
                    a.box(x,x+.25,.7,.95,base-.23,top-.32,7,1,True)
                    a.box(x-.09,x+.34,.61,1.04,base-.2,base+.63,0,11,True)
    a.flush(m,mats,COLORS)

def detail(a,j,solid):
    a.wall(j.c,j.u)
    W=j.width/2
    k=j.seed
    def box(l,r,y,Y,z,Z,col=1,t=7):a.box(l,r,y,Y,z,Z,t,col,True)
    if j.kind=='lamp':
        box(-.17,.17,-.17,.17,-.28,.68,2)
        box(-.073,.073,-.073,.073,.65,6.07,2)
        if solid:return
        for h in (.60,1.,5.14,5.92):box(-.11,.11,-.11,.11,h,h+.12,3)
        for side in (-1,1):
            for i in range(4):
                x=(i+.5)*.17*side
                z=5.25+i*i*.042
                box(x-.12,x+.12,-.045,.045,z,z+.23,2)
        for x,h in ((-.68,5.81),(0,6.1),(.68,5.81)):
            box(x-.2,x+.2,-.2,.2,h,h+.1,3)
            box(x-.147,x+.147,-.147,.147,h+.1,h+.55,7)
            box(x-.195,x+.195,-.19,.19,h+.55,h+.64,2)
            box(x-.06,x+.06,-.06,.06,h+.64,h+.78,3)
    elif j.kind=='plaza':
        if solid:return
        # Near-flush inset on the game's existing ground, with a tiled stone border.
        def surface(r,height,tile):
            a.q([a.pt(x,y,height+j.height*y/j.width) for x,y in ((-r,r),(r,r),(r,-r),(-r,-r))],tile)
        surface(W,.059,0)
        if k%4==0 and not a.lite:surface(1.,.066,6)
    elif j.kind=='seat':
        for x in (-1.92,1.92):
            box(x-.55,x+.55,-.61,.61,-.19,.61,11,0)
            if not solid:box(x-.45,x+.45,-.51,.51,.61,.92,10)
        box(-1.36,1.36,-.3,.28,-.15,.47,12)
        if not solid:box(-1.36,1.36,-.32,-.24,.47,.91,12)
    elif j.kind=='portal':
        for side in (-1,1):
            v=side*1.43
            box(-W,W,v-.15,v+.15,-.26,1.,11,0)
            for x in (-W+.16,W-.16):box(x-.08,x+.08,v-.1,v+.1,1.,2.64,2)
        box(W-.17,W,-1.3,1.3,-.18,2.62,2)
        box(-W,W,-1.61,1.61,2.61,2.79,4)
        if not solid:
            for i in range(8):
                x=-W+i*j.width/8
                box(x,x+j.width/8,-1.28,1.28,-.22,.18-.021*i,8 if i<4 else 2)
            for side in (-1,1):
                y=side*1.43
                box(-W,W,y-.17,y+.17,1.,1.11,2)
                box(-W,W,y-.13,y+.13,2.3,2.61,0,6)
    elif j.kind=='row':
        box(-W,W,-2.,1.5,-.26,5.45,4,11)
        if not solid:
            for side in (1,-1):
                a.wall(j.c+np.array([j.u[1],-j.u[0]])*(1.5 if side==1 else -2.),side*j.u)
                for i in range(5):container(a,-W+i*2.8,-W+(i+1)*2.8,0,5.45,k+31*i,True,side==1)
    elif j.kind=='kiosk':
        col=(4,5,6,13)[k%4]
        box(-W,W,-1.45,1.,-.22,2.92,1)
        if solid:return
        a.panel(-W+.19,W-.19,1.02,.94,2.23,8,0)
        box(-W,W,-1.54,1.54,2.32,3.05,col)
        a.panel(-W+.15,W-.15,1.555,2.39,3.,2+k//7%4,0)
        box(-W+.1,W-.1,1.01,1.41,.88,.97,col)
        for x in (-W+.11,W-.11):box(x-.09,x+.09,1.,1.13,-.13,2.32,col)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,detail,MAT,COLORS,gehomes.UV)

def attach(bld,jobs,box):
    import kzhighart
    solid=[j for j in jobs if j.kind!='plaza']
    for i in range(0,len(solid),40):
        bld=kzhighart.attach(bld,solid[i:i+40],box,mesh,SIZE)
    paving=[j for j in jobs if j.kind=='plaza']
    if paving:
        # Flat paving neither obstructs a vehicle nor excludes spawn positions.
        before=bld
        bld=kzhighart.attach(bld,paving,box,mesh,SIZE)
        if bld is not None:bld=bld[0],before[1] if before else [],bld[2]
    return bld
