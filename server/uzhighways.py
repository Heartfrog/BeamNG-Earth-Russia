"""Uzbekistan freight corridors. Geometry is fitted to the game's final road alignment."""
from functools import lru_cache
from pathlib import Path
import sys,gzip,json
import numpy as np
import azinfra,euguardrails,exitsigns as ex,furniture as ft,roads
import kghighways as kg,kzhighways as kh,uzbekistan,uzhighart as art,uzpavement as pv
from uzguides import interior
from geroadart import Job

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/uz_highways.bin').read_bytes()))

def galleries(frame,box):return kg.galleries(frame,box,data)
def sites(frame,box):
    for row in kg.sites(frame,box,data):
        if row[0]=='pass':yield row

def land(frame,p,sea):
    return uzbekistan.inside(*frame.enu_to_geodetic(*p.T,0.)[:2]) and kh.dry(frame,p,sea)

def centre(frame,box):
    x,y,X,Y=box
    return frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)[:2]

def surfaces(frame,box,lines,chunks,rings,props,drives,ground,bands,sea=None):
    if not lines or not interior(frame,box):return []
    main=[r for r in kg.rural(lines) if r[1].kind=='paved' and r[1].cls in kh.MAIN]
    if not main:return []
    y,x=centre(frame,box)
    sand=pv.desert(y,x)
    kh.shoulders(chunks,main)
    if sand:
        # Use already clipped shoulders. No extra planes over crossings or side roads.
        for ch in chunks:
            if ch.get('layer')=='edge' and ch.get('m') in ('bne_edge_gravel','bne_dirt_gravel'):
                ch.update(m='bne_uz_sand',tl=16.,w=2.55)
    if x>64.7 and not pv.pass_area(y,x):return []
    free=azinfra.clearance(lines,rings,props,drives,bands)
    result=[];taken=[]
    for k,p,seed in kg.sites(frame,box,data):
        if k=='pass':continue
        hit=ex._nearest(p,main)
        if not hit or hit[0]>125:continue
        dist,fid,sp,line,_,_,base,u=hit
        la,lo,_=frame.enu_to_geodetic(*base,0.)
        way=pv.alignment(la,lo,u)
        if not way:continue
        route=data()['ways'][way][0]
        if route=='A380' and (sp.urban or not sand and k!='bay'):continue
        if sp.oneway:
            u=u*(sp.dir or 1)
            if (p-base)@kh.right(u)<-2:continue
        elif (p-base)@kh.right(u)<0:u=-u
        n=kh.right(u)
        # Clear a long, parallel gravel apron. Occupants are always on the outer half.
        for width,length in ([(14.,42.),(7.,30.)] if k=='bay' else [(13.,32.)]):
            c=base+n*(sp.width/2+width/2+.45)
            if not ft._owns(box,*c) or any(np.linalg.norm(c-b)<85 for b in taken):break
            foot=np.array([c+u*a+n*b for a in np.linspace(-length/2,length/2,15)
                           for b in np.linspace(-width/2,width/2,7)])
            if not all(free(q,1.65,fid) and free(q,.15) for q in foot):continue
            if not land(frame,foot,sea):continue
            z=ground(foot)
            if not np.isfinite(z).all() or np.ptp(z)>1.3:continue
            axis=np.array([c+u*t*length+n*d for t,d in ((-.5,-.45),(-.38,0),(0,0),(.38,0),(.5,-.45))])
            part=kh.gravel(axis,width)
            part['uz_stop']=(k,c.tolist(),u.tolist(),seed)
            result.append(part);taken.append(c);break
    return result

def plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands=None,sea=None,fuel=()):
    if not interior(frame,box):return []
    y,x=centre(frame,box)
    jobs=[]
    if pv.pass_area(y,x) or x>66 and any(getattr(sp,'mountain',False) for _,sp,_,_ in lines):
        jobs=kg.plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,
                     bands,sea,fuel,profile=sys.modules[__name__])
    pads=[r for r in obstacles if 'uz_stop' in r]
    if not pads:return jobs
    guard=euguardrails._rail_segments(barriers)
    free=azinfra.clearance(lines,rings,props,[r for r in obstacles if 'uz_stop' not in r],bands)
    for pad in pads:
        k,c,u,seed=pad['uz_stop']
        c=np.array(c);u=np.array(u);n=kh.right(u)
        if k=='fuel' and any(np.linalg.norm(c-np.asarray(r['pos'][:2]))<95
                             for site in fuel or () for r in site.get('props',()) if 'pos' in r):continue
        def place(kind,q,axis):
            if not ft._owns(box,*q):return
            w,d,_=art.SIZE[kind]
            pts=np.array([q+a*axis+b*kh.right(axis) for a in np.linspace(-w/2,w/2,9) for b in (-d,0,d)])
            if not all(free(p,.95) and not euguardrails._near_barrier(p,guard,1.25) for p in pts):return
            if any(np.linalg.norm(q-j.c)<w/2+j.width/2+1. for j in jobs):return
            z=np.asarray(ground(pts))
            if np.isfinite(z).all() and np.ptp(z)<.52:
                jobs.append(Job(kind,q,axis,float(np.mean(z)),w,seed=seed))
        if k=='bay':
            place('parking',c-u*11+n*(pad['w']/2-1.),kh.right(u))
            if pad['w']>10:
                for a in (-8.8,8.8):place('lorry',c+u*a+n*4.2,u)
        else:place(k,c+n*2.4,-u)
    return jobs

def attach(bld,jobs,box):return kg.attach(bld,jobs,box,kit=art)

def transmission(bld,frame,box,props,wires):
    import kzindustry,tjindustry,azoil
    if not interior(frame,box):return bld
    y,x=centre(frame,box)
    if x>64.7 or y<39.7:return bld
    kzindustry.bundle(frame,wires,'UZ')
    jobs,replace=tjindustry.towers(frame,box,props,uzbekistan)
    if not jobs:return bld
    result=azoil.attach(bld,jobs,box,[],[],tjindustry)
    if result is not bld:props[:]=[p for i,p in enumerate(props) if i not in replace]
    return result
