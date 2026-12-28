"""Dushanbe only. OSM site anchors, footprint assignment and street placement."""
import math
import numpy as np
import tajikistan as tj
import dushart as art

# Latitude, longitude, local long-axis bearing from east, width, depth, model height.
# OSM ways 520892164, 1375034135, node 2418169686, way 520874359, relations 23092340/23092377.
SITES={
    'nations':(38.576303,68.778731,90,131,87,55),
    'somoni':(38.573926,68.785360,90,46,35,40),
    'flag':(38.579003,68.780107,0,4,4,165),
    'navruz':(38.582662,68.768733,-5,114,128,38),
    'mosque':(38.595881,68.763368,28,198,136,74),
    'independence':(38.591244,68.781667,90,77,77,121)}
# Mapped fountain rows in the Somoni gardens and Independence Square.
WATER=((38.573927,68.784175),(38.573925,68.783354),(38.573923,68.782504),
       (38.591106,68.785942),(38.591368,68.785948),(38.591106,68.785300),
       (38.591370,68.785303),(38.591112,68.784630),(38.591372,68.784635))
SQUARE=(38.591238,68.783815)

def floors(cls,area,seed):
    # Only used for tagged buildings with no mapped height or storey count.
    k=int(seed*1000000007)
    if cls in ('office','offices') and 480<=area<=4600:return 6+k%10
    if cls in ('hotel','apart_hotel') and 440<=area<=6000:return 4+k%8
    if cls in ('government','administrative','civic','townhall','courthouse','parliament') and area>=650:return 3+k%4
    if cls in ('mall','shopping_centre','shopping_mall') and area>=950:return 2+k%3

def assign(s,at,area,box):
    if (s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal')
        or at.get('_am_faith') or len(s.ring)>48 or not 180<area<50000 or s.height<5):return
    cls,sub=s.cls,at.get('subtype')
    n=s.floors or 0
    if sub in ('industrial','religious','education','agricultural') or n<1:return
    if cls in ('government','administrative','government_office','civic','public','townhall','courthouse','parliament','embassy') or sub=='government':
        if area>=390 and n<=16:s.tj_form='ministry'
    elif cls in ('hotel','resort','apart_hotel') and n>=3:s.tj_form='hotel'
    elif cls in ('shopping_centre','shopping_mall','mall','department_store','retail','supermarket') or (sub=='commercial' and area>3000 and n<=5 and cls in ('commercial','yes','building',None)):
        if n<=7 and area>850:s.tj_form='mall'
    elif (cls in ('office','commercial','offices') or sub=='office' or
          (cls in ('yes','building',None) and sub=='commercial')) and n>=5:s.tj_form='glass'
    elif cls in ('apartments','residential','building','yes',None) and sub in ('residential','unknown',None,'') and n>=8 and tj.shared.seed(s)%100<48:
        s.tj_form='crown'
    if not s.tj_form:return
    _,_,a,b=box(s.ring)
    if b<4 or area<.57*4*a*b or (at.get('roof_shape') and s.roof!='flat'):
        s.tj_form=None
        return
    if s.tj_form!='crown':
        s.roof='flat';s.skel=None;s.hf=False;s.eave=None

def active(s,lo,hi):
    if not s.tj_form:return False
    if s.tj_form in SITES:return True
    if s.min_h or s.holes or s.portal or s.roof!='flat' or hi-lo>4:return False
    return s.tj_form!='crown' or tj.choose(s,lo,hi) in ('glazed','gold','court','screen','rosette','pastel')

