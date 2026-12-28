"""Tashkent architecture, anchor ownership and mapped pedestrian approaches."""
from pathlib import Path
from functools import lru_cache
import math,json
import numpy as np
import uzbekistan as uz,dushanbe,tashart as art

# Centroids, local X-axis from east, clearance envelope, model height in metres.
# OSM ids in order: 325125766, 44491343, 95639945, 878651866, 44351799,
# 528058882, node 568803017, 44862183, 663102409, 1091887670, 1330404732.
SITES={
 'television':(41.345678,69.284823,-5,103,117,375),
 'uzhotel':(41.311357,69.282731,-90,86,39,71.5),
 'chorsu':(41.326777,69.235107,-16,92,92,33),
 'nest':(41.312069,69.251949,-4.5,184,61,266.5),
 'congress':(41.30954,69.28258,-127.3,87,114,40.2),
 'friendship':(41.308639,69.241357,175.7,134,158,34),
 'globe':(41.316433,69.266798,160,26,22,17),
 'pearl':(41.302676,69.267270,-109.3,57,40,54),
 'hilton':(41.314017,69.249098,-5,46,31,90),
 'aloqa':(41.313896,69.246492,-4.8,51,44,100),
 'bomi':(41.312421,69.245552,-5.1,55,38,160)}
WATER=((41.316804,69.267739,14),(41.315712,69.267204,14),
       (41.316172,69.267431,7),(41.31634,69.267513,7),
       (41.31602,69.269777,23),(41.315298,69.269441,23),
       (41.310992,69.241349,14),(41.310965,69.241820,14))
SQUARE=(41.316275,69.267254)
SQUARES=((*SQUARE,-20,4,5),(41.310540,69.241499,-4.3,5,5))
# Leave the existing Friendship Square monument clear.
RESERVED=((41.316433,69.266798,13),(41.310429,69.241530,10))
PUBLIC=('public','cultural','museum','theatre','cinema','community_centre','library','arts_centre')

def inside(lat,lon):
    return bool(lat and lon and 41.2<lat<41.42 and 69.12<lon<69.43 and
                ((lat-41.31)/.11)**2+((lon-69.275)/.155)**2<1 and uz.zone(lat,lon)=='Tashkent')

def floors(cls,area,seed):
    if cls in PUBLIC and area>520:return 2+int(seed*277)%3
    return dushanbe.floors(cls,area,seed)

def assign(s,at,area,box):
    if (s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal')
        or at.get('_am_faith') or len(s.ring)>52 or not 200<area<60000 or s.height<5):return
    cls,sub=s.cls,at.get('subtype')
    if sub in ('industrial','religious','education','agricultural') or (at.get('roof_shape') and s.roof!='flat'):return
    n=s.floors or 0
    k=uz.shared.seed(s)
    if cls in PUBLIC and area>480 and 1<n<=8:form='palace'
    elif cls in ('government','administrative','government_office','civic','townhall','courthouse','parliament') or sub=='government':
        form='ministry' if n<=16 and area>420 else None
    elif cls in ('mall','department_store','shopping_centre','shopping_mall','supermarket','retail') or (sub=='commercial' and n<=4 and area>3200):
        form='mall' if area>900 and n<=8 else None
    elif cls in ('office','offices','commercial','hotel','apart_hotel') or sub in ('office','commercial'):
        form=('hotel' if cls in ('hotel','apart_hotel') else 'glass') if n>=4 else None
    elif cls in ('apartments','residential','yes','building',None) and sub in ('residential','unknown',None,'') and n>=10 and k%100<39:
        form='crown'
    else:return
    if not form:return
    _,_,a,b=box(s.ring)
    if b<4 or area<.55*4*a*b:return
    s.uz_form=form
    if form!='crown':
        s.roof='flat';s.skel=None;s.hf=False;s.eave=None

def active(s,lo,hi):
    if not s.uz_form:return False
    if s.uz_form in SITES:return True
    if s.min_h or s.holes or s.portal or s.roof!='flat' or hi-lo>4:return False
    return s.uz_form!='crown' or uz.choose(s,lo,hi) in ('gold','glazed','color','court','pastel')

def sites(items,frame,box,own,elev,plan):
    x0,y0,x1,y1=box
    for name,(lat,lon,angle,w,d,h) in SITES.items():
        x,y,_=frame.geodetic_to_enu(lat,lon,0.)
        if not (x0-172<x<x1+172 and y0-172<y<y1+172):continue
        a=math.radians(angle)
        u=np.array([math.cos(a),math.sin(a)])
        v=np.array([-u[1],u[0]])
        c=np.array([x-x0,y-y0])
        def overlaps(item):
            r=item[0].ring-c
            p,q=r@u,r@v
            X,Y=(p.min()+p.max())*.5,(q.min()+q.max())*.5
            if abs(X)>w*.515 or abs(Y)>d*.515:return False
            if np.ptp(p)>w*1.42+5 or np.ptp(q)>d*1.42+5:return False
            if name=='television':
                return math.hypot(X,Y)<14 or (np.ptp(p)>64 and np.ptp(q)>65)
            if name=='chorsu':return math.hypot(X,Y)<45
            if name=='pearl':return abs(Y)<16 and abs(X)<25
            return True
        ground=np.asarray(elev(np.array([lat]),np.array([lon])),float).reshape(-1)[0]
        z=float(frame.geodetic_to_enu(lat,lon,ground)[2])
        if not np.isfinite(z):continue
        items=[i for i in items if not overlaps(i)]
        if not (own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1):continue
        A,B=u*w/2,v*d/2
        r=np.array([c-A-B,c+A-B,c+A+B,c-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'uz_'+name},lat=lat,lon=lon)
        s.uz_form=name;s.uz_zone=None;s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=None
        items.append((s,z,z))
    return items

@lru_cache(None)
def entries():
    return np.array(json.loads((Path(__file__).parent/'data/tashkent_entrances.json').read_bytes())['points'])

def entrances(frame,box,roads,free,ground,points=None):
    import furniture
    from geroadart import Job
    pts=entries() if points is None else points
    x,y,_=frame.geodetic_to_enu(*pts.T,0.)
    jobs=[]
    for k in np.flatnonzero((x>=box[0]-1)&(x<=box[2]+1)&(y>=box[1]-1)&(y<=box[3]+1)):
        c=np.array([x[k],y[k]])
        if not furniture._owns(box,*c):continue
        if any(np.linalg.norm(c-j.c)<8 for j in jobs):continue
        u=np.array([1.,0.]);best=45.
        for _,sp,line,_ in roads:
            line=np.asarray(line)
            for p,q in zip(line[:-1,:2],line[1:,:2]):
                v=q-p
                L=np.linalg.norm(v)
                if L<1:continue
                v=v/L
                dist=np.linalg.norm(c-p-v*np.clip((c-p)@v,0,L))
                if dist<best:u=v;best=dist
        test=c+np.arange(-2.,3.)[:,None]*u
        if not all(free(p,2.45) for p in test):continue
        z=np.asarray(ground(test))
        if np.isfinite(z).all() and np.ptp(z)<.38:
            jobs.append(Job('metro',c,u,float(z.max()),6.,seed=int(k)))
    return jobs

def plan(*args):
    import sys
    return dushanbe.plan(*args,profile=sys.modules[__name__])

def apply(bld,frame,box,*args):
    import geroads
    jobs,trees=plan(frame,box,*args)
    for p in trees:
        p[6]=max(p[6],12.4+4.4*p[7])
    for i in range(0,len(jobs),28):bld=geroads.attach(bld,jobs[i:i+28],box,art)
    return bld,trees
