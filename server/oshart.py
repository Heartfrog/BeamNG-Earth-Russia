"""Southern Kyrgyzstan. Covered trading bays, grape trellises and religious silhouettes."""
import numpy as np
import armenia,azerbaijan,gehomes,kzculture,azculture
from geheritage import rectangle,prism

MAT='bne_kg_south'
COLORS='ffffff f6e6c2 292f35 995133 74412c 30837e 254875 b75731 e2ae46 849445 427238 783449 588534 c03222 ec8028 8eb44a'.split()
SHOPS=('tea','shops','fruit','market')
SPECIAL=('village','twin','azure','metro','sulaiman','asaf','babur','museum')
SIZE={'stall':(4.,1.55,3.),'aisle':(15.,3.2,4.7),'tea':(8.,3.3,4.6),'strip':(12.,2.55,3.9),
      'crop':(6.,2.82,.6)}

class Kit(azerbaijan.Kit):
    material=MAT

def vine(a,c,u,w,d,k,z):
    a.wall(c,u)
    x=w/2;y=d/2
    for i in (-1,1):
        for j in (-1,1):
            p=i*(x-.05);q=j*(y-.05)
            a.box(p-.055,p+.055,q-.055,q+.055,z-.2,z+2.14,7,4,True)
        a.box(-x,x,i*(y-.07)-.065,i*(y-.07)+.065,z+2.,z+2.14,7,4,True)
    for i in range(6):
        l=-x+i*w/6;r=l+w/6
        a.box(l,l+.064,-y,y,z+2.12,z+2.24,7,4,True)
        a.box(l+.018,r-.025,-y,y,z+2.14,z+2.31+.09*((k+i*7)%3),7,(9,10,12)[(k+i)%3],True)
        if a.lite:continue
        for side in (-1,1):
            h=z+2.-.07*((k+i+side)%4)
            q=side*(y-.13)
            a.box(l+.03,r-.09,q-.13,q+.13,h,h+.24,7,10 if i%2 else 12,True)
            if (i+k+side)%3==0:
                p=(l+r)/2
                a.box(p-.08,p+.08,q-.12,q+.12,h-.13,h+.04,7,11,True)
                a.box(p-.04,p+.04,q-.07,q+.07,h-.22,h-.13,7,11,True)

def facade(m,s,r,base,top,lite,mats,kind):
    a=Kit(lite)
    k=armenia.seed(s)
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4 else int(lengths.argmax())
    for j,L in enumerate(lengths):
        if L<2:continue
        a.wall(r[j],edges[j]/L)
        n=max(1,round(L/2.3))
        for i in range(n):
            x=i*L/n;X=(i+1)*L/n
            a.panel(x,X,.033,top-.47,top-.17,3 if k%3 else 6,0)
            if not lite and kind=='brick':a.panel(x,X,.039,base+.02,base+.35,2,0)
        for p in (0,L-.24):
            a.box(p,p+.24,.023,.14,base,top-.16,2 if kind!='adobe' else 0,0,True)
        if j==front and kind in ('lime','adobe','brick') and L>=6. and not s.shop:
            # Shaded timber gallery. Keep the posts between window bays.
            import kyrgyzstan as kg
            n=kg.bay_count(L,True,k)
            z=base+(top-base)/s.floors-.34
            a.box(0,L,.01,.97,z,z+.115,7,4,True)
            for i in range(n+1):
                p=.09+(L-.18)*i/n
                a.box(p-.065,p+.065,.74,.87,base-.27,z,7,4,True)
                if not lite:a.box(p-.095,p+.095,.71,.9,z-.22,z,3,0,True)
    a.flush(m,mats,COLORS)

def canopy(a,x,X,y,Y,z,rise,col):
    mid=(x+X)/2
    for l,r,h,H in [(x,mid,z,z+rise),(mid,X,z+rise,z)]:
        q=[a.pt(l,Y,h),a.pt(r,Y,H),a.pt(r,y,H),a.pt(l,y,h)]
        a.q(q,7,col);a.q(q[::-1],7,1)
        for p in (y,Y):
            q=[a.pt(l,p,h-.13),a.pt(r,p,H-.13),a.pt(r,p,H),a.pt(l,p,h)]
            a.q(q if p==Y else q[::-1],7,col)

def produce(a,x,X,y,z,k,simple=False):
    a.box(x,X,y-.86,y,z-.21,z+.72,7,4,True)
    for i in range(4):
        p=x+i*(X-x)/4;w=(X-x)/4
        a.box(p+.012,p+w-.012,y-.83,y-.01,z+.72,z+.93,7,8,True)
        col=(13,14,15,10,11)[(i+k)%5]
        a.box(p+.055,p+w-.055,y-.78,y-.052,z+.93,z+1.02,7,col,True)
        if a.lite or simple:continue
        for j in range(3):
            cx=p+w*(j+1)/4
            cy=y-.29-.27*(j%2)
            a.box(cx-.076,cx+.076,cy-.085,cy+.085,z+1.015,z+1.15,7,col,True)

