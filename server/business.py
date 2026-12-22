"""Procedural glass offices, standalone stores and shopping centres."""
import math,random
import numpy as np
MAT='bne_business'
NAMES=('Spire','Terraces','Helix','Arc','Market','High street','Gallery','Orbit','Quarter')
OFFICES={'office','offices','commercial','business_center','office_building'}
STORES={'retail','mall','shop','shopping_centre','supermarket','department_store','shopping_mall'}
GLASS=('80c7ed','65bbaa','b5c9da','81a4da','edaa75','819097','a7d7dc','ceb690')
def choose(s,lo,hi):
    if s.cls not in OFFICES|STORES or not s.floors or s.deck or s.portal or s.steeple or s.fr_house or s.holes:return None
    if s.roof not in ('flat','skillion') or not 4<=len(s.ring)<=100 or hi-lo>5:return None
    r=s.ring;e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if min(lengths)<.15 or max(lengths)<4 or sum(lengths)>1400:return None
    k=int(s.seed*1000000007)
    if s.cls in STORES or (s.cls=='commercial' and s.floors<=2):
        if s.roof!='flat' or s.min_h or not 2.6<=s.height<=36 or area<22:return None
        if area>=1150 or (s.cls in ('mall','shopping_mall','shopping_centre') and area>400):
            return 6+(k//31)%3
        if s.floors<=2 and s.height<=12:return 3+int(s.floors)
        if s.cls in STORES:return None
    if not 3<=s.floors<=125 or not 9<=s.height<=490 or not 95<=area<=11000:return None
    if sum(lengths)>630 or sum(lengths)*s.floors>45000:return None
    return (k//17)%4 if s.floors>=10 else 1+k%3

def palette(s):
    k=int(s.seed*1000000007)
    glass=GLASS[(k//103)%len(GLASS)]
    accent=('b63730','258474','d59845','36699a','884559','40877c')[(k//67)%6]
    colors=[glass,'f5f1e9','293744','bdc9d0',accent,'ffffff','717e88','dbb77b','364a56','df6e38','3e8267','9a4432','4a668c','885970']
    out=[tuple(bytes.fromhex(c))+(255,) for c in colors]
    for gain in (.68,.8,.92,1.06,1.16):
        out.append(tuple(min(255,round(x*gain)) for x in out[0][:3])+(255,))
    return out

class Faces:
    def __init__(self):self.p=[];self.uv=[];self.ids=[]
    def q(self,p,t,c,w=1.,h=1.):
        self.p.append(p);self.ids.append(c)
        u=(t%4*512+16.5)/2048;v=1-(t//4*512+495.5)/2048
        U=u+479*w/2048;V=v+479*h/2048
        self.uv.append(((u,v),(U,v),(U,V),(u,V)))
    def flush(self,m,s,materials,collision):
        if not self.p:return
        tokens=[(materials.index(MAT),color) for color in palette(s)] if collision is None else [collision]
        ids=self.ids if collision is None else [0]*len(self.p)
        m.quads(np.asarray(self.p,float),np.asarray(self.uv,float),np.array(ids,np.int64),tokens)

def tower(m,s,z0,top,lite,materials,kind,collision=None):
    r=np.asarray(s.ring,float);c=r.mean(0);rel=r-c
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    u=e[lengths.argmax()]/max(lengths)
    convex=np.all(e[:,0]*np.roll(e[:,1],-1)-e[:,1]*np.roll(e[:,0],-1)>=-.0001)
    front=s.front if s.front is not None and 0<=s.front<len(r) and lengths[s.front]>=5 else int(lengths.argmax())
    rounded=kind==3 and convex and len(r)<=8 and min(lengths)>8 and not s.min_h
    if rounded:
        # Collinear subdivisions at the lobby become quadratic arcs on the upper floors.
        mapped=[];curved=[]
        for i,point in enumerate(r):
            radius=min(7.,.29*min(lengths[i-1],lengths[i]))
            a=point-e[i-1]*radius/lengths[i-1];b=point+e[i]*radius/lengths[i]
            for t in (0,.25,.5,.75,1):
                mapped.append(a*(1-2*t)+point*2*t if t<=.5 else point*(2-2*t)+b*(2*t-1))
                curved.append(a*(1-t)**2+point*(2*t*(1-t))+b*t*t)
        r=np.array(mapped);rel=r-c;curve=np.array(curved)-c
        e=np.roll(r,-1,axis=0)-r;lengths=np.linalg.norm(e,axis=1)
        front=5*front+4
    seed=int(s.seed*1000000007)
    f=int(s.floors);base=top-s.height;h=s.height/f
    elevated=(s.min_h or 0)>.5
    start=0 if elevated else 1
    # Keep the mapped base and inset the upper storeys only on convex plans.
    def section(k,scale=1):
        t=(k-start)/(f-start)
        xy=rel
        if convex:
            if kind==0:xy=rel*(1-.21*t**1.7)
            if kind==2:
                angle=(1 if seed%2 else -1)*1.14*t
                ca,sa=math.cos(angle),math.sin(angle)
                rotated=rel@np.array([[ca,sa],[-sa,ca]])
                # Fit the rotated slab inside each original boundary half-plane.
                normals=np.column_stack([e[:,1],-e[:,0]])
                limits=(normals*rel).sum(1)
                fit=min(limits/np.maximum((normals@rotated.T).max(1),.001))
                xy=rotated*min(1-.12*t,fit)
            if kind==3:
                mix=min(1.,(k-start)/3)
                xy=(rel*(1-mix)+curve*mix if rounded else rel)*(1-.16*t**3)
        z=np.full(len(r),base+h*k)
        if kind==0 or s.roof=='skillion':
            run=rel@u
            z-=min(14.,s.height*.12)*t*(run-run.min())/max(.01,np.ptp(run))
        return np.column_stack([c+xy*scale,z])
    faces=Faces()
    ring=section(start)
    def span(A,B,C,D,tex,color,rows=4):
        L=np.linalg.norm(B[:2]-A[:2])
        n=1 if collision is not None else max(1,round(L/13.5))
        if n==1:faces.q([A,B,C,D],tex,color,min(1,max(.125,round(L/1.7)/8)),rows/4);return
        for j in range(n):
            a=j/n;b=(j+1)/n
            faces.q([A+(B-A)*a,A+(B-A)*b,D+(C-D)*b,D+(C-D)*a],tex,color,1,rows/4)
    if not elevated:
        for i,a in enumerate(r):
            j=(i+1)%len(r)
            A=np.r_[a,z0];B=np.r_[r[j],z0]
            if collision is None:
                span(A,B,ring[j],ring[i],1,0 if i!=front else 4,1)
                if i==front:
                    axis=e[i]/lengths[i];n=np.array([axis[1],-axis[0]])
                    mid=(a+r[j])/2+n*.06
                    def door(x,y,z):return (*(mid+x*axis+y*n),z)
                    w=min(2.8,lengths[i]*.39)
                    faces.q([door(-w,0,base),door(w,0,base),door(w,0,base+h*.92),door(-w,0,base+h*.92)],5,5)
                    if not lite:
                        faces.q([door(-w,1,h+base),door(w,1,h+base),door(w,0,h+base),door(-w,0,h+base)],7,3)
                        faces.q([door(-w,1,h+base-.19),door(w,1,h+base-.19),door(w,1,h+base),door(-w,1,h+base)],7,2)
            else:faces.q([A,B,ring[j],ring[i]],7,2)
    scale=1.
    cuts=sorted(set(range(start,f,4))|{f}|({round(f*.48),round(f*.79)} if kind==1 and convex and f>=10 else set()))
    for k,l in zip(cuts,cuts[1:]):
        step=kind==1 and convex and f>=10 and k in (round(f*.48),round(f*.79))
        if step:
            scale-=.135
            inner=section(k,scale)
            for i in range(len(r)):
                j=(i+1)%len(r)
                faces.q([ring[i],ring[j],inner[j],inner[i]],7,6)
            ring=inner
        upper=section(l,scale)
        for i,A in enumerate(ring):
            j=(i+1)%len(r);B=ring[j];C=upper[j];D=upper[i]
            tint=14+min(4,int(k/f*4)+int((i+seed)%3==0))
            span(A,B,C,D,kind,tint,l-k)
            if collision is not None:continue
            if (kind==1 or kind==3 or l==f or step) and lengths[i]>1:
                off=(A+B)/2;off[2]=0;off[:2]-=c
                off*=.06/max(np.linalg.norm(off),.1)
                dz=np.array([0,0,.18 if l!=f else .43])
                faces.q([D+off-dz,C+off-dz,C+off,D+off],7,3 if kind!=1 else 2)
            if not lite and kind in (0,2) and lengths[i]>2:
                for a in (0,.97):
                    b=a+min(.03,.32/lengths[i])
                    off=np.r_[rel[i]*.004,0.]
                    faces.q([A+(B-A)*a+off,A+(B-A)*b+off,D+(C-D)*b+off,D+(C-D)*a+off],7,3)
        ring=upper
    faces.flush(m,s,materials,collision)
    tok=collision if collision is not None else (materials.index(MAT),palette(s)[6])
    m.poly([tuple(p) for p in ring],[(.88,.62)]*len(ring),tok)
    if elevated:m.poly([(*p,base) for p in r[::-1]],[(.88,.62)]*len(r),tok)

def retail(m,s,z0,top,lite,materials,kind):
    seed=int(s.seed*1000000007)
    r=s.ring;edges=np.roll(r,-1,axis=0)-r
    lens=np.linalg.norm(edges,axis=1)
    front=s.front if s.front is not None and 0<=s.front<len(r) and lens[s.front]>=min(9,.6*max(lens)) else int(lens.argmax())
    base=top-s.height;H=s.height
    mall=kind>=6
    faces=Faces()
    for side,(a,e,L) in enumerate(zip(r,edges,lens)):
        dx,dy=e/L
        def pt(x,y,z):return (a[0]+dx*x+dy*y,a[1]+dy*x-dx*y,z)
        def panel(x,X,y,z,Z,t,c):
            faces.q([pt(x,y,z),pt(X,y,z),pt(X,y,Z),pt(x,y,Z)],t,c)
        def box(x,X,y,Y,z,Z,t,c):
            panel(x,X,Y,z,Z,t,c)
            if Z>top:panel(X,x,y,z,Z,t,c)
            for xx,p,q in ((x,y,Y),(X,Y,y)):
                faces.q([pt(xx,p,z),pt(xx,q,z),pt(xx,q,Z),pt(xx,p,Z)],7,c)
            for zz,p,q in ((Z,Y,y),(z,y,Y)):
                faces.q([pt(x,p,zz),pt(X,p,zz),pt(X,q,zz),pt(x,q,zz)],7,c)
        def label(x,w,z,h,t):
            panel(x-w*.5,x+w*.5,.39,z,z+h,t,5)
        main=side==front
        n=max(1,round(L/5.4))
        w=L/n
        accent=(4,9,10,11,12,13)[seed%6]
        plinth=min(4.3,H*(.41 if kind==5 else .67))
        for j in range(n):
            x=j*w;X=x+w
            panel(x,X,0,z0,base,7,2)
            door=main and (j==n//2 if mall else j%2==0)
            window=main or (side+1)%len(r)==front or (side==((front+1)%len(r)) and mall)
            panel(x,X,0,base,base+plinth,5 if door else 4 if window else 6,5 if window else 6)
            if window and not lite:box(x,x+.13,0,.13,base,base+plinth,7,2)
            color=1 if not mall else (1,2,3)[kind-6]
            if kind==8:color=(1,4,2,3)[(j//2+seed)%4]
            if kind==6 and j%5==1:color=6
            panel(x,X,0,base+plinth,top,6,color)
            if kind==5 and L>=2:
                panel(x+.25,X-.25,.045,base+H*.62,base+H*.91,0,4)
            if kind==7 and L>4:
                panel(x,X,.04,base+plinth+.15,top-.18,2,0)
            if mall and not lite and L>3:
                box(x+.03,x+.22,.06,.27,base+plinth,top+.1,7,3 if kind!=8 else 2)
        if L<2.8:continue
        box(.01,L-.01,.005,.24,top-.16,top+.24,7,accent if kind!=6 else 2)
        if not main:
            if mall:box(.02,L-.02,.02,.24,base+plinth-.1,base+plinth+.2,7,accent)
            continue
        if not mall:
            z=base+plinth
            h=H*(.19 if kind==5 else .29)
            shops=max(1,round(L/10))
            for j in range(shops):
                x=j*L/shops;X=(j+1)*L/shops
                t=8+(seed+3*j)%5
                box(x+.03,X-.03,.035,.33,z,z+h,7,9+t-8)
                width=min((X-x)*.88,h*4.3)
                label((x+X)/2,width,z+h*.135,h*.74,t)
            if not lite:box(.06,L-.06,.05,.94,z-.11,z+.015,7,2)
        else:
            center=(n//2+.5)*w if n>=3 else L/2
            width=min(17.,L*.55,2*(L-center)-.32)
            l=center-width/2;u=center+width/2
            # A projecting entrance breaks up the otherwise flat retail frontage.
            rise=min(2.7,H*.19)
            box(l,u,.035,.31,base+plinth,top+rise,6,accent if kind!=7 else 2)
            for x in (l,u-.47):box(x,x+.47,.04,.49,base,top+rise+.08,7,1 if kind!=6 else 2)
            h=min(2.4,width/5,(H+rise-plinth)*.78)
            label(center,min(width-.99,4.7*h),top+rise-h-.22,h,kind+7)
            box(l-.1,u+.1,.035,1.48,base+plinth-.2,base+plinth+.04,7,3 if kind!=7 else 7)
            if kind==7:
                # Faceted half-round drum above the entrance.
                radius=width*.43
                for j in range(10):
                    def arc(t,z):return pt(center-radius*math.cos(t*math.pi/10),.36+1.85*math.sin(t*math.pi/10),z)
                    z=top+rise-h-.38
                    if z>base+plinth+.3:
                        faces.q([arc(j,base+plinth+.08),arc(j+1,base+plinth+.08),arc(j+1,z),arc(j,z)],1,0,.25,.65)
                        A=arc(j,z);B=arc(j+1,z)
                        faces.q([A,B,pt(center-radius*math.cos((j+1)*math.pi/10),.31,z),pt(center-radius*math.cos(j*math.pi/10),.31,z)],7,3)
            if kind==6:
                # Raised glazed entrance pavilion with silver mullions.
                if H>=7:
                    for j in range(5):
                        xx=l+.57+(width-1.14)*j/5
                        panel(xx,xx+(width-1.14)/5-.06,.414,base+plinth+.18,top+rise-h-.41,1,0)
            if kind==6 and not lite:
                for j in range(n):
                    x=(j+.5)*w
                    if abs(x-center)>width*.5+w*.5:
                        box(x-w*.42,x+w*.42,.04,.35,base+plinth+.2,top-.2,7,2)
                        panel(x-w*.38,x+w*.38,.38,base+plinth+.33,top-.32,3,0)
    if mall and len(r)==4:
        # Inset skylights on convex roofs, built by interpolating opposite edges.
        nxt=np.roll(edges,-1,axis=0)
        if np.all(edges[:,0]*nxt[:,1]>edges[:,1]*nxt[:,0]) and min(lens)>13:
            a,b,c,d=np.roll(r,-front,axis=0)
            def roof(x,y,h):
                return (*((a*(1-x)+b*x)*(1-y)+(d*(1-x)+c*x)*y),top+h)
            for start,end in ([ (.18,.82) ] if kind==6 else [(.18,.37),(.63,.82)] if kind==7 else [(.33,.67)]):
                steps=8 if kind==6 else 2
                for j in range(steps):
                    def sample(k):
                        t=k/steps
                        return .32+.36*t,.05+(2.45*math.sin(math.pi*t) if kind==6 else 1.35*(1-abs(t*2-1)))
                    y,h=sample(j);Y,H=sample(j+1)
                    faces.q([roof(start,y,h),roof(end,y,h),roof(end,Y,H),roof(start,Y,H)],1 if kind!=8 else 6,0 if kind!=8 else 3)
                    for x in [start,end]:
                        side=[roof(x,y,0),roof(x,Y,0),roof(x,Y,H),roof(x,y,h)]
                        faces.q(side if x==end else side[::-1],7,6)
    faces.flush(m,s,materials,None)
