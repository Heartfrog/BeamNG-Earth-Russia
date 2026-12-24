"""Offline Kazakhstan transit, small businesses and residential courtyards."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math,zlib
import numpy as np
import azinfra,euguardrails,exitsigns as ex,furniture,kzguides,kzhighways as kh,kazakhstan,shelters
from kzstreetart import Job,SIZE,attach

STOPS=('glass','mosaic','remote')
SIGNS={'fruit':27,'market':26,'tea':24,'grill':25,'store':20,'kiosk':30}
PRIORITY=('stop','play','market','tea','grill','fruit','kiosk','ad','store')

@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/kz_street.bin').read_bytes()))['cells']

def nearby(frame,box):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    pins=[]
    for i in range(int(min(la)*100),int(max(la)*100)+1):
        for j in range(int(min(lo)*100),int(max(lo)*100)+1):
            for kind,a,b,seed in cells().get(f'{i}:{j}',()):
                p=np.array(frame.geodetic_to_enu(a,b,0.)[:2])
                if furniture._owns(box,*p):pins.append((kind,p,seed))
    return sorted(pins,key=lambda r:(PRIORITY.index(r[0]),r[2]))

def shelter(town,city,k):
    if town:return 'glass' if k%100<(72 if city else 43) else 'mosaic'
    return 'remote' if k%100<78 else 'mosaic'

def corners(p,u,w,d):
    return p+np.array([s*w*.5*u+t*d*kh.right(u) for s in (-1,1) for t in (-1,1)])

def plan(frame,box,lines,items,rings,props,park,blocks,barriers,ground,bands=None,sea=None,previous=()):
    jobs=[];taken=set()
    if not kzguides.interior(frame,box):return jobs,taken
    origin=np.array(box[:2])
    lat,lon,_=frame.enu_to_geodetic(*(origin+np.array(box[2:]))*.5,0.)
    city=kazakhstan.zone(lat,lon) in ('Almaty','Astana')
    native={d.group:d for d in shelters.SHELTERS.values()}
    stops=[j.c for j in previous if j.kind=='shelter']
    # Keep BeamNG.Earth's rail checks, curb setback, yaw, width and post heights.
    for i,row in enumerate(props):
        if row[0] not in native:continue
        d=native[row[0]]
        p=np.array(row[1:3]);stops.append(p)
        if len(jobs)>=18:continue
        hit=ex._nearest(p,lines)
        y,x,_=frame.enu_to_geodetic(*p,0.)
        k=zlib.crc32(f'{y:.6f}/{x:.6f}'.encode())
        kind=shelter(hit[2].urban if hit else city,city,k)
        yaw=math.radians(row[4]);u=np.array([math.sin(yaw),-math.cos(yaw)])
        w=min(SIZE[kind][0],2*d.half)
        p=p+kh.right(u)*(d.front-d.back)*.5
        if not kh.inside(frame,corners(p,u,w,.8)):continue
        jobs.append(Job(kind,p,u,row[3]-d.lift,w,seed=k))
        taken.add(i)
    ads=[]
    for i,row in enumerate(props):
        if row[0]!='billboard':continue
        p=np.array(row[1:3]);ads.append(p)
        if len(jobs)>=20:continue
        yaw=math.radians(row[4])
        u=np.array([math.cos(yaw),math.sin(yaw)])
        if not kh.inside(frame,corners(p,u,5.4,.24)):continue
        y,x,_=frame.enu_to_geodetic(*p,0.)
        k=zlib.crc32(f'ad/{y:.6f}/{x:.6f}'.encode())
        jobs.append(Job('ad',p,u,row[3],5.4,seed=k))
        taken.add(i)
    flats=[s for s,_,_ in items if getattr(s,'kz_zone','') and s.cls in ('residential','apartments')
           and (s.floors or 0)>=3 and not s.kz_industry and not s.kz_culture]
    pins=nearby(frame,box)
    if not pins and not flats:return jobs,taken
    free=azinfra.clearance(lines,rings,props,blocks,bands)
    rails=euguardrails._rail_segments(barriers)
    cars=np.asarray([r[:2] for r in park or ()],float).reshape(-1,2)
    occupied=[(j.c,math.hypot(j.width/2,SIZE[j.kind][1])) for j in jobs]
    courts=[];shops=[]
    def place(kind,p,u,k,index=0):
        if len(jobs)>=24 or not furniture._owns(box,*p) or np.linalg.norm(u)<.99:return False
        w,d,h=SIZE[kind]
        radius=math.hypot(w/2,d)
        if any(np.linalg.norm(p-q)<r+radius+.55 for q,r in occupied):return False
        if len(cars) and np.min(np.linalg.norm(cars-p,axis=1))<radius+2.85:return False
        # Sweep discs down the long axis, so a slim shelter can fit beside a road.
        count=math.ceil(w/max(.7,d))
        r=math.hypot(w/(2*count),d)+.14
        for t in (np.arange(count)+.5)/count-.5:
            q=p+t*w*u
            if not free(q,r) or euguardrails._near_barrier(q,rails,r):return False
        samples=np.vstack([p,corners(p,u,w,d),p+np.array([-1,1])[:,None]*u*w/2])
        if not kh.inside(frame,samples) or not kh.dry(frame,samples,sea):return False
        z=np.asarray(ground(samples))
        if not np.isfinite(z).all() or np.ptp(z)>(.21 if kind in ('court','play') else .28):return False
        jobs.append(Job(kind,p,u,float(np.max(z))-.025,w,height=index,seed=k))
        occupied.append((p,radius))
        return True

    def court(p,u,k,kind):
        if len(courts)>=3 or any(np.linalg.norm(p-q)<43 for q in courts):return False
        if not place(kind,p,u,k):return False
        courts.append(p)
        return True
    for kind,p,k in pins:
        if len(jobs)>=24:break
        hit=ex._nearest(p,lines)
        if kind=='play':
            court(p,hit[7] if hit else np.array([1.,0.]),k,'play')
            continue
        if not hit or hit[0]>65 or hit[2].link or hit[2].cls=='motorway' or np.linalg.norm(hit[7])<.99:continue
        sp=hit[2];u=kh.frontage(hit,p);v=kh.right(u)
        edge=hit[6]-v*sp.width/2
        if kind=='stop':
            if hit[0]>20 or any(np.linalg.norm(p-q)<17 for q in stops):continue
            # On a seam defer to the native stop, which can be owned by the next tile.
            if np.min(np.r_[p-origin,np.array(box[2:])-p])<10:continue
            name=shelter(sp.urban,city,k)
            if place(name,edge-v*max(1.65,hit[0]-sp.width/2),u,k):stops.append(p)
            continue
        if kind=='ad':
            if hit[0]<sp.width/2 or any(np.linalg.norm(p-q)<125 for q in ads):continue
            if place('ad',p,v,k):ads.append(p)
            continue
        if len(shops)>=5 or any(np.linalg.norm(p-q)<32 for q in shops):continue
        if (not ads and kind in ('store','kiosk') and k%8==0 and sp.urban
                and sp.cls in ('primary','secondary','tertiary') and hit[0]>14
                and place('ad',edge-v*6.,v,k//8)):
            ads.append(edge-v*6.)
        if place(kind,p,u,k):
            shops.append(p)
            continue
        # Mapped shop inside a footprint. Use a little fascia board rather than a second building.
        if hit[0]<sp.width/2+2 or hit[0]>32:continue
        if any(place('board',edge-v*dist,u,k,SIGNS[kind]) for dist in (3.8,2.45)):
            shops.append(p)

    for s in flats:
        if len(courts)>=3 or len(jobs)>=24:break
        k=int(s.seed*1000000007)
        if k%100>=56:continue
        ring=np.asarray(s.ring)[:,:2]+origin
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            length=np.linalg.norm(b-a)
            if length<14:continue
            u=(b-a)/length
            mid=(a+b)*.5
            if (ring.mean(0)-mid)@kh.right(u)<0:u=-u
            kind='court' if courts or k//100%2 else 'play'
            if any(court(mid-kh.right(u)*d,u,k,kind) for d in (10.,16.)):break
    return jobs,taken

def apply(bld,frame,box,lines,items,rings,props,park,blocks,barriers,ground,bands=None,sea=None,previous=()):
    limits=list(rings)
    if bld:
        limits.extend(np.array([[r[0],r[1]],[r[3],r[4]]]) for r in bld[1] if len(r)>=6)
    jobs,taken=plan(frame,box,lines,items,limits,props,park,blocks,barriers,ground,bands,sea,previous)
    result=attach(bld,jobs,box)
    if result is not bld and taken:props[:]=[r for i,r in enumerate(props) if i not in taken]
    return result