def sites(items,frame,box,own,elev,plan):
    """Replace matching parts even on a neighbouring tile. Only the anchor owner emits the model."""
    x0,y0,x1,y1=box
    for name,(lat,lon,angle,w,d,h) in SITES.items():
        x,y,_=frame.geodetic_to_enu(lat,lon,0.)
        if not (x0-170<x<x1+170 and y0-170<y<y1+170):continue
        a=math.radians(angle)
        u=np.array([math.cos(a),math.sin(a)])
        v=np.array([-u[1],u[0]])
        c=np.array([x-x0,y-y0])
        def overlaps(item):
            r=item[0].ring-c
            p,q=r@u,-r@v
            if np.ptp(p)>1.6*w+4 or np.ptp(q)>1.6*d+4:return False
            X,Y=(p.min()+p.max())*.5,(q.min()+q.max())*.5
            if abs(X)>w*.51 or abs(Y)>d*.51:return False
            if name=='navruz' and Y>-23 and abs(X)>24:return False
            if name=='nations' and abs(X)>45 and abs(Y)>26:return False
            if name=='independence' and math.hypot(X,Y)>39:return False
            return True
        ground=np.asarray(elev(np.array([lat]),np.array([lon])),float).reshape(-1)[0]
        z=float(frame.geodetic_to_enu(lat,lon,ground)[2])
        if not np.isfinite(z):continue
        items=[i for i in items if not overlaps(i)]
        if not (own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1):continue
        A,B=u*w/2,v*d/2
        r=np.array([c-A-B,c+A-B,c+A+B,c-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'tj_'+name},lat=lat,lon=lon)
        s.tj_form=name;s.tj_zone=None;s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=None
        items.append((s,z,z))
    return items

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea,profile=None):
    import almaty,azinfra,euguardrails,furniture,kzhighways
    from geroadart import Job
    lat,lon,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if profile:
        if not profile.inside(lat,lon):return [],[]
    elif tj.zone(lat,lon)!='Dushanbe':return [],[]
    origin=np.array(box[:2])
    limits=list(rings)
    for s,_,_ in items:
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:
                limits.append(origin+c+np.array([-w/2,w/2])[:,None]*u)
    major={fid for fid,sp,*_ in roads if sp.urban and not sp.link and sp.cls in ('trunk','primary','secondary','tertiary')}
    usable=[r for r in walks or () if r.get('fid') in major]
    entries,trees,free=almaty.avenues(frame,box,roads,usable,props,park,drives,obstacles,limits,walls,
        rails,bands,ground,np.empty((0,3)),True,entrances=profile.entrances if profile else None,channel_rate=0)
    if sea is not None and trees:
        xy=np.asarray([t[1:3] for t in trees])
        y,x,_=frame.enu_to_geodetic(*xy.T,0.)
        dep,level,_=sea.water(y,x,wait=False)
        trees=[t for t,wet in zip(trees,np.isfinite(level)|(dep>0)) if not wet]
    guards=euguardrails._rail_segments(rails)
    jobs=[j for j in entries if j.kind=="metro" and kzhighways.dry(frame,[j.c],sea)]
    for j in azinfra.medians(box,roads,ground,free,guards,wide=True):
        if len(jobs)>=100:break
        if any(v.kind in ('median','metro') and np.linalg.norm(j.c-v.c)<4.85 for v in jobs):continue
        if kzhighways.dry(frame,[j.c],sea):jobs.append(j._replace(kind='median'))
    for j in azinfra.streets(box,usable,roads,ground,free,guards,True):
        if len(jobs)>=200:break
        if j.kind not in ('az_rail','az_lamp'):continue
        if profile and any(e.kind=="metro" and np.linalg.norm(j.c-e.c)<4.8 for e in entries):continue
        if not kzhighways.dry(frame,[j.c],sea):continue
        jobs.append(j._replace(kind=j.kind[3:]))
    def fixed(kind,c,w,k,axis=None):
        circular=kind=='circle' and getattr(profile,'circular_clearance',False)
        if not furniture._owns(box,*c) or not free(c,w*.5+1.5 if circular else w*.71):return
        if euguardrails._near_barrier(c,guards,w*.5+1.8 if circular else w*.77):return
        if circular:
            angles=np.arange(12)*math.pi/6
            pts=np.vstack((c,c+np.column_stack((np.cos(angles),np.sin(angles)))*(w*.5)))
        else:pts=c+np.array([[0,0],[-1,-1],[-1,1],[1,-1],[1,1]])*(w*.5)
        if kind!='fountain' and not kzhighways.dry(frame,pts,sea):return
        z=np.asarray(ground(pts))
        if np.isfinite(z).all() and np.ptp(z)<(.75 if kind=='fountain' else .42 if circular else .21):
            jobs.append(Job(kind,c,np.array([1.,0.]) if axis is None else axis,float(z.max()),w,seed=k))
    if profile:
        for k,(y,x,w) in enumerate(getattr(profile,'CIRCLES',())):
            fixed('circle',np.array(frame.geodetic_to_enu(y,x,0.)[:2]),w,k)
        for k,(y,x,w) in enumerate(profile.WATER):
            fixed('fountain',np.array(frame.geodetic_to_enu(y,x,0.)[:2]),w,k)
        # Reserve the whole feature even when its owning tile is over a seam.
        for y,x,angle,n,m in profile.SQUARES:
            c=np.array(frame.geodetic_to_enu(y,x,0.)[:2])
            if not (box[0]-85<c[0]<box[2]+85 and box[1]-85<c[1]<box[3]+85):continue
            a=math.radians(angle)
            u=np.array([math.cos(a),math.sin(a)])
            v=np.array([-u[1],u[0]])
            avoid=[(np.array(frame.geodetic_to_enu(y,x,0.)[:2]),r) for y,x,r in profile.RESERVED]
            avoid.extend((np.array(frame.geodetic_to_enu(y,x,0.)[:2]),w/2) for y,x,w in profile.WATER)
            avoid.extend((job.c,job.width/2) for job in jobs if job.kind!='square')
            for i in range(-n,n+1):
                for j in range(-m,m+1):
                    p=c+10*(i*u+j*v)
                    if not furniture._owns(box,*p) or any(np.linalg.norm(q-p)<r+7.2 for q,r in avoid):continue
                    fixed('square',p,9.99,i+j,u)
    elif 38.56<lat<38.61 and 68.75<lon<68.81:
        for k,(y,x) in enumerate(WATER):
            fixed('fountain',np.array(frame.geodetic_to_enu(y,x,0.)[:2]),15 if k<3 else 11,k)
        c=np.array(frame.geodetic_to_enu(*SQUARE,0.)[:2])
        for i in range(-3,4):
            for j in range(-7,8):
                fixed('square',c+np.array([i,j])*12,11.99,i+j)
    if profile and trees:
        avoid=[(j.c,j.width/2+.95) for j in jobs if j.kind in ('fountain','metro','median')]
        trees=[t for t in trees if all(np.linalg.norm(p-t[1:3])>r for p,r in avoid)]
    return jobs,trees

def apply(bld,frame,box,*args):
    import geroads
    jobs,trees=plan(frame,box,*args)
    for i in range(0,len(jobs),36):bld=geroads.attach(bld,jobs[i:i+36],box,art)
    return bld,trees
