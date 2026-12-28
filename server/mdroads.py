"""Moldovan highway verges. Sample complete roads, then assign each module to one tile."""
from functools import lru_cache
import numpy as np
import furniture as ft, exitsigns as ex, azinfra, euguardrails, geroads
import kzhighways as kh, kghighways as common, moldova, mdpavement, mdroadart as art
from geroadart import Job

def interior(frame,box):
    x,y,X,Y=box
    a,b=np.array([(i,j) for i in (x,(x+X)/2,X) for j in (y,(y+Y)/2,Y)]).T
    return moldova.inside(*frame.enu_to_geodetic(a,b,0.)[:2])

def sites(frame,box):
    return common.sites(frame,box,lambda:{'cells':cells()})

@lru_cache(1)
def cells():
    return {f'{i}:{j}':v for (i,j),v in mdpavement.index()[2].items()}

def dry(frame,pts,sea):
    return moldova.inside(*frame.enu_to_geodetic(*pts.T,0.)[:2]) and kh.dry(frame,pts,sea)

def surfaces(frame,box,lines,chunks,rings,props,drives,ground,bands,sea):
    if not lines or not interior(frame,box):return []
    main=common.rural(lines)
    if not main:return []
    kh.shoulders(chunks,main)
    free=azinfra.clearance(lines,rings,props,drives,bands)
    pads=[];result=[]
    for kind,p,k in sites(frame,box):
        if kind!='bay':continue
        hit=ex._nearest(p,main)
        if not hit or not hit[2].width/2+2.<hit[0]<29 or hit[2].cls=='motorway':continue
        u=kh.frontage(hit,p);n=kh.right(u)
        if abs((p-hit[6])@u)>4:continue
        c=hit[6]-n*(hit[2].width/2+3.2)
        if not ft._owns(box,*c) or any(np.linalg.norm(c-q)<42 for q in pads):continue
        pts=np.array([c+a*u+b*n for a in range(-9,10,3) for b in (-1.75,0,1.75)])
        if not all(free(q,1.12) for q in pts) or not dry(frame,pts,sea):continue
        z=np.asarray(ground(pts))
        if not np.isfinite(z).all() or np.ptp(z)>.84:continue
        pads.append(c)
        result.append(kh.gravel([c+a*u+b*n for a,b in ((-10,.66),(-7,0),(7,0),(10,.66))],4.65))
    return result

