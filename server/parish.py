"""Compact chapel and five-cupola parish church on mapped sites."""
import numpy as np
import math
import village

def classify(cls,sub,name):
    sub=str(sub or '').lower()
    if cls in ('semidetached_house','terrace','single_family','single_family_home'):return 'house'
    if cls in ('apartment','apartment_building','multifamily'):return 'apartments'
    if cls not in ('','yes','building','religious','place_of_worship'):return cls
    if sub=='religious' or cls in ('religious','place_of_worship') or not sub:
        if any(word in name for word in ('mosque','synagogue','мечеть','синагог','baptist','баптист','мусульман','католич','костёл','буддий','лютеран')):return 'religious'
        if any(word in name for word in ('часовн','chapel','каплиц')):return 'chapel'
        if any(word in name for word in ('церков','церкв','церква','собор','храм','church','cathedral')):return 'church'
    if sub=='residential':return 'residential'
    if sub and sub not in ('building','unknown'):return sub
    return '' if cls=='yes' else cls

def clearance(r,p):
    edges=np.roll(r,-1,axis=0)-r
    rel=p-r
    d=np.clip((edges*rel).sum(1)/np.maximum((edges*edges).sum(1),1e-9),0,1)
    x,y=rel.T
    cross=(y>0)!=(np.roll(y,-1)>0)
    if np.count_nonzero(x[cross]-y[cross]*edges[cross,0]/edges[cross,1]>0)%2==0:return 0
    return np.linalg.norm(rel-edges*d[:,None],axis=1).min()

def choose(s,box):
    if (getattr(s,'ru_zone',None) or '').startswith('GE_'):return 0
    if s.cls not in ('church','chapel','cathedral') or s.holes or s.min_h or s.deck or s.portal:return 0
    if s.roof not in ('flat','gabled','hipped') or not 3<=s.height<=32 or s.steeple not in ('spire','campanile',False,None):return 0
    c,u,a,b=box
    r=s.ring
    area=abs(np.dot(r[:,0],np.roll(r[:,1],-1))-np.dot(r[:,1],np.roll(r[:,0],-1)))/2
    if b<2.15 or a>34 or a>4*b or area<.47*4*a*b or clearance(r,c)<min(3.25,b*.51):return 0
    v=np.array([-u[1],u[0]])
    if b>=4.4 and a>=6 and s.cls!='chapel' and all(clearance(r,c+x*a*.43*u+y*b*.40*v)>min(1.5,b*.21) for x in (-1,1) for y in (-1,1)):return 5
    return 1

