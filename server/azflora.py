"""Near-road crop meshes, irrigation channels and ornamental planting."""
import math
import numpy as np
import azland as land


COLORS='688838 85a647 47702e 32572a a1b958 c13d2c ffa12b 796046 507879 cfad66 a99761 708943 5b762f'.split()

def draw(a,j):
    kind,c,u,g,w,rise,h,k=j
    a.wall(c,u)
    X=w/2
    def box(x,X,y,Y,z,Z,col,t=7):a.box(x,X,y,Y,z,Z,t,col,True)
    def band(x,y,low,r,high,R,col,n=7,stretch=1.):
        for i in range(n):
            def edge(m,r,z):
                t=m*math.tau/n+k*.1
                return a.pt(x+r*math.cos(t)*stretch,y+r*math.sin(t),z)
            a.q([edge(i+1,r,low),edge(i,r,low),edge(i,R,high),edge(i+1,R,high)],7,col)
    def crown(x,y,z,r,col,n=7):
        band(x,y,z-r*.75,r*.39,z-.12*r,r,col,n)
        band(x,y,z-.12*r,r,z+.56*r,.73*r,col,n)
        band(x,y,z+.56*r,.73*r,z+.89*r,.035*r,col+1,n)
    if kind=='az_irrigation':
        box(-X,X,-.63,.63,-.28,.036,27,3)
        box(-X,X,-.38,.38,.036,.05,28)
        for side in (-1,1):
            y=side*.54
            box(-X,X,y-.15,y+.15,.036,.245,27,3)
            if not a.lite:
                for i in range(5):
                    x=-X+.4+i*(w-.8)/4
                    for d in (-1,1):
                        q=[a.pt(x-.06,y,.21),a.pt(x+.06,y,.21),a.pt(x+d*.16+.01,y,.54),a.pt(x+d*.16-.01,y,.54)]
                        a.q(q,7,20);a.q(q[::-1],7,20)
        return
    if kind=='az_tea_row':
        # Bevel the hedge shoulders and vary the fresh leaf colour at the top.
        section=[(-.45,-.18),(-.68,.51),(-.53,.84),(-.21,1.02),(.24,1.02),(.53,.85),(.68,.49),(.45,-.18)]
        for i,((y,z),(Y,Z)) in enumerate(zip(section,section[1:])):
            a.q([a.pt(-X,y,z),a.pt(X,y,z),a.pt(X,Y,Z),a.pt(-X,Y,Z)][::-1],7,(23,22,20,21,20,22,23)[i])
        for side in (-1,1):
            x=side*X
            for i in range(3):
                q=[a.pt(x,*section[t]) for t in (i,i+1,6-i,7-i)]
                a.q(q if side>0 else q[::-1],7,22)
        if not a.lite:
            for i in range(7):
                x=-X+.3+i*(w-.6)/6
                y=.18*math.sin(k+i)
                box(x-.17,x+.17,y-.16,y+.16,.98,1.04+.05*(i%2),24 if (i+k)%3 else 20)
        return
    if kind=='az_topiary':
        for i,x in enumerate((-.58,0,.58)):
            crown(x,0,.41,.5 if i!=1 else .64,22,6)
        return
    apple=kind=='az_apple'
    radius=(1.43 if apple else 1.25)*(.93+.022*(k%7))
    z=(2.4 if apple else 1.94)+.06*(k%6-2)
    band(0,0,-.48,.14,z,.078,3,6)
    crown(0,0,z,radius,20 if apple else 22)
    if a.lite:return
    for i in range(3):
        t=i*math.tau/3+k*.1
        crown(.65*math.cos(t),.65*math.sin(t),z+.49,.79,20 if apple else 22,5)
    for i in range(10):
        t=i*math.tau/10+k*.2
        r=radius*(.85 if i%2 else .94)
        x,y=r*math.cos(t),r*math.sin(t)
        Z=z+(.18 if i%2 else -.21)
        col=25 if apple else 26
        band(x,y,Z-.098,.045,Z,.115,col,5)
        band(x,y,Z,.115,Z+.106,.031,col,5)

