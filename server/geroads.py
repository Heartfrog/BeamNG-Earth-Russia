"""Georgian roadside planning on generated road geometry and sampled ground."""
import math
import numpy as np
import fast,furniture,roads,roadmesh,euguardrails,russian,islands
import geroadart as art
from geroadart import Job
from rudetail import roll

def covers(cells,wanted,explicit=False):
    # Only whole single ground lines can use the source feature's fractions.
    # A tunnel, bridge or multipart split makes those fractions ambiguous.
    by_id={}
    excluded=set()
    for f in cells:
        if f is None:continue
        flags=f.rules.get('flags')
        if flags is None:continue
        ids=np.flatnonzero(np.isin(flags.value,('is_covered','is_tunnel','is_bridge','avalanche_protector')))
        for idx in ids:
            i,v,start,end=flags.feature[idx],flags.value[idx],flags.start[idx],flags.end[idx]
            fid=str(f.ids[int(i)])
            if fid not in wanted:continue
            if v in ('is_bridge','is_tunnel'):
                excluded.add(fid);continue
            if explicit and v!="avalanche_protector":continue
            a,b=float(start),float(end)
            if 0<=a<b<=1:by_id.setdefault(fid,set()).add((a,b))
    return {k:sorted(v) for k,v in by_id.items() if k not in excluded}

def portals(chunks,box):
    tubes=[c for c in chunks if c.get('tunnel') and not c.get('no_tube') and
           any(c.get('portal') or ()) and (c.get('tunnel_h') or roadmesh.TUNNEL_H)>=roadmesh.TUNNEL_H]
    for ch,r in zip(tubes,roadmesh.ribbons(tubes) if tubes else ()):
        if r is None or r[5] is None:continue
        l,right,_,_,_,z=r
        mid=(l+right)*.5
        w=float(np.median(np.linalg.norm(l-right,axis=1)))+2*roadmesh.TUNNEL_SHOULDER
        if not 5<w<32:continue
        for end,i,j in zip(ch['portal'],[0,-1],[1,-2]):
            if not end or not furniture._owns(box,*mid[i]):continue
            d=mid[i]-mid[j]
            if np.linalg.norm(d)<.001:continue
            d=d/np.linalg.norm(d)
            yield Job('portal',mid[i]+d*.36,np.array([-d[1],d[0]]),z[i],w,height=ch.get('tunnel_h') or roadmesh.TUNNEL_H)

def plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands=None,am=False,az=False,kg=False,profile=None):
    if kg:
        import kghighways
        if not (profile or kghighways).interior(frame,box):return []
    elif az:
        import azguides
        if not azguides.interior(frame,box):return []
    elif am:
        import amguides
        if not amguides.interior(frame,box):return []
    elif russian.tile_country(frame,box)!='GE' or not russian.interior(frame,box):return []
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    high=not (am or az or kg) and russian.zone(float(lat),float(lon))=='GE_Highland'
    jobs=[p._replace(kind='az_portal') if az else p._replace(kind='am_portal') if am else p for p in portals(chunks,box)]
    circles=islands.ring_fids(lines)
    eligible=[(fid,sp,p) for fid,sp,p,_ in lines if not sp.link and not sp.urban and
              sp.cls in ('motorway','trunk','primary','secondary','tertiary') and (sp.kind=='paved' or profile and sp.kind in ('gravel','dirt'))
              and 4.3<=sp.width<=23 and fid not in circles and len(p)>1]
    if not eligible:return jobs
    pavement=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in lines])
    blocked=fast.Others([(j,float(r.get('w') or 4)/2,r['n']) for j,r in enumerate(obstacles) if 'n' in r])
    rails=euguardrails._rail_segments(barriers)
    rocks=fast.Others([(i,.35,np.asarray(w['base'])) for i,w in enumerate(walls) if len(w.get('base',()))>=2])
    bounds=np.array([(np.min(r,axis=0)[:2],np.max(r,axis=0)[:2]) for r in rings if len(r)]).reshape(-1,2,2)
    objs=np.array([r[1:3] for r in props if len(r)>=3 and isinstance(r[1],(int,float,np.number))],float).reshape(-1,2)
    def free(q,r):
        return (pavement.clear(q,None,r+.42) and blocked.clear(q,None,r+.65)
            and not euguardrails._near_barrier(q,rails,r+.52) and rocks.clear(q,None,r+.36)
            and not np.any(((q>bounds[:,0]-r-.4)&(q<bounds[:,1]+r+.4)).all(1))
            and not np.any(((objs-q)**2).sum(1)<(r+.55)**2))
    from collections import Counter
    counts=Counter(fid for fid,_,_,_ in lines)
    covered=covers(cells,{fid for fid in counts if counts[fid]==1},explicit=kg)
    sheds=(profile or kghighways).galleries(frame,box) if kg else ()
    sites=[];stops=[]
    for fid,sp,p in eligible:
        length=furniture._arclen(p)[-1]
        if not np.isfinite(length) or length<18:continue
        # Limit long ways to the segments within reach of this tile.
        arc=furniture._arclen(p)
        lo,hi=np.minimum(p[:-1,:2],p[1:,:2]),np.maximum(p[:-1,:2],p[1:,:2])
        seg=np.flatnonzero((hi[:,0]>=x-28)&(lo[:,0]<=X+28)&(hi[:,1]>=y-28)&(lo[:,1]<=Y+28))
        if not len(seg):continue
        start=max(0,math.floor((arc[seg[0]]-6)/5)*5)
        stop=min(length,arc[seg[-1]+1]+6)
        stations=np.arange(start,stop,5.)
        centres,_=furniture._at(p,stations)
        near=(centres[:,0]>x-25)&(centres[:,0]<X+25)&(centres[:,1]>y-25)&(centres[:,1]<Y+25)
        stations=stations[near]
        if not len(stations):continue
        def sample(offset):return furniture._at(p,stations+offset)[0][:,:2]
        A,B=sample(-2.5),sample(2.5)
        U=(B-A)/np.maximum(np.linalg.norm(B-A,axis=1)[:,None],.01)
        N=np.c_[-U[:,1],U[:,0]]
        half=sp.width*.5
        C=(A+B)*.5
        back,front=sample(-14),sample(14)
        # k indexes roadside station groups. The same feature keeps its style across tiles.
        for i,s in enumerate(stations):
            if s<3 or s+3>length or np.linalg.norm(B[i]-A[i])<4.8:continue
            if not pavement.clear(C[i],fid,half+1.):continue
            a=C[i]-back[i];b=front[i]-C[i]
            turn=math.atan2(a[0]*b[1]-a[1]*b[0],a@b)
            if abs(turn)>1.53:continue
            cover=any(l*length<=s-2.5 and s+2.5<=r*length for l,r in covered.get(fid,()))
            if sheds and not cover:
                cover=any(roads._off_line(C[i],line)<4 and roads._off_line(A[i],line)<4
                          and roads._off_line(B[i],line)<4 for line in sheds)
            if not cover and min(s,length-s)<9:continue
            for side in (1,-1):
                if cover and side==-1:continue
                normal=N[i]*side
                q=C[i]+normal*(half+1.56)
                if not furniture._owns(box,*(C[i] if cover else q)):continue
                if not cover and not all(free(t,.56) for t in (q,q+U[i]*2.35,q-U[i]*2.35)):continue
                if cover and (abs(turn)>.51 or not all(free(C[i]+normal*r*(half+1.56),.55) for r in (-1,1))):continue
                sites.append((fid,sp,int(s/5),C[i],q,U[i]*side,normal,turn*side,cover))
    if not sites:return jobs
    C,Q,U,N=[np.stack([s[i] for s in sites]) for i in (3,4,5,6)]
    samples=[C,Q,Q-2.5*U,Q+2.5*U,Q+4*N,Q+13*N,Q+4*N+2*U,Q+4*N-2*U,
             C-2.5*U,C+2.5*U,C-(Q-C)-4*N,Q+2.2*N,Q+5.8*N]
    # Look for occasional elevated shelves well behind the uphill shoulder.
    ridge=Q+24*N
    hill_ids=[] if am or az or kg else [i for i,(fid,sp,j,c,q,u,n,turn,cover) in enumerate(sites)
              if not cover and sp.cls!='motorway' and furniture._owns(box,*ridge[i])
              and j%4==0 and roll((fid,j,int(n[0]*10),int(n[1]*10)),'hill-cross')==0]
    levels=np.asarray(ground(np.vstack(samples)),float).reshape(len(samples),-1)
    skip=bands.points(Q,1.) if bands is not None else np.zeros(len(Q),bool)
    if hill_ids:
        spots=ridge[hill_ids]
        zhill=np.asarray(ground(np.vstack([spots,spots+[1,0],spots-[1,0],spots+[0,1],spots-[0,1]]))).reshape(5,-1)
        for idx,i in enumerate(hill_ids):
            p=ridge[i]
            h=zhill[:,idx]
            if not np.isfinite(h).all() or not np.isfinite(levels[0,i]) or h[0]-levels[0,i]<6:continue
            if np.ptp(h)>1.18 or not free(p,3.5) or not pavement.clear(p,None,12.):continue
            if bands is not None and bands.points(p[None,:],2.0)[0]:continue
            jobs.append(Job('hill_cross',p,U[i],h[0],2.,seed=sites[i][2]))
            stops.append(p)
            break
    for i,(fid,sp,j,c,q,u,n,turn,cover) in enumerate(sites):
        if len(jobs)>=120:break
        z=levels[:,i]
        if skip[i] or not np.isfinite(z).all():continue
        mountain=high or sp.mountain or z[0]>(1450 if kg else 770) or abs(z[5]-z[0])>4
        if cover:
            if (mountain or kg) and abs(z[8]-z[9])<1.2:
                sign=1 if z[4]>z[10] else -1
                jobs.append(Job('gallery',c,u*sign,z[0],5.,(z[9]-z[8])*sign,sp.width/2+1.52))
            continue
        k=roll((fid,j//12),'road')
        rise=z[3]-z[2]
        if abs(rise)>1.34 or abs(z[1]-z[0])>1.12:continue
        uphill=z[4]-z[0]
        kind=None;h=0
        if uphill>1.32:
            kind='net' if uphill>2.4 and k<74 else 'wall'
            h=min(3.65,max(.85,uphill-.36))
        elif turn<-.31 and sp.cls!='motorway':kind='bend' if j%2==0 else 'barrier'
        elif uphill<-.98 or (mountain and turn<-.12) or (abs(z[9]-z[8])>.22 and k<26):
            kind='block' if k<34 else 'barrier'
        elif abs(z[9]-z[8])>.17 and uphill>-.28 and k<78:kind='drain'
        if kind:
            if az and kind in ('block','barrier'):kind='az_block'
            if am and kind=='barrier' and j%4==0:kind='am_barrier'
            jobs.append(Job(kind,q,u,z[1],5.,rise,h,k))
        # Small rest stops and stalls need a broad unobstructed shoulder.
        if sp.cls=='motorway' or abs(turn)>.19 or abs(z[4]-z[0])>.76:continue
        mark=roll((fid,j,tuple(map(float,np.round(n,1)))),'stop')
        if mark>=4 or any(np.linalg.norm(c-t)<105 for t in stops):continue
        pos=q+4*n
        view=mountain and z[5]<z[0]-2.9 and mark<3
        if view:obj='lookout'
        elif am or az or kg:continue
        elif mark==0 and mountain:obj='shrine' if k%2 else 'cross'
        elif mark==1 or (mark==2 and not mountain):obj=('honey','fruit','water')[roll((fid,j),'wares')%3]
        else:continue
        if np.ptp(z[[4,6,7,11,12]])>(.61 if view else .4):continue
        if not furniture._owns(box,*pos) or not free(pos,3.85 if view else 2.22) or (bands is not None and bands.points(pos[None,:],2.2)[0]):continue
        if kind and (kg or kind!='drain'):continue
        jobs.append(Job(obj,pos,u,max(z[4],z[6],z[7]),6.6 if view else 3.7,seed=k))
        stops.append(c)
    return jobs

def attach(bld,jobs,box,kit=art):
    if not jobs:return bld
    import buildings as b
    pieces,boxes,collision=bld or ([],[],None)
    origin=np.array(box[:2])
    close=kit.mesh(b,jobs,origin)
    far=kit.mesh(b,jobs,origin,lite=True)
    if close is None or len(close[0])>56000:return bld
    parts=list(pieces)
    if len(parts)<roads.BLD_PARTS_MAX:parts.append(close+(far,))
    else:
        # The tile has already consumed all shape slots. Merge into a compatible part.
        def combine(m,extra):
            mats=list(m[4])
            if tuple(mats)==tuple(extra[4]):return b._concat([m[:6],extra[:6]])
            idx=mats.index(kit.MAT)
            return b._concat([m[:6],(*extra[:3],np.full_like(extra[3],idx),mats,extra[5])])
        for i,m in enumerate(parts):
            if len(m)<7 or m[6] is None or kit.MAT not in m[4] or kit.MAT not in m[6][4]:continue
            if max(len(m[0])+len(close[0]),len(m[6][0])+len(far[0]))>56000:continue
            parts[i]=combine(m,close)+(combine(m[6],far),)
            break
        else:return bld
    solid=kit.mesh(b,jobs,origin,solid=True)
    guards=[]
    if solid is not None:
        collision=b._concat([collision,solid]) if collision is not None else solid
        for j in jobs:
            if kit is not art:
                if j.kind in kit.LIGHT:continue
                _,depth,height=kit.SIZE[j.kind]
                if j.kind=='gallery':depth=j.height+.7
                r=abs(j.u)*(j.width/2+.15)+abs(j.u[::-1])*(depth+.2)
                guards.append([*(j.c-r),j.z-2.,*(j.c+r),j.z+height+1.])
                continue
            if j.kind.startswith('kz_'):continue
            if j.kind.startswith('az_') and j.kind not in ('az_wall','az_block'):continue
            if j.kind in ('drain','portal','am_portal','channel'):continue
            depth=j.height+.7 if j.kind=='gallery' else 1.7 if j.kind=='lookout' else 1.
            r=abs(j.u)*j.width*.51+abs(j.u[::-1])*depth
            guards.append([*(j.c-r),j.z-2.,*(j.c+r),j.z+max(3.,j.height+1.,7.7 if j.kind=='gallery' else 0.)])
    return parts,[*boxes,*guards],collision
