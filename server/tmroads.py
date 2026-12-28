"""Aşgabat–Türkmenabat. Use actual road geometry for orientation and lane clearance."""
from functools import lru_cache
from pathlib import Path
import json,gzip,math
import numpy as np
import turkmenistan as tm
import tmawtart as art

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tmawtoban.bin').read_bytes()))

@lru_cache(1)
def axes():
    groups={}
    for ll in data()['main']:
        p=np.asarray(ll)[:,::-1]
        for a,b in zip(p,p[1:]):
            for x in range(int(min(a[0],b[0])*50)-1,int(max(a[0],b[0])*50)+2):
                for y in range(int(min(a[1],b[1])*50)-1,int(max(a[1],b[1])*50)+2):
                    groups.setdefault((x,y),[]).append([a,b])
    return {k:np.array(v) for k,v in groups.items()}

def aligned(ll):
    # ll is lon,lat. Verify position and direction, not just a rectangular corridor.
    i=np.argmax(np.linalg.norm(np.diff(ll,axis=0),axis=1))
    a,b=ll[i:i+2];p=(a+b)*.5
    s=axes().get(tuple((p*50).astype(int)))
    if s is None:return False
    scale=[87600.,111100.]
    u=(b-a)*scale
    d=(s[:,1]-s[:,0])*scale
    q=(p-s[:,0])*scale
    n=np.maximum(.001,np.sum(d*d,axis=1))
    t=np.clip(np.sum(q*d,axis=1)/n,0,1)
    return bool(np.any((np.sum((q-t[:,None]*d)**2,axis=1)<28**2)&((d@u)**2>.89*n*(u@u))))

def candidates():
    # A canopy bridges each pair of opposing payment points. Neither support sits in the median.
    taken=set()
    for k,y,x,i,t in data()['sites']:
        if i in taken:continue
        if k=='toll':
            for name,Y,X,j,T in data()['sites']:
                if name!=k or j==i or j in taken:continue
                if math.hypot((y-Y)*111100,(x-X)*87600)<46:
                    taken.add(j)
                    y,x=(y+Y)/2,(x+X)/2
                    break
        yield k,y,x,i,t

def plan(frame,box,lines,props,park,obstacles,rings,bands,ground,sea,fuel):
    import azinfra,furniture,exitsigns as ex,kzhighways as kh
    from geroadart import Job
    if not lines:return []
    x,y,X,Y=box
    roads=[r for r in lines if r[1].kind=='paved' and not getattr(r[1],'tunnel',False) and not getattr(r[1],'bridge',False)]
    if not roads:return []
    free=azinfra.clearance(lines,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    result=[]
    def place(k,c,u,i,width=0.):
        if not furniture._owns(box,*c):return False
        w,d,h=art.SIZE[k];w=width or w
        n=kh.right(u)
        pts=np.array([c+w*f*u+d*t*n for f in np.linspace(-.5,.5,7) for t in (-.5,0,.5)])
        if not tm.inside(*frame.enu_to_geodetic(*pts.T,0.)[:2]) or not kh.dry(frame,pts,sea):return False
        if k=='toll':
            if not all(free(q,1.74) for q in (c+w*.5*u,c-w*.5*u)):return False
            if any(np.linalg.norm(c-j.c)<65 for j in result):return False
        elif not free(c,.5*math.hypot(w,d)+.5) or any(np.linalg.norm(c-j.c)<(j.width+w)*.54 for j in result):return False
        hts=np.asarray(ground(pts))
        if not np.isfinite(hts).all() or np.ptp(hts)>(2.4 if k=='toll' else 1.12):return False
        result.append(Job(k,c,u,float(hts.max()),w,seed=i))
        return True
    for kind,lat,lon,i,t in candidates():
        p=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        if not (x-150<p[0]<X+150 and y-150<p[1]<Y+150):continue
        axis=np.array([math.cos(t),math.sin(t)])
        nearby=[r for r in roads if r[1].cls not in ('service','residential','track')]
        hit=ex._nearest(p,nearby)
        if not hit or hit[0]>470:continue
        dist,fid,sp,line,_,_,base,u=hit
        n=kh.right(u)
        if kind=='toll':
            if dist>27 or abs(axis@u)<.76:continue
            # Fit the outer edges of the two mapped approaches, including real width changes.
            ends=[]
            for road in nearby:
                h=ex._nearest(p,[road])
                if not h or h[0]>24 or abs(h[7]@u)<.83:continue
                off=(h[6]-p)@n
                ends.extend([off-h[2].width*.5,off+h[2].width*.5])
            if not ends:continue
            w=max(18,2*max(map(abs,ends))+6)
            if w<=56:place('toll',p,n,i,w)
        elif kind=='garden':
            for side in (-1,1):
                for s in (-55,0,55):
                    place('garden',base+side*n*(sp.width/2+17)+u*s,u,i+s)
        elif dist<320:
            if kind=='fuel' and any(np.linalg.norm(p-r['pos'][:2])<70 for st in fuel or () for r in st.get('props',()) if 'pos' in r):continue
            if (p-base)@n<0:n=-n;u=-u
            k='station' if kind=='fuel' else 'rest'
            # Preserve a site's centre, including tile ownership, when looking for space.
            if not furniture._owns(box,*p):continue
            for delta in (0,17,-17,32,-32):
                if place(k,p+u*delta,-u,i):break
    return result

def apply(bld,frame,box,*args,placed=None):
    import geroads
    jobs=plan(frame,box,*args)
    for i in range(0,len(jobs),12):
        part=jobs[i:i+12]
        new=geroads.attach(bld,part,box,art)
        if new is not bld and placed is not None:placed.extend(part)
        bld=new
    return bld
