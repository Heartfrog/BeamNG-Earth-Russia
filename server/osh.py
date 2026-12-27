"""Osh and southern lowlands. Mapped trade, worship and heritage with fitted roadside modules."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import armenia,azculture,kyrgyzstan as kg,oshart as art

ZONES=('South','Batken')
RETAIL=('shop','retail','commercial','marketplace','bazaar','market','convenience','greengrocer','bakery','supermarket')
HERITAGE=('asaf','babur','museum','sulaiman')

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/kg_south.bin').read_bytes()))
    d['ys']=np.array([r[0] for r in d['sites']])
    d['stop_y']=np.array([r[0] for r in d['stops']])
    d['markets']=[(fid,np.array(p)) for fid,p in d['markets']]
    d['bounds']=np.array([[*p.min(0),*p.max(0)] for _,p in d['markets']])
    return d

def market(y,x):
    import rusigns
    a,b,c,e=data()['bounds'].T
    return any(rusigns.in_ring((x,y),data()['markets'][i][1])
               for i in np.flatnonzero((a<=x)&(b<=y)&(c>=x)&(e>=y)))

def match(lat,lon):
    d=data()
    return azculture.match(lat,lon,(d['sites'],d['ys']))

def trading(cls,at,y,x):
    return ((cls in RETAIL or cls in armenia.GENERIC or cls=='warehouse') and
            at.get('subtype') not in ('residential','religious','agricultural','military') and
            not at.get('religion') and market(y,x))

def assign(s,at,y,x,area,oriented):
    if s.min_h or s.deck or s.fr_house or at.get('_piece') or at.get('_holes') or at.get('portal'):return ''
    cls=s.cls;tag=at.get('_osh_site')
    religion=str(at.get('religion') or '').lower()
    if religion not in ('','muslim','islam') or at.get('subtype') in ('residential','agricultural','military'):return ''
    if cls=='mosque' or (religion and cls in azculture.PLAIN):tag=tag or 'mosque'
    if tag in HERITAGE+('mosque',) and cls in azculture.PLAIN+('mosque','tomb','mausoleum','museum','civic'):
        _,_,A,B=oriented(s.ring)
        if B<.75 or A/B>4 or area<.45*4*A*B:return ''
        if tag in HERITAGE:return tag
        if B>=2.4 and A<85:
            return 'village' if B<5.3 else 'metro' if B>15 else ('twin','azure')[armenia.seed(s)%2]
        return ''
    if religion or at.get('subtype')=='religious' or s.steeple:return ''
    if not (12<=area<48000 and 1<=s.floors<=3 and s.height/s.floors>=2.2 and len(s.ring)<66):return ''
    if s.roof not in ('flat','hipped','gabled','skillion'):return ''
    if cls not in RETAIL+('warehouse','cafe','restaurant','teahouse') and cls not in armenia.GENERIC:return ''
    name=str(at.get('name') or '').lower()
    if tag=='tea' or cls=='teahouse' or any(t in name for t in ('чайхана','чайкана','чойхона')):return 'tea'
    if tag=='fruit' or cls=='greengrocer':return 'fruit'
    if tag=='market' or cls in ('marketplace','bazaar','market') or trading(cls,at,y,x):
        return 'market' if area>=140 else 'shops'
    if cls in ('shop','convenience','retail','bakery','commercial') and s.floors<=2 and area<900:return 'shops'
    return ''

def special(s,lo,hi):
    return s.kg_local in art.SPECIAL and not (s.min_h or s.holes or s.portal) and hi-lo<(8 if s.kg_local in HERITAGE else 4.5)

def shop(s,lo,hi):
    return s.kg_local in art.SHOPS and not (s.min_h or s.holes or s.portal) and hi-lo<2.8

def inside(frame,points):
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return all(kg.zone(a,b) in ZONES for a,b in zip(y,x))

def farms(frame,box,features,roads,place):
    """Fit irrigated field strips to Overture farmland. Reject holes and the far side of the road."""
    import fast,rusigns,vegetation
    near=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in roads])
    seen=set()
    lo=np.array(box[:2]);hi=np.array(box[2:])
    la,ln,_=frame.enu_to_geodetic(*np.array([(x,y) for x in box[::2] for y in box[1::2]]).T,0.)
    low=np.array([ln.min(),la.min()]);high=np.array([ln.max(),la.max()])
    trials=0
    for layer in features:
        if layer is None or not len(layer) or 'class' not in layer.attrs:continue
        for i in np.flatnonzero((layer.kind==3)&(np.asarray(layer.attrs['class'])=='farmland')):
            key=int(vegetation._fid_key(layer.ids[i]))
            if key in seen:continue
            seen.add(key)
            for part in layer.parts(int(i)):
                if not part or len(part[0])<3:continue
                outer=np.asarray(part[0])[:,:2]
                if np.any(outer.min(0)>high) or np.any(outer.max(0)<low):continue
                rings=[np.column_stack(frame.geodetic_to_enu(p[:,1],p[:,0],0.)[:2]) for p in part if len(p)>=3]
                poly=rings[0]
                if np.ptp(poly,axis=0).min()<18:continue
                u=np.asarray(vegetation._edge_axis(poly))
                if not np.isfinite(u).all():continue
                v=np.array([-u[1],u[0]])
                corners=np.array([(x,y) for x in box[::2] for y in box[1::2]])
                def stations(axis):
                    a,b=poly@axis,corners@axis
                    start=a.min()+3
                    return np.arange(start+6*max(0,math.ceil((b.min()-start)/6)),min(b.max(),a.max()-2),6)
                for t in stations(v):
                    for d in stations(u):
                        p=u*d+v*t
                        if np.any(p<lo) or np.any(p>=hi) or near.clear(p,None,58.) or not near.clear(p,None,4.):continue
                        trials+=1
                        if trials>170:return
                        if not rusigns.in_ring(p,poly):continue
                        kind='ditch' if round((t-(poly@v).min()-3)/6)%6==0 else 'crop'
                        place(kind,p,u,key,rings)

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea=None,fields=(),region=None,fields_only=False):
    import almaty,azinfra,bishkek,euguardrails,exitsigns,furniture,kzhighways as kh,rusigns
    from geroadart import Job
    origin=np.array(box[:2]);centre=(origin+box[2:])/2
    y,x,_=frame.enu_to_geodetic(*centre,0.)
    corners=[(a,b) for a in box[::2] for b in box[1::2]]
    contains=region.lowlands if fields_only else region.inside if region else inside
    if not region and kg.zone(y,x) not in ZONES:return [],[],[]
    if not contains(frame,[centre,*corners]):return [],[],[]
    limits=list(rings)
    for s,_,_ in items:
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:limits.append(origin+c+np.array([-w/2,w/2])[:,None]*u)
    doors=region.approaches(items,origin) if region else bishkek.approaches(items,origin,ZONES)
    if fields_only:
        water,trees=[],[]
    else:
        water,trees,_=getattr(region,"avenues",almaty.avenues)(frame,box,roads,walks,props,park,drives,obstacles,limits,walls,rails,bands,
                                 ground,doors,False,channel_rate=84)
    if sea is not None and trees:
        lat,lon,_=frame.enu_to_geodetic(*np.asarray([p[1:3] for p in trees]).T,0.)
        dep,lvl,_=sea.water(lat,lon,wait=False)
        trees=[p for p,wet in zip(trees,np.isfinite(lvl)|(dep>0)) if not wet]
    blocks=drives+obstacles+[dict(n=[j.c-j.u*j.width/2,j.c+j.u*j.width/2],w=.94) for j in water]
    clear=azinfra.clearance(roads,limits,list(props)+trees+[('park',*p[:2]) for p in park or ()],blocks,bands)
    barriers=euguardrails._rail_segments(rails)
    jobs=[];occupied=[];crops=[]
    def place(kind,c,u,k,within=()):
        field=kind in ('crop','ditch')
        if (len(crops)>=56 if field else len(jobs)>=18) or not furniture._owns(box,*c):return False
        W,D,_=(region.art.SIZE if kind=='compound' else art.SIZE)[kind] if kind!='ditch' else (6.,.69,.3)
        v=kh.right(u)
        if np.linalg.norm(u)<.99:return False
        if any(np.linalg.norm(c-p)<r+math.hypot(W/2,D)+.28 for p,r in occupied):return False
        if not field and len(doors) and np.any(np.linalg.norm(doors[:,:2]-c,axis=1)<doors[:,2]+W*.5):return False
        samples=np.array([c+u*i*W*.5+v*j*D for i in (-1,0,1) for j in (-1,0,1)])
        if within and not all(rusigns.in_ring(q,within[0]) and not any(rusigns.in_ring(q,r) for r in within[1:]) for q in samples):return False
        n=math.ceil(W/max(D,1))
        r=math.hypot(D,W/(2*n))+.12
        for i in range(n):
            q=c+u*W*((i+.5)/n-.5)
            if not clear(q,r) or euguardrails._near_barrier(q,barriers,r):return False
        if not contains(frame,samples) or not kh.dry(frame,samples,sea):return False
        z=np.asarray(ground(samples))
        if not np.isfinite(z).all() or np.ptp(z)>(.54 if field else .4):return False
        rise=z[7]-z[1]
        residual=z-((samples-c)@u)*rise/W
        if np.ptp(residual)>(.19 if field else .24):return False
        job=Job('az_irrigation' if kind=='ditch' else kind,c,u,float(residual.mean()),W,float(rise),seed=int(k))
        if field:crops.append(job)
        else:
            jobs.append(job)
            occupied.append((c,math.hypot(W/2,D)))
        return True

    if fields_only:
        if roads:farms(frame,box,fields,roads,place)
        return [],[],[j for j in crops if j.kind=='crop']
    d=region.data() if region else data()
    # Put stalls beside the mapped shops only when the site lacks a building.
    a,b=np.searchsorted(d['stop_y'],[y-.008,y+.008])
    if roads:
        for lat,lon,kind,key in d['stops'][a:b]:
            if abs(lon-x)>.011:continue
            p=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
            if not furniture._owns(box,*p):continue
            hit=exitsigns._nearest(p,roads)
            if not hit or hit[0]>48 or hit[2].link or hit[2].cls in ('trunk','motorway'):continue
            u=kh.frontage(hit,p)
            placed=place({'fruit':'stall','market':'aisle','tea':'tea'}[kind],p,u,key)
            if not placed and hasattr(region,'frontage'):region.frontage(roads,p,key,place)
            if region and kind=='market':
                for side in (-1,1):
                    for gap in (10.6,15.2):place('stall',p+side*gap*u,u,key+side*round(gap))
    a,b,c,e=d['bounds'].T
    for i in np.flatnonzero((a<x+.011)&(b<y+.009)&(c>x-.011)&(e>y-.009)):
        fid,poly=d['markets'][i]
        ring=np.column_stack(frame.geodetic_to_enu(poly[:,1],poly[:,0],0.)[:2])
        edges=np.roll(ring,-1,axis=0)-ring
        u=edges[np.argmax(np.linalg.norm(edges,axis=1))]
        if np.linalg.norm(u)<6:continue
        u=u/np.linalg.norm(u)
        v=kh.right(u)
        before=len(jobs)
        # All neighbouring tiles share the same grid origin and aisle spacing.
        rows=math.ceil(np.ptp(ring@v)/12)
        cols=math.ceil(np.ptp(ring@u)/18)
        # Distribute the bounded number of rows through large market grounds.
        for row in sorted(range(rows),key=lambda r:((r+fid)*2654435761)%2**32):
            Y=(ring@v).min()+6+row*12
            if abs(Y-centre@v)>np.linalg.norm(centre-origin):continue
            for col in range(cols):
                if len(jobs)>=18:break
                p=u*((ring@u).min()+9+18*col)+v*Y
                kind=('aisle','aisle','strip','stall')[(fid+row*3+col)%4]
                place(kind,p,u if row%2 else -u,fid+row*31+col,[ring])
        if before==len(jobs) and roads and hasattr(region,'frontage'):
            middle=(ring.max(0)+ring.min(0))*.5
            if furniture._owns(box,*middle):region.frontage(roads,middle,fid,place)
    if hasattr(region,'compounds'):region.compounds(frame,box,place,rings)
    if hasattr(region,"walls"):region.walls(frame,box,ground,clear,barriers,sea,jobs)
    if roads:farms(frame,box,fields,roads,place)
    water.extend(j for j in crops if j.kind=='az_irrigation')
    jobs.extend(j for j in crops if j.kind=='crop')
    return water,trees,jobs

def apply(bld,frame,box,*args):
    import azinfra
    water,trees,jobs=plan(frame,box,*args)
    bld=art.attach(bld,jobs,box)
    return azinfra.attach(bld,water,box),trees
