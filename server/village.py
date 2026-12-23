"""Village set. Pure Python model shared between Blender and the road-tile exporter."""
import math
import numpy as np
import ps_flats, finishes
MAT="bne_ps6_village"
HOUSES={'house','detached','bungalow','dacha','cabin','summer_house','residential'}
def choose(s,lo,hi):
    f=s.floors
    if not f or f>3 or f<1 or s.cls not in HOUSES|{'apartments','building','',None}:return None
    if s.holes or s.fr_house or s.deck or s.portal or s.min_h or s.steeple or s.shop or s.windows is False:return None
    if not 2.45<=s.height/f<=3.9 or hi-lo>min(2.8,max(1.5,s.height*.5)) or s.roof not in ('gabled','hipped','flat'):return None
    if len(s.ring)<4 or len(s.ring)>18:return None
    r=np.asarray(s.ring);e=np.roll(r,-1,axis=0)-r
    area=abs(float(np.dot(r[:,0],e[:,1])-np.dot(r[:,1],e[:,0])))*.5
    lengths=np.linalg.norm(e,axis=1)
    if min(lengths)<.85 or max(lengths)>61:return None
    if s.cls in ('','building',None) and (ps_flats.MODE!='russia' or s.plain):return None
    key=int(float(s.seed)*1000000007)
    tagged=s.cls in HOUSES or s.cls=='apartments'
    if f in (2,3) and (95 if s.cls=='apartments' else 145)<=area<=1800 and s.cls in ('apartments','residential','building','',None) and max(lengths)>=11:
        if key%100>=(98 if tagged else 93):return None
        return 6+(key//100)%2
    if f>2 or s.cls=='apartments' or not (26 if tagged else 38)<=area<=(325 if tagged else 235) or max(lengths)>26:return None
    if not tagged and s.roof=='flat' and (area>165 or max(lengths)>19 or min(lengths)<1.3):return None
    if key%100>=(98 if tagged else 92):return None
    if 60<=key%100<78:return 8+(key//100)%2
    return (key//100)%6

def model(r,f,top,height,z0,front,style,roof,rise,seed,lite=False,across=False):
    r=np.asarray(r,float);edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    if front is None or front<0 or front>=len(r) or lengths[front]<4:front=int(lengths.argmax())
    base=top-height+.45;fh=(height-.45)/f
    aged=style in (8,9)
    brick=style==9
    if aged:style=4 if brick else 1
    timber=style<4;flats=style>=6
    cap=8 if timber else 9
    metal=(7,6,11)[(seed//1319)%3]
    if aged:metal=11 if brick else 6
    faces=[]
    def emit(p,t,uv=None):
        if uv is None:uv=[(0,0),(1,0),(.5,1)] if len(p)==3 else [(0,0),(1,0),(1,1),(0,1)]
        faces.append((p,[((t%4+(16.5+479*u)/512)/4,1-(t//4+(495.5-479*v)/512)/4) for u,v in uv],0))
    for side,(a,d,L) in enumerate(zip(r,edges,lengths)):
        dx,dy=d/L
        def pt(x,y,z):return (a[0]+dx*x-dy*y,a[1]+dy*x+dx*y,z)
        def panel(x,y,z,w,h,t):emit([pt(x,y,z),pt(x+w,y,z),pt(x+w,y,z+h),pt(x,y,z+h)],t)
        def box(x,y,z,w,b,h,t,fronttile=None):
            p=[pt(x,y,z),pt(x+w,y,z),pt(x+w,y+b,z),pt(x,y+b,z)]
            q=[(u,v,z+h) for u,v,_ in p]
            for j in range(4):
                k=(j+1)%4
                emit([p[j],p[k],q[k],q[j]],fronttile if not j and fronttile!=None else t)
            emit(q,t);emit(p[::-1],t)
        panel(0,0,z0,L,base-z0,10)
        if flats:
            count=max(1,round(L/3.2))
            p,u,t=ps_flats.pattern(ps_flats.STYLES[style-6],count,f,(seed+side*13)%53,side==front,False,lite,L<7 or (L<13 and side!=front))
            q=p@np.array([[d[0]/(3.2*count),d[1]/(3.2*count),0],[-dy,dx,0],[0,0,fh/3]])
            q+=(a[0],a[1],base)
            q[p[:,2]<0,2]=base+.9375*p[p[:,2]<0,2]
            if roof!='flat':
                high=(p[:,1]<-.1)&(q[:,2]>top-.52)
                q[high,2]=top-.52+(q[high,2]-top+.52)*.29
            faces.extend((points,uv,1) for points,uv in zip(q.reshape(-1,4,3),u.reshape(-1,4,2)))
            if not lite:box(.01,-.075,top-.25,L-.02,.09,.14,8)
            continue
        n=max(2,round(L/(2.55 if timber else 3.05)))
        w=L/n
        for level in range(f):
            z=base+fh*level
            for j in range(n):
                panel(w*j,0,z,w,fh,style)
                x=(j+.5)*w
                decay=(seed+17*side+7*j+level*3)%11
                if aged and not lite and w>1.5:
                    # Broken courses of render and mismatched replacement siding.
                    for k in range(2+decay%3):
                        length=w*(.21+.045*((decay+3*k)%7))
                        xx=w*j+(.05 if decay%2 else w-length-.05)
                        panel(xx,-.009,z+.03+k*.127,length,.119,10 if brick else 3)
                    if decay%3==0:panel(w*j+.04,-.012,z+fh-.47,w*.34,.21,5 if brick else 2)
                if side==front and level==0 and j==n//2:
                    h=min(2.1,fh-.25)
                    panel(x-.52,-.024,z,1.04,h,14+style%2)
                    if lite:continue
                    for k in range(3):box(x-.87,-1.78+k*.31,z-.45+k*.15,1.74,1.79-k*.31,.15,10)
                    for m in [-.71,.71]:box(x+m-.047,-.94,z,.094,.094,h+.07,cap)
                    box(x-.96,-1.13,z+h+.04,1.92,1.15,.12,metal)
                    if timber:
                        for m in [-.73,.73]:box(x+m-.045,-.89,z+.77,.09,.88,.085,8)
                    continue
                if side!=front and (side+j+seed)%5==0:continue
                ww=min(w*.60,1.22 if timber else 1.62)
                hh=min(1.48,fh*.60);sill=z+fh*.30
                panel(x-ww/2,-.042,sill,ww,hh,12 if timber else 13)
                if lite:continue
                if aged and decay in (0,3,6):
                    for k in range(2+int(brick)):
                        zz=sill+.23+k*.36
                        slope=(.14 if k%2 else -.11)
                        xl,xr=x-ww*.55,x+ww*.55
                        emit([pt(xl,-.115,zz),pt(xr,-.115,zz+slope),pt(xr,-.115,zz+slope+.145),pt(xl,-.115,zz+.145)],3)
                elif aged and timber and ww>.85 and w>2.2:
                    for sign in (-1,1):
                        panel(x+sign*(ww/2+.24)-.16,-.084,sill-.045*(decay%3),.32,hh,2)
                box(x-ww/2-.09,-.12,sill-.072,ww+.18,.13,.075,8)
                if timber:
                    box(x-ww/2-.10,-.10,sill+hh,ww+.20,.11,.115,8)
                    for m in [-1,1]:
                        panel(x+m*(ww/2+.037)-.038,-.047,sill,.076,hh,8)
                    if side==front:
                        emit([pt(x-ww*.61,-.09,sill+hh+.105),pt(x+ww*.61,-.09,sill+hh+.105),pt(x,-.09,sill+hh+.26)],8)
        if not lite:
            box(.006,-.06,base,.12,.07,top-base-.13,cap)
            box(.004,-.088,top-.24,L-.008,.095,.12,cap)
            if f==2:box(.004,-.055,base+fh-.05,L-.008,.06,.10,cap)
    if roof!='flat' and len(r)==4:
        k=(int(np.argmin(lengths[:2]))+int(across))%2
        A,B,C,D=np.roll(r,-k,axis=0)
        mid=(A+B+C+D)*.25
        def xyz(a,h):return (float(a[0]),float(a[1]),float(h))
        l=(A+B)/2;rr=(C+D)/2
        # Three curved sections swept between opposite gables.
        if style<6 and f<=2 and seed//113%100<36 and rise>.35:
            kind=seed//12011%3
            for start,end in ((A,B),(C,D)):
                span=np.linalg.norm(end-start)
                tangent=(end-start)/span
                outward=np.array([tangent[1],-tangent[0]])
                def trim(x,X,z,Z,t,depth):
                    def point(u,y):return xyz((start+end)/2+tangent*u+outward*depth,top+y)
                    emit([point(x,z),point(X,z),point(X,Z),point(x,Z)],t)
                trim(-span/2,span/2,0,.1,8,.02)
                if rise>1.25 and span>3.6:
                    half=min(.42,span*.075)
                    for offset in ((0,),(-1.4,1.4),(-2.3,0,2.3))[kind]:
                        c=offset*half
                        trim(c-half,c+half,rise*.18,rise*.60,12,.055)
                        if not lite:
                            trim(c-half-.07,c+half+.07,rise*.18-.08,rise*.18,8,.065)
                            trim(c-half-.07,c+half+.07,rise*.60,rise*.60+.08,8,.065)
            steps=6 if lite else 12
            def section(t):
                u=abs(2*t-1)
                return top+rise*(1-u**(1.6,2.,3.4)[kind])**(.62,.5,.8)[kind]
            for j in range(steps):
                t=j/steps;v=(j+1)/steps
                p=xyz(A+(B-A)*t,section(t));q=xyz(A+(B-A)*v,section(v))
                b=xyz(D+(C-D)*v,section(v));a=xyz(D+(C-D)*t,section(t))
                emit([p,q,b,a],metal,[(t,0),(v,0),(v,1),(t,1)])
                emit([xyz(l,top),q,p],style)
                emit([xyz(rr,top),a,b],style)
                if not lite and j in (0,steps-1):
                    u0,u1=(a,p) if not j else (q,b)
                    emit([(x,y,z-.14) for x,y,z in (u0,u1)]+[u1,u0],8)
            return faces
        inset=min(.46,np.linalg.norm(B-A)/max(.1,2*np.linalg.norm(rr-l))) if roof=='hipped' else 0
        left=l+(rr-l)*inset;right=rr+(l-rr)*inset
        crown=top+rise
        fac=.36/max(1,np.linalg.norm(B-A)/2)
        def fascia(aa,bb):
            emit([(aa[0],aa[1],aa[2]-.115),(bb[0],bb[1],bb[2]-.115),bb,aa],8)
        for a,b,peak in [(A,B,left),(C,D,right)]:
            if inset:
                aa=xyz(a+(a-peak)*fac,top-rise*fac);bb=xyz(b+(b-peak)*fac,top-rise*fac)
                emit([aa,bb,xyz(peak,crown)],metal)
                if not lite:fascia(aa,bb)
            else:
                emit([xyz(a,top),xyz(b,top),xyz(peak,crown)],4 if style==6 else 5 if style==7 else style)
                if rise>1.5:
                    u=(b-a)/np.linalg.norm(b-a)
                    out=np.array([u[1],-u[0]])
                    cent=(a+b)/2+.03*out
                    size=min(.51,rise*.18)
                    z=top+rise*.22
                    emit([xyz(cent-u*size,z),xyz(cent+u*size,z),xyz(cent+u*size,z+size*1.68),xyz(cent-u*size,z+size*1.68)],12)

        # Extend the roof planes past the eaves.
        along=(rr-l)/np.linalg.norm(rr-l)
        shift=.22*along if not inset else 0*along
        for a,b,u,v in [(B,C,left,right),(D,A,right,left)]:
            direction=shift if a is B else -shift
            fac=.36/max(1,np.linalg.norm(B-A)/2)
            p=xyz(a+(a-u)*fac-direction,top-rise*fac)
            q=xyz(b+(b-v)*fac+direction,top-rise*fac)
            y=xyz(v+direction,crown);x=xyz(u-direction,crown)
            emit([p,q,y,x],metal)
            if not lite:
                for aa,bb in ([(p,q)] if inset else [(p,q),(q,y),(x,p)]):
                    emit([(aa[0],aa[1],aa[2]-.115),(bb[0],bb[1],bb[2]-.115),bb,aa],8)
        if not lite:
            chimney=left*.32+right*.68
            cx,cy=chimney
            for size,z,h,t in [(.44,crown-.5,1.24,4),(.56,crown+.74,.11,10)]:
                q=[]
                for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:q.append((cx+a*size/2,cy+b*size/2,z+h))
                emit(q,t)
                for j,a in enumerate(q):
                    b=q[(j+1)%4];emit([(a[0],a[1],z),(b[0],b[1],z),b,a],t)
    return faces


def draw(m,s,r,z0,top,lite,materials,style,rise):
    seed=int(float(s.seed)*1000000007)
    faces=model(r,int(s.floors),top,s.height,z0,s.front,style,s.roof,rise,seed,lite,bool(s.across))
    tokens=[(materials.index(n),(255,255,255,255)) for n in (MAT,ps_flats.MATS[0])]
    seed=int(float(s.seed)*1000000007)
    palette=finishes.colors(seed)
    if style in (8,9):
        palette=tuple(tuple(int(x*f) for x,f in zip(col[:3],factors))+(255,) for col,factors in zip(palette,[(.71,.65,.56),(.68,.51,.41),(1,1,1),(.67,.65,.59)]))
    tokens.extend([(tokens[0][0],palette[0]),(tokens[0][0],palette[1]),(tokens[1][0],palette[2]),(tokens[0][0],palette[3])])
    quads=[]
    for pts,uv,i in faces:
        if i==0:
            tile=finishes.tile(uv[0],4)
            if tile<=5:i=2
            elif tile in (6,7,11):i=3
            elif tile in (8,9):i=5
        elif finishes.tile(uv[0],8)<32:i=4
        if len(pts)==3:m.tri(*pts,*uv,tokens[i])
        else:quads.append((pts,uv,i))
    pts,uv,ids=zip(*quads)
    m.quads(np.asarray(pts,float),np.asarray(uv,float),np.asarray(ids,np.int64),tokens)
