"""Reusable street modules. X follows the wall, Y points toward the road, Z points up."""
import numpy as np
import random,math
MAT='bne_arcade'
NAMES=('Passage','Red gables','Green gables','Brick arcade')
def choose(s,lo,hi):
    if not s.floors or s.min_h or s.holes or s.fr_house or s.deck or s.portal or s.steeple or hi-lo>1.7:return None
    if s.roof not in ('flat','gabled','hipped') or not 2<=s.floors<=9:return None
    retail=s.cls in ('retail','mall','shop','commercial','shopping_centre','shopping_mall','department_store','supermarket')
    mixed=s.cls in ('mixed_use','mixed','residential_commercial','shop_house')
    if not (retail or mixed or (s.shop and s.cls in ('residential','apartments'))):return None
    r=s.ring;e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if min(lengths)<.55 or max(lengths)<7 or len(r)>65:return None
    seed=int(s.seed*1000000007)
    if retail and s.roof=='flat' and (area>=1000 or (s.cls in ('mall','shopping_centre','shopping_mall') and area>=300)):
        if s.cls=='commercial' and s.floors>2:return None
        if 2.5<=s.height/s.floors<=6 and s.height<=38 and sum(lengths)*s.floors<=3500:
            if seed%100<58 or s.cls in ('mall','shopping_centre','shopping_mall'):return 0
        return None
    if not (2<=s.floors<=3 and 2.6<=s.height/s.floors<=4.7 and 65<=area<1000 and max(lengths)>=10):return None
    if not mixed and seed%100>=(56 if retail else 45):return None
    if len(r)==4:
        after=np.roll(e,-1,axis=0)
        if np.any(e[:,0]*after[:,1]<=e[:,1]*after[:,0]) or min(lengths)<4:return None
    if len(r)!=4 and s.roof!='flat':return None
    return 1+(seed//100)%3

def uv(t):
    x=512*(t%4)+8.5
    y=(t//4*128 if t<40 else 1280+(t-40)//4*256)+8.5
    a,b=x/2048,(x+495)/2048
    c,d=1-(y+(111 if t<40 else 239))/2048,1-y/2048
    return ((a,c),(b,c),(b,d),(a,d))
UV=[uv(i) for i in range(52)]
COL=['ffffff','b99868','f3eddc','52636a','8e3829','29593d','c8c2b6','777269','d4af79']
class Kit:
    def __init__(self,lite=False):
        self.faces=[];self.lite=lite;self.custom={}
        self.wall((0.,0.),(1.,0.))
    def wall(self,a,u):
        self.a=a;self.u=u
    def pt(self,x,y,z):
        a,b=self.a;dx,dy=self.u
        return (a+x*dx+y*dy,b+x*dy-y*dx,z)
    def q(self,pts,t,c=0):self.faces.append((pts,t,c))
    def panel(self,x,X,y,z,Z,t,c=0):
        self.q([self.pt(x,y,z),self.pt(X,y,z),self.pt(X,y,Z),self.pt(x,y,Z)],t,c)
    def box(self,x,X,y,Y,z,Z,t=51,c=0,back=False):
        self.panel(x,X,Y,z,Z,t,c)
        if back:self.panel(X,x,y,z,Z,t,c)
        for xx,p,q in [(x,y,Y),(X,Y,y)]:
            self.q([self.pt(xx,p,z),self.pt(xx,q,z),self.pt(xx,q,Z),self.pt(xx,p,Z)],51,c)
        for zz,p,q in [(Z,Y,y),(z,y,Y)]:
            self.q([self.pt(x,p,zz),self.pt(X,p,zz),self.pt(X,q,zz),self.pt(x,q,zz)],51,c)
    def sign(self,x,w,z,h,tenant,y):
        if not self.lite:self.box(x,x+w,y-.14,y,z,z+h,51,3)
        self.panel(x+.025,x+w-.025,y+.014,z+.018,z+h-.018,tenant)
    def shop(self,x,w,z,h,tenant,brick,door=True):
        self.panel(x,x+w,0,z,z+h,brick)
        if door and w>=4.1:
            opening=min(w*.49,2.74)
            mid=x+(w*.54 if tenant%2 else w*.43)
            self.panel(mid-opening/2,mid+opening/2,.048,z+.02,z+h*.73,47)
            for left,right in [(x+.18,mid-opening/2-.09),(mid+opening/2+.09,x+w-.18)]:
                if right-left>.32:
                    self.panel(left,right,.038,z+.13*h,z+h*.69,46)
                    if not self.lite:self.box(left,right,.04,.19,z+.1*h,z+.13*h,51,2)
        else:self.panel(x+.19,x+w-.19,.034,z+.06,z+h*.73,47 if door else 46)
        self.sign(x+.055,w-.11,z+h*.738,h*.245,tenant,.25)
        if not self.lite:
            self.box(x+.02,x+.18,.01,.135,z,z+h*.73,brick)
            self.box(x+.09,x+w-.09,.01,.47,z+h*.705,z+h*.73,51,3)
    def flat(self,x,w,z,h,brick,j):
        self.panel(x,x+w,0,z,z+h,brick)
        trim=40 if brick==41 else 41
        count=max(1,round(w/2.85))
        for k in range(count):
            center=x+(k+.5)*w/count
            a=min(w/count*.29,.98)
            if a<.38:continue
            self.panel(center-a-.1,center+a+.1,.026,z+.21*h,z+.83*h,trim)
            self.panel(center-a,center+a,.052,z+.25*h,z+.78*h,48+(j+k)%2)
            if not self.lite:self.box(center-a-.12,center+a+.12,.03,.18,z+.21*h,z+.245*h,51,2)
    def awning(self,x,w,z,t):
        self.q([self.pt(x,1,z),self.pt(x+w,1,z),self.pt(x+w,.01,z+.23),self.pt(x,.01,z+.23)],t)
        self.panel(x,x+w,1,z-.09,z,51,5 if t==42 else 4)
        for xx,p,q in [(x,0,1),(x+w,1,0)]:
            self.q([self.pt(xx,p,z-.09),self.pt(xx,q,z-.09),self.pt(xx,q,z+.23*(1-q)),self.pt(xx,p,z+.23*(1-p))],t)
    def pediment(self,x,w,z,t):
        # Projected cross gable with a stepped brick surround.
        half=w*.5;rise=min(2.35,w*.42)
        for k in range(6):
            a=half*(1-k/6)
            self.box(x-a,x+a,.01,.24,z+k*rise/6,z+(k+1)*rise/6,41 if t==42 else 40,0,True)
        for side in (-1,1):
            l,r=sorted((x,x+side*(half+.14)))
            def height(X):return z+rise+.35-abs(x-X)*rise/(half+.14)
            self.q([self.pt(l,.43,height(l)),self.pt(r,.43,height(r)),self.pt(r,-1.35,height(r)),self.pt(l,-1.35,height(l))],t)
            self.q([self.pt(l,.43,height(l)-.115),self.pt(r,.43,height(r)-.115),self.pt(r,.43,height(r)),self.pt(l,.43,height(l))],51,5 if t==42 else 4)
        a=min(.72,w*.14)
        self.panel(x-a,x+a,.28,z-.1,z+rise*.48,48)
        for k in range(8):
            def arc(j,R):
                theta=math.pi*(1-j/8)
                return self.pt(x+R*math.cos(theta),.305,z+rise*.48+R*.78*math.sin(theta))
            self.q([arc(k,a),arc(k+1,a),arc(k+1,a+.14),arc(k,a+.14)],51,2 if t==42 else 4)
            self.q([arc(k,.003),arc(k+1,.003),arc(k+1,a),arc(k,a)],50)
    def mall(self,x,w,z,h,tenant,level,door,depth):
        self.panel(x,x+w,0,z,z+h,44)
        self.panel(x+.12,x+w-.12,.045,z+(.12*h if level else .015),z+.693*h,45 if level else 47 if door else 46)
        self.box(x+.01,x+w-.01,.055,depth,z+.69*h,z+h,44,1)
        self.sign(x+.12,w-.24,z+.717*h,h*.252,tenant,depth+.13)
        if not self.lite:
            self.box(x,x+.125,.01,.18,z,z+h*.69,51,2)
            if level:self.box(x+.02,x+w-.02,.03,.21,z+.065*h,z+.11*h,51,6)
    def entrance(self,x,w,z,h):
        self.box(x,x+w,.04,1.78,z+h*.65,z+h*.721,51,1)
        if not self.lite:
            for k in range(3):
                self.box(x+.48,x+w-.48,.01,1.88-k*.34,z-.06,z+.085*(k+1),51,6)
        for xx in [x+.24,x+w-.24]:
            self.box(xx-.15,xx+.15,1.21,1.53,z,z+h*.65,44,2,True)
            if not self.lite:
                for k in range(2):self.box(xx-.24,xx+.24,1.15,1.6,z+h*.65-.13-.21*k,z+h*.65-.035-.21*k,51,1,True)
    def flush(self,m,materials):
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),np.asarray([self.custom.get(j,UV[i]) for j,i in enumerate(t)],float),np.asarray(c,np.int64),[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in COL])

