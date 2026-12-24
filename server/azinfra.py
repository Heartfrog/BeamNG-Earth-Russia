"""Azerbaijani street details. Use real walks, divided roads, decks and mapped crossings."""
import gzip,json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
import azguides,geroads,furniture,fast,sidewalks,roadmesh,euguardrails,exitsigns
from geroadart import Job
from rudetail import roll

@lru_cache(1)
def records():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/az_infra.bin').read_bytes()))['cells']

def nearby(frame,box):
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    for i in range(int((lat-(Y-y+100)/110000)*100),int((lat+(Y-y+100)/110000)*100)+1):
        for j in range(int((lon-(X-x+100)/80000)*100),int((lon+(X-x+100)/80000)*100)+1):
            for kind,a,b,c,d in records().get(f'{i}:{j}',()):
                p=np.array(frame.geodetic_to_enu(a,b,0.)[:2])
                if not furniture._owns(box,*p):continue
                q=np.array(frame.geodetic_to_enu(c,d,0.)[:2])
                yield kind,p,q

def clearance(lines,rings,props,obstacles,bands):
    roads=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in lines])
    blocked=fast.Others([(i,float(row.get('w') or 4)/2,row['n']) for i,row in enumerate(obstacles) if len(row.get('n',()))>1])
    bounds=np.array([(np.min(r,0)[:2],np.max(r,0)[:2]) for r in rings if len(r)]).reshape(-1,2,2)
    pts=np.array([r[1:3] for r in props if len(r)>2 and isinstance(r[1],(int,float,np.number))],float).reshape(-1,2)
    def free(p,r,ignore=None,check=True):
        return ((not check or roads.clear(p,ignore,r)) and blocked.clear(p,None,r+.25)
                and not np.any(((p>bounds[:,0]-r-.2)&(p<bounds[:,1]+r+.2)).all(1))
                and not np.any(np.sum((pts-p)**2,1)<(r+.48)**2)
                and (bands is None or not bands.points(p[None,:],r)[0]))
    return free

def approaches(frame,box,roads,drives,rings,props,ground,bands):
    if not azguides.interior(frame,box):return []
    local=[r for r in roads if not r[1].urban and not r[1].link and r[1].cls in
           ('secondary','tertiary','unclassified','residential','service')]
    if not local:return []
    free=clearance(roads,rings,props,drives,bands)
    result=[]
    for kind,p,q in nearby(frame,box):
        if kind!='farm':continue
        hit=exitsigns._nearest(p,local)
        if not hit or hit[0]>3:continue
        _,fid,sp,_,_,_,at,d=hit
        u=q-at;length=np.linalg.norm(u)
        if length<11 or abs((u/length)@d)>.56:continue
        path=np.linspace(at+u/length*(sp.width/2-.35),q,9)
        if not all(free(t,1.8,fid) for t in path):continue
        if any(np.linalg.norm(path[0]-r['n'][0][:2])<24 for r in result):continue
        z=np.asarray(ground(path))
        if not np.isfinite(z).all() or np.max(abs(np.diff(z)))>.32:continue
        result.append(dict(m='bne_dirt_gravel',w=3.15,tl=6.5,p=21,n=[[float(x),float(y),0.] for x,y in path]))
    return result

def spans(frame,box,lines,chunks,free,ground):
    main=[r for r in lines if r[1].cls in ('motorway','trunk','primary','secondary','tertiary') and not r[1].link]
    if not main:return
    decks=fast.Others([(i,float(c['w'])/2,c['n']) for i,c in enumerate(chunks) if c.get('deck') and not c.get('tunnel') and len(c.get('n',()))>1])
    seen=[]
    for kind,p,q in nearby(frame,box):
        if kind=='farm':continue
        length=np.linalg.norm(q-p)
        if length<1:continue
        u=(q-p)/length
        if kind=='entry':
            hit=exitsigns._nearest(p,main)
            if not hit or hit[0]>hit[2].width/2+18:continue
            # The open end faces away from the buried corridor.
            mid=p-u*1.6
            sites=np.stack([mid-u*1.8,mid,mid+u*1.8])
            if not all(free(t,1.97) and decks.clear(t,None,2.) for t in sites):continue
            z=np.asarray(ground(sites))
            if np.isfinite(z).all() and np.ptp(z)<.46 and all(np.linalg.norm(mid-t)>6 for t in seen):
                yield Job('az_entry',mid,u,float(np.mean(z)),4.4)
                seen.append(mid)
        elif 12<length<62:
            mid=(p+q)/2
            path=np.linspace(p,q,15)
            if not all(free(t,2.,check=False) and decks.clear(t,None,2.2) for t in path):continue
            if not all(free(t,2.65) for t in (p,q)):continue
            if not any((hit:=exitsigns._nearest(t,main)) and hit[0]<hit[2].width/2 and abs(hit[7]@u)<.55 for t in path[3:-3]):continue
            z=np.asarray(ground(path))
            if not np.isfinite(z).all() or np.ptp(z)>2.2 or any(np.linalg.norm(mid-t)<20 for t in seen):continue
            yield Job('az_span',mid,u,float(z.max()),length)
            seen.append(mid)

