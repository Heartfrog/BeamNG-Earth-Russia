"""Armenian sacred buildings and carved monuments. Local metres, Z up."""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
import armenia as am,gehomes
from geheritage import rectangle,edges,prism,band,cross
from geculture import ring

MAT='bne_am_culture'
CARVINGS=(4,5,6,8,9,10)
FORMS=('chapel','basilica','domed','cross_plan','cathedral','monastery')
HEIGHTS=dict(zip(FORMS,(19,27,44,44,65,48)))
@lru_cache(None)
def records(layer):
    rows=json.loads((Path(__file__).parent/'data/am_culture.json').read_bytes())[layer]
    return rows,np.array([row[:2] for row in rows])

def match(lat,lon):
    """Use only mapped points inside the footprint. Never snap to a nearby house."""
    rows,xy=records('amfaith')
    lo=np.array([lat.min(),lon.min()]);hi=np.array([lat.max(),lon.max()])
    start,end=np.searchsorted(xy[:,0],[lo[0],hi[0]+1e-10])
    if start==end:return ''
    ids=start+np.flatnonzero((xy[start:end,1]>=lo[1])&(xy[start:end,1]<=hi[1]))
    hits=set()
    for idx in ids:
        y,x=xy[idx]
        mask=(lat>y)!=(np.roll(lat,1)>y)
        a=np.flatnonzero(mask)
        if np.count_nonzero(x<lon[a]+(y-lat[a])*(lon[a-1]-lon[a])/(lat[a-1]-lat[a]))%2:
            hits.add(rows[idx][2])
    return next((k for k in ('exclude','cathedral','monastery','church','chapel') if k in hits),'')

def classify(s,at,part):
    if at.get('ruins') in ('yes',True) or part or at.get('_parts_drawn') or s.fr_house or s.deck:return ''
    cls=s.cls or ''
    if cls not in ('church','chapel','cathedral','monastery','religious','place_of_worship','building','yes',''):return ''
    if at.get('subtype') not in (None,'','unknown','religious','civic','cultural'):return ''
    name=str(at.get('name') or '').lower()
    if any(w in name for w in ('synagogue','mosque','museum','street','school','hotel','ruins','catholic','evangelical','orthodox','կաթոլիկ','մզկիթ','ավերակ','թանգարան','դպրոց','католич','православ','мечеть')):return ''
    if str(at.get('religion') or '').lower() not in ('','christian','christianity','armenian_apostolic'):return ''
    if str(at.get('denomination') or '').lower() not in ('','armenian_apostolic','armenian apostolic','armenian_orthodox','armenian'):return ''
    mapped=at.get('_am_faith','')
    if mapped=='exclude':return ''
    if cls=='monastery' or mapped=='monastery' or any(w in name for w in ('monastery','վանք','монастыр')):return 'monastery'
    if cls=='cathedral' or mapped=='cathedral' or any(w in name for w in ('cathedral','մայր տաճար','собор')):return 'cathedral'
    if cls=='chapel' or mapped=='chapel' or 'մատուռ' in name or 'chapel' in name:return 'chapel'
    if cls=='church' or mapped=='church' or any(w in name for w in ('եկեղեց','church','церковь')) or (cls in ('religious','place_of_worship') and 'armenian' in str(at.get('denomination'))):return 'church'
    return ''

def choose(s,box,area):
    _,_,A,B=box
    if B<1.45 or A>56 or A/B>4.2 or area<13 or area/(4*A*B)<.59:return ''
    form=s.am_form
    if form=='monastery' and A>=14 and B>=10 and area/(4*A*B)>=.87:return form
    if (form=='cathedral' and B>=7) or (form=='church' and A>=18 and B>=11):return 'cathedral'
    if form=='monastery' and B>5:return 'cross_plan'
    if B<3.35 or area<69 or (form=='chapel' and A<10):return 'chapel'
    if A/B>2.25 or (B<6.4 and am.seed(s)%4==0):return 'basilica'
    return 'cross_plan' if am.seed(s)%2 and B>=5 else 'domed'

def eligible(s,lo,hi):
    return bool(s.am_form and not (s.holes or s.min_h or s.portal or s.deck or s.fr_house)
                and hi-lo<=(1.45 if s.am_form=='monastery' else 4.5))

