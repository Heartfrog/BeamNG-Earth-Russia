"""Kyrgyz highway scenery, using the final road widths and the draped terrain."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import azinfra,euguardrails,exitsigns as ex,furniture as ft,geroads,islands
import kghighart as art,kyrgyzstan as kg,kzhighways as kh,roads
from geroadart import Job
from rudetail import roll

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/kg_highways.bin').read_bytes()))

def interior(frame,box):
    x,y,X,Y=box
    grid=np.array([(a,b) for a in (x,(x+X)/2,X) for b in (y,(y+Y)/2,Y)])
    lat,lon,_=frame.enu_to_geodetic(*grid.T,0.)
    return 39.1<lat[4]<43.3 and 69.1<lon[4]<80.4 and kg.inside(lat,lon)

def galleries(frame,box,source=data):
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    result=[]
    for row in source()['galleries']:
        if abs(row[0][0]-lat)>.035 or abs(row[0][1]-lon)>.045:continue
        p=np.column_stack(frame.geodetic_to_enu(*np.asarray(row).T,0.)[:2])
        if len(p)>1:result.append(p)
    return result

def sites(frame,box,source=data):
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    for i in range(int((min(lat)-.002)*100),int((max(lat)+.002)*100)+1):
        for j in range(int((min(lon)-.003)*100),int((max(lon)+.003)*100)+1):
            for k,a,b,seed in source()['cells'].get(f'{i}:{j}',()):
                p=np.array(frame.geodetic_to_enu(a,b,0.)[:2])
                if x-150<p[0]<X+150 and y-150<p[1]<Y+150:yield k,p,seed

def rural(lines):
    rings=islands.ring_fids(lines)
    return [r for r in kh.rural(lines,kh.MAIN+('tertiary','unclassified'))
            if r[0] not in rings and 4.3<=r[1].width<=23 and r[1].kind in ('paved','gravel','dirt')]

def stations(line,box,step,start,margin):
    """Use the original way's station numbers even across a tile seam."""
    arc=ft._arclen(line)
    x,y,X,Y=box
    indices=set()
    for i,(a,b) in enumerate(zip(line[:-1,:2],line[1:,:2])):
        lo,hi=0.,1.
        for v,d,L,H in zip(a,b-a,(x-margin,y-margin),(X+margin,Y+margin)):
            if abs(d)<1e-7:
                if v<L or v>H:hi=-1
            else:
                l,h=sorted(((L-v)/d,(H-v)/d))
                lo=max(lo,l);hi=min(hi,h)
        if lo>hi:continue
        l,h=(arc[i]+(arc[i+1]-arc[i])*q for q in (lo,hi))
        indices.update(range(max(0,math.ceil((l-start)/step)),math.floor((h-start)/step)+1))
    s=np.array([start+k*step for k in sorted(indices) if start+k*step<arc[-1]-start])
    if len(s):
        p,u=ft._at(line,s)
        for at,c,d in zip(s,p,u):
            if np.linalg.norm(d)>.99:yield at,c[:2],d

def land(frame,samples,sea):
    a,b,_=frame.enu_to_geodetic(*samples.T,0.)
    return kg.inside(a,b) and kh.dry(frame,samples,sea)

def surfaces(frame,box,lines,chunks,rings,props,drives,ground,bands,sea=None,profile=None):
    import sys
    region=profile or sys.modules[__name__]
    if not lines or not region.interior(frame,box):return []
    main=rural(lines)
    if not main:return []
    kh.shoulders(chunks,main)
    free=azinfra.clearance(lines,rings,props,drives,bands)
    pads=[]
    def pad(fid,sp,p,u):
        if not ft._owns(box,*p) or any(np.linalg.norm(p-c)<48 for c in pads):return
        n=kh.right(u)
        pts=np.array([p+a*u+b*n for a in (-9,-6,-3,0,3,6,9) for b in (-2.,0.,2.)])
        if not all(free(q,1.55,fid) for q in pts):return
        if not all(free(q,.24) for q in pts) or not region.land(frame,pts,sea):return
        z=np.asarray(ground(pts))
        if np.isfinite(z).all() and np.ptp(z)<.92 and np.min(z)>800:pads.append(p)
        else:return
        # Short flares ease into the existing gravel edge without a new AI lane.
        axis=np.array([p+a*u+b*n for a,b in ((-10,-.8),(-7,0),(0,0),(7,0),(10,-.8))])
        return kh.gravel(axis,4.6)
    result=[]
    for kind,point,seed in region.sites(frame,box):
        if kind not in ('bay','lookout','cafe','fuel'):continue
        hit=ex._nearest(point,main)
        if not hit or hit[0]>48 or hit[2].cls=='motorway':continue
        dist,fid,sp,_,_,_,at,u=hit
        if (point-at)@kh.right(u)<0:u=-u
        c=at+kh.right(u)*(sp.width/2+3.3)
        part=pad(fid,sp,c,u)
        if part:result.append(part)
    for fid,sp,line,_ in main:
        if sp.cls in ('motorway','unclassified'):continue
        for s,p,u in stations(line,box,410,30,24):
            pick=roll((fid,int(s)),'kg-bay')
            if pick>=14:continue
            if pick%2:u=-u
            c=p+kh.right(u)*(sp.width/2+3.3)
            part=pad(fid,sp,c,u)
            if part:result.append(part)
    return result

def plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands=None,sea=None,fuel=(),profile=None):
    import sys
    region=profile or sys.modules[__name__]
    if not region.interior(frame,box):return []
    jobs=geroads.plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands,kg=True,profile=profile)
    sheds=region.galleries(frame,box)
    for i,j in enumerate(jobs):
        if j.kind=='portal' and any(roads._off_line(j.c,line)<25 for line in sheds):
            jobs[i]=j._replace(kind='shed_portal')
    main=rural(lines)
    if not main:return jobs
    free=azinfra.clearance(lines,rings,props,obstacles,bands)
    rails=euguardrails._rail_segments(barriers)
    def open_at(p,r):
        return free(p,r) and not euguardrails._near_barrier(p,rails,r+.35)
    def room(p,r):
        for j in jobs:
            delta=p-j.c
            if j.kind=='gallery':
                if abs(delta@j.u)<r+j.width/2 and abs(delta@kh.right(j.u))<j.height+r+.7:return False
            elif j.kind in ('wall','net','barrier','block','drain','bend'):
                if abs(delta@j.u)<r+j.width/2 and abs(delta@kh.right(j.u))<r+.72:return False
            elif np.linalg.norm(delta)<=r+j.width/2+.4:return False
        return True
    def add_sign(k,p,u,seed):
        if not ft._owns(box,*p) or not open_at(p,.58) or not room(p,.83):return
        width=art.SIZE[k][0]
        foot=np.array([p,p-u*width/2,p+u*width/2])
        if not all(open_at(q,.35) and room(q,.28) for q in foot) or not region.land(frame,foot,sea):return
        z=np.asarray(ground(foot))
        if np.isfinite(z).all() and np.ptp(z)<.78:
            jobs.append(Job(k,p,u,float(z[0]),width,seed=seed))

    # Pass points come only from mapped road nodes, never nearby hiking saddles.
    for k,p,seed in sorted(region.sites(frame,box),key=lambda site:(site[0]!='pass',site[2])):
        if k in ('bay','toll'):continue
        hit=ex._nearest(p,main)
        if not hit:continue
        dist,fid,sp,line,_,_,base,u=hit
        if k in ('pass','herd'):
            if dist>(28 if k=='pass' else 115) or (k=='herd' and sp.cls=='motorway'):continue
            s=ft._project(line,base[None])[0]
            length=ft._arclen(line)[-1]
            for side in ([roads._travel(sp)] if sp.oneway else [1,-1]):
                offset=12 if k=='pass' else 83
                target=s-offset*side
                if k=='pass' and not 4<target<length-4:target=s
                if not 0<=target<=length:continue
                centre,t=ft._at(line,np.array([target]))
                right=kh.right(t[0]*side)
                if k=='herd' and any(j.kind=='herd' and j.u@right>.5 for j in jobs):continue
                for extra in ((3.35,4.3,2.6) if k=='pass' else (2.1,3.3)):
                    before=len(jobs)
                    add_sign(k,centre[0,:2]+right*(sp.width/2+extra),right,seed)
                    if len(jobs)>before:break
            continue
        if not ft._owns(box,*p) or sp.cls=='motorway':continue
        w,d,_=art.SIZE[k]
        if not sp.width/2+d+.85<dist<(54 if k in ('fuel','cafe') else 32):continue
        if k=='fuel' and fuel is not None and len(fuel):continue
        if k=='memorial' and not profile and seed%4:continue
        if any(j.kind==k and np.linalg.norm(j.c-p)<110 for j in jobs):continue
        if abs((p-base)@u)>3.5:continue
        u=kh.frontage(hit,p)
        n=kh.right(u)
        pts=np.array([p+a*u+b*n for a in (-w/2,-w/4,0,w/4,w/2) for b in (-d,0,d)])
        if not room(p,math.hypot(w/2,d)) or not all(open_at(q,.84) for q in pts):continue
        if not region.land(frame,pts,sea):continue
        z=np.asarray(ground(pts))
        if not np.isfinite(z).all() or np.ptp(z)>.65:continue
        if k in ('cafe','fuel') and np.mean(z)<1400:continue
        jobs.append(Job(k,p,u,float(np.mean(z)),w,seed=seed))

    # Regular posts on open stretches. Snow extensions need high terrain.
    candidates=[]
    for fid,sp,line,_ in main:
        if sp.cls=='unclassified' or sp.kind=='dirt':continue
        for s,p,u in stations(line,box,46.,13.,20):
            for side in (1,-1):
                c=p+kh.right(u)*side*(sp.width/2+1.08)
                if not ft._owns(box,*c) or not open_at(c,.47):continue
                candidates.append((c,u*side,p,roll((fid,int(s)),'snow')))
    if candidates:
        z=np.asarray(ground(np.vstack([[c,p] for c,u,p,k in candidates]))).reshape(-1,2)
        for (c,u,p,k),(h,road) in zip(candidates,z):
            if not np.isfinite(h+road) or abs(h-road)>.56 or not room(c,.45):continue
            kind='snow' if road>2250 or road>1750 and k<45 else 'post'
            jobs.append(Job(kind,c,u,float(h),art.SIZE[kind][0],seed=k))
    return jobs

def attach(bld,jobs,box,kit=art):
    # Limit dense rockfall mesh batches before handing them to the normal LOD exporter.
    group=[];cost=0
    for j in jobs:
        n=1050 if j.kind=='net' else 650 if j.kind in ('cafe','fuel','lookout') else 230
        if cost+n>49000:
            bld=geroads.attach(bld,group,box,kit=kit)
            group=[];cost=0
        group.append(j);cost+=n
    return geroads.attach(bld,group,box,kit=kit)
