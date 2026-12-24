"""Kazakhstan rural roads. Site records are candidates, never unconditional spawns."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import azinfra,exitsigns as ex,furniture,euguardrails,kzguides,russian
from kzhighart import Job,SIZE,attach

MAIN=('motorway','trunk','primary','secondary')
LOCAL=('primary','secondary','tertiary','unclassified')
SERVICES=('truck','rest','fuel','motel','cafe','shelter')
LINEAR=('drift','wire','concrete')

@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/kz_highways.bin').read_bytes()))['cells']

def nearby(frame,box):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    south,north,west,east=min(la),max(la),min(lo),max(lo)
    for i in range(int((min(la)-.002)*100),int((max(la)+.002)*100)+1):
        for j in range(int((min(lo)-.003)*100),int((max(lo)+.003)*100)+1):
            for k,a,b,seed,*end in cells().get(f'{i}:{j}',()):
                pad=168 if k=='rail' else 95 if end or k=='farm' else 40
                if not (south-pad/110000<a<north+pad/110000 and west-pad/60000<b<east+pad/60000):continue
                p=np.array(frame.geodetic_to_enu(a,b,0.)[:2])
                if not (x-pad<p[0]<X+pad and y-pad<p[1]<Y+pad):continue
                q=np.array(frame.geodetic_to_enu(*end,0.)[:2]) if end else None
                yield k,p,q,seed

def rural(lines,classes):
    return [(fid,sp,p,w) for fid,sp,p,w in lines if sp.cls in classes and not sp.link and not sp.urban
            and not getattr(sp,'bridge',False) and not getattr(sp,'tunnel',False) and len(p)>=2]

def shoulders(chunks,lines):
    """Reuse the base game's trimmed edge runs, including junction and gore cutouts."""
    import roads
    main=[r for r in rural(lines,MAIN+('tertiary',)) if r[1].kind=='paved']
    if not main:return
    for c in chunks:
        if c.get('layer')!='edge' or c.get('m') not in (roads.EDGE_DECAL['m'],roads.GRASS_EDGE_DECAL['m'],'bne_edge_gravel'):continue
        nodes=c.get('n',())
        if len(nodes)<2:continue
        p=np.array(nodes)[:,:2]
        if np.linalg.norm(p[0]-p[-1])<4:continue
        hit=ex._nearest((p[len(p)//2]+p[(len(p)-1)//2])*.5,main)
        if hit is None or abs(hit[0]-hit[2].width/2-.85)>.76:continue
        tangent=p[-1]-p[0]
        if abs(tangent@hit[7])<.86*np.linalg.norm(tangent):continue
        # Preserve the centreline of the existing shoulder. Only the texture and feather width change.
        c.update(m='bne_edge_gravel' if roads.SURFACE_V2 else 'bne_dirt_gravel',
                 w=2.10 if hit[2].cls in MAIN else 1.68,tl=8.)

def inside(frame,points):
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return all(cc=='KZ' for cc in russian.borders().codes_at(np.column_stack((y,x))))

def dry(frame,points,sea):
    if sea is None:return True
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    depth,level,_=sea.water(y,x,wait=False)
    return not np.any(np.isfinite(level)|(depth>0))

def right(d):return np.array([d[1],-d[0]])

def frontage(hit,p):
    u=hit[7]
    return -u if (p-hit[6])@right(u)>0 else u

def gravel(p,w):
    return dict(m='bne_dirt_gravel',w=w,tl=7.,p=21,n=[[float(x),float(y),0.] for x,y in p])

def surfaces(frame,box,lines,rings,props,drives,ground,bands,sea=None):
    """Drape farm entrances and parking pads on terrain before the road mesh is assembled."""
    if not lines or not kzguides.interior(frame,box):return []
    farms=rural(lines,('secondary','tertiary','unclassified','service'))
    main=rural(lines,MAIN)
    result=[]
    free=azinfra.clearance(lines,rings,props,drives,bands)
    occupied=[];entrances={};pins=[]
    for kind,p,q,seed in nearby(frame,box):
        if kind!='farm':
            pins.append((kind,p,q,seed))
            continue
        hit=ex._nearest(p,farms)
        if not hit or hit[0]>63:continue
        if seed not in entrances or hit[0]<entrances[seed][0]:
            entrances[seed]=(hit[0],p)
    pins.extend(('farm',p,None,seed) for seed,(_,p) in entrances.items())
    for kind,p,q,seed in pins:
        if kind not in ('truck','rest','farm','track') or not furniture._owns(box,*p):continue
        if kind in ('truck','rest'):
            hit=ex._nearest(p,main)
            if not hit or not 15<hit[0]<145:continue
            u=frontage(hit,p)
            w=13.5 if kind=='truck' else 8.
            length=32 if kind=='truck' else 18
            axis=p+np.linspace(-length/2,length/2,15)[:,None]*u
            pts=np.vstack([axis+right(u)*d for d in np.linspace(-w/2,w/2,7)])
            if not all(free(t,1.35) for t in pts):continue
            if not inside(frame,pts) or not dry(frame,pts,sea):continue
            z=ground(pts)
            if not np.isfinite(z).all() or np.ptp(z)>.94:continue
            if any(np.linalg.norm(p-c)<36 for c in occupied):continue
            result.append(gravel(axis,w));occupied.append(p)
            # Join only an existing access aisle. Never cut a new motorway exit.
            local=ex._nearest(p,[r for r in farms if r[1].cls=='service'])
            if not local or local[0]>35:continue
            q=p;hit=local
        else:
            hit=ex._nearest(p,farms)
            if not hit or (kind=='track' and hit[0]>3.5):continue
            if kind=='farm':
                if not 13<hit[0]<63:continue
                q=p
        _,fid,sp,_,_,_,start,d=hit
        v=q-start;L=np.linalg.norm(v)
        if L<10 or abs(v@d)>.55*L:continue
        v/=L
        end=L-(1.5 if kind=='farm' else 0)
        path=start+np.linspace(sp.width/2-.14,end,int(L/1.7)+2)[:,None]*v
        if not all(free(t,1.72,fid) for t in path):continue
        if not inside(frame,path) or not dry(frame,path,sea):continue
        if any(np.linalg.norm(path[0]-r['n'][0][:2])<15 for r in result):continue
        z=np.asarray(ground(path))
        if np.isfinite(z).all() and np.max(abs(np.diff(z)))<.26:
            result.append(gravel(path,3.14 if kind in ('farm','track') else 6.1))
    return result

def crossings(p,lines):
    hit=ex._nearest(p,lines)
    if not hit or hit[0]>6:return
    _,fid,sp,line,i,t,_,_=hit
    arc=furniture._arclen(line);pos=arc[i]+t*(arc[i+1]-arc[i])
    for sign in ((sp.dir or 1,) if sp.oneway else (-1,1)):
        for count in (1,2,3):
            station=pos-sign*count*48
            if station<2 or station>arc[-1]-2:continue
            a,d,_=ex._station(line,station)
            d=d*sign
            # The face normal is the right normal of the local X axis.
            yield a[:2]+right(d)*(sp.width/2+1.95),right(d),count

def plan(frame,box,lines,rings,props,barriers,obstacles,park,fuel,ground,bands=None,sea=None):
    if not lines or not kzguides.interior(frame,box):return []
    roads=rural(lines,MAIN+('tertiary','unclassified'))
    if not roads:return []
    high=[r for r in roads if r[1].cls in MAIN]
    rails=euguardrails._rail_segments(barriers)
    free=azinfra.clearance(lines,rings,props,obstacles,bands)
    pads=[r for r in obstacles if r.get('m')=='bne_dirt_gravel' and r.get('w')==13.5]
    bay_free=azinfra.clearance(lines,rings,props,[r for r in obstacles if r.get('w')!=13.5],bands) if pads else free
    # Preserve the footings and maintenance clearance of the base transmission network.
    towers=np.array([r[1:3] for r in props if r[0]=='pylon'],float).reshape(-1,2)
    pumps=np.array([r['pos'][:2] for site in fuel for r in site.get('props',()) if 'pos' in r],float).reshape(-1,2)
    cars=np.array([r[:2] for r in park or ()],float).reshape(-1,2)
    jobs=[];samples=[];taken=[]
    def candidate(kind,c,u,seed,w=None):
        if not furniture._owns(box,*c) or len(jobs)>=48:return False
        W,D,H=SIZE[kind];w=W if w is None else w
        if np.linalg.norm(u)<.99:return False
        linear=kind in LINEAR
        if not linear and any(np.linalg.norm(c-t)<r+math.hypot(w/2,D)+.5 for t,r in taken):return False
        a=c-u*w*.5;b=c+u*w*.5
        if linear:
            samples_xy=np.linspace(a,b,math.ceil(w/1.65)+1)
            check=samples_xy
            margin=D+.32
        else:
            check=np.vstack((c,[p+right(u)*side*D for p in (a,b) for side in (-1,1)]))
            samples_xy=check
            margin=math.hypot(w/2,D)+.33
        for p in (check if linear else [c]):
            if not (bay_free if kind=='lorry' else free)(p,margin) or euguardrails._near_barrier(p,rails,margin+.12):return False
            if len(towers) and np.min(np.linalg.norm(towers-p,axis=1))<margin+6.:return False
            if len(cars) and np.min(np.linalg.norm(cars-p,axis=1))<margin+2.9:return False
            if len(pumps) and np.min(np.linalg.norm(pumps-p,axis=1))<margin+1.8:return False
        if not inside(frame,check):return False
        jobs.append(Job(kind,c,u,0.,w,0.,H,seed));samples.append(samples_xy)
        if not linear:taken.append((c,margin))
        return True
    # Two short screen runs at the documented KAZ02 drift corridor near Bozaygyr.
    # Use the road tangent, leaving a wide snow catchment and a maintenance gap.
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if abs(y-51.482418)<.006 and abs(x-71.222076)<.009:
        pin=np.array(frame.geodetic_to_enu(51.4824182,71.2220762,0.)[:2])
        hit=ex._nearest(pin,high)
        if hit and hit[0]<12:
            d=hit[7] if hit[7][1]>0 else -hit[7]
            for i in (-58,-46,-34,-22,22,34,46,58):
                candidate('drift',hit[6]+i*d-48*right(d),d,32,12)
    stops=[]
    for kind,p,q,seed in nearby(frame,box):
        if kind in LINEAR:
            c=(p+q)/2;hit=ex._nearest(c,roads)
            if not hit:continue
            span=q-p;w=np.linalg.norm(span)
            if w<1.8 or hit[0]>dict(wire=72,drift=270,concrete=24)[kind]:continue
            if kind=='concrete' and abs(span@hit[7])<.73*w:continue
            candidate(kind,c,span/w,seed,w)
        elif kind=='culvert':
            axis=q-p;L=np.linalg.norm(axis)
            if L<4:continue
            hit=ex._nearest((p+q)/2,roads)
            if not hit or hit[0]>hit[2].width*.5+2 or abs(axis@hit[7])>.72*L:continue
            normal=right(hit[7])
            if ((p-hit[6])@normal)*((q-hit[6])@normal)>=0:continue
            for end in (p,q):
                out=normal if (end-hit[6])@normal>0 else -normal
                # Face the ditch and stay beyond the carriageway shoulder.
                depth=(end-hit[6])@out
                c=end+out*max(0,hit[2].width/2+3.15-depth)
                if candidate('culvert',c,-right(out),seed) and seed%4==0 and not hit[2].oneway:
                    # A short protective run, deliberately confined to drainage crossings.
                    candidate('concrete',hit[6]+out*(hit[2].width/2+1.95),hit[7],seed,6.)
        elif kind=='rail':
            for c,u,count in crossings(p,roads):candidate('advance',c,u,count)
        elif kind in SERVICES:
            hit=ex._nearest(p,high)
            if hit and hit[0]<145 and hit[0]>hit[2].width/2+4:stops.append((kind,p,seed,hit))
    # One service cluster at most per tile. Keep buildings on their source site.
    for kind,p,seed,hit in sorted(stops,key=lambda row:(SERVICES.index(row[0]),row[2])):
        u=frontage(hit,p);v=right(u)
        if kind=='truck':
            posted=candidate(kind,p+v*10-u*11,right(u),seed)
            occupied=False
            if seed%3 and any(np.linalg.norm(p-np.mean(r['n'],axis=0)[:2])<1 for r in pads):
                occupied=candidate('lorry',p-v*4.,u,seed)
            if posted or occupied:break
        elif kind=='rest':
            if candidate(kind,p-v*9,u,seed):break
        elif kind=='shelter':
            if candidate(kind,p,u,seed):break
        elif kind in ('fuel','motel','cafe'):
            native=kind=='fuel' and len(pumps) and np.min(np.linalg.norm(pumps-p,axis=1))<62
            built=not native and candidate(kind,p,u,seed)
            if kind=='fuel' or not built:
                # The full building or pumps may already exist. Use a small roadside marker.
                sign='pylon' if kind=='fuel' else kind+'_sign'
                anchor=hit[6]-v*(hit[2].width/2+5.6)
                if any(candidate(sign,anchor+u*d,right(u),seed) for d in (-11.,11.,-18.)):break
            if built:break
    if not jobs:return []
    pts=np.vstack(samples)
    z=np.asarray(ground(pts),float)
    if sea is not None:
        la,lo,_=frame.enu_to_geodetic(*pts.T,0.)
        depth,level,_=sea.water(la,lo,wait=False)
        z=np.where(np.isfinite(level)|(depth>0),np.nan,z)
    out=[];start=0
    for j,ps in zip(jobs,samples):
        h=z[start:start+len(ps)];start+=len(ps)
        if not np.isfinite(h).all():continue
        if j.kind in LINEAR:
            if abs(h[-1]-h[0])>.21*j.width or np.max(abs(h-np.linspace(h[0],h[-1],len(h))))>.26:continue
            out.append(j._replace(z=float((h[0]+h[-1])/2),rise=float(h[-1]-h[0])))
        elif np.ptp(h)<(.14 if j.kind=='lorry' else .42 if j.kind in SERVICES else .31):
            out.append(j._replace(z=float(h[0])))
    return out
