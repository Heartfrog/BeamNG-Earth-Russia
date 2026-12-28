"""Mapped roadside crosses and cemetery plots. Positions in the streaming ENU frame."""
import math,sys
from functools import lru_cache
import numpy as np
from geroadart import Job
import mdculture,moldova
from mdcentral import Kit

MAT=moldova.MAT
SIZE={'wayside':(1.8,1.,3.95),'graves':(3.7,2.12,1.86),'stones':(3.7,2.12,1.5)}
LIGHT=set()

@lru_cache(1)
def index():
    _,yards,points=mdculture.data()
    cells={}
    for key,christian,ring in yards:
        p=np.array(ring)
        lo,hi=p.min(0),p.max(0)
        for i in range(int(lo[0]*50),int(hi[0]*50)+1):
            for j in range(int(lo[1]*50),int(hi[1]*50)+1):
                cells.setdefault((i,j),{})[key]=(christian,p)
    return cells,np.asarray(points)

def candidates(frame,box,ring):
    from polygon import Path
    x0,y0,x1,y1=box
    p=np.column_stack(frame.geodetic_to_enu(*ring.T,0.)[:2])
    if np.any(p.max(0)<[x0,y0]) or np.any(p.min(0)>[x1,y1]):return
    edges=np.diff(p,axis=0)
    L=np.linalg.norm(edges,axis=1)
    if L.max()<.1:return
    u=edges[L.argmax()]/L.max();v=np.array([-u[1],u[0]])
    axes=np.array([u,v])
    center=(p.min(0)+p.max(0))/2
    extent=(np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])-center)@axes.T
    a,b=np.maximum(extent.min(0),((p-center)@axes.T).min(0))
    c,d=np.minimum(extent.max(0),((p-center)@axes.T).max(0))
    # Paired rows with a broad central aisle and regular gaps for walking.
    I,J=np.meshgrid(np.arange(math.floor(a/4.55),math.ceil(c/4.55)+1),
                    np.arange(math.floor(b/3.25),math.ceil(d/3.25)+1))
    ij=np.column_stack((I.ravel(),J.ravel()))
    q=center+(ij*[4.55,3.25])@axes
    ok=(q[:,0]>=x0)&(q[:,1]>=y0)&(q[:,0]<x1)&(q[:,1]<y1)&(ij[:,0]%7!=0)&(ij[:,1]%8!=0)
    path=Path(p)
    for dx in (-2.,0.,2.):
        for dy in (-1.25,1.25):ok&=path.contains_points(q+u*dx+v*dy)
    ids=np.flatnonzero(ok)
    if not len(ids):return
    y,x,_=frame.enu_to_geodetic(*q[ids].T,0.)
    countries=moldova.russian.borders().codes_at(np.column_stack((y,x)))
    for n in np.argsort((ij[ids,0]*73856093+ij[ids,1]*19349663)%99991):
        k=ids[n]
        if countries[n]=='MD':yield q[k],u,int(ij[k,0]*43+ij[k,1]*11)

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea):
    import azinfra,euguardrails,kzhighways,exitsigns
    entries,pts=index()
    sites={k:r for cell in mdculture.nearby(frame,box) for k,r in entries.get(cell,{}).items()}
    x0,y0,x1,y1=box
    lat,lon,_=frame.enu_to_geodetic((x0+x1)/2,(y0+y1)/2,0.)
    points=pts[(abs(pts[:,1]-lat)<(y1-y0+100)/104000)&(abs(pts[:,2]-lon)<(x1-x0+100)/68000)]
    if not len(points) and not sites:return []
    objects=list(props)+[('park',*p[:2]) for p in park or ()]
    blocked=list(obstacles)+list(drives)+[dict(n=r['base'],w=1.) for r in walls if len(r.get('base',()))>=2]
    limits=list(rings)+[s.ring+np.array(box[:2]) for s,_,_ in items if s.md_culture or s.md_form or s.dn_form]
    clear=azinfra.clearance(roads,limits,objects,blocked,bands)
    guards=euguardrails._rail_segments(rails)
    jobs=[];taken={}
    def add(kind,q,u,seed):
        r=1.18 if kind=='wayside' else 2.22
        if not clear(q,r) or euguardrails._near_barrier(q,guards,r+.4):return
        i,j=np.floor(q/4).astype(int)
        if any(np.linalg.norm(q-p)<3.04 for a in range(i-1,i+2) for b in range(j-1,j+2)
               for p in taken.get((a,b),())):return
        v=np.array([-u[1],u[0]])
        samples=np.array([q]+[q+u*a*r*.79+v*b*r*.45 for a,b in ((1,1),(1,-1),(-1,-1),(-1,1))])
        h=np.asarray(ground(samples))
        if not np.isfinite(h).all() or np.ptp(h)>.42 or not kzhighways.dry(frame,samples,sea):return
        jobs.append(Job(kind,q,u,float(h[0]),SIZE[kind][0],seed=seed))
        taken.setdefault((i,j),[]).append(q)
    driveable=[row for row in roads if row[1].cls not in ('motorway','motorway_link','footway','cycleway','path','steps')]
    for key,y,x in points:
        q=np.array(frame.geodetic_to_enu(y,x,0.)[:2])
        if not (x0<=q[0]<x1 and y0<=q[1]<y1) or not moldova.zone(float(y),float(x)):continue
        hit=exitsigns._nearest(q,driveable)
        if not hit or hit[0]>24 or hit[0]<hit[2].width*.5+1.25:continue
        u=hit[-1]
        if np.dot(hit[-2]-q,[u[1],-u[0]])<0:u=-u
        add('wayside',q,u,int(key))
    for key,(orth,ring) in sites.items():
        for q,u,k in candidates(frame,box,ring):
            if len(jobs)>=96:return jobs
            add('graves' if orth else 'stones',q,u,k+key)
    return jobs