def flyovers(chunks,box,ground):
    decks=[c for c in chunks if c.get('deck') and not c.get('ctx') and not c.get('tunnel')
           and c.get('fixed') and c.get('jn') is None and 7.5<=c.get('w',0)<=40]
    if not decks:return
    for rib in roadmesh.ribbons(decks):
        if rib is None or rib[5] is None:continue
        left,right,_,_,_,z=rib
        for side,edge in [(1,right),(-1,left)]:
            heights=ground((edge[1:]+edge[:-1])*.5)
            for i,(a,b) in enumerate(zip(edge,edge[1:])):
                c=(a+b)/2
                if not furniture._owns(box,*c):continue
                w=np.linalg.norm(b-a)
                if w<.4 or w>32:continue
                level=(z[i]+z[i+1])/2
                terrain=float(heights[i])
                if not np.isfinite(terrain) or level-terrain<6:continue
                yield Job('az_fascia',c,(b-a)*side/w,level,w,side*(z[i+1]-z[i]))

def streets(box,walks,lines,ground,free,rails,major):
    ids={fid:sp for fid,sp,_,_ in lines if sp.urban and not sp.link and sp.kind=='paved'}
    for row in walks:
        fid=row.get('fid')
        if fid not in ids or row.get('median') or row.get('w',0)<1.25 or len(row.get('pts',()))<2:continue
        h=row.get('height',row.get('h',.15))
        if not .09<=h<=.24:continue
        side=row['side']
        curb,_=sidewalks.run_geometry(row['pts'],side,row['w'],row.get('end_n'))
        arc=furniture._arclen(curb)
        length=arc[-1]
        if length<8:continue
        count=int((length-4)/4)
        s=np.linspace(2,length-2,count+1)
        pts=furniture._at(curb,s)[0][:,:2]
        elevations=np.asarray(ground(pts))
        seed=roll((fid,side),'az-avenue')
        cuts=list(row.get('ramps') or [])+list(row.get('drives') or [])
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            c=(p+q)/2;w=np.linalg.norm(q-p)
            if not furniture._owns(box,*c) or w<3 or w<s[i+1]-s[i]-.035:continue
            if any(a<s[i+1]+1 and b>s[i]-1 for a,b in cuts):continue
            z,Z=elevations[i:i+2]
            if not np.isfinite([z,Z]).all() or abs(Z-z)>.56:continue
            u=(q-p)*side/w
            outside=np.array([-u[1],u[0]])
            if not all(free(t+.26*outside,.23,fid) for t in (p,c,q)):continue
            k='az_kerb'
            if row['w']>=1.85 and not euguardrails._near_barrier(c,rails,2.6):
                if (seed+i)%9==0 and free(c+.42*outside,1.65,fid):k='az_lamp'
                elif seed<(58 if major else 32) and min(s[i],length-s[i+1])>=5:k='az_rail'
            yield Job(k,c,u,(z+Z)/2,w,side*(Z-z),h,seed)