def fields(frame,box,roads,features,free,ground,explicit=None):
    from geroadart import Job
    import vegetation as v
    import fast
    nearby=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in roads])
    seen=set();jobs=[];used=[]
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,x,X,X]),np.array([y,Y,y,Y]),0.)
    lower,upper=np.array([lo.min(),la.min()]),np.array([lo.max(),la.max()])
    from itertools import chain
    if explicit is None:explicit=land.Crops((*lower,*upper))
    for lu in chain([explicit],features):
        if lu is None or not len(lu) or lu.attrs.get('class') is None:continue
        for i in np.flatnonzero((np.asarray(lu.kind)==3)&(np.asarray(lu.attrs['class'])=='farmland')):
            key=v._fid_key(lu.ids[i] if getattr(lu,'ids',None) is not None else str(lu.parts(int(i))))
            if key in seen:continue
            seen.add(key)
            for part in lu.parts(int(i)):
                if not part or len(part[0])<3:continue
                ring=np.asarray(part[0],float)
                if np.any(ring[:,:2].min(0)>upper) or np.any(ring[:,:2].max(0)<lower):continue
                cy,cx=ring[:,1].mean(),ring[:,0].mean()
                region=int(land.profiles(cy,cx))
                # The native vegetation pass handles the other fruit and tea parcels.
                if lu is explicit:kind=lu.rows[i][1]
                elif any(np.all(ring[:,:2].max(0)>=p[3]) and np.all(ring[:,:2].min(0)<=p[4]) for p in explicit.rows):continue
                elif region==land.QUBA and key%100>=69:kind='az_apple'
                elif region==land.LANKARAN and key%100>=76:
                    kind='az_tea_row' if key//100%2 else 'az_citrus'
                elif region in (land.NAKHCHIVAN,land.LOWLAND) and key//1000%3!=0:kind='az_irrigation'
                else:continue
                m=1/np.cos(np.radians(cy))
                xy=np.column_stack(v._to3857(*ring[:,:2].T))
                if not np.isfinite(xy).all() or np.ptp(xy,axis=0).min()<18*m:continue
                axis=v._edge_axis(xy)
                if not np.isfinite(axis).all():continue
                ditch=kind=='az_irrigation'
                along,across=(6.,6.) if ditch else (4.,3.) if kind=='az_tea_row' else (5.7,7.)
                pts=v._lattice(xy,part[1:],axis,along*m,across*m,m*.65,m*.55)
                if pts is None or not len(pts):continue
                if ditch:
                    normal=np.array([-axis[1],axis[0]])
                    spans=xy@normal
                    distance=np.minimum(pts@normal-spans.min(),spans.max()-pts@normal)
                    pts=pts[(distance>=2*m)&(distance<8*m)]
                    if not len(pts):continue
                lon,lat=v._to4326(*pts.T)
                local=np.column_stack(frame.geodetic_to_enu(lat,lon,0.)[:2])
                keep=np.flatnonzero((local[:,0]>=x)&(local[:,0]<X)&(local[:,1]>=y)&(local[:,1]<Y))
                if not len(keep):continue
                import rusigns
                rings=[np.asarray(rr,float)[:,:2] for rr in part if len(rr)>=3]
                def within(q):
                    la,lo,_=frame.enu_to_geodetic(*q,0.)
                    point=np.array([lo,la])
                    return rusigns.in_ring(point,rings[0]) and not any(rusigns.in_ring(point,r) for r in rings[1:])
                picks=[]
                for j in keep:
                    p=local[j]
                    if (lu is not explicit and nearby.clear(p,None,52.)) or not nearby.clear(p,None,4.):continue
                    ends=np.array([p-axis*along*.49,p,p+axis*along*.49])
                    if not all(free(t,1.6 if 'row' not in kind and not ditch else 1.) and within(t) for t in ends):continue
                    if any(np.linalg.norm(p-q)<2.75 for q in used):continue
                    picks.append((p,ends,j));used.append(p)
                    if len(picks)>=60-len(jobs):break
                if not picks:continue
                heights=np.asarray(ground(np.vstack([row[1] for row in picks]))).reshape(-1,3)
                for (p,ends,j),z in zip(picks,heights):
                    if not np.isfinite(z).all() or np.ptp(z)>(.31 if ditch else .86):continue
                    if abs((z[0]+z[2])*.5-z[1])>.12:continue
                    jobs.append(Job(kind,p,axis,z[1],along,z[2]-z[0],seed=int((key+int(j))%97)))
                if len(jobs)>=60:return jobs
    return jobs

def roadside(frame,box,roads,walks,props,park,obstacles,rings,ground,bands,existing,features):
    from geroadart import Job
    import azinfra,azguides
    if not azguides.interior(frame,box):return []
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    region=int(land.profiles(y,x))
    obstacles=list(obstacles)+[dict(n=[j.c-j.u*j.width/2,j.c+j.u*j.width/2],w=2.) for j in existing
                                if j.kind not in ('az_kerb','az_rail','az_fascia')]
    free=azinfra.clearance(roads,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    if region in (land.LOWLAND,land.NAKHCHIVAN,land.QUBA,land.LANKARAN):
        return fields(frame,box,roads,features,free,ground)
    if region!=land.BAKU:return []
    import furniture,sidewalks
    jobs=[]
    for r in walks or ():
        if r.get('w',0)<1.7 or len(r.get('pts',()))<2 or r.get('median'):continue
        p,out=sidewalks.run_geometry(r['pts'],r['side'],r['w'],r.get('end_n'))
        p[:,:2]+=out*(r['w']+1.24)
        L=furniture._arclen(p)[-1]
        if L<18:continue
        pts,us=furniture._at(p,np.arange(8,L-5,12.))
        for q,u in zip(pts[:,:2],us):
            if not furniture._owns(box,*q) or not free(q,1.42):continue
            if any(a-3<=np.linalg.norm(q-p[0,:2])<=b+3 for a,b in r.get('drives',())):continue
            if any(np.linalg.norm(q-j.c)<3 for j in jobs):continue
            z=ground(np.array([q-u,q,q+u]))
            if np.isfinite(z).all() and np.ptp(z)<.2:jobs.append(Job('az_topiary',q,u,z[1],2.1,z[2]-z[0]))
            if len(jobs)>=24:return jobs
    return jobs
