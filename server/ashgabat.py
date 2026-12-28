"""Ashgabat city profile. One owner per landmark and mapped street feature."""
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import json,math
import numpy as np
import ashart as art,dushanbe,tashkent,turkmenistan as tm

# OSM ways 257737556, 259552289, 257735550. Dimensions in metres.
SITES={
    'neutrality':(37.8821078,58.3333308,0,57,54,95),
    'independence':(37.8811777,58.3823493,0,60,60,118),
    'wedding':(37.9264715,58.3414603,0,108,108,68)}
SQUARE=(37.9377573,58.3789244)

def inside(y,x):
    return y is not None and x is not None and 37.84<y<38.01 and 58.21<x<58.49 and tm.zone(y,x)=='Ashgabat'

def ceremonial(y,x):
    # Southern monumental belt, central government quarter and western developments.
    return (37.865<y<37.94 and 58.257<x<58.425 or
            37.933<y<37.958 and abs(x-58.378-(y-37.938)*.83)<.016 or
            37.935<y<37.968 and 58.266<x<58.31)

def assign(s,at,area,box,y,x):
    core=ceremonial(y,x)
    s.tm_old=not core
    if (s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal')
        or at.get('_am_faith') or len(s.ring)>48 or not 180<area<50000 or s.height<5
        or (at.get('roof_shape') and s.roof!='flat')):return
    cls,sub,n=s.cls,at.get('subtype'),s.floors or 0
    if sub in ('industrial','religious','education','agricultural') or n<1:return
    if cls in ('government','administrative','government_office','civic','public','townhall','courthouse','parliament','embassy') or sub=='government':
        if area>=390 and n<=16:s.tm_form='ministry'
    elif cls in ('hotel','resort','apart_hotel') and n>=3:s.tm_form='hotel'
    elif cls in ('shopping_centre','shopping_mall','mall','department_store','retail','supermarket') or (sub=='commercial' and area>3000 and n<=5 and cls in ('commercial','yes','building',None)):
        if n<=7 and area>850:s.tm_form='mall'
    elif (cls in ('office','commercial','offices') or sub=='office' or
          (cls in ('yes','building',None) and sub=='commercial')) and n>=5:s.tm_form='glass'
    elif (cls in ('apartments','residential','building','yes',None) and sub in ('residential','unknown',None,'')
          and area>500 and n>=6 and tm.shared.seed(s)%100<(72 if core else 9 if n>=12 else 0)):
        s.tm_form='crown'
    if not s.tm_form:return
    _,_,a,b=box(s.ring)
    if b<4 or area<.65*4*a*b:
        s.tm_form=None
        return
    s.roof='flat';s.skel=None;s.hf=False;s.eave=None

def active(s,lo,hi):
    if not s.tm_form:return False
    if s.tm_form in SITES:return True
    if s.min_h or s.holes or s.portal or s.roof!='flat' or hi-lo>4:return False
    return s.tm_form!='crown' or tm.choose(s,lo,hi) in tm.FLATS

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
            return math.hypot(X,Y)<w*.52
        ground=np.asarray(elev(np.array([lat]),np.array([lon])),float).reshape(-1)[0]
        z=float(frame.geodetic_to_enu(lat,lon,ground)[2])
        if not np.isfinite(z):continue
        items=[i for i in items if not overlaps(i)]
        if not (own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1):continue
        A,B=u*w/2,v*d/2
        r=np.array([c-A-B,c+A-B,c+A+B,c-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'tm_'+name},lat=lat,lon=lon)
        s.tm_form=name;s.tm_zone=None;s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=None
        items.append((s,z,z))
    return items

@lru_cache(None)
def data():
    raw=json.loads((Path(__file__).parent/'data/ashgabat.json').read_bytes())
    return {key:np.asarray(raw[key]) for key in ('water','entries','rings')}

def entrances(frame,box,roads,free,ground):
    return tashkent.entrances(frame,box,roads,free,ground,data()['entries'])

def plan(frame,box,*args):
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if not inside(y,x):return [],[]
    def near(k):
        p=data()[k]
        return p[(abs(p[:,0]-y)<((box[3]-box[1])/2+210)/109000)&
                 (abs(p[:,1]-x)<((box[2]-box[0])/2+210)/86000)]
    circles=near('rings')
    profile=SimpleNamespace(inside=inside,entrances=entrances,WATER=near('water'),CIRCLES=circles,
        SQUARES=[(*SQUARE,-39,6,4)],RESERVED=[(y,x,w/2) for y,x,w in circles])
    jobs,trees=dushanbe.plan(frame,box,*args,profile=profile)
    # Median lengths alone do not describe the width of a planted reservation.
    fixed=[j for j in jobs if j.kind in ('metro','fountain','circle')]
    jobs=[j for j in jobs if j.kind!='median' or all(
        np.linalg.norm(j.c-v.c)>math.hypot(j.width/2,j.height)+v.width/2 for v in fixed)]
    # Avoid ornamental trees intersecting the stair canopies and fountain bowls.
    occupied=[(j.c,j.width/2+1.4) for j in jobs if j.kind in ('metro','circle','fountain','lamp')]
    trees=[p for p in trees if all(np.linalg.norm(c-p[1:3])>r for c,r in occupied)]
    return jobs,trees

def apply(bld,frame,box,*args):
    import geroads
    jobs,trees=plan(frame,box,*args)
    for p in trees:
        p[6]=max(p[6],10.5+2.3*p[7])
    for i in range(0,len(jobs),28):bld=geroads.attach(bld,jobs[i:i+28],box,art)
    return bld,trees

def boulevards(feats,out,cols):
    """Use spare space only on divided primary roads without surveyed width or lane evidence."""
    import roads
    ll=np.asarray(feats.lonlat).reshape(-1,2)
    if not len(ll) or ll[:,0].max()<58.25 or ll[:,0].min()>58.43 or ll[:,1].max()<37.86 or ll[:,1].min()>37.97:return out
    offsets=np.asarray(feats.coord_off)[np.asarray(feats.ring_off)[np.asarray(feats.part_off,dtype=int)]]
    for i,s in enumerate(out):
        if (not s or s.cls not in ('primary','trunk') or s.kind!='paved' or s.link or not s.urban
            or not s.oneway or not s.median or not 15<s.median<32 or s.lanes or roads.parking_width(s)>0
            or cols['has_w'][i] or np.isfinite(cols['osm_w'][i]) or np.isfinite(cols['osm_lanes'][i])):continue
        a,b=map(int,offsets[i:i+2])
        if b-a<2 or not all(ceremonial(y,x) and inside(y,x) for x,y in ll[a:b]):continue
        tags=roads.lane_tags(feats,i) or {}
        if any(k.startswith(('lane','parking','cycleway','turn','bus','width','junction')) for k in tags):continue
        # Preserve a green reservation and cap expansion on the sidewalk side at 1.25 m.
        width=min(10.5,s.width+2.5,s.median-5.0)
        if width>s.width:out[i]=s._replace(width=width)
    return out
