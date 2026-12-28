"""Mapped trolleybus contact wires and street trees. No alteration of traffic geometry."""
from functools import lru_cache
from pathlib import Path
import json,math,sys
import numpy as np
import chisinau
from mdcityart import Kit,MAT

@lru_cache(None)
def network(filename='chisinau.json'):
    records=np.asarray(json.loads((Path(__file__).parent/'data'/filename).read_bytes()),float)
    records[:,[0,1,4,5]]*=1e-7
    records[:,[2,3,6,7]]*=.001
    return records

def spans(frame,box,east=False,balti=False):
    from geotiles import box_owns
    x0,y0,x1,y1=box
    lat,lon,_=frame.enu_to_geodetic((x0+x1)/2,(y0+y1)/2,0.)
    data=network('balti_wires.json') if balti else network('dniester_wires.json') if east else network()
    take=data[(abs(data[:,0]-lat)<((y1-y0)/2+50)/108000)&
              (abs(data[:,1]-lon)<((x1-x0)/2+50)/73000)]
    if not len(take):return
    def enu(i):
        x,y,_=frame.geodetic_to_enu(take[:,i],take[:,i+1],0.)
        return np.column_stack((x,y))
    for p,q,row in zip(enu(0),enu(4),take):
        x,y=(p+q)*.5
        if box_owns(box,x,y):
            yield p,q,row[2:4],row[6:8],row[8]

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea,east=False,balti=False):
    import furniture,azinfra,euguardrails,kzhighways
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if balti:
        import moldova
        if moldova.zone(y,x)!='Bălți':return [],[]
    elif east:
        import dniester
        if not dniester.inside(y,x):return [],[]
    elif not chisinau.inside(y,x):return [],[]
    usable=[r for r in roads if len(r[2])>1 and r[1].kind=='paved' and r[1].cls in
            ('trunk','primary','secondary','tertiary','residential','unclassified')]
    if not usable:return [],[]
    blocked=list(obstacles)+list(drives)
    blocked.extend(dict(n=r['base'],w=1.) for r in walls if len(r.get('base',()))>=2)
    limits=list(rings)
    for s,_,_ in items:
        if s.md_form in chisinau.SITES or s.dn_form:limits.append(s.ring+np.array(box[:2]))
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:
                limits.append(np.array(box[:2])+c+np.array([-w/2,w/2])[:,None]*u)
    objects=list(props)+[('park',*p[:2]) for p in park or ()]
    free=azinfra.clearance(roads,limits,objects,blocked,bands)
    guards=euguardrails._rail_segments(rails)
    jobs=[];trees=[];poles=[]
    def safe(t,r):
        return (furniture._owns(box,*t) and free(t,r) and not euguardrails._near_barrier(t,guards,r+.5)
                and kzhighways.dry(frame,[t],sea))
    # Check the streamed road as well as the mapped wire. Use the same node
    # normal on both sides of a tile seam, with a single owner for each span.
    candidates=list(spans(frame,box,east,balti))
    older=east or balti
    if candidates:
        aa=np.array([p[:2] for _,_,line,_ in usable for p in line[:-1]])
        ab=np.array([p[:2] for _,_,line,_ in usable for p in line[1:]])-aa
        weights=np.maximum(np.sum(ab*ab,1),1.e-8)
        widths=np.array([r[1].width for r in usable for _ in r[2][:-1]])
        stations=np.array([[p,(p+q)/2,q] for p,q,*_ in candidates])
        levels=np.asarray(ground(stations.reshape(-1,2))).reshape(-1,3)
        for (p,q,n,N,single),heights in zip(candidates,levels):
            if not np.isfinite(heights).all() or np.ptp(heights)>4.6:continue
            d=q-p;length=np.linalg.norm(d)
            if length<.12:continue
            u=d/length
            c=(p+q)/2
            t=np.clip(np.sum((c-aa)*ab,1)/weights,0.,1.)
            at=aa+t[:,None]*ab
            dist=np.sum((c-at)**2,1)
            dist[(ab@u)**2<.54*weights]=np.inf
            idx=int(dist.argmin())
            if dist[idx]>min(4.,widths[idx]*.45)**2:continue
            h,H=heights[0]+6.28,heights[2]+6.28
            if (h+H)/2-heights[1]<5.6:continue
            for center in ([0.] if single else [-1.56,1.56]):
                for shift in (center-.32,center+.32):
                    jobs.append((p+n*shift,h,q+N*shift,H,.028,11))
            # A cantilever over the carriageway, supported outside all live
            # lanes. The pole never needs to be placed on a traffic island.
            if length<7 or any(np.linalg.norm(c-r)<21 for r in poles):continue
            normal=np.array([-u[1],u[0]])
            for sign in (-1,1):
                post=at[idx]+normal*sign*(widths[idx]/2+1.35)
                if not safe(post,.54) or np.linalg.norm(post-c)>13:continue
                z=ground(post[None,:])[0]
                if not np.isfinite(z) or abs(z-heights[1])>1.05:continue
                top=(h+H)*.5+.33
                tip=c-normal*sign*(.62 if single else 2.2)
                jobs.extend([(post,z-.48,post,top+1.04,.156 if older else .122,14 if older else 5),(post,top,tip,top,.048,11),
                             (post,top+.97,(tip+post)*.5,top,.031,11)])
                for delta in ([0.] if single else [-1.56,1.56]):
                    point=c+(n+N)*.5*delta
                    jobs.append((point,top-.35,point,top,.04,5))
                    jobs.append((point-.39*normal,top-.33,point+.39*normal,top-.33,.04,11))
                if older:
                    jobs.extend([(post,z-.4,post,z+.76,.183,11),(post,z+.76,post,z+1.42,.18,1),
                                 (post,top+.62,post,top+.79,.21,5)])
                poles.extend([c,post])
                break
    if older:return jobs,trees
    native=[p[1:3] for p in props if p[0]==furniture.G_STREET_TREE]
    widths={}
    for walk in walks or ():
        fid=walk.get('fid')
        if not walk.get('median'):widths[fid]=max(widths.get(fid,0.),float(walk.get('w') or 0))
    for fid,sp,line,_ in usable:
        if not sp.urban or sp.link or sp.cls not in ('primary','secondary','tertiary','trunk'):continue
        path=np.asarray(line,float)
        L=furniture._arclen(path)[-1]
        # Retain station spacing along long ways without walking distant tiles.
        if L<19:continue
        mid,axes=furniture._at(path,np.arange(9.,L-8.,10.4))
        for sign in (-1,1):
            pts=mid[:,:2]+sign*np.column_stack((-axes[:,1],axes[:,0]))*(sp.width/2+max(4.45,widths.get(fid,2.5)+1.85))
            pts=pts[(pts[:,0]>=box[0])&(pts[:,0]<box[2])&(pts[:,1]>=box[1])&(pts[:,1]<box[3])]
            if not len(pts):continue
            z=np.asarray(ground(pts))
            for point,h in zip(pts,z):
                if len(trees)>=86:return jobs,trees
                if not np.isfinite(h) or not safe(point,1.34):continue
                if any(np.linalg.norm(point-t)<7.6 for t in native) or any(np.linalg.norm(point-t)<3.6 for t in poles):continue
                k=int(abs(point[0]*31+point[1]*97))%101
                trees.append([furniture.G_STREET_TREE,*map(float,point),float(h)-.05,k*3.6,1.,11.4+k*.028,k*.01])
                native.append(point)
    return jobs,trees

def mesh(b,jobs,origin,lite=False,solid=False):
    if solid or not jobs:return
    a=Kit(lite)
    for p,h,q,H,r,col in jobs:
        start=np.array([*(p-origin),h]);end=np.array([*(q-origin),H])
        u=end-start;length=np.linalg.norm(u)
        if length<.01:continue
        u/=length
        v=np.cross(u,[0,0,1] if abs(u[2])<.9 else [1,0,0])
        v/=np.linalg.norm(v)
        w=np.cross(u,v)
        corners=[(v+w)*r,(w-v)*r,(-v-w)*r,(v-w)*r]
        for i,l in enumerate(corners):
            k=corners[i-1]
            a.q([start+k,start+l,end+l,end+k],7,col)
        if r>.1:a.q([end+k for k in corners],7,col)
    if not a.faces:return
    m=b.Mesh()
    a.flush(m,b.MATERIALS)
    p,u,t,idx,c=m.arrays()
    return p,u,t,idx,b.MATERIALS,c

def apply(bld,frame,box,*args):
    import geroads
    jobs,trees=plan(frame,box,*args)
    for i in range(0,len(jobs),1000):
        bld=geroads.attach(bld,jobs[i:i+1000],box,sys.modules[__name__])
    return bld,trees
