"""Tajik mountain corridors. Use native deck and tunnel geometry and a compact OSM site index."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math,sys
import numpy as np
import azinfra,euguardrails,exitsigns,furniture as ft,roads
import kghighways as kg,kzhighways as kh,tajikistan as tj,tjhighart as art
from geroadart import Job
from rudetail import roll

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tj_highways.bin').read_bytes()))

def interior(frame,box):
    x,y,X,Y=box
    grid=np.array([(a,b) for a in (x,(x+X)/2,X) for b in (y,(y+Y)/2,Y)])
    la,lo,_=frame.enu_to_geodetic(*grid.T,0.)
    return 36.5<la[4]<41.2 and 67.2<lo[4]<75.3 and tj.inside(la,lo)

def land(frame,p,sea):
    return tj.inside(*frame.enu_to_geodetic(*p.T,0.)[:2]) and kh.dry(frame,p,sea)

def galleries(frame,box):return kg.galleries(frame,box,data)
def sites(frame,box):return kg.sites(frame,box,data)
def surfaces(*args,**kw):return kg.surfaces(*args,**kw,profile=sys.modules[__name__])
def attach(bld,jobs,box):return kg.attach(bld,jobs,box,kit=art)

def plan(frame,box,lines,cells,chunks,props,barriers,obstacles,rings,walls,ground,bands=None,sea=None,decks=()):
    if not interior(frame,box):return []
    # Ground jobs must not intercept the visible bridge decks.
    jobs=kg.plan(frame,box,lines,cells,chunks,props,barriers,obstacles+list(decks),rings,walls,
                 ground,bands,sea,profile=sys.modules[__name__])
    guard=euguardrails._rail_segments(barriers)
    for i,j in enumerate(jobs):
        if j.kind not in ('portal','shed_portal'):continue
        lat,lon,_=frame.enu_to_geodetic(*j.c,0.)
        d,k=min((math.hypot((lat-y)*111100,(lon-x)*86900),k) for y,x,k in data()['tubes'])
        if d<65:jobs[i]=j._replace(kind='portal',seed=k)
        else:jobs[i]=j._replace(seed=-1)
    # Only treat narrow native road decks. Keep the route, clearance and driving surface intact.
    free=azinfra.clearance([],rings,props,obstacles,bands)
    for deck in decks:
        line=np.asarray(deck['n'])
        width=deck['w']
        if not 3.45<=width<=9.8 or len(line)<2:continue
        length=ft._arclen(line)[-1]
        if length<5 or length>220:continue
        n=math.ceil(length/5)
        p,_=ft._at(line,np.linspace(0,length,n+1))
        for i,(a,b) in enumerate(zip(p,p[1:])):
            w=np.linalg.norm(b[:2]-a[:2])
            if w<2 or abs(b[2]-a[2])>.18*w:continue
            for s in (-1,1):
                u=(b[:2]-a[:2])*s/w
                c=(a[:2]+b[:2])*.5-kh.right(u)*(width/2+.25)
                if not ft._owns(box,*c):continue
                pts=np.array([c+t*w*u for t in (-.5,0,.5)])
                if any(not free(t,.32) or euguardrails._near_barrier(t,guard,1.4) for t in pts):continue
                if not tj.inside(*frame.enu_to_geodetic(*pts.T,0.)[:2]):continue
                jobs.append(Job('span',c,u,float((a[2]+b[2])/2),w,s*(b[2]-a[2]),seed=i))
    main=[r for r in lines if r[1].cls in ('motorway','trunk','primary','secondary') and
          r[1].kind=='paved' and not r[1].link and len(r[2])>=2]
    clear=azinfra.clearance(lines,rings,props,obstacles+list(decks),bands)
    def vacant(p,r):
        return clear(p,r) and not euguardrails._near_barrier(p,guard,r+.25)
    for kind,p,key in sites(frame,box):
        if kind!='toll' or not main or not ft._owns(box,*p):continue
        # BeamNG.Earth can already have a toll island and booth on the plaza.
        if any(len(row)>2 and row[0]=='tollbooth' and np.linalg.norm(p-row[1:3])<55 for row in props):continue
        hit=exitsigns._nearest(p,main)
        if not hit or hit[0]>18:continue
        _,fid,sp,line,_,_,c,t=hit
        if not 4.5<sp.width<26:continue
        u=kh.right(t)
        width=sp.width+7.
        # Keep every island outside every lane, including parallel carriageways.
        foot=np.array([c+u*(side*(width/2-1.23)+d)+t*l for side in (-1,1)
                       for d in (-1.,0.,1.) for l in (-2.5,0.,2.5)])
        if not all(vacant(q,.72) for q in foot) or not land(frame,foot,sea):continue
        levels=np.asarray(ground(np.vstack([foot,c,c+3*t,c-3*t])))
        if not np.isfinite(levels).all() or np.ptp(levels)>1.27:continue
        if any(j.kind in ('gallery','portal','shed_portal') and np.linalg.norm(c-j.c)<16 for j in jobs):continue
        jobs=[j for j in jobs if abs((j.c-c)@t)>5.8 or abs((j.c-c)@u)>width/2+.6]
        jobs.append(Job('toll',c,u,float(max(levels[-3:])),width,seed=key))
    # Small fallen fragments at the toe of a cut, never in the travelled lanes.
    for wall in list(jobs):
        if wall.kind not in ('wall','net') or roll(tuple(np.round(wall.c,1)),'talus')>=12:continue
        c=wall.c+kh.right(wall.u)*.89
        if not ft._owns(box,*c):continue
        pts=np.array([c+d*wall.u for d in (-1.12,0,1.12)])
        if not all(vacant(q,.48) for q in pts) or not land(frame,pts,sea):continue
        z=ground(pts)
        if np.isfinite(z).all() and np.ptp(z)<.29:
            jobs.append(Job('rubble',c,wall.u,float(z[1]),2.35,float(z[2]-z[0]),seed=wall.seed))
    return jobs
