"""Mapped Bishkek and Chüy public spaces, neighbourhood buildings and street details."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import armenia,kyrgyzstan as kg,kgcityart as art

ZONES=('Bishkek','Chuy')
DORDOI=25491570

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/kg_bishkek.bin').read_bytes()))
    for key in ('squares','civic','markets'):
        d[key]=[(fid,np.asarray(p)) for fid,p in d[key]]
        d[key+'_bounds']=np.array([[*r.min(0),*r.max(0)] for _,r in d[key]])
    for key in ('entries','kiosks'):d[key]=np.array(d[key])
    return d

def site(key,y,x):
    import rusigns
    d=data()
    a,b,c,e=d[key+'_bounds'].T
    for i in np.flatnonzero((a<=x)&(b<=y)&(c>=x)&(e>=y)):
        fid,ring=d[key][i]
        if rusigns.in_ring((x,y),ring):return fid
    return None

def district(y,x):
    # Roughly 450 m blocks. Adjacent homes share a colour family outside the centre.
    if 42.844<y<42.898 and 74.552<x<74.657:return None
    return (int(y*250)*13+int(x*180)*7)%5

def container_site(cls,attrs,y,x,area):
    return (42.93<y<42.947 and 74.61<x<74.626 and 15<=area<=38000 and
            (cls in armenia.GENERIC or cls in ('marketplace','bazaar','market','shop','retail','commercial','warehouse','mall'))
            and attrs.get('subtype') not in ('residential','religious','agricultural','military')
            and not attrs.get('religion') and site('markets',y,x)==DORDOI)

def assign(s,attrs,y,x,area):
    if s.min_h or s.steeple or s.deck or s.fr_house or attrs.get('_holes') or attrs.get('portal'):return ''
    if s.roof not in ('gabled','flat','hipped','skillion') or len(s.ring)>64:return ''
    n=s.floors or 0
    if not 1<=n<=14 or not 2.2<=s.height/n<=7:return ''
    sub=attrs.get('subtype')
    if sub in ('religious','residential','agricultural','military') or attrs.get('religion'):return ''
    cls=s.cls;k=armenia.seed(s)
    generic=cls in armenia.GENERIC
    if 175<area<30000 and (cls in ('government','civic','townhall','public','administrative',
            'library','museum','theatre','arts_centre','community_centre','university') or
            ((generic or cls in ('office','commercial')) and site('civic',y,x))):
        return art.PUBLIC[k//37%3]
    if 15<=area<=38000 and (generic or cls in ('marketplace','bazaar','market','shop','retail',
                                                'commercial','warehouse','mall')):
        market=site('markets',y,x)
        if market==DORDOI and n<=3 and s.height<=10.5:return 'containers'
        if n<=2 and (cls in ('bazaar','marketplace','market') or
                     (market and area>=95 and cls in ('commercial','retail','mall'))):return 'bazaar'
    if n<=2 and 12<=area<=620 and cls in ('retail','shop','bakery','pharmacy','convenience',
                                          'cafe','restaurant','supermarket','kiosk'):
        return {'bakery':'bakery','pharmacy':'pharmacy','cafe':'canteen','restaurant':'canteen',
                'shop':'grocer','supermarket':'grocer','convenience':'grocer'}.get(cls,art.SHOPS[k//19%4])
    return ''

def active(s,lo,hi):
    return bool(s.kg_local in art.PUBLIC+art.MARKETS+art.SHOPS and not (s.holes or s.min_h or s.portal) and hi-lo<2.8)

def approaches(items,origin,zones=ZONES):
    # Use the exact bay centres drawn on the frontage, including offset vehicle gates.
    points=[]
    for s,lo,hi in items:
        if s.ps_yard:
            c,u,w,off=s.ps_yard[:4]
            points.append([*(origin+c+u*off),2.25])
            continue
        j=s.front
        if j not in range(len(s.ring)):continue
        p=s.ring[j];v=s.ring[(j+1)%len(s.ring)]-p
        length=np.linalg.norm(v)
        if length<=4:continue
        if active(s,lo,hi):
            n=art.bays(length,s.kg_local)
            indices=[n//2] if s.kg_local not in art.MARKETS else range(1,n,3)
        elif s.kg_local in ('tea','shops','market','fruit'):
            n=max(1,min(45,round(length/3.45)))
            indices=[i for i in range(n) if i==n//2 or (s.kg_local!='tea' and i%3==1)]
        elif s.kg_zone in zones and (kind:=kg.choose(s,lo,hi)):
            home=kind in kg.HOUSES
            n=kg.bay_count(length,home,armenia.seed(s))
            indices=[n//2] if home or n<10 else range(2,n,6)
        else:continue
        for i in indices:points.append([*(origin+p+v*((i+.5)/n)),.9])
    return np.array(points).reshape(-1,3)

def inside(frame,xy):
    lat,lon,_=frame.enu_to_geodetic(*np.asarray(xy).T,0.)
    return all(kg.zone(y,x) in ZONES for y,x in zip(lat,lon))

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea=None):
    import almaty,azinfra,euguardrails,exitsigns,furniture,kzhighways as kh,kzstreetart,rusigns
    from geroadart import Job
    origin=np.array(box[:2])
    centre=(origin+box[2:])*.5
    y,x,_=frame.enu_to_geodetic(*centre,0.)
    zone=kg.zone(y,x)
    if zone not in ZONES or not inside(frame,[(a,b) for a in box[::2] for b in box[1::2]]):return [],[],[],[]
    limits=list(rings)
    for s,_,_ in items:
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:limits.append(origin+c+np.array([-w/2,w/2])[:,None]*u)
    d=data()
    def points(key):
        pts=d[key]
        return pts[(abs(pts[:,1]-x)<.012)&(abs(pts[:,2]-y)<.009)]
    def local(x,y):return np.array(frame.geodetic_to_enu(y,x,0.)[:2])
    def polygon(r):
        return np.column_stack(frame.geodetic_to_enu(r[:,1],r[:,0],0.)[:2])
    def nearby(r):
        l,b=r.min(0);h,t=r.max(0)
        return l-.012<x<h+.012 and b-.009<y<t+.009
    barriers=euguardrails._rail_segments(rails)
    parked=[('park',*r[:2]) for r in park or ()]
    features=[];courts=[];taken=[]
    blocks=list(obstacles)
    free=azinfra.clearance(roads,limits,list(props)+parked,drives+blocks,bands)

    def place(kind,p,u,k,within=None,check=None):
        if not furniture._owns(box,*p) or (kind=='plaza' and len(features)>=220):return False
        w,depth,H=(art.SIZE[kind] if kind in art.SIZE else kzstreetart.SIZE[kind])
        v=kh.right(u)
        # Sample the whole footprint, not just its centre. No gates, parked cars or roads.
        corners=p+np.array([i*u*w/2+j*v*depth for i in (-1,1) for j in (-1,1)])
        samples=np.vstack([p,corners,p-u*w/2,p+u*w/2,p-v*depth,p+v*depth])
        if within is not None and not all(rusigns.in_ring(q,within) for q in samples):return False
        radius=math.hypot(w/2,depth)
        if any(np.linalg.norm(p-q)<radius+r+.32 for q,r in taken):return False
        count=max(1,math.ceil(w/max(1.,depth)))
        sweep=math.hypot(w/(2*count),depth)+.12
        clear=check or free
        for t in (np.arange(count)+.5)/count-.5:
            q=p+t*w*u
            if not clear(q,sweep) or euguardrails._near_barrier(q,barriers,sweep):return False
        if not inside(frame,samples) or not kh.dry(frame,samples,sea):return False
        z=np.asarray(ground(samples))
        if not np.isfinite(z).all():return False
        rise=z[6]-z[5]
        residual=z-((samples-p)@u)*rise/w
        if np.ptp(z)>.45:return False
        if kind=='plaza':
            # A ground panel can tilt in both directions. Match adjacent edge heights.
            residual-=((samples-p)@v)*(z[8]-z[7])/(2*depth)
        if np.ptp(residual)>(.072 if kind=='plaza' else .25):return False
        job=Job(kind,p,u,float(residual.mean()),w,float(rise),height=float(z[8]-z[7]) if kind=='plaza' else 0.,seed=int(k))
        (courts if kind in ('play','court') else features).append(job)
        if kind!='plaza':taken.append((p,radius))
        return True

    major=[r for r in roads if r[1].cls in ('primary','secondary','tertiary','trunk')]
    if major:
        for fid,X,Y,A,B,stairs in points('entries'):
            p=local(X,Y);v=local(A,B)-p
            if np.linalg.norm(v)<1:continue
            u=v/np.linalg.norm(v)
            hit=exitsigns._nearest(p,major)
            if not hit or hit[0]>hit[2].width/2+32:continue
            for distance in ((2.2,.5,-1.2) if stairs else (-2.2,-4.)):
                c=p+distance*u
                if any(np.linalg.norm(c-j.c)<7 for j in features):break
                if place('portal',c,u,fid):
                    blocks.append(dict(n=[c-2.5*u,c+2.5*u],w=3.4))
                    break
    avenues,trees,_=almaty.avenues(frame,box,roads,walks,props,park,drives,blocks,limits,walls,
            rails,bands,ground,approaches(items,origin),zone=='Bishkek',channel_rate=96 if zone=='Bishkek' else 73)
    if sea is not None and trees:
        pts=np.array([r[1:3] for r in trees])
        la,lo,_=frame.enu_to_geodetic(*pts.T,0.)
        dep,level,_=sea.water(la,lo,wait=False)
        trees=[p for p,wet in zip(trees,np.isfinite(level)|(dep>0)) if not wet]
    blocks.extend(dict(n=[j.c-j.u*j.width*.5,j.c+j.u*j.width*.5],w=.9) for j in avenues)
    objects=list(props)+parked+trees
    free=azinfra.clearance(roads,limits,objects,drives+blocks,bands)
    east=np.array([1.,0.])
    # Lay out paving and paired standards relative to each mapped square, stable across tile seams.
    for fid,r in d['squares']:
        if not nearby(r):continue
        poly=polygon(r)
        lo=poly.min(0);hi=poly.max(0)
        for side in (-1,1):
            xx=lo[0]+6 if side==-1 else hi[0]-6
            for i,yy in enumerate(np.arange(lo[1]+8,hi[1]-3,22)):
                place('lamp',np.array([xx,yy]),east,fid+i,poly)
                place('seat',np.array([xx,yy+7]),east[::-1],fid+i,poly)
        for i,xx in enumerate(np.arange(lo[0]+16,hi[0]-9,10)):
            if not box[0]<=xx<box[2]:continue
            for j,yy in enumerate(np.arange(lo[1]+6,hi[1]-5,10)):
                place('plaza',np.array([xx,yy]),east,i+j,poly)
    # Empty parts of the main bazaar can carry aligned, paired stacks of trading containers.
    for fid,r in d['markets']:
        if fid!=DORDOI or not nearby(r):continue
        poly=polygon(r)
        lo=poly.min(0)
        for xx in np.arange(lo[0]+10,min(box[2],poly[:,0].max()),19):
            if xx<box[0] or xx>=poly[:,0].max():continue
            for yy in np.arange(lo[1]+8,min(box[3],poly[:,1].max()),12):
                if yy<box[1]:continue
                if sum(o.kind=='row' for o in features)>=10:break
                index=round((yy-lo[1]-8)/12)
                place('row',np.array([xx,yy]),east*(-1 if index%2 else 1),fid+index+int(xx-lo[0]),poly)
    if roads:
        for fid,X,Y in points('kiosks'):
            if sum(o.kind=='kiosk' for o in features)>=8:break
            p=local(X,Y)
            if not furniture._owns(box,*p):continue
            hit=exitsigns._nearest(p,roads)
            if not hit or hit[0]>42 or hit[2].link or hit[2].cls=='motorway':continue
            place('kiosk',p,kh.frontage(hit,p),fid)
    # Prefer mapped courtyard voids. Remove only the host's enclosing ring from clearance.
    flats=[s for s,l,h in items if s.kg_zone in ZONES and s.floors in (4,5) and kg.choose(s,l,h) in kg.FLATS]
    for s in flats:
        if len(courts)>=4:break
        k=armenia.seed(s)
        kind='play' if k%2 else 'court'
        def courtyard(c,u,poly=None,check=None):
            return all(np.linalg.norm(j.c-c)>33 for j in courts) and place(kind,c,u,k,poly,check)
        host=s.ring+origin
        if s.holes:
            bounds=np.array([host.min(0),host.max(0)])
            rest=[r for r in limits if len(r) and not np.allclose([r.min(0)[:2],r.max(0)[:2]],bounds,rtol=0,atol=.35)]
            check=azinfra.clearance(roads,rest,objects,drives+blocks,bands)
            for hole in s.holes:
                poly=hole+origin
                if courtyard(poly.mean(0),east,poly,check):break
            continue
        # Where separate blocks enclose the yard, look into the gap between them.
        if len(flats)<2:continue
        for i,(p,q) in enumerate(zip(host,np.roll(host,-1,axis=0))):
            length=np.linalg.norm(q-p)
            if length<14 or i==s.front:continue
            u=(q-p)/length
            mid=(p+q)/2
            v=kh.right(u)
            if not any(16<(f.ring.mean(0)+origin-mid)@v<65 and abs((f.ring.mean(0)+origin-mid)@u)<length*.55+12
                       for f in flats if f is not s):continue
            if any(courtyard(mid+v*gap,u) for gap in (10.,16.,22.)):break
    # Ornamental lanterns occupy an occasional open interval beyond the aryk.
    if zone=='Bishkek' and major:
        lamps=[j.c for j in features if j.kind=='lamp']
        for j in avenues:
            if j.kind!='kz_aryk' or j.width<2.2:continue
            p=j.c-kh.right(j.u)*1.5
            if any(np.linalg.norm(p-q)<31 for q in lamps):continue
            hit=exitsigns._nearest(p,major)
            if hit and hit[0]<hit[2].width/2+10 and place('lamp',p,j.u,j.seed):lamps.append(p)
            if len(lamps)>=12:break
    return avenues,trees,features,courts

def apply(bld,frame,box,*args):
    import azinfra,kzstreetart
    avenues,trees,features,courts=plan(frame,box,*args)
    bld=art.attach(bld,features,box)
    bld=kzstreetart.attach(bld,courts,box)
    return azinfra.attach(bld,avenues,box),trees