def draw(a,j,solid):
    k=j.seed
    if j.kind=='wayside':
        col=(5,3,13,10)[k%4]
        a.block(0,0,1.26,.91,-.29,.29,14,28)
        a.block(0,0,.82,.71,.29,.83,9,28)
        a.block(0,0,.95,.79,.83,.96,1)
        a.block(0,0,.18,.16,.96,3.58,col)
        if solid:return
        for z,L in [(2.7,1.69),(3.24,.89)]:
            a.block(0,0,L,.15,z,z+.14,col)
            a.panel(-L*.47,L*.47,.085,z+.048,z+.088,7,6)
        a.block(0,.097,.073,.011,1.11,3.48,6)
        if k%3:
            for s in (-1,1):
                a.rod((.022*s,0,3.91),(s*1.04,0,3.29),.094,16)
                a.block(.81*s,0,.087,.096,.05,3.42,13)
            a.block(0,0,1.76,.13,3.32,3.41,13)
        if not a.lite:
            a.block(0,.142,.46,.077,1.44,2.04,2)
            a.panel(-.182,.182,.185,1.49,1.99,7,13)
            a.block(0,.19,.04,.02,1.55,1.92,6)
            a.block(0,.19,.22,.022,1.78,1.82,6)
        return
    if solid:
        a.block(0,0,3.56,1.84,-.24,.22,14)
        a.block(0,-.73,3.44,.26,.22,1.03,5)
        return
    a.block(0,0,3.61,1.94,-.31,.11,14,28)
    for i,x in enumerate((-1.14,0.,1.14)):
        stone=(11,5,1,14)[(i+k)%4]
        h=.96+((i*7+k)%6)*.076
        a.block(x,0,.94,1.69,.11,.235,stone)
        a.block(x,.14,.74,1.1,.235,.25,13)
        if j.kind=='graves' and (k+i)%3:
            a.block(x,-.69,.15,.15,.23,h+.22,stone)
            a.block(x,-.69,.7,.14,h-.19,h-.06,stone)
            if not a.lite:a.block(x,-.69,.4,.12,h+.04,h+.12,stone)
        else:
            a.block(x,-.67,.67,.18,.23,h,stone)
            if not a.lite:
                for z in (h-.28,h-.37):a.panel(x-.19,x+.19,-.566,z,z+.028,7,2)
        if not a.lite and (k+i)%2:
            for d in (-.12,.03,.16):a.block(x+d,.01,.115,.22,.25,.39+d*.3,7 if d>0 else 6)
    if k%3 and not a.lite:
        col=(3,5,10,11)[k%4]
        for s in (-1,1):
            for x in (-1.79,1.79):a.block(x,s*.94,.052,.052,.1,.69,col)
            a.block(0,s*.94,3.6,.043,.55,.62,col)
            a.block(1.79*s,0,.043,1.88,.55,.62,col)

def mesh(b,jobs,origin,lite=False,solid=False):
    a=Kit(lite)
    for j in jobs:
        a.wall(j.c-origin,j.u)
        start=len(a.faces)
        draw(a,j,solid)
        for i in range(start,len(a.faces)):
            p,t,c=a.faces[i]
            a.faces[i]=(np.asarray(p)+[0,0,j.z],t,c)
    if not a.faces:return
    m=b.Mesh()
    a.flush(m,b.MATERIALS,(b.MATERIALS.index(b.PANEL),(128,128,128,255)) if solid else None)
    p,u,t,mi,c=m.arrays()
    return p,u,t,mi,b.MATERIALS,c

def apply(bld,frame,box,*args):
    import geroads
    jobs=plan(frame,box,*args)
    for i in range(0,len(jobs),48):bld=geroads.attach(bld,jobs[i:i+48],box,sys.modules[__name__])
    return bld
