"""Azerbaijani industrial sites. Global frame for planning, tile-local for mesh output."""
from functools import lru_cache
from pathlib import Path
import json,math,os
import numpy as np
import fast,furniture,roads,russian,azoilart as art

@lru_cache(None)
def records():
    data=json.loads((Path(__file__).parent/'data/az_industry.json').read_bytes())
    return {name:(rows,np.array([r[0] for r in rows])) for name,rows in data.items() if name!='source'}

def nearby(layer,y,x,dy,dx):
    rows,ys=records()[layer]
    start,end=np.searchsorted(ys,[y-dy,y+dy])
    return [r for r in rows[start:end] if abs(r[1]-x)<dx]

def building(s,at,area,box):
    if s.deck or s.min_h or s.fr_house or at.get('_piece') or at.get('_holes') or at.get('portal'):return ''
    c,u,A,B=box
    if B<2.8 or A>57 or area/(4*A*B)<.68:return ''
    y,x=at['_az_xy']
    if A/B<1.22 and B>=3 and len(s.ring)>=6 and nearby('tanks',y,x,.000045,.00006):return 'tank'
    if s.cls in ('industrial','factory','manufacture','warehouse','workshop','hangar','works') and B>=4 and A>=6 and A/B<5 and 4.5<=s.height<=17 and area/(4*A*B)>.91 and s.floors<=3:
        return 'shed'
    return ''

def render(m,s,box,lo,hi,lite,mats,tok=None):
    c,u,A,B=box
    h=max(s.height+hi-lo,4.5)
    if s.az_industry=='tank':h=min(29,max(h,min(B*1.1,17)))/.78
    art.draw(m,mats,s.az_industry,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A,B,h))

def prepare(frame,box,lines,roads_near,rings,props,park,drives,ground,bands,wells,sea=None,profile=None):
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if profile is None:
        if not (38.32<lat<41.94 and 44.65<lon<50.95):return [],[]
        rows=nearby('jobs',lat,lon,(Y-y+28)/180000,(X-x+28)/146000)
    else:
        rows=profile.nearby('jobs',lat,lon,(Y-y+28)/180000,(X-x+28)/115000)
    model=profile or art
    if not rows:return [],[]
    xy=np.array([r[:2] for r in rows])
    centers=np.column_stack(frame.geodetic_to_enu(xy[:,0],xy[:,1],np.zeros(len(xy)))[:2])
    land=np.ones(len(xy),bool)
    if sea is not None:
        depth,level,known=sea.water(xy[:,0],xy[:,1],wait=False)
        land=~np.isfinite(level)&(depth<=0)
    segments=[(j,float(r[1]),r[0]) for j,r in enumerate(lines) if len(r)>=3 and len(r[0])>=2]
    road=fast.Others(segments+[(('road',i),sp.width/2,p) for i,(_,sp,p,_) in enumerate(roads_near)])
    blocks=fast.Others([(i,r['w']/2,r['n']) for i,r in enumerate(drives) if 'w' in r and 'n' in r])
    bounds=np.asarray([(p[:,:2].min(0),p[:,:2].max(0)) for p in rings if len(p)]).reshape(-1,2,2)
    objects=np.array([r[1:3] for r in props if len(r)>2 and isinstance(r[1],(float,int,np.number))]+
                     [r[:2] for r in park or ()]+[r[:2] for r in wells],float).reshape(-1,2)
    used=[];jobs=[];spurs=[];pending=[]
    def clear(p,r):
        if not blocks.clear(p,None,r):return False
        if np.any(((p>bounds[:,0]-r)&(p<bounds[:,1]+r)).all(1)):return False
        if np.any(((objects-p)**2).sum(1)<(r+1.3)**2):return False
        return True
    def inside(points):
        a,b,_=frame.enu_to_geodetic(*points.T,0.)
        return all(v==('AZ' if profile is None else getattr(profile,'CC','KZ')) for v in russian.borders().codes_at(np.column_stack((a,b))))
    for row,c,dry in zip(rows,centers,land):
        la,lo,kind,source,yaw,length=row
        if not dry or not furniture._owns(box,*c):continue
        u=np.array([math.cos(yaw),math.sin(yaw)])
        seed=int(round(la*1e6))*17+int(round(lo*1e6))
        if length:
            pts=c+np.linspace(-length/2,length/2,max(3,math.ceil(length/1.6)+1))[:,None]*u
            margin=getattr(profile,"WIDTH",{}).get(kind,.9)+.2
        else:
            A,B,_=model.SIZES[kind]
            margin=math.hypot(A,B)+1.
            pts=np.vstack([c,c+np.array([[1,1],[1,-1],[-1,1],[-1,-1]])@[u*A,[-u[1]*B,u[0]*B]]])
        if not inside(pts):continue
        if not length and (np.any(pts<[x-1,y-1]) or np.any(pts>[X+1,Y+1])):continue
        if any(not road.clear(p,None,margin) or not clear(p,margin) for p in (pts if length else [c])):continue
        if bands is not None and np.any(bands.points(pts,margin if length else 1.2)):continue
        pending.append((kind,c,u,seed,length,margin,pts))
    if not pending:return [],[]
    # One terrain request, shared by all pipe spans, posts and equipment pads.
    samples=np.vstack([r[-1] for r in pending])
    heights=np.asarray(ground(samples),float)
    if sea is not None:
        a,b,_=frame.enu_to_geodetic(*samples.T,0.)
        depth,level,_=sea.water(a,b,wait=False)
        heights=np.where(np.isfinite(level)|(depth>0),np.nan,heights)
    offset=0
    for kind,c,u,seed,length,margin,pts in pending:
        if len(jobs)>=(64 if profile is None else 26):break
        z=heights[offset:offset+len(pts)]
        offset+=len(pts)
        if any((not length or not span) and np.linalg.norm(c-other)<margin+r+(length+span)/2 for other,r,span in used):continue
        if any(np.linalg.norm(c-np.array(w[:2]))<margin+7 for w in wells):continue
        if not np.isfinite(z).all() or np.ptp(z)>(1.55 if length else .85):continue
        if not length and np.max(abs(z[1:]-z[0]))>.39:continue
        if length and np.max(abs(z-np.linspace(z[0],z[-1],len(z))))>.27:continue
        dz=float(z[-1]-z[0]) if length else 0.
        g=float((z[0]+z[-1])*.5 if length else z[0])
        used.append((c,margin,length))
        jobs.append((kind,c,u,g,seed,length,dz))
    if profile is not None:return jobs,spurs
    # Short unmarked gravel approaches use the same terrain draping as driveways.
    for kind,c,u,g,k,length,dz in jobs:
        if kind not in ('jack','rig','shed') or len(spurs)>=5:continue
        best=65.
        for j,half,line in segments:
            if lines[j][2] not in ('service','track','driveway','unclassified','industrial'):continue
            p=np.asarray(line)[:,:2];d=np.diff(p,axis=0)
            q=p[:-1]+d*np.clip(((c-p[:-1])*d).sum(1)/np.maximum((d*d).sum(1),1e-8),0,1)[:,None]
            dist=np.linalg.norm(q-c,axis=1);idx=dist.argmin()
            if dist[idx]<best:best=float(dist[idx]);target=q[idx];width=half
        if best>=65 or best<width+11:continue
        direction=(c-target)/best
        stop=best-(13 if kind=='shed' else 7)
        if stop<width+4:continue
        pts=target+np.linspace(width+.06,stop,math.ceil(best/2)+1)[:,None]*direction
        if np.any(pts<[x,y]) or np.any(pts>[X,Y]) or not inside(pts):continue
        if any(np.linalg.norm(pts[:,None]-np.array(d['n'])[None,:,:2],axis=2).min()<3.6 for d in spurs):continue
        if not all(clear(p,2.) for p in pts) or any(not road.clear(p,None,1.35) for p in pts[2:]):continue
        if any(other is not c and np.linalg.norm(pts-other,axis=1).min()<r+2+span/2 for other,r,span in used):continue
        if bands is not None and np.any(bands.points(pts,2.)):continue
        if sea is not None:
            a,b,_=frame.enu_to_geodetic(*pts.T,0.)
            depth,level,_=sea.water(a,b,wait=False)
            if np.any(np.isfinite(level)|(depth>0)):continue
        heights=np.asarray(ground(pts))
        if not np.isfinite(heights).all() or np.max(abs(np.diff(heights)))>.38:continue
        spurs.append(dict(m='bne_dirt_gravel',w=3.55,tl=6.5,p=21,n=[[float(a),float(b),0.] for a,b in pts]))
    return jobs,spurs

