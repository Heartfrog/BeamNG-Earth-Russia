"""Small local roadside structures, industrial fences and public square details."""
import sys,math
import numpy as np
import dniester as dn,dniesterart as art,mdboulevard
from geroadart import Job
MAT=dn.MAT
SIZE={'post':(3.1,1.67,5.3),'panel':(4.,.31,2.5)}
LIGHT={'paving','banner'}

def near(frame,box,rows):
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    centers=rows if rows.ndim==2 else rows.mean(1)
    match=(abs(centers[:,0]-y)<((box[3]-box[1])/2+65)/106000)&(abs(centers[:,1]-x)<((box[2]-box[0])/2+65)/71000)
    selected=rows[match]
    if not len(selected):return []
    p=selected.reshape(-1,2)
    return np.column_stack(frame.geodetic_to_enu(*p.T,0.)[:2]).reshape(selected.shape)

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea,perimeter=None):
    import azinfra,euguardrails,furniture,kzhighways,exitsigns
    objects=list(props)+[('park',*p[:2]) for p in park or ()]
    blocked=list(obstacles)+list(drives)+[dict(n=r['base'],w=1.) for r in walls if len(r.get('base',()))>=2]
    limits=list(rings)
    limits.extend(s.ring+np.array(box[:2]) for s,_,_ in items if s.dn_form in dn.SITES)
    clear=azinfra.clearance(roads,limits,objects,blocked,bands)
    guards=euguardrails._rail_segments(rails)
    jobs=[];taken=[]
    def safe(c,r):
        return (clear(c,r) and not euguardrails._near_barrier(c,guards,r+.46)
                and all(np.linalg.norm(c-p)>s+r for p,s in taken))
    def own(c):
        if not furniture._owns(box,*c):return False
        y,x,_=frame.enu_to_geodetic(*c,0.)
        test=dn.inside if perimeter is None else perimeter[1]
        return test(float(y),float(x))
    def heights(points):
        h=np.asarray(ground(np.asarray(points)))
        if not np.isfinite(h).all() or not kzhighways.dry(frame,points,sea):return
        return h
    if perimeter is not None:
        return panels(near(frame,box,perimeter[0]),jobs,safe,own,heights,True)
    _,posts,edges=dn.data()
    paved=[r for r in roads if r[1].kind=='paved' and r[1].cls in
           ('trunk','primary','secondary','tertiary','residential','unclassified','service') and len(r[2])>=2]
    for p in near(frame,box,posts):
        hit=exitsigns._nearest(p,paved)
        if not hit or hit[0]>16:continue
        _,_,sp,_,_,_,c,u=hit
        placed=False
        for delta in (0.,7.,-7.,14.,-14.):
            for sign in (1,-1):
                axis=u*sign
                out=np.array([-axis[1],axis[0]])
                q=c+u*delta+out*(sp.width*.5+3.35)
                if not safe(q,2.26):continue
                h=heights([q,q+axis*1.62,q-axis*1.62,q+out,q-out])
                if h is None or np.ptp(h)>.54:continue
                if own(q):jobs.append(Job('post',q,axis,float(h.max()),3.1))
                taken.append((q,4.))
                placed=True
                break
            if placed:break
    # Only tile safe parts of a plaza, never a whole block over through traffic.
    sites=np.array([dn.SITES[key][:2] for key in ('suvorov','granite','plinth','bust','memorial')])
    for c in near(frame,box,sites):
        u=np.array([.99756,.06976]);v=np.array([-u[1],u[0]])
        for j in range(-2,3):
            for i in range(-3,4):
                q=c+4*i*u+4*j*v
                if not own(q) or not safe(q,2.85):continue
                corners=[q+2*(a*u+b*v) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                h=heights([q,*corners])
                if h is None or np.ptp(h)>.13:continue
                jobs.append(Job('paving',q,u,float(h.max())+.023,4.,seed=(i+j)%2))
                if abs(i)==3 and abs(j)==2:
                    jobs.append(Job('banner',q,u,float(h.max()),1.4))
                    taken.append((q,1.3))
    return panels(near(frame,box,edges),jobs,safe,own,heights)

def panels(segments,jobs,safe,own,heights,openings=False):
    # Follow the actual edge and leave all obstructed spans out. Test the full
    # panel length, including both ends, before attaching solid wall geometry.
    seen=set()
    for p,q in segments:
        length=np.linalg.norm(q-p)
        if length<4:continue
        u=(q-p)/length
        n=math.ceil(length/4.5);w=length/n
        for i in range(n):
            if openings and n>=7 and i in (n//2,n//2-1):continue
            c=p+(i+.5)*w*u
            key=tuple(np.round(c,1))
            if key in seen or not own(c) or not safe(c,.78):continue
            samples=[c+u*t*w for t in (-.5,-.25,0.,.25,.5)]
            if not all(safe(v,.78) for v in samples):continue
            h=heights(samples)
            if h is None or np.ptp(h)>.72:continue
            jobs.append(Job('panel',c,u,float((h[-1]+h[0])*.5),w,float(h[-1]-h[0])))
            seen.add(key)
            if len(jobs)>230:return jobs
    return jobs

def draw(a,j,solid):
    if j.kind=='panel':
        w=j.width
        a.block(0,0,w,.28,-.46,2.18,14,30)
        if not solid:
            a.block(-w*.5,0,.25,.46,-.51,2.36,5)
            a.block(0,0,w,.36,2.18,2.32,14)
            a.block(0,0,w,.32,-.45,.43,5)
    elif j.kind=='post':
        a.block(0,0,2.46,2.17,-.63,2.79,1,28)
        if solid:return
        for L in a.sides(0,0,2.46,2.17):
            a.panel(-.43*L,.43*L,.05,1.,2.26,8,10)
            a.block(0,.11,L,.28,.77,.96,20)
        a.block(0,0,3.08,2.84,2.79,3.07,20)
        a.box(-1.49,1.49,1.34,1.51,2.38,3.11,23)
        a.flag(-1.04,-.82,3.,2.5)
        a.block(-1.46,1.24,.32,.38,-.38,1.18,16)
        # The arm is fixed upright, outside the carriageway.
        for k in range(10):
            a.block(-1.46,1.24,.119,.133,1.18+.35*k,1.53+.35*k,16 if k%2 else 0)
    elif not solid and j.kind=='paving':
        a.block(0,0,3.99,3.99,-.24,0,14 if j.seed else 24,28)
    elif not solid and j.kind=='banner':
        a.block(0,0,.37,.37,-.33,5.62,5)
        a.flag(0,0,4.,3.3)
        a.block(0,.16,1.02,.16,1.95,5.24,16)
        a.block(0,.17,1.04,.19,3.12,3.95,25)

def mesh(b,jobs,origin,lite=False,solid=False):
    a=art.Kit(lite)
    for j in jobs:
        a.wall(j.c-origin,j.u)
        start=len(a.faces)
        draw(a,j,solid)
        if len(a.faces)==start:continue
        p,t,col=zip(*a.faces[start:])
        points=np.array(p)
        points[:,:,2]+=j.z+((points[:,:,:2]+origin-j.c)@j.u)*(j.rise/j.width)
        a.faces[start:]=zip(points,t,col)
    if not a.faces:return
    m=b.Mesh()
    a.flush(m,b.MATERIALS,(b.MATERIALS.index(b.PANEL),(128,128,128,255)) if solid else None)
    p,u,t,mi,c=m.arrays()
    return p,u,t,mi,b.MATERIALS,c

def apply(bld,frame,box,*args):
    import geroads
    wires,_=mdboulevard.plan(frame,box,*args,east=True)
    for i in range(0,len(wires),1000):
        bld=geroads.attach(bld,wires[i:i+1000],box,mdboulevard)
    jobs=plan(frame,box,*args)
    for i in range(0,len(jobs),64):
        bld=geroads.attach(bld,jobs[i:i+64],box,sys.modules[__name__])
    return bld