def plan(frame,box,lines,props,park,drives,obstacles,rings,walls,rails,bands,ground,sea,fuel=(),gas=True):
    import kgstreet,shelters
    jobs=[];trees=[];replace={}
    main=common.rural(lines)
    if not main or not interior(frame,box):return jobs,trees,replace
    main=[r for r in main if r[1].cls!='unclassified' or r[1].width>=5.]
    if not main:return jobs,trees,replace
    pins=list(sites(frame,box))
    objects=list(props)+[('park',*p[:2]) for p in park or ()]
    blocked=list(obstacles)+list(drives)+[dict(n=r['base'],w=1.) for r in walls if len(r.get('base',()))>=2]
    clear=azinfra.clearance(lines,rings,objects,blocked,bands)
    existing=euguardrails._rail_segments(rails)
    def space(p,r):
        return clear(p,r) and not euguardrails._near_barrier(p,existing,r+.85)
    def room(p,r):
        for j in jobs:
            d=p-j.c
            if abs(d@j.u)<r+j.width*.5 and abs(d@kh.right(j.u))<r+art.SIZE[j.kind][1]:return False
        return True
    native={s.group:s for s in shelters.SHELTERS.values()}
    stops=[]
    for i,row in enumerate(props):
        if row[0] not in native:continue
        p=np.array(row[1:3],float);stops.append(p)
        hit=ex._nearest(p,main)
        if not hit or hit[0]>16 or not ft._owns(box,*p):continue
        if any(t=='bare' and np.linalg.norm(a-p)<9 for t,a,k in pins):continue
        s=native[row[0]];u=kh.right(kgstreet.axis(row[4]))
        c=p+kh.right(u)*(s.front-s.back)*.5
        w=min(4.6,2*s.half)
        pts=kgstreet.footprint(c,u,w,1.16)
        if not dry(frame,pts,sea) or any(h[0]<h[2].width/2+.15 for h in (ex._nearest(q,lines) for q in pts)):continue
        replace[len(jobs)]=i
        jobs.append(Job('stop',c,u,row[3]-s.lift,w,seed=int(abs(c[0]))))
    for kind,p,k in sorted(pins,key=lambda r:r[2]):
        if kind=='bare' or not ft._owns(box,*p):continue
        # Back of an occasional mapped pull-off. Leave the parking apron and end flares clear.
        if kind=='bay':
            if k%7:continue
            hit=ex._nearest(p,main)
            if not hit or not hit[2].width/2+2.<hit[0]<25 or hit[2].cls=='motorway':continue
            p=hit[6]-kh.right(kh.frontage(hit,p))*(hit[2].width/2+8.25)
            kind='stall'
        if kind=='fuel' and (not gas or fuel):continue
        if kind=='stop' and (any(t=='bare' and np.linalg.norm(a-p)<12 for t,a,_ in pins)
                            or any(np.linalg.norm(p-q)<24 for q in stops)):continue
        hit=ex._nearest(p,main)
        if not hit or hit[2].cls=='motorway' or abs((p-hit[6])@hit[7])>4:continue
        if hit[0]>(66 if kind in ('fuel','cafe') else 26):continue
        u=kh.frontage(hit,p);w,d,_=art.SIZE[kind]
        if kind=='stop':
            if hit[0]<.5:continue
            p=hit[6]-kh.right(u)*max(hit[0],hit[2].width*.5+2.45)
        if not ft._owns(box,*p) or not room(p,w*.64):continue
        if any(j.kind==kind and np.linalg.norm(p-j.c)<(16 if kind=='stop' else 80) for j in jobs):continue
        pts=kgstreet.footprint(p,u,w,d)
        if not all(space(q,.68) for q in pts) or not dry(frame,pts,sea):continue
        h=np.asarray(ground(pts))
        if not np.isfinite(h).all() or np.ptp(h)>.46:continue
        jobs.append(Job(kind,p,u,float(h.mean()),w,seed=k))
        if kind=='stop':stops.append(p)

    # Culvert ends on the two verges of a real transverse driveway. Leave its deck to the base road.
    for row in drives:
        path=np.asarray(row.get('n',()))
        w=float(row.get('w',0))
        if len(path)<2 or not 1.75<=w<=5.2:continue
        for a,b in zip(path[:-1,:2],path[1:,:2]):
            hit=ex._nearest((a+b)*.5,main)
            if hit[0]>22:continue
            u=kh.frontage(hit,(a+b)*.5);n=kh.right(u)
            length=np.linalg.norm(b-a)
            if length<.2 or abs(u@(b-a))>.32*length:continue
            frac=((hit[6]-a)@n-hit[2].width/2-2.85)/((b-a)@n)
            if not 0<=frac<=1:continue
            p=a+frac*(b-a)
            if not ft._owns(box,*p) or not room(p,w*.7):continue
            span=w/abs(n@(b-a)/length)+1.8
            pts=np.array([p+u*s*(span/2-.09)+n*t for s in (-1,1) for t in (-.71,0,.71)])
            if not all(space(q,.21) for q in pts) or not dry(frame,pts,sea):continue
            h=np.asarray(ground(pts))
            if np.isfinite(h).all() and np.ptp(h)<.32:
                jobs.append(Job('culvert',p,u,float(h.mean()),span,seed=1))

    # Sample all verge modules together. Each call to drawn_ground invokes the terrain grader.
    samples=[];candidates=[]
    # Offset the endpoints independently on bends to join adjacent modules on slopes.
    for fid,sp,line,_ in main:
        if len(candidates)>150:break
        paved=sp.kind=='paved'
        for side in ([sp.dir] if sp.oneway and sp.dir else [1,-1]):
            for s,p,d in common.stations(line,box,6.,12.,19):
                pick=ft._h01(fid,side,int(s//96),'md-shoulder')
                ends,t=ft._at(line,np.array([s-3,s+3]))
                if t[0]@t[1]<.93:continue
                bend=abs(t[0,0]*t[1,1]-t[0,1]*t[1,0])
                if paved and (pick<.14 or bend>.065):
                    name='steel' if sp.cls in ('trunk','motorway') or pick<.075 else 'block'
                    offset=1.69
                elif .23<pick<.61 and sp.cls!='motorway':name='ditch';offset=2.85
                else:continue
                ends=ends[:,:2]+side*np.column_stack((t[:,1],-t[:,0]))*(sp.width/2+offset)
                c=ends.mean(0);w=np.linalg.norm(ends[1]-ends[0])
                if not ft._owns(box,*c) or not 4.2<w<8.:continue
                u=(ends[0]-ends[1])*side/w
                pts=np.linspace(ends[0],ends[1],5)
                radius=.94 if name=='ditch' else .76
                if not all(space(q,radius) for q in pts):continue
                # Do not close off the frontage of a station or a parking place.
                if any(kind in ('bay','fuel','stop','cafe','stall') and abs((a-c)@u)<16
                       and 0<(c-a)@kh.right(u)<38 for kind,a,_ in pins):continue
                if any(j.kind!=name and abs((j.c-c)@u)<w/2+j.width/2+.25 and
                       abs((j.c-c)@kh.right(u))<art.SIZE[j.kind][1]+radius for j in jobs):continue
                samples.append(pts)
                candidates.append(Job(name,c,u,0.,w,rise=side,seed=int(s)))
            if paved and sp.cls!='unclassified' and (sp.kmh or 80)>=50:
                for s,p,d in common.stations(line,box,50.,18.,18):
                    c=p+kh.right(d)*side*(sp.width/2+1.29)
                    if not ft._owns(box,*c) or not room(c,.8) or not space(c,.66):continue
                    if any(str(row[0]).startswith('eu_marker') and np.linalg.norm(c-row[1:3])<19 for row in props):continue
                    samples.append(np.array([c,p]))
                    candidates.append(Job('post',c,side*kh.right(d),0.,.16))
            if sp.cls=='motorway':continue
            for s,p,d in common.stations(line,box,12.,16.,24):
                k=ft._h01(fid,side,int(s//180),'md-orchard')
                if k>.56:continue
                seed=ft._h01(fid,side,int(s),'md-tree')
                c=p+kh.right(d)*side*(sp.width/2+5.7+seed*.7)
                if not ft._owns(box,*c) or not room(c,1.63) or not space(c,2.1):continue
                samples.append(np.array([c,c+.38*d,c-.38*d]))
                candidates.append(Job('tree',c,d,0.,.5,seed=seed))
    if samples:
        pts=np.vstack(samples)
        y,x,_=frame.enu_to_geodetic(*pts.T,0.)
        valid=np.asarray(moldova.russian.borders().codes_at(np.column_stack((y,x))))=='MD'
        if sea is not None:
            depth,level,_=sea.water(y,x,wait=False)
            valid&=~(np.isfinite(level)|(depth>0))
        heights=np.where(valid,ground(pts),np.nan)
        rows=list(zip(candidates,np.split(heights,np.cumsum(list(map(len,samples)))[:-1])))
        for j,h in sorted(rows,key=lambda pair:pair[0].kind in ('tree','post')):
            if not np.isfinite(h).all():continue
            c=j.c
            if j.kind=='tree':
                if len(trees)>=56 or np.ptp(h)>.25 or not room(c,1.65):continue
                if any(np.linalg.norm(c-q[1:3])<7 for q in trees):continue
                seed=j.seed
                trees.append([ft.G_STREET_TREE,*map(float,c),float(h[0])-.055,seed*360,1.,9.4+seed*3.2,seed])
            elif j.kind=='post':
                if abs(h[0]-h[1])<.64 and room(c,1.13):jobs.append(j._replace(z=float(h[0])))
            else:
                if np.ptp(h)>.87 or np.max(abs(h-np.linspace(h[0],h[-1],5)))>(.064 if j.kind=='ditch' else .19):continue
                if not room(c,1.18):continue
                jobs.append(j._replace(z=float((h[0]+h[-1])/2),rise=float((h[0]-h[-1])*j.rise)))
    return jobs,trees,replace

def apply(bld,frame,box,lines,props,*args,filter_trees,placed=None):
    jobs,trees,replace=plan(frame,box,lines,props,*args)
    trees=filter_trees(trees) if trees else []
    for _,x,y,z,_,_,_,seed in trees:
        if seed<.73:jobs.append(Job('paint',np.array([x,y]),np.array([1.,0.]),z,.44,seed=int(seed*100)))
    taken=set()
    for start in range(0,len(jobs),40):
        part=jobs[start:start+40]
        new=geroads.attach(bld,part,box,art)
        if new is not bld:
            if placed is not None:placed.extend(part)
            taken.update(replace[i] for i in range(start,start+len(part)) if i in replace)
        bld=new
    if taken:props[:]=[row for i,row in enumerate(props) if i not in taken]
    props.extend(trees)
    return bld
