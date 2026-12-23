"""Small render-only fixtures seated on the final draped sidewalk, in tile coordinates."""
import numpy as np

MATERIAL='bne_district_furniture'

def place(jobs,mesh,piece,origin,stations):
    points,tri,_,mat=mesh
    curb=piece[1]-origin
    arc=np.r_[0.,np.linalg.norm(np.diff(curb[:,:2],axis=0),axis=1).cumsum()]
    top=points[tri[(mat==1)|(mat==3)|(mat==5)|(mat>=12)]]
    if not len(top):return
    def at(s):return np.array([np.interp(s,arc,x) for x in curb.T])[:2]
    def height(q):
        a,b,c=top.transpose(1,0,2)
        v,w=b-a,c-a
        def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
        det=cross(v,w)
        with np.errstate(divide='ignore',invalid='ignore'):
            r=q-a[:,:2]
            i,j=cross(r,w)/det,cross(v,r)/det
        valid=np.flatnonzero((abs(det)>1e-7)&(i>=-1e-5)&(j>=-1e-5)&(i+j<1.00001))
        if len(valid):
            k=valid[0]
            return a[k,2]+i[k]*v[k,2]+j[k]*w[k,2]
        return np.nan
    for s,kind in stations:
        d=at(s+1)-at(s-1)
        if np.linalg.norm(d)<1.98:continue
        n=np.array([-d[1],d[0]])/np.linalg.norm(d)
        if n@piece[2][np.searchsorted(arc,s)-1]<0:n=-n
        u=np.array([n[1],-n[0]])
        centre=at(s)+n*.58
        span=.24 if kind<2 else 1.38
        z=[height(centre+u*x+n*y) for x in (-span,span) for y in (-.23,.23)]
        if not np.isfinite(z).all() or np.ptp(z)>.14:continue
        jobs.append((centre,u,n,float(np.mean(z)),kind))

def build(jobs,mat,limit):
    points=[];tri=[];uv=[]
    def box(x,y,z,w,d,h,t=0):
        i=len(points)
        for dz in (z,z+h):
            for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                points.append((*tuple(p+u*(x+a*w/2)+n*(y+b*d/2)),g+dz))
                uv.append(((t+.5+.44*a)/4,.5+.44*(1 if dz>z else -1)))
        for a,b,c,e in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            tri.extend(((i+a,i+b,i+c),(i+a,i+c,i+e)))
    for p,u,n,g,kind in jobs:
        if len(points)+256>limit:break
        if kind<2:
            box(0,0,-.09,.36,.36,.24)
            box(0,0,.15,.22,.22,.53)
            box(0,0,.68,.12,.12,3.27)
            box(0,0,.67,.25,.25,.06,3)
            box(0,0,3.73,.18,.18,.08,3)
            if kind:box(0,0,3.92,1.43,.10,.10)
            for x in (-.58,.58) if kind else (0,):
                box(x,0,3.98,.42,.42,.09)
                box(x,0,4.07,.32,.32,.52,2)
                for a in (-.16,.16):
                    for b in (-.16,.16):box(x+a,b,4.07,.035,.035,.52)
                box(x,0,4.59,.54,.54,.09)
                box(x,0,4.68,.33,.33,.12)
                box(x,0,4.8,.09,.09,.16,3)
        else:
            for x in (-.87,.29):
                box(x,0,-.09,.095,.43,.5)
                box(x,-.19,.4,.07,.07,.5)
            for y in (-.16,0,.16):box(-.29,y,.41,1.78,.145,.065,1)
            for z in (.61,.77):box(-.29,-.14,z,1.78,.06,.135,1)
            box(1.07,0,-.09,.32,.32,.21)
            box(1.07,0,.12,.42,.42,.59)
            box(1.07,0,.71,.45,.45,.055,3)
            box(1.07,0,.765,.35,.35,.012)
            for x in (.88,1.26):box(x,0,.76,.035,.08,.16)
            box(1.07,0,.92,.48,.47,.05)
            for x in (-1.10,.52):
                box(x,.12,.46,.05,.055,.18)
                box(x,0,.64,.06,.4,.055)
    if not tri:return None
    return np.asarray(points),np.asarray(tri,np.int64),np.asarray(uv),np.full(len(tri),mat,np.int64)
