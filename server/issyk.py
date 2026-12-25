"""Mapped lodging and camps of the eastern Kyrgyz valleys."""
import gzip,json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
import armenia,azculture,kyrgyzstan as kg,issykart as art

ZONES=('Issyk-Kul','Karakol','Naryn')
HOTELS=('hotel','resort','motel','hostel','sanatorium')
CABINS=('guest_house','chalet','alpine_hut','wilderness_hut','bungalow','cabin')
def east(y,x):
    return kg.zone(y,x) in ZONES and x>75.8

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/kg_issyk.bin').read_bytes()))
    # n=0 is a beach module carrying a unit direction instead of a camp polygon.
    d['camps']=sorted(d['camps']+d.pop('beach'))
    for k in ('sites','camps'):d[k+'_y']=np.array([p[0] for p in d[k]])
    d['resorts']=[(i,np.asarray(p)) for i,p in d['resorts']]
    d['bounds']=np.array([[*p.min(0),*p.max(0)] for i,p in d['resorts']])
    d['coast']=np.asarray(d['coast'],float)/1e7
    a,b=d['coast'][:-1],d['coast'][1:]
    d['strips']=(np.minimum(a[:,1],b[:,1]),np.maximum(a[:,1],b[:,1]))
    return d

def on_lake(pts):
    # Only the shoreline edges intersecting this small latitude band can affect ray casting.
    d=data()
    lo,hi=d['strips']
    i=np.flatnonzero((lo<=pts[:,1].max())&(hi>pts[:,1].min()))
    if not len(i):return False
    x,y=d['coast'][i].T
    u,v=d['coast'][i+1].T
    for a,b in pts:
        mask=(y>b)!=(v>b)
        if np.count_nonzero(x[mask]+(b-y[mask])*(u[mask]-x[mask])/(v[mask]-y[mask])>a)%2:return True
    return False

def grounds(y,x):
    import rusigns
    if not (42.08<y<42.78 and 76.12<x<78.42):return False
    d=data()
    a,b,c,e=d['bounds'].T
    return any(rusigns.in_ring((x,y),d['resorts'][i][1])
               for i in np.flatnonzero((a<=x)&(x<=c)&(b<=y)&(y<=e)))

def match(lat,lon):
    d=data()
    return azculture.match(lat,lon,(d['sites'],d['sites_y']))

def use(cls,attrs,y,x,area):
    if (attrs.get('_piece') or attrs.get('_holes') or attrs.get('portal') or attrs.get('religion')
        or attrs.get('subtype') in ('religious','industrial','military','agricultural','education')):return ''
    if cls in ('ger','yurt'):return 'felt'
    generic=cls in armenia.GENERIC
    if not (generic or cls in HOTELS+CABINS+('hut','house','residential','apartments')):return ''
    tag=attrs.get('_lake_site')
    if tag:return tag
    if cls in HOTELS:return 'spa' if cls=='sanatorium' else 'hotel'
    if cls in CABINS[:-2]:return 'lodge'
    if (generic or cls in ('bungalow','cabin')) and 38<=area<12000 and grounds(y,x):
        return 'villa' if area<190 else 'hotel'
    return ''

def floors(tag,area):
    if tag=='felt':return 1
    if tag=='villa':return 1 if area<95 else 2
    if tag=='lodge':return 1 if area<88 else 2 if area<350 else 3
    if tag=='spa':return 5 if area>950 else 3
    return 2 if area<340 else 3 if area<850 else 4