def draw(m,s,box,z0,top,lite,materials,count):
    c,u,a,b=box
    v=np.array([-u[1],u[0]])
    stone=(245,239,210) if count==5 else (239,205,158)
    roof=(50,111,101) if count==5 else (53,93,156)
    gold=(255,195,63)
    palette=[stone,roof,gold,(255,255,245),(62,69,78),(101,69,47),(142,132,125)]
    tokens=[(materials.index(village.MAT),(*col,255)) for col in palette]
    faces=[]
    def quad(p,i,t=8):
        uv=[((t%4+.08+.84*x)/4,1-(t//4+.92-.84*y)/4) for x,y in ((0,0),(1,0),(1,1),(0,1))]
        faces.append((p,uv,i))
    def rect(pt,x,z,w,h,i,d=0,t=8):
        quad([pt(x-w/2,d,z),pt(x+w/2,d,z),pt(x+w/2,d,z+h),pt(x-w/2,d,z+h)],i,t)
    base=top-s.height
    edges=np.roll(s.ring,-1,axis=0)-s.ring
    front=s.front if s.front is not None else int(np.argmin(np.linalg.norm(edges,axis=1)))
    for j,(p,e) in enumerate(zip(s.ring,edges)):
        L=np.linalg.norm(e)
        D=e/L
        N=np.array([D[1],-D[0]])
        def pt(x,d,z):return (*list(p+D*x+N*d),z)
        rect(pt,L/2,z0,L,base+.48-z0,6,t=10)
        rect(pt,L/2,base+.48,L,s.height-.48,0)
        rect(pt,L/2,top-.36,L,.24,3,.04)
        if L<1.8:continue
        n=max(1,round(L/3.3))
        if j==front and n%2==0:n-=1
        for k in range(n):
            x=(k+.5)*L/n
            door=j==front and k==n//2
            w=min(1.65 if door else .91,L/n*.59)
            z=base if door else base+s.height*.29
            h=min(2.24 if door else 3,s.height*.62)
            rect(pt,x,z,w+.32,h,3,.05)
            rect(pt,x,z,w,h,5 if door else 4,.08,15 if door else 12)
            if not lite:
                for i in range(6):
                    def arc(k,r):
                        t=k*math.pi/6
                        return pt(x+r*math.cos(t),.075,z+h+r*math.sin(t))
                    quad([arc(i,w/2),arc(i,w/2+.16),arc(i+1,w/2+.16),arc(i+1,w/2)],3)
                    quad([arc(i,.001),arc(i,w/2),arc(i+1,w/2),arc(i+1,.001)],4)
                if not door:rect(pt,x,z,.065,h,3,.11)
        if not lite:
            for x in (.22,L-.22):rect(pt,x,base+.48,.31,s.height-.5,3,.035)
    rise=min(3,b*.48)
    for p,e in zip(s.ring,edges) if len(s.ring)==4 else ():
        m.tri((*p,top),(*(p+e),top),(*c,top+rise),(.03,.49),(.22,.49),(.125,.27),tokens[1])
    def dome(pos,r,main):
        steps=12 if main and not lite else 8
        z=top+rise+1.05*r
        def ring(radius,h):
            return [(*(pos+radius*r*(u*math.cos(t)+v*math.sin(t))),h) for t in np.arange(steps)*(2*math.pi/steps)]
        prev=ring(.74,top-.06)
        for rad,dz,i in [(.74,-.2,0),(.83,-.16,3),(.83,0,3),(.66,.07,1),(1,.49,2 if main else 1),(.94,.91,2 if main else 1),(.43,1.4,2 if main else 1),(.065,1.94,2)]:
            nxt=ring(rad,z+r*dz)
            for k in range(steps):
                q=[prev[k-1],prev[k],nxt[k],nxt[k-1]]
                quad(q,i)
                if dz==-.2 and not lite:
                    mid=(np.array(q[2])+q[3])*.5
                    mid[:2]+=(mid[:2]-pos)*.035
                    d=(np.array(q[2])-q[3])*.22
                    mid[2]-=.13*r
                    low=mid-[0,0,.58*r]
                    quad([low-d,low+d,mid+d,mid-d],4,12)
            prev=nxt
        def crossbar(dx,dy,dz,tilt=0):
            w,n=v,-u
            def endpoint(x,y,h):return (*(pos+r*(x*w+y*n)),z+r*(dz+h+x*tilt))
            low=[endpoint(x,y,-dy) for x,y in [(-dx,-.035),(dx,-.035),(dx,.035),(-dx,.035)]]
            high=[(x,y,h+2*r*dy) for x,y,h in low]
            for k in range(4):quad([low[k-1],low[k],high[k],high[k-1]],2)
            quad(high,2)
            quad(low[::-1],2)
        crossbar(.044,.53,2.42)
        crossbar(.34,.042,2.58)
        crossbar(.19,.036,2.82)
        crossbar(.21,.038,2.18,-.32)
    dome(c,min(3.25,b*.51),True)
    if count==5:
        for x in (-1,1):
            for y in (-1,1):dome(c+x*a*.43*u+y*b*.40*v,min(1.5,b*.21),False)
    pts,uv,ids=zip(*faces)
    m.quads(np.asarray(pts,float),np.asarray(uv,float),np.asarray(ids,np.int64),tokens)