def front(a,x,X,z,h,k,kind,door,simple=False):
    tea=kind=='tea'
    depth=1.15 if tea else .8
    color=(5,6,7,4)[k%4]
    cap=z+min(2.44,h*.73)
    a.panel(x+.13,X-.13,.058,z+(.04 if door else .39),cap,5 if door else 4,0)
    a.box(x,X,.01,depth-.09,cap,cap+.11,7,color,True)
    tile=8 if tea else 12+k%2 if kind=='fruit' else (9,12,13,14,15)[k%5] if kind=='market' else (10,11,14,15)[k%4]
    a.box(x,X,depth-.09,depth,cap,cap+min(.63,h*.24),7,color,True)
    if not tea or door:a.panel(x+.025,X-.025,depth+.022,cap+.06,cap+min(.63,h*.24),tile,0)
    else:a.panel(x,X,depth+.022,cap+.06,cap+.42,3,0)
    a.box(x,x+.13,depth-.14,depth,z-.17,cap,7,4 if tea else color,True)
    if tea:
        a.box(x,x+.22,depth-.21,depth+.04,cap-.26,cap,3,0,True)
        if not door:a.box(x+.22,X-.11,.32,.86,z+.07,z+.51,7,4,True)
    if not door and kind in ('fruit','market'):produce(a,x+.19,X-.08,depth+.06,z,k,simple)