def hip(kit,r,top,t):
    lens=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    a,b,c,d=np.roll(r,-int(lens.argmax()),axis=0)
    u=(a+d)/2;v=(b+c)/2
    amount=min(.38,.38*min(lens)/max(lens))
    left=u+(v-u)*amount;right=v+(u-v)*amount
    H=min(3.4,min(lens)*.24)
    # Project tile UVs along the eave so the courses stay parallel on a hip.
    for p,q,Q,P in [(a,b,right,left),(c,d,left,right),(b,c,right,right),(d,a,left,left)]:
        e=q-p;den=e@e
        ta,tb=[float(np.clip(((point-p)@e)/den,0,1)) for point in (P,Q)]
        (u,v),(U,_),(_,V),_=UV[t]
        kit.custom[len(kit.faces)]=[(u,v),(U,v),(u+tb*(U-u),V),(u+ta*(U-u),V)]
        if Q is P:
            # Split the eave in three and use two triangles with one shared apex.
            kit.custom.pop(len(kit.faces))
            middle=(p+q)*.5+(p-P)*.001
            kit.custom[len(kit.faces)]=[(u,v),((u+U)/2,v),(U,v),(u+ta*(U-u),V)]
            kit.q([(*p,top),(*middle,top),(*q,top),(*P,top+H)],t)
        else:kit.q([(*p,top),(*q,top),(*Q,top+H),(*P,top+H)],t)

