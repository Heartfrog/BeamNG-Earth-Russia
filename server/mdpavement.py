"""Moldovan surface defaults, only after the native construction and wear gates."""
from functools import lru_cache
import math
import numpy as np
import regionalpavement as pv, regionalpaint as rp, furniture

@lru_cache(1)
def index():
    import mdnorth
    rings,quality,points=mdnorth.read('md_roads')
    cells={};sites={}
    for ring in rings:
        p=np.asarray(ring)
        y,x=np.floor(p.min(0)*200).astype(int)
        Y,X=np.floor(p.max(0)*200).astype(int)
        for i in range(y,Y+1):
            for j in range(x,X+1):cells.setdefault((i,j),[]).append(p)
    for row in points:sites.setdefault((int(row[1]*100),int(row[2]*100)),[]).append(row)
    return cells,quality,sites

def industrial(y,x):
    for p in index()[0].get((int(y*200),int(x*200)),()):
        a,b=p[:-1],p[1:]
        m=(a[:,0]>y)!=(b[:,0]>y)
        a,b=a[m],b[m]
        if np.count_nonzero(a[:,1]+(y-a[:,0])*(b[:,1]-a[:,1])/(b[:,0]-a[:,0])>x)%2:return True
    return False

def select(frame,p,sp,source,key,quality,roll,raw):
    if not key or sp.kind!='paved' or sp.link:return key
    import moldova
    y,x,_=frame.enu_to_geodetic(*p[[0,-1],:2].mean(0),0.)
    zone=moldova.zone(float(y),float(x))
    if not zone:return None
    local=sp.cls in pv.LOCAL
    works=local and industrial(y,x)
    bad='poor' if furniture._h01(source,'md-chip')<.5 else 'poor2'
    # Do not overwrite explicit asphalt, even inside a factory yard.
    if works and (key in pv.CONCRETE or (not raw and sp.surf in ('','paved',None))):
        if quality in ('good','excellent'):return key
        if quality in pv.ROUGH or roll<.64:return 'broken' if bad=='poor' else 'broken2'
        return 'slabs'
    if key in pv.CONCRETE or quality in pv.ROUGH:return key
    major=sp.cls in pv.MAJOR
    if quality=='excellent' or (major and quality=='good'):return 'new'
    if quality=='good':return 'standard'
    if quality=='intermediate':return 'repaired' if roll<.64 else 'weathered'
    if works:return bad if roll<.39 else 'repaired'
    if zone=='Chișinău':
        if rp.distance2(y,x,47.0246,28.8323)<2400**2 and sp.cls!='service':return 'new'
        if local:return bad if roll<.14 else 'repaired' if roll<.74 else 'standard'
        return 'standard'
    if sp.cls=='motorway':return 'new'
    corridor=.5+.31*math.sin(x*28+y*13)+.19*math.cos(y*31-x*11)
    if major:
        if sp.urban:return 'standard'
        if corridor<(.56 if sp.cls=='trunk' else .30):return 'new'
        return 'weathered' if corridor>.68 else 'repaired'
    if sp.cls in ('secondary','tertiary'):
        if sp.urban:return 'standard' if corridor<.39 else 'repaired'
        return bad if corridor>.82 else 'repaired' if corridor>.23 else 'weathered'
    if local:
        town=zone=='Bălți' or any(rp.distance2(y,x,Y,X)<r*r for Y,X,r in pv.centres('MD'))
        if roll<(.16 if town else .36):return bad
        if roll<.76:return 'repaired'
        return 'standard' if town else 'weathered'
    return key