def palette(k):
    stone=am.TUFF[k//13%len(am.TUFF)]
    trim=('edbf91','ffe3bd','cf8568','cfaa93')[k//41%4]
    return [stone,trim,'f5dab4','383130','ffffff',
            ('74423a','535356','834332','5a6263','503939')[k//59%5],
            '423737','756058','aa7254','b36f51','d8b76d']

class Kit(gehomes.Kit):
    def export(self,m,materials,colors,tok=None):
        p,t,c=zip(*self.faces)
        options=[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors]
        m.quads(np.array(p,float),gehomes.UV[list(t)],np.zeros(len(c),np.int64) if tok is not None else np.array(c,np.int64),[tok] if tok is not None else options)

def inset(a,x,r,z,Z,door=False):
    # Deep stone jambs with a rounded lintel.
    a.panel(x-r,x+r,.037,z,Z,13 if door else 12,4)
    t=.17 if door else .087
    if not a.lite:
        for l in (x-r-t,x+r):a.box(l,l+t,.012,.125,z,Z,7,1)
    steps=4 if a.lite else 8
    def pt(i,R,y):
        angle=math.pi*(1-i/steps)
        return a.pt(x+R*math.cos(angle),y,Z+R*math.sin(angle))
    for i in range(steps):
        a.q([pt(i,r+t,.126),pt(i,r,.126),pt(i+1,r,.126),pt(i+1,r+t,.126)],7,1)
        a.q([pt(i,r,.039),a.pt(ptx(i,r,steps,x),.039,Z-.002),a.pt(ptx(i+1,r,steps,x),.039,Z-.002),pt(i+1,r,.039)],7,3)
def ptx(i,r,n,x):return x-r*math.cos(i*math.pi/n)

def hall(a,c,u,A,B,z0,g,h,k,solid,entrance=True,annex=False,clerestory=False):
    r=rectangle(c,u,A,B)
    z=g+h
    rise=min(B*.68,5.2,h*.52)
    if solid:prism(a,r,z0,z,7);return
    prism(a,r,z0,g+.25,3,7)
    for j,p,d,L in edges(r):
        a.wall(p,d)
        N=max(1,round(L/3.15))
        for i in range(N):
            x=L*i/N;X=L*(i+1)/N
            count=max(1,round(h/3.5))
            for b in range(count):
                a.panel(x,X,0,g+.25+(h-.25)*b/count,g+.25+(h-.25)*(b+1)/count,k%2)
            if j==3 and entrance:continue
            if L/N>1.4 and (j%2==0 or i==N//2):
                if clerestory and j%2==0:
                    inset(a,(x+X)*.5,.21,g+h*.792,g+h*.86)
                else:inset(a,(x+X)*.5,min(.32,L/N*.14),g+h*.36,g+h*.73)
            if not a.lite and i and not annex:a.box(x-.1,x+.1,0,.19,g+.24,z-.27,0,1)
        if entrance and j==3:
            w=min(.96,B*.42,h*.22)
            inset(a,B,w,g+.23,g+min(h*.63,3.8),True)
            if h>5.8:
                rad=min(.92,h*.078)
                a.panel(B-rad,B+rad,.08,z-2*rad-.47,z-.47,15,1)
            if h>=8.8:
                for side in (-1,1):
                    inset(a,B+side*B*.55,.27,g+h*.37,g+h*.72)
                a.panel(B-.59,B+.59,.052,g+5,g+min(h*.73,10),CARVINGS[k%6],1)
        a.box(0,L,0,.16,z-.28,z,14,1)
    x,y,Y,X=r
    p=(x+X)/2;q=(y+Y)/2
    for l,b,f,t in ((x,y,q,p),(Y,X,p,q)):
        a.q([(*l,z),(*b,z),(*f,z+rise),(*t,z+rise)],11,5)
    for l,b,t in ((y,Y,q),(X,x,p)):
        a.q([(*l,z),(*b,z),(*(t+.001*(b-l)),z+rise),(*(t+.001*(l-b)),z+rise)],0)
        if B>1.55 and not annex:
            a.wall(l,(b-l)/(2*B))
            R=min(rise*.27,.77)
            a.panel(B-R,B+R,.055,z+.11,z+.11+2*R,15,1)

def spire(a,c,u,r,z,h,k):
    sides=(8,12,16)[k%3]
    wall=ring(c,u,r,sides)
    lip=ring(c,u,r*1.095,sides)
    band(a,wall,z,wall,z+h,1)
    band(a,wall,z+h-.25,lip,z+h-.13,7,1)
    band(a,lip,z+h-.13,lip,z+h+.075,14,1)
    for j,p,d,L in edges(wall):
        a.wall(p,d)
        if j%2==0 or sides==8:
            inset(a,L*.5,min(.32,L*.18),z+h*.24,z+h*.71)
        if not a.lite and r>1.25:a.box(0,.09,.005,.09,z,z+h-.26,7,1)
    tip=z+h+r*(1.34+.22*(k//7%3))
    top=ring(c,u,.036,sides)
    if k%3==1:
        # Pleated conical roof.
        rim=lip.copy()
        lip[::2]=c+(lip[::2]-c)*.86
        band(a,rim,z+h+.075,lip,z+h+.09,7,1)
    band(a,lip,z+h+(.09 if k%3==1 else .075),top,tip,11,5)
    cross(a,c,u,tip-.04,min(2.18,max(.82,r*.47)))

def church(a,c,u,A,B,z0,g,k,form,solid):
    v=np.array([-u[1],u[0]])
    if form=='chapel':
        h=min(6.4,max(3.05,B*1.4))
        hall(a,c,u,A*.95,B*.91,z0,g,h,k,solid)
        if solid:return
        peak=g+h+min(B*.91*.68,5.2,h*.52)
        if k%3==1 and B>2:
            spire(a,c-u*A*.53,u,B*.23,peak-.33*B,B*.84,k)
        else:cross(a,c-u*A*.69,u,peak-.04,.92)
        return
    if form=='basilica':
        h=min(10,max(4.8,B*1.4))
        hall(a,c,u,A*.95,B*.56,z0,g,h,k,solid,clerestory=True)
        for sign in (-1,1):
            hall(a,c+v*B*.742*sign,u,A*.84,B*.212,z0,g,h*.57,k,solid,False,True)
        if not solid:cross(a,c-u*A*.79,u,g+h+min(B*.56*.68,5.2,h*.52)-.04,1.35)
        return
    grand=form=='cathedral'
    wing=form=='cross_plan' or grand
    h=min(17 if grand else 12,max(5.3,B*(1.28+.09*(k%3))))
    breadth=B*(.55 if wing else .73)
    hall(a,c,u,A*.95,breadth,z0,g,h,k,solid)
    if wing:hall(a,c+.085*A*u,v,B*.96,min(A*.41,B*.57),z0,g,h*.95,k,solid,False)
    if grand:
        for sign in (-1,1):
            p=c-u*A*.64+v*sign*B*.73
            R=min(A*.17,B*.19)
            hall(a,p,u,R,R,z0,g,h*.9,k,solid,False,True)
            if not solid:spire(a,p,u,R*.78,g+h*.9,R*1.65,k+1)
    if solid:return
    r=min(breadth*.88,A*.39,8.)
    spire(a,c+u*A*.085,u,r,g+h-.09,min(11,r*1.52+.9),k)

def stone(a,c,u,z,k,kind,solid=False):
    a.wall(c,u)
    h=1.65+.19*(k%6)
    w=h*.22
    if kind=='obelisk':
        h=4.1+k%4
        prism(a,rectangle(c,u,.94,.94),z-.5,z+.47,3,7)
        base=rectangle(c,u,.51,.51)
        neck=rectangle(c,u,.31,.31)
        band(a,base,z+.47,neck,z+h,1)
        band(a,neck,z+h,rectangle(c,u,.01,.01),z+h+.62,7,1)
        return
    if kind=='stele':h*=1.45
    if kind=='stone':h*=.68
    a.box(-w-.18,w+.18,-.38,.38,z-.52,z+.24,3,7,True)
    a.box(-w,w,-.17,.17,z+.24,z+h,1,0,True)
    if solid:return
    a.box(-w-.052,w+.052,-.21,.21,z+h,z+h+.118,7,1,True)
    for j in (-1,1):
        if kind=='khachkar':
            a.panel(-j*w,j*w,j*.18,z+.25,z+h,CARVINGS[k%6])
        else:
            a.panel(-j*w*.72,j*w*.72,j*.18,z+h*.57,z+h*.57+min(w*1.44,h*.38),15,1)
            a.panel(-j*w*.64,j*w*.64,j*.18,z+h*.31,z+h*.51,7,3)
            if not a.lite:
                for t in range(3):
                    Z=z+h*(.35+t*.05)
                    a.panel(-j*w*.45,j*w*.45,j*.19,Z,Z+.021,7,10)

def monastery(a,c,u,A,B,z0,g,k,solid):
    v=np.array([-u[1],u[0]])
    # Separate halves leave a 5 m west gate. Keep the path clear to the church.
    A-=.46;B-=.46
    for side in (-1,1):
        for p,d,L in ((c+side*v*B,u,A),(c-A*u+side*v*(B+2.5)/2,v,(B-2.5)/2)):
            prism(a,rectangle(p,d,L,.32),z0,g+2.55,0)
            if not solid:prism(a,rectangle(p,d,L,.4),g+2.55,g+2.75,7,1)
    prism(a,rectangle(c+A*u,v,B,.32),z0,g+2.55,0)
    for side in (-1,1):
        p=c-u*(A-.46)+v*side*3.19
        prism(a,rectangle(p,u,.85,.69),z0,g+4.7,1)
        if not solid:prism(a,rectangle(p,u,.93,.76),g+4.7,g+4.91,7,1)
    if not solid:
        a.wall(c-A*u,-v)
        a.box(-2.59,2.59,-.9,.29,g+4.32,g+4.68,14,1,True)
        cross(a,c-A*u,-v,g+4.68,1.3)
    church(a,c+.17*A*u,u,min(.51*A,1.21*B),.47*B,z0,g,k,'cross_plan' if k%2 else 'domed',solid)
    hall(a,c+.15*A*u+.766*B*v,u,.68*A,.133*B,z0,g,3.6,k,solid,False,True)
    for i in range(3+k%3):
        p=c+u*A*(-.61+.19*i)-v*B*.71
        stone(a,p,u,g,k+i,'khachkar',solid)

def draw(m,s,box,z0,g,lite,materials,tok=None):
    c,u,A,B=box
    if u[0]<0:u=-u
    a=Kit(lite);k=am.seed(s)
    if s.am_form=='monastery':monastery(a,c,u,A,B,z0,g,k,tok is not None)
    else:church(a,c,u,A,B,z0,g,k,s.am_form,tok is not None)
    a.export(m,materials,palette(k),tok)
