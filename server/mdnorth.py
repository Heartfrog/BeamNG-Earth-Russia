"""Bălți and the north. Classification uses mapped uses before district hints."""
from functools import lru_cache
from pathlib import Path
import json,math,zlib
import numpy as np
import moldova
ROOT=Path(__file__).parent/'data'
MAT='bne_md_north'
REGIONS=('Bălți','North')
GENERIC={None,'','yes','building','unknown'}
RETAIL={'commercial','retail','shop','department_store','mall','shopping_mall','shopping_centre','marketplace','supermarket','pharmacy','bakery','market'}
INDUSTRY={'industrial','factory','warehouse','workshop','manufacture','production','industrial_building'}
def inside(y,x):
    return y is not None and x is not None and 47.57<=y<48.55 and 26.55<x<29.24 and moldova.zone(y,x) in REGIONS

def read(name):
    return json.loads(zlib.decompress((ROOT/(name+'.bin')).read_bytes()))

@lru_cache(1)
def districts():
    rows,shops=read('north_blocks')
    out={}
    for land,ring in rows:
        xy=np.asarray(ring)
        x,y=np.floor(xy.min(0)*200).astype(int)
        X,Y=np.floor(xy.max(0)*200).astype(int)
        for j in range(y,Y+1):
            for i in range(x,X+1):out.setdefault((j,i),[]).append((land,xy))
    return out,np.array(shops)

@lru_cache(16384)
def district(y,x):
    for use,r in districts()[0].get((int(y*200),int(x*200)),()):
        a,b=r[:-1],r[1:]
        m=(a[:,1]>y)!=(b[:,1]>y)
        A,B=a[m],b[m]
        if np.count_nonzero(A[:,0]+(y-A[:,1])*(B[:,0]-A[:,0])/(B[:,1]-A[:,1])>x)%2:return use
    return ''

def tenancy(y,x,area):
    if moldova.zone(y,x)!='Bălți':return 0
    Y,X,size,num=districts()[1].T
    match=((Y-y)*111180)**2+((X-x)*75000)**2<min(13.**2,area*.105)
    match&=(size>.61*area)&(size<1.62*area)
    return int(num[match].max()) if match.any() else 0

def use(cls,sub,y,x,area):
    if sub in ('agricultural','religious','education','medical','government','residential'):return ''
    if cls in INDUSTRY:return 'industrial'
    if cls in RETAIL:return 'retail'
    if cls not in GENERIC:return ''
    if sub in ('industrial','commercial','retail'):return sub
    if sub not in (None,'','unknown'):return ''
    if tenancy(y,x,area):return 'retail'
    land=district(y,x)
    if land=='industrial' and area>=210:return land
    if land in ('retail','commercial') and area>=75:return land
    return ''

def floors(cls,attrs,y,x,area,seed):
    purpose=use(cls,attrs.get('subtype'),y,x,area)
    if not purpose and cls in ('house','detached','single_family') and 142<=area<=530 and seed<.78:
        from mdcentral import hillside
        if hillside(y,x):return (3 if area>230 and seed<.36 else 2),3.55
    if purpose=='industrial':return (1 if area<850 or seed<.58 else 2),5.25
    if purpose:return (1 if area<310 else 2 if area<1700 else 3),3.74
    return None,None

def assign(s,attrs,area,y,x):
    if not inside(y,x) or s.min_h or s.deck or s.steeple or s.fr_house or attrs.get('_holes') or attrs.get('portal'):return
    if attrs.get('_am_faith') or not 42<=area<=52000 or len(s.ring)>64 or s.height<2.54:return
    sub=attrs.get('subtype')
    if s.cls in ('apartments','residential') or sub in ('residential','mixed_use'):
        if (s.floors or 0)>=3 and s.cls in GENERIC|{'apartments','residential','mixed_use'} and tenancy(y,x,area):s.shop=True
        return
    if attrs.get('roof_shape') and s.roof!='flat':return
    n=s.floors or 0
    if n<1:return
    role=use(s.cls,sub,y,x,area)
    k=moldova.shared.seed(s)
    if role=='industrial' and area>=116 and n<=7:
        s.north_form='depot' if s.cls=='warehouse' or area<440 else ('mill','workshop','hall')[k%3]
    elif role in ('commercial','retail') and n<=5:
        s.north_form='arcade' if n==1 or area<320 else 'department' if area>=1050 or n>=3 else 'gallery'
    elif n>5 and s.cls in GENERIC and tenancy(y,x,area):s.shop=True
    if s.north_form:
        s.roof='flat';s.skel=s.eave=None;s.hf=False

