"""Kyrgyz street scenery, after base stops, active fuel sites and local market meshes."""
from functools import lru_cache
from pathlib import Path
import sys,gzip,json,math,zlib
import numpy as np
import azinfra,euguardrails,exitsigns as ex,furniture,kyrgyzstan,kzhighways as kh,shelters
import kgguides,kgstreetart as art
from geroadart import Job

ORDER=('bare','stop','fuel','tea','fruit','kiosk','ad','shop')
@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/kg_street.bin').read_bytes()))['cells']

def nearby(frame,box):
    return query(frame,box,cells(),ORDER)

def query(frame,box,index,order):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    pins=[]
    for i in range(int(min(la)*100)-1,int(max(la)*100)+2):
        for j in range(int(min(lo)*100)-1,int(max(lo)*100)+2):
            for kind,a,b,seed in index.get(f'{i}:{j}',()):
                # Bare stop flags apply across the tile line too.
                p=np.array(frame.geodetic_to_enu(a,b,0.)[:2])
                if furniture._owns(box,*p) or (kind=='bare' and x-12<p[0]<X+12 and y-12<p[1]<Y+12):
                    pins.append((kind,p,seed))
    return sorted(pins,key=lambda r:(order.index(r[0]),r[2]))

def mural(zone,k):
    fav={'Issyk-Kul':10,'Karakol':10,'Naryn':11,'Talas':11,'Chuy':1,'South':2,'Batken':2}.get(zone)
    return fav if fav and k%5<2 else art.MURALS[(k//7)%4]

def advert(zone,k):
    fav={'Issyk-Kul':20,'Karakol':20,'Naryn':23,'Batken':26,'South':28,'Talas':27,'Chuy':21}.get(zone)
    return fav if fav and k%4==0 else 20+k//11%12

def axis(yaw):
    a=math.radians(yaw)
    return np.array([math.cos(a),math.sin(a)])

def footprint(p,u,w,d):
    v=kh.right(u)
    return p+np.array([x*w*.5*u+y*d*v for x in (-1,0,1) for y in (-1,0,1)])

def inside(frame,xy):
    y,x,_=frame.enu_to_geodetic(*xy.T,0.)
    return kyrgyzstan.inside(y,x)

def shelter(zone,k):return 'wing' if k%2 else 'mosaic'
zone=kyrgyzstan.zone
interior=kgguides.interior
signs={'fruit':(15,), 'tea':(12,), 'kiosk':(8,9,17)}

def plan(frame,box,lines,rings,props,park,blocks,barriers,ground,bands=None,sea=None,
         previous=(),fuel=(),walks=(),gas=True,*,existing=(),profile=None,items=()):
    extra=profile
    profile=profile or sys.modules[__name__]
    art=profile.art
    jobs=[];taken=set()
    if not profile.interior(frame,box):return jobs,taken
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    zone=profile.zone(lat,lon)
    pins=profile.nearby(frame,box)
    native={s.group:s for s in shelters.SHELTERS.values()}
    bare=[p for k,p,_ in pins if k=='bare']
    stops=[j.c for j in previous if j.kind in ('shelter','stop')];ads=[];shops=[];sites=[];occupied=[];pumps=[]
    wells=profile.existing_wells(items,box) if hasattr(profile,'existing_wells') else []
    def record(job,depth):
        jobs.append(job)
        occupied.append((job.c,math.hypot(job.width/2,depth)))
    def near(p,pts,r):
        return any(np.linalg.norm(p-q)<r for q in pts)
    for i,row in enumerate(props):
        if row[0] not in native and row[0]!='billboard':continue
        p=np.array(row[1:3],float);u=axis(row[4])
        yy,xx,_=frame.enu_to_geodetic(*p,0.)
        k=zlib.crc32(f'{row[0]}/{yy:.6f}/{xx:.6f}'.encode())
        if row[0]=='billboard':
            ads.append(p)
            kind='ad';idx=profile.advert(zone,k);w,d,_=art.SIZE[kind];z=row[3]
        else:
            stops.append(p)
            if near(p,bare,9):continue
            s=native[row[0]]
            # Stock shelters face -X. Keep the same curb, roof span and floor datum.
            u=kh.right(u)
            p=p+kh.right(u)*(s.front-s.back)*.5
            kind=profile.shelter(zone,k)
            idx=profile.mural(zone,k);w=min(2*s.half,art.SIZE[kind][0]);d=.74;z=row[3]-s.lift
        if len(jobs)>=20 or not np.isfinite(z) or not profile.inside(frame,footprint(p,u,w,d)):continue
        record(Job(kind,p,u,z,w,height=idx,seed=k),d)
        taken.add(i)
    # Dress only known slab geometry. Leave the real pumps, trigger areas and colliders alone.
    for station in fuel or ():
        if not isinstance(station,dict):continue
        areas=station.get('areas',())
        pumps.extend(np.array(r['pos'][:2]) for r in areas)
        if not gas or not areas or station.get('energy'):continue
        c=np.mean([r['pos'][:2] for r in areas],axis=0)
        seed=zlib.crc32(str(station.get('id',station.get('ll'))).encode())
        if hasattr(profile,'station_seed'):seed=profile.station_seed(frame,c,seed)
        sites.append((c,seed))
        for r in station.get('props',()):
            if len(jobs)>=22 or not r['shape'].lower().endswith('/s_fuel_structure_06.dae'):continue
            p=np.array(r['pos'][:2]);u=axis(r['yaw']);sx,sy,sz=r['scale']
            w,d=14*sx,8.61*sy
            if 4<w<48 and 2<d<23 and abs(sz-1.)<.01 and profile.inside(frame,footprint(p,u,w,d)):
                record(Job('fascia',p,u,r['pos'][2],w,height=d,seed=seed),d)
    def finish():
        if hasattr(profile,'finish'):profile.finish(zone,jobs)
        return jobs,taken
    if not lines or (not pins and not sites and extra is None):return finish()
    obstacles=list(blocks)
    for r in walks or ():
        if len(r.get('pts',()))>=2:obstacles.append(dict(n=r['pts'],w=r['w']))
    free=azinfra.clearance(lines,rings,props,obstacles,bands)
    rails=euguardrails._rail_segments(barriers)
    cars=np.asarray([r[:2] for r in park or ()],float).reshape(-1,2)
    def place(kind,p,u,k,index=0):
        if len(jobs)>=26 or not furniture._owns(box,*p) or np.linalg.norm(u)<.99:return False
        w,d,h=art.SIZE[kind]
        radius=math.hypot(w/2,d)
        if any(np.linalg.norm(p-q)<radius+r+.45 for q,r in occupied):return False
        if wells and near(p,wells,16 if kind=='fountain' else radius+1.3):return False
        if near(p,pumps,radius+4.5) or (len(cars) and np.min(np.linalg.norm(cars-p,axis=1))<radius+2.85):return False
        count=math.ceil(w/max(.7,d))
        r=math.hypot(w/(2*count),d)+.16
        for t in (np.arange(count)+.5)/count-.5:
            q=p+t*w*u
            if not free(q,r) or euguardrails._near_barrier(q,rails,r+.25):return False
        pts=footprint(p,u,w,d)
        if not profile.inside(frame,pts) or not kh.dry(frame,pts,sea):return False
        z=np.asarray(ground(pts))
        if not np.isfinite(z).all() or np.ptp(z)>(.32 if kind in ('fuel','tea') else .25):return False
        record(Job(kind,p,u,float(z.max())-.03,w,height=index,seed=k),d)
        return True
    # The earlier highland layer and the southern bazaar layer have first claim.
    mountain=[j.c for j in previous if j.kind in ('cafe','fuel','station','rest')]
    if hasattr(profile,'retail_spacing'):
        shops.extend(j.c for j in previous if j.kind in profile.retail_spacing)
    pylons=[]
    def pylon(p,k,hit):
        if near(p,pylons,45):return
        u=kh.frontage(hit,p);v=kh.right(u)
        for shift in (0,8,-8,13,-13):
            q=hit[6]-v*(hit[2].width/2+4.6)+u*shift
            if place('pylon',q,v,k):
                pylons.append(p);return
    for p,k in sites:
        hit=ex._nearest(p,lines)
        if hit and hit[0]<58 and not hit[2].link and hit[2].cls!='motorway':pylon(p,k,hit)
    courts=[]
    def court(p,u,k,kind):
        if len(courts)>=3 or near(p,courts,43) or not place(kind,p,u,k):return False
        courts.append(p)
        return True
    for kind,p,k in pins:
        if len(jobs)>=26:break
        if kind=='bare' or (kind=='shop' and k%10>=4):continue
        hit=ex._nearest(p,lines)
        if kind=='play':
            court(p,hit[7] if hit else np.array([1.,0.]),k,'play')
            continue
        if not hit or hit[0]>62 or hit[2].link or hit[2].cls=='motorway' or np.linalg.norm(hit[7])<.99:continue
        dist,_,sp,_,_,_,base,_=hit
        if getattr(sp,'bridge',False) or getattr(sp,'tunnel',False):continue
        u=kh.frontage(hit,p);v=kh.right(u)
        edge=base-v*sp.width/2
        if kind=='stop':
            if dist>21 or near(p,stops,18) or near(p,bare,10):continue
            if min(p[0]-x,X-p[0],p[1]-y,Y-p[1])<10:continue
            # No side information for centreline bus-stop nodes.
            if dist<1.:continue
            style=profile.shelter(zone,k)
            start=max(1.85,dist-sp.width/2)
            for off in (start,max(start+1.,3.55),max(start+2.,4.8)):
                if place(style,edge-v*off,u,k,profile.mural(zone,k)):
                    stops.append(p);break
            continue
        if kind=='fuel' and getattr(profile,'fuel_pylon',False):
            # A mapped forecourt often has its own roof and one or more service lanes.
            if not gas or near(p,mountain,profile.forecourt_gap) or near(p,pumps,56) or near(p,[q for q,_ in sites],60):continue
            if dist>=sp.width/2+5.3 and abs((p-base)@u)<=5 and place('fuel',p,u,k):
                sites.append((p,k))
            approach=ex._nearest(p,[r for r in lines if r[1].cls in ('trunk','primary','secondary','tertiary','residential','unclassified')
                                    and not r[1].link and not getattr(r[1],'bridge',False) and not getattr(r[1],'tunnel',False)])
            if approach and approach[2].width/2<approach[0]<58 and abs((p-approach[6])@approach[7])<6:
                pylon(p,k,approach)
            continue
        if dist<sp.width/2+1 or abs((p-base)@u)>5:continue
        if kind=='bins':
            court(p,u,k,kind)
            continue
        if kind=='fountain':
            if dist<=36 and not near(p,[j.c for j in jobs if j.kind==kind],16):place(kind,p,u,k)
            continue
        if kind!='ad' and hasattr(profile,'forecourt_gap') and near(p,mountain,profile.forecourt_gap):continue
        if kind=='fuel':
            if not gas or near(p,mountain,42) or near(p,pumps,56) or near(p,[q for q,_ in sites],60):continue
            if dist>=sp.width/2+5.3 and place('fuel',p,u,k):
                sites.append((p,k));pylon(p,k,hit)
            continue
        if kind=='ad' or (kind=='shop' and k%10==0 and sp.urban and sp.cls in ('primary','secondary','tertiary')):
            if not near(p,ads,155):
                q=p if kind=='ad' else edge-v*6.
                if place('ad',q,v,k,profile.advert(zone,k)):ads.append(q)
            if kind=='ad':continue
        if len(shops)>=6 or dist>44 or near(p,shops,27) or near(p,mountain,24):continue
        if any(np.all(p>lo-.6) and np.all(p<hi+.6) for lo,hi in existing):continue
        shop=kind=='shop'
        if shop:kind='kiosk'
        if kind=='market':
            kind=profile.produce(zone,k)
            # Face the customer toward the road. Keep clusters on this same frontage.
            if profile.market(place,kind,k,p,edge,u,v,zone):
                shops.append(p)
                continue
        elif kind not in getattr(profile,'board_only',()) and place(kind,p,u,k):
            shops.append(p);continue
        # Try a short shift towards the street for a mobile vendor. Keep the same
        # frontage and recheck every candidate against paths, roads and obstacles.
        if kind in ('fruit','dried','melon','kiosk','textile') and not shop:
            room=dist-sp.width/2-3.15
            offsets=(2.,4.,6.,9.,12.,15.,18.) if kind in ('fruit','dried','melon','textile') else (2.,4.,6.)
            if any(place(kind,p+v*shift,u,k) for shift in offsets if shift<=room):
                shops.append(p);continue
        # A mapped tenant inside a building gets a small sign where the verge is empty.
        if dist>32 or kind=='fruit' and k%2:continue
        choices=profile.signs[kind]
        idx=choices[k%len(choices)]
        if any(place('board',edge-v*off,u,k,idx) for off in (4.4,3.1,2.)):
            shops.append(p)
    if extra is not None:
        profile.residential(items,box,zone,court,jobs)
        def channel_clear(p,r):
            return (free(p,r) and not euguardrails._near_barrier(p,rails,r+.25)
                    and not near(p,pumps,r+4.5) and not near(p,cars,r+2.8)
                    and not any(np.linalg.norm(p-c)<r+radius for c,radius in occupied))
        if hasattr(profile,'avenue'):
            profile.avenue(place,zone,lines,box,jobs,ads)
        elif hasattr(profile,'streetscape'):
            profile.streetscape(frame,box,zone,lines,ground,sea,channel_clear,jobs,props,walks)
        else:profile.channels(frame,box,zone,lines,ground,sea,channel_clear,jobs)
    return finish()

def apply(bld,frame,box,lines,items,rings,props,*args,base_boxes=0,profile=None):
    limits=list(rings)
    previous=[]
    if bld:
        # Base building boxes exclude geometry but may contain a mapped shop.
        # Only later guards from the local scenery passes indicate an existing stall.
        for i,r in enumerate(bld[1]):
            if len(r)<6:continue
            limit=np.array([[r[0],r[1]],[r[3],r[4]]])
            limits.append(limit)
            if i>=base_boxes:previous.append(limit)
    origin=np.array(box[:2])
    for s,_,_ in items:
        if getattr(s,'ps_yard',None):
            for c,u,w,*_ in [s.ps_yard[:7],*(s.ps_yard[7] if len(s.ps_yard)>7 else ())]:
                limits.append(origin+c+np.array([-w/2,w/2])[:,None]*u)
    jobs,taken=plan(frame,box,lines,limits,props,*args,existing=previous,profile=profile,
                    items=items)
    result=(profile.art if profile else art).attach(bld,jobs,box)
    if result is not bld and taken:props[:]=[r for i,r in enumerate(props) if i not in taken]
    return result