def medians(box,lines,ground,free,rails,wide=False):
    ways=[r for r in lines if r[1].urban and r[1].oneway and r[1].dir and not r[1].link
          and r[1].cls in ('primary','trunk','secondary','tertiary') and len(r[2])>1]
    if len(ways)<2:return
    x,y,X,Y=box
    sites_to_check=[]
    for fid,sp,line,_ in ways:
        others=[r for r in ways if str(r[0])>str(fid)]
        if not others:continue
        arc=furniture._arclen(line)
        for i,(a,b) in enumerate(zip(line,line[1:])):
            if np.any(np.maximum(a[:2],b[:2])<[x-20,y-20]) or np.any(np.minimum(a[:2],b[:2])>[X+20,Y+20]):continue
            length=arc[i+1]-arc[i]
            if length<.01:continue
            d=(b[:2]-a[:2])*sp.dir/length
            n=np.array([-d[1],d[0]])
            start=max(10,math.ceil(arc[i]/5)*5)
            for s in np.arange(start,min(arc[i+1],arc[-1]-9),5.):
                p=a[:2]+d*sp.dir*(s-arc[i])
                if not (x-18<p[0]<X+18 and y-18<p[1]<Y+18):continue
                hit=exitsigns._nearest(p+n*(sp.width/2+5),others)
                if not hit or hit[7]@d*hit[2].dir>-.985:continue
                gap=(hit[6]-p)@n-(sp.width+hit[2].width)/2
                if not 3.8<gap<(21 if wide else 14):continue
                c=p+n*(sp.width+gap)/2
                if not furniture._owns(box,*c):continue
                h=min(6. if wide else 3.25,gap/2-.64)
                sites=np.array([c-2.47*d,c,c+2.47*d])
                if not all(free(t,h+.24) and not euguardrails._near_barrier(t,rails,h+.3) for t in sites):continue
                sites_to_check.append((c,d,h,int(s/5),np.vstack((sites,c+h*n,c-h*n))))
    if not sites_to_check:return
    heights=ground(np.vstack([s[-1] for s in sites_to_check])).reshape(-1,5)
    for (c,d,h,k,_),z in zip(sites_to_check,heights):
        if not np.isfinite(z).all() or np.ptp(z)>.29:continue
        yield Job('az_median',c,d,z[1],4.98,z[2]-z[0],h,k)

def plan(frame,box,lines,cells,chunks,walks,props,barriers,obstacles,rings,walls,ground,bands=None):
    if not azguides.interior(frame,box):return []
    lat,lon,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    major=azguides.azerbaijan.zone(lat,lon) in ('Baku','Sumqayit','Ganja','Absheron','Nakhchivan')
    jobs=geroads.plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands,az=True)
    free=clearance(lines,rings,props,obstacles,bands)
    rails=euguardrails._rail_segments(barriers)
    crossings=list(spans(frame,box,lines,chunks,free,ground))
    jobs.extend(crossings)
    if crossings:
        reserved=list(obstacles)
        for j in crossings:
            reserved.append(dict(n=[j.c-j.u*j.width/2,j.c+j.u*j.width/2],w=3.6))
        free=clearance(lines,rings,props,reserved,bands)
    jobs.extend(flyovers(chunks,box,ground))
    jobs.extend(medians(box,lines,ground,free,rails))
    if walks:jobs.extend(streets(box,walks,lines,ground,free,rails,major))
    # Dress the uphill side of urban roads where no native retaining wall exists.
    if major:
        candidates=[]
        rock=fast.Others([(i,.4,w['base']) for i,w in enumerate(walls) if len(w.get('base',()))>=2])
        for j in list(jobs):
            if j.kind not in ('az_rail','az_kerb'):continue
            n=np.array([-j.u[1],j.u[0]])
            p=j.c+4.25*n
            if not furniture._owns(box,*p) or not all(free(q,.8) and rock.clear(q,None,1.3) for q in (p,p+j.u*2,p-j.u*2)):continue
            candidates.append((j,p,p+n*3))
        if not candidates:return jobs
        heights=ground(np.vstack([r[1:] for r in candidates])).reshape(-1,2)
        for (j,p,_),z in zip(candidates,heights):
            if np.isfinite(z).all() and abs(z[0]-j.z)<.85 and z[1]-z[0]>1.1:
                jobs.append(Job('az_wall',p,j.u,z[0],j.width,j.rise,min(3.5,z[1]-z[0])))
    return jobs

def attach(bld,jobs,box):
    # Split dense streets before the engine's vertex limit.
    for i in range(0,min(len(jobs),360),55):
        bld=geroads.attach(bld,jobs[i:i+55],box)
    return bld