def active(s,lo,hi):
    return s.north_form and not (s.min_h or s.holes or s.portal or hi-lo>4 or s.roof!='flat')

def village(s,kind,k):
    return s.md_zone=='North' and kind in ('lime','pastel','porch','brick','stone') and k//137%10<7

def paint(colors,kind,k):
    colors[0]=('fff8e8','f2efd8','dfedf0','fffdf0','d4e9e7')[k//61%5] if kind!='brick' else 'c7896c'
    colors[1]=('2563a6','248477','327998','416849','86462e')[k//73%5]
    colors[5]=('66767c','8b4137','41644f','535965','377279')[k//89%5]
    colors[12]=('335780','326b80','426e63','645952')[k//79%4]

def gallery(a,L,z,h,k,entry,w):
    end=z+h-.42
    whole=k%3!=0
    x,X=(.13,L-.13) if whole else (max(.12,(entry-.68)*w),min(L-.12,(entry+1.68)*w))
    d=1.16
    a.box(x,X,.0,d+.09,z-.37,z+.018,28,7,True)
    a.box(x-.09,X+.09,0,d+.1,end,end+.19,7,1,True)
    q=[a.pt(*p) for p in [(x-.13,d+.24,end+.21),(X+.13,d+.24,end+.21),(X+.13,0,end+.51),(x-.13,0,end+.51)]]
    a.q(q,11,5);a.q(q[::-1],7,2)
    count=max(1,round((X-x)/2.66))
    pts=np.linspace(x+.11,X-.11,count+1)
    for i,p in enumerate(pts):
        a.box(p-.071,p+.071,d-.16,d,z,end,0,1,True)
        for Z in (z+.14,end-.29):
            a.box(p-.103,p+.103,d-.183,d+.023,Z,Z+.19,7,2,True)
        if i==count:continue
        P=pts[i+1]
        a.panel(p,P,d+.117,end,end+.18,14 if k%2 else 20,4)
        if a.lite:continue
        for u,sgn in ((p,1),(P,-1)):
            points=[a.pt(u+sgn*t,d-.054,end-b) for t,b in ((.06,0),(.06,.39),(.23,.16),(.49,0))]
            a.q(points,7,1);a.q(points[::-1],7,1)
        if not p<(entry+.5)*w<P and whole and k//59%3:
            a.box(p,P,d-.13,d,z+.09,z+.61,0,1,True)
            a.panel(p,P,d+.02,z+.16,z+.49,20 if k%2 else 14,4)
            a.box(p,P,d-.16,d+.03,z+.61,z+.68,7,2,True)

def window(a,c,d,sill,cap,w,k):
    for sign in (-1,1):
        p=c+sign*(d+.075)
        a.box(p-.071,p+.071,.021,.135,sill-.06,cap+.08,0,1,True)
        if w>2.25 and k%4:
            mid=c+sign*(d+.342)
            a.box(mid-.173,mid+.173,.03,.08,sill,cap,0,1,True)
            for z in (sill+.09,cap-.166):a.panel(mid-.173,mid+.173,.1,z,z+.074,7,2)
    a.box(c-d-.19,c+d+.19,.04,.23,sill-.11,sill,7,1,True)
    a.box(c-d-.16,c+d+.16,.04,.17,cap,cap+.22,7,1,True)
    a.panel(c-d-.12,c+d+.12,.18,cap+.026,cap+.192,14 if k%3 else 20,4)

@lru_cache(None)
def edges():
    # Reuse the mapped industrial outlines. Keep sections short for tile ownership.
    segments=[]
    for land,ring in read('north_blocks')[0]:
        if land!='industrial':continue
        for (x,y),(X,Y) in zip(ring,ring[1:]):
            length=math.hypot((X-x)*75000,(Y-y)*111180)
            if length<18 or not inside(y,x) or not inside(Y,X):continue
            points=np.linspace((y,x),(Y,X),math.ceil(length/70)+1)
            segments.extend(zip(points,points[1:]))
    return np.array(segments).reshape(-1,2,2)

def overhead(bld,frame,box,*args):
    import mdboulevard,geroads,dniesterstreet
    jobs,_=mdboulevard.plan(frame,box,*args,balti=True)
    for i in range(0,len(jobs),1000):
        bld=geroads.attach(bld,jobs[i:i+1000],box,mdboulevard)
    if len(dniesterstreet.near(frame,box,edges())):
        panels=dniesterstreet.plan(frame,box,*args,perimeter=(edges(),inside))
        for i in range(0,len(panels),64):
            bld=geroads.attach(bld,panels[i:i+64],box,dniesterstreet)
    return bld