def draw(m,s,r,z0,top,lite,mats):
    a=Kit(lite);kind=s.kg_local;k=armenia.seed(s)
    base=top-s.height
    h=s.height/s.floors
    e=np.roll(r,-1,axis=0)-r
    lens=np.linalg.norm(e,axis=1)
    j0=s.front if s.front in range(len(r)) and lens[s.front]>3 else int(lens.argmax())
    for j,L in enumerate(lens):
        if L<.1:continue
        a.wall(r[j],e[j]/L)
        a.panel(0,L,0,z0,base,1,4)
        n=max(1,min(45,round(L/3.45)));w=L/n
        trading=j==j0 or (kind=='market' and L>lens.max()*.72)
        for i in range(n):
            x=i*w;X=x+w
            for f in range(s.floors):
                z=base+h*f
                a.panel(x,X,0,z,z+h,0 if kind=='tea' or k%3 else 1,0)
                if w<1.52:continue
                if f==0 and trading:
                    front(a,x,X,z,h,k+i*7,kind,i==n//2 or (kind!='tea' and i%3==1),lens.sum()>120)
                elif kind!='market':
                    a.panel(x+.33,X-.33,.042,z+.65,z+h-.48,4,0)
            if w>=1.5:a.panel(x,X,.08,top-.32,top-.04,6 if kind=='tea' else 2,0)
        if kind=='market' and j==j0 and s.roof=='flat' and len(r)==4 and lens.min()>4:
            # Span the hall on rectangular plans. Keep only a shallow awning on skew plans.
            axis=e[j]/L
            offset=(r-r[j])@axis
            depth=(r-r[j])@np.array([-axis[1],axis[0]])
            square=(abs(offset[(j+2)%4]-L)<.35 and abs(offset[j-1])<.35 and
                    abs(depth[(j+2)%4]-depth[j-1])<.35)
            reach=depth[j-1] if square else min(2.,lens.min()*.35)
            count=max(1,round(L/7.))
            for i in range(count):
                canopy(a,i*L/count,(i+1)*L/count,-reach,.98,top+.06,.94,5 if i%2 else 6)
    a.flush(m,mats,COLORS)

def culture(m,s,box,z0,g,lite,mats,tok=None):
    c,u,A,B=box;v=np.array([-u[1],u[0]])
    form=s.kg_local;k=armenia.seed(s)
    a=kzculture.Kit(lite);solid=tok is not None
    trim=8+k%3
    colors=kzculture.palette('azure',k)
    colors[0]=('e4b781','faf1dd','f2d39d','f9f5eb')[k//13%4]
    colors[3]=('1a998d','3468a7','227968','28a6b0','469b7a')[k//41%5]
    if form=='asaf':
        colors[0]='c79869';colors[3]='9e785c'
        azculture.hall(a,c+v*B*.16,u,A*.91,B*.79,z0,g,B*1.04,solid,2,trim)
        kzculture.portal(a,c-v*B*.87,u,A*.64,z0,g,B*1.44,B*.27,solid)
        if not solid:azculture.dome(a,c+v*B*.17,u,g+B*1.04,B*.7,2,trim,True)
    elif form=='babur':
        colors[0]='fcf4e2'
        prism(a,rectangle(c,u,A*.92,B*.9),z0,g+2.22,0,0)
        if not solid:
            a.wall(c,u)
            a.panel(-.48,.48,B*.9+.02,g,g+1.87,5,4)
            a.box(-A,A,-B,B,g+2.11,g+2.24,7,1,True)
            colors[3]='c6b7a4'
            azculture.dome(a,c,u,g+2.22,B*.74,2,trim,True)
    elif form=='museum':
        # Fan-shaped glazed opening and a heavy concrete visor.
        a.wall(c,u)
        a.box(-A,A,-B,B*.72,z0,g+4.3,1,2,True)
        if not solid:
            a.panel(-A*.92,A*.92,B*.73,g+.1,g+4.21,4,4)
            a.box(-A,A,-B,B,g+4.27,g+4.66,7,1,True)
            for i in range(-6,7):
                x=A*i/7
                a.q([a.pt(.34*x-.09,B*.77,g),a.pt(.34*x+.09,B*.77,g),
                     a.pt(x+.09,B*.77,g+4.3),a.pt(x-.09,B*.77,g+4.3)],7,1)
    else:
        large=form in ('metro','sulaiman')
        R=min(B*.118,2.7);width=A-2.7*R;depth=B*.72
        h=min(17.,max(4.,B*.93))
        azculture.hall(a,c,u,width,depth,z0,g,h,solid,2 if form=='village' else 0,trim,entry=True)
        if form!='village':
            kzculture.portal(a,c-v*B*.92,u,min(width*.46,h*.49),z0,g,h*1.2,B*.23,solid)
        count=4 if large else 2 if form=='twin' else 1
        for i in range(count):
            p=c+u*(A-1.45*R)*(-1 if i%2==0 else 1)+v*(B-1.45*R)*(-1 if i<2 else 1)
            if solid:prism(a,rectangle(p,u,R,R),z0,g+h*(3 if large else 2.5),0)
            else:azculture.spire(a,p,u,z0,g,h*(3 if large else 2.5),R,trim,large)
        if not solid:
            azculture.dome(a,c,u,g+h,min(depth,width)*.72,1 if large else k%3,trim)
            if large or form=='twin':
                for side in (-1,1):
                    for end in (-1,1):
                        azculture.dome(a,c+side*u*width*.73+end*v*depth*.72,u,g+h,depth*.18,2,trim,True)
    a.export(m,mats,colors,tok)

def detail(a,j,solid):
    a.wall(j.c,j.u)
    k=j.seed;W=j.width/2;kind=j.kind
    if kind=='crop':
        if solid:return
        for i in range(5):
            y=(i-2)*1.08;col=(9,10,12,15)[k%4]
            for side in (-1,1):
                l,r=sorted((y,y+side*.47))
                a.q([a.pt(-W,r,.04 if side==1 else .32),a.pt(W,r,.04 if side==1 else .32),
                     a.pt(W,l,.32 if side==1 else .04),a.pt(-W,l,.32 if side==1 else .04)],7,col)
        return
    if kind in ('tea','strip'):
        tea=kind=='tea';D=2.1 if tea else 1.65
        a.box(-W,W,-D,D,-.24,3.06,0,0,True)
        if solid:return
        canopy(a,-W,W,-D-.35,D+(1.16 if tea else .82),3.12,1.16 if tea else .58,5 if tea else 7)
        a.wall(j.c+np.array([j.u[1],-j.u[0]])*D,j.u)
        n=3 if tea else 4
        for i in range(n):front(a,-W+i*j.width/n,-W+(i+1)*j.width/n,0,3.06,k+7*i,'tea' if tea else 'shops',tea and i==1 or not tea)
        return
    big=kind=='aisle';d=3.15 if big else 1.48
    n=4 if big else 1;w=j.width/n
    h=3.35 if big else 2.27
    for i in range(n+1):
        x=-W+.08+(j.width-.16)*i/n
        for y in (-d+.11,d-.11):a.box(x-.065,x+.065,y-.065,y+.065,-.26,h,7,4,True)
    for i in range(n):
        x=-W+w*i;X=x+w
        if not solid:
            canopy(a,x,X,-d,d,h,.82 if big else .62,(5,6,7,8)[(k+i)%4])
            for side in (-1,1):
                a.panel(x+.06 if side==1 else X-.06,X-.06 if side==1 else x+.06,side*d,h-.48,h,12+(i+k)%2,0)
        for side in ((-1,1) if big else (1,)):
            y=d-.22 if side==1 else -d+1.08
            if solid:a.box(x+.15,X-.15,y-.86,y,-.19,1.,7,4,True)
            else:produce(a,x+.15,X-.15,y,0,k+i)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,detail,MAT,COLORS,gehomes.UV)

def attach(bld,jobs,box):
    import kzhighart
    solid=[j for j in jobs if j.kind!='crop']
    for i in range(0,len(solid),6):bld=kzhighart.attach(bld,solid[i:i+6],box,mesh,SIZE)
    fields=[j for j in jobs if j.kind=='crop']
    if fields:
        boxes=bld[1] if bld else []
        bld=kzhighart.attach(bld,fields,box,mesh,SIZE)
        if bld:bld=bld[0],boxes,bld[2]
    return bld