def assign(s,attrs,y,x,area,oriented):
    if s.min_h or s.steeple or s.deck or s.fr_house or attrs.get('_parts_drawn'):return ''
    tag=use(s.cls,attrs,y,x,area)
    if not tag:return ''
    if tag=='felt':
        _,_,a,b=oriented(s.ring)
        return tag if 1.55<=b<=5 and a<1.38*b and area>2.32*a*b and s.floors==1 else ''
    if not (18<area<18000 and 1<=s.floors<=14 and 2.15<=s.height/s.floors<=5
            and len(s.ring)<=72 and s.roof in ('gabled','hipped','flat','skillion')):return ''
    if np.linalg.norm(np.roll(s.ring,-1,axis=0)-s.ring,axis=1).sum()*s.floors>4800:return ''
    k=armenia.seed(s)
    if tag=='spa':return 'sanatorium'
    if tag=='villa' and s.floors<=2:return 'pavilion'
    if tag=='lodge' and s.floors<=3 and area<470:
        return 'pavilion' if grounds(y,x) else 'lodge'
    if s.floors<=2 and area<200:return 'lodge'
    return ('sanatorium','lagoon','terraces')[k//79%3]

def active(s,lo,hi):
    return s.kg_local in art.STAYS and not (s.holes or s.min_h or s.portal) and hi-lo<(1.25 if s.kg_local=='felt' else 4.)

def camp_sites(y,x):
    d=data()
    a,b=np.searchsorted(d['camps_y'],[y-.008,y+.008])
    return [p for p in d['camps'][a:b] if abs(p[1]-x)<.011]

def plan(frame,box,roads,props,park,obstacles,rings,rails,bands,ground,items,sea=None):
    import azinfra,furniture,euguardrails,kzhighways as kh,rusigns
    from geroadart import Job
    origin=np.array(box[:2]);centre=(origin+box[2:])*.5
    y,x,_=frame.enu_to_geodetic(*centre,0.)
    if not east(y,x):return []
    anchors=camp_sites(y,x)
    if not anchors:return []
    limits=list(rings)
    for s,_,_ in items:
        if s.ps_yard:
            # Reserve the whole courtyard including open space behind a gate.
            limits.append(np.array([origin+c+u*p*w/2 for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]] for p in (-1,1)]))
    clear=azinfra.clearance(roads,limits,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    barriers=euguardrails._rail_segments(rails)
    jobs=[];taken=[]
    angles=np.arange(12)*math.pi/6
    circle=np.vstack(([0,0],np.column_stack((np.cos(angles),np.sin(angles)))))
    for lat,lon,key,n,boundary in anchors:
        a=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        if np.any(np.abs(a-centre)>np.abs(centre-origin)+18):continue
        for i in range(max(1,n)):
            # Ring of inward facing doors with the centre open. Individual mapped yurts stay in place.
            t=(key%360)*math.pi/180+2*math.pi*i/max(1,n)
            radial=np.array([math.cos(t),math.sin(t)])
            c=a+radial*(0 if n<=1 else 8.7+.35*((key+i)%4))
            if not furniture._owns(box,*c):continue
            u=np.array([radial[1],-radial[0]]) if n>1 else np.array([1.,0.])
            kind='big' if n>1 and not i else 'small'
            if n==0:
                kind='shade'
                u=np.asarray(boundary)
            radius=art.SIZE[kind][0]*.5
            r=radius+.53
            if any(np.linalg.norm(c-p)<r+R for p,R in taken):continue
            if not clear(c,r) or euguardrails._near_barrier(c,barriers,r):continue
            samples=c+circle*r
            la,lo,_=frame.enu_to_geodetic(*samples.T,0.)
            if not kg.inside(la,lo) or not kh.dry(frame,samples,sea):continue
            pts=np.column_stack((lo,la))
            if n and boundary and not all(rusigns.in_ring(p,np.asarray(boundary)) for p in pts):continue
            if 42.05<lat<42.82 and 76.1<lon<78.45 and on_lake(pts):continue
            z=np.asarray(ground(samples))
            if not np.isfinite(z).all() or np.ptp(z)>(.19 if not n else .75) or abs(z[0]-z.mean())>.21:continue
            # Level platforms anchored into the low side of a slope.
            jobs.append(Job(kind,c,u,float(z.mean() if not n else z.max()+.03),2*radius,seed=key+i*13))
            taken.append((c,r))
            if len(jobs)>=22:return jobs
    return jobs

def attach(bld,box,jobs):
    import kzhighart
    for i in range(0,len(jobs),10):
        bld=kzhighart.attach(bld,jobs[i:i+10],box,art.mesh,art.SIZE)
    return bld