def attach(bld,jobs,box,wells,obstacles,profile=None):
    model=profile or art
    import buildings as b
    if not jobs:return bld
    blocked=fast.Others([(i,float(r.get('w') or 4)/2,r['n']) for i,r in enumerate(obstacles) if 'n' in r])
    origin=np.array(box[:2])
    pieces,boxes,col=bld or ([],[],None)
    visual=[];guards=[]
    for job in jobs:
        kind,c,u,g,k,length,dz=job
        A,B,H=model.SIZES.get(kind,(length*.5,.5,2.6))
        if kind in getattr(profile,'WIDTH',{}):A,B=length*.5,profile.WIDTH[kind]
        if kind=='pylon':B,H=max(B,4.2*length/35.8),length*1.04
        elif kind=='dam':A=length*.5
        if not blocked.clear(c,None,math.hypot(A,B)+.6):continue
        if kind=='jack' and os.environ.get('BNE_AZ_PUMP_ANIMATION','1')!='0':
            wells.append([round(float(c[0]),2),round(float(c[1]),2),round(g,2),round(math.degrees(math.atan2(u[1],u[0]))-90,1)])
        else:visual.append(job)
        r=abs(u)*A+abs(u[::-1])*B
        guards.append([*(c-r),g-1,*(c+r),g+H])
    if not visual:return (pieces,[*boxes,*guards],col) if bld else bld
    def mesh(lite,collision):
        m=b.Mesh()
        tok=(b.MATERIALS.index(b.PANEL),(128,128,128,255)) if collision else None
        for kind,c,u,g,k,length,dz in visual:
            model.draw(m,b.MATERIALS,kind,c-origin,u,g,k,lite,tok,length,dz)
        p,uv,t,i,colors=m.arrays()
        return p,uv,t,i,b.MATERIALS,colors
    close=mesh(False,False);far=mesh(True,False)
    if len(close[0])>56000 or len(pieces)>=roads.BLD_PARTS_MAX:return bld
    solid=mesh(True,True)
    return [*pieces,close+(far,)],[*boxes,*guards],b._concat([col,solid]) if col is not None else solid