def assemble(s,z0,top,lite,kind):
    kit=Kit(lite);r=s.ring
    seed=int(s.seed*1000000007);rng=random.Random(seed)
    deck=list(range(40));rng.shuffle(deck)
    edges=np.roll(r,-1,axis=0)-r;lens=np.linalg.norm(edges,axis=1)
    front=s.front if s.front is not None and 0<=s.front<len(r) and lens[s.front]>=min(11,max(lens)*.72) else int(lens.argmax())
    base=top-s.height;h=s.height/s.floors
    tile=42 if kind==2 else 43 if kind==1 else 42+seed%2
    if kind==0 and sum(lens)*s.floors>2200:kit.lite=True
    serial=0
    for i,(a,d,L) in enumerate(zip(r,edges,lens)):
        kit.wall(a,d/L)
        if z0<base:kit.panel(0,L,0,z0,base,50)
        main=i==front
        facing=main or (L>=9 and (i in (s.street or ()) or (kind==0 and L>=max(lens)*.47)))
        n=max(1,round(L/(6.7 if kind==0 else 5.7)))
        w=L/n
        if kind==0:
            middle=n//2
            for k in range(s.floors):
                for j in range(n):
                    x=j*w;z=base+k*h
                    if facing:
                        depth=1.16 if k==0 and main else .33+.09*(k%3)
                        kit.mall(x,w,z,h,deck[serial%40],k,j==middle or j%4==1,depth)
                        serial+=1
                    else:kit.panel(x,x+w,0,z,z+h,44,2 if k%2 else 0)
            if main:
                kit.entrance(middle*w,w,base,h)
                if n>=4:
                    left=(middle-1)*w;right=(middle+2)*w
                    for x in (left+.18,right-.18):
                        kit.box(x-.15,x+.15,1.05,1.36,base,base+.65*h,44,2,True)
                    for x,X in [(left,middle*w),((middle+1)*w,right)]:
                        kit.box(x,X,.03,1.75,base+h*.65,base+h*.72,51,1)
                    # Broad angled cladding frames the entrance glazing.
                    for k in range(1,s.floors):
                        z=base+k*h
                        x=right if k%2 else left
                        sign=-1 if k%2 else 1
                        u=x+sign*w*.65
                        a,b=sorted((x,u))
                        offset=sign*w*.18
                        kit.q([kit.pt(a,.24,z+.11*h),kit.pt(b,.24,z+.11*h),kit.pt(b+offset,.24,z+.69*h),kit.pt(a+offset,.24,z+.69*h)],44,1)
                    kit.box(left,right,.01,.39,top+.42,top+1.04,44,1,True)
            if L>2:kit.box(.015,L-.015,0,.25,top,top+.41,44,2,True)
        else:
            for j in range(n):
                x=j*w
                accent=(j+seed)%3==1
                if facing:
                    kit.shop(x,w,base,h,deck[serial%40],41 if accent or kind==3 else 40)
                    serial+=1
                else:kit.flat(x,w,base,h,41 if kind==3 else 40,j)
                for k in range(1,s.floors):
                    brick=41 if (kind==3 and not accent) or (kind==2 and j==n//2 and main) else 40
                    kit.flat(x,w,base+k*h,h,brick,j+k)
                if facing and w>=3.5 and (j+seed)%3==0:kit.awning(x+.07,w-.14,base+h*.64,tile)
                if main and w>3.3 and (j==n//2 or n>=6 and j==1):
                    kit.pediment(x+w/2,min(w*.84,5.4),top,tile)
            if L>1.4:
                for k in range(1,s.floors):kit.box(.005,L-.005,.005,.135,base+k*h,base+k*h+.115,41)
                kit.box(.01,L-.01,.002,.26,top-.14,top,51,5 if tile==42 else 4)
    if kind:
        if len(r)==4:hip(kit,r,top,tile)
    return kit
